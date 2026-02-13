#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：震荡市龙头战法 (N型低吸模式)
策略说明：筛选出首板涨停后，经历短期缩量回调并重新出现资金介入迹象的个股。

1. 在项目中的用途
- 短线战法：专门针对强势股的回调低吸机会。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_n_shape_low_buy。
- 机会捕捉：在洗盘结束、重新启动的临界点捕捉买入机会。

2. 算法逻辑
- 基因识别：必须在最近 10 日内出现过“首板”涨停（排除连板，追求第一波调整后的反抽）。
- 洗盘特征：涨停后第二天允许冲高回落，第三天必须低开低走进行缩量洗盘，且不能跌破首板涨停的起涨点。
- 启动确认：第四天（或观察期末尾）应有资金介入迹象，表现为价格企稳回升。
"""

import numpy as np
import talib as tl

__author__ = 'joe '
__date__ = '2023/3/10 '


# 震荡市的龙头战法（N型低吸模式）
# 策略逻辑：
# 1.第一天涨停（首板）
# 2.第二天继续冲高（不要买）
# 3.第三天低开低走（洗盘，缩量）
# 4.第四天低开，但有资金介入，快速拉升（买入点）
#
# 关键判断：
# 1.回调是否缩量
# 2.缩量后是否有资金介入（最关键）
# 3.首板后成功率较高
# 4.如果调整期跌破第一个涨停板的开盘价，则走弱
def check(code_name, data, date=None, threshold=10):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    
    # 至少需要10个交易日的数据
    if len(data.index) < threshold:
        return False
    
    # 取最近10个交易日的数据进行分析
    data = data.tail(n=threshold)
    
    # 计算5日均量，用于判断缩量和放量
    data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
    data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
    
    # 从后往前查找首板涨停日（第一天）
    first_limitup_idx = None
    first_limitup_open = None
    first_limitup_close = None
    first_limitup_volume = None
    
    for i in range(len(data) - 1, -1, -1):
        p_change = data.iloc[i]['p_change']
        # 找到涨停日（涨幅大于9.5%）
        if p_change > 9.5:
            first_limitup_idx = i
            first_limitup_open = data.iloc[i]['open']
            first_limitup_close = data.iloc[i]['close']
            first_limitup_volume = data.iloc[i]['volume']
            break
    
    # 如果没有找到首板涨停，返回False
    if first_limitup_idx is None:
        return False
    
    # 检查是否是首板（之前没有连续涨停）
    if first_limitup_idx > 0:
        prev_p_change = data.iloc[first_limitup_idx - 1]['p_change']
        if prev_p_change > 9.5:
            # 不是首板，返回False
            return False
    
    # 检查后续交易日是否足够
    if first_limitup_idx + 3 >= len(data):
        return False
    
    # 第二天：继续冲高（不要买）
    day2_idx = first_limitup_idx + 1
    day2_data = data.iloc[day2_idx]
    day2_open = day2_data['open']
    day2_close = day2_data['close']
    day2_p_change = day2_data['p_change']
    
    # 第二天应该高开或平开，收盘价应该高于首板收盘价或接近
    # 允许小幅回调，但不能大幅下跌
    if day2_open < first_limitup_close * 0.95:  # 低开超过5%，不符合
        return False
    
    # 第三天：低开低走（洗盘，缩量）
    day3_idx = first_limitup_idx + 2
    day3_data = data.iloc[day3_idx]
    day3_open = day3_data['open']
    day3_close = day3_data['close']
    day3_p_change = day3_data['p_change']
    day3_volume = day3_data['volume']
    day3_vol_ma5 = day3_data['vol_ma5']
    
    # 第三天必须低开
    if day3_open >= day2_close * 0.98:  # 低开幅度太小，不符合洗盘特征
        return False
    
    # 第三天必须低走（收盘价低于开盘价或下跌）
    if day3_close >= day3_open or day3_p_change > -2:
        return False
    
    # 第三天必须缩量（成交量小于首板成交量的70%，或小于5日均量）
    # 判断1：第三天成交量应该小于首板成交量的70%
    if day3_volume > first_limitup_volume * 0.7:
        return False
    
    # 判断2：第三天成交量应该小于5日均量（如果5日均量有效）
    if day3_vol_ma5 > 0:
        vol_ratio = day3_volume / day3_vol_ma5
        if vol_ratio > 0.8:  # 缩量不明显
            return False
    
    # 检查是否跌破首板开盘价（走弱信号）
    if day3_close < first_limitup_open:
        return False
    
    # 第四天：低开，但有资金介入，快速拉升（买入点）
    day4_idx = first_limitup_idx + 3
    day4_data = data.iloc[day4_idx]
    day4_open = day4_data['open']
    day4_close = day4_data['close']
    day4_p_change = day4_data['p_change']
    day4_volume = day4_data['volume']
    day4_vol_ma5 = day4_data['vol_ma5']
    day4_high = day4_data['high']
    
    # 排除第四天涨停的情况（买入点不应该在涨停时，风险极高）
    if day4_p_change >= 9.5:
        return False  # 第四天涨停，风险极高，排除
    if day4_p_change >= 7.0:
        return False  # 第四天接近涨停，风险很高，排除
    
    # 第四天必须低开
    if day4_open >= day3_close * 0.98:
        return False
    
    # 第四天必须有资金介入（放量）
    if day4_vol_ma5 > 0:
        vol_ratio = day4_volume / day4_vol_ma5
        if vol_ratio < 1.2:  # 放量不明显，资金介入不明确
            return False
    
    # 第四天必须上涨（收盘价高于开盘价）
    if day4_close <= day4_open:
        return False
    
    # 第四天涨幅应该较大（至少3%），但不超过7%（避免接近涨停）
    if day4_p_change < 3:
        return False
    if day4_p_change >= 7.0:
        return False  # 涨幅过大，接近涨停，风险很高
    
    # 成交额不低于1亿（确保有足够的流动性）
    amount = day4_close * day4_volume
    if amount < 100000000:  # 1亿
        return False
    
    # 可选：检查是否有十字星形态（底部逐步抬高）
    # 这里简化处理，主要关注量价关系
    
    return True

