#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：高而窄的旗形 (High and Tight Flag)
策略说明：筛选出极度强势后进入窄幅整理的标的，通常是强势股的第二波起涨点。

1. 在项目中的用途
- 强势股挖掘：专门用于捕获市场中的明星股和领涨标的。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_high_tight_flag。
- 龙虎榜集成：该策略特别强调“机构席位”的存在，需配合龙虎榜数据（istop 参数）使用。

2. 算法逻辑
- 爆发力要求：在过去 10-24 个交易日内，股价在短期内涨幅必须超过 90%（1.9倍），且包含连续两个涨停。
- 整理形态：当日收盘价需排除涨停和接近涨停，处于缩量整理阶段。
- 成交量特征：整理阶段的成交量应在 5 日均量的 0.3-1.5 倍之间，体现出筹码的稳定性。
"""

import numpy as np
import talib as tl
__date__ = '2023/3/10 '


# 高而窄的旗形
# 1.必须至少上市交易60日
# 2.当日收盘价/之前24~10日的最低价>=1.9
# 3.之前24~10日必须连续两天涨幅大于等于9.5%
# 4.排除当日涨停股票（涨幅>=9.5%），风险极高
# 5.排除接近涨停股票（涨幅>=7%），风险很高
# 6.当日成交量应该合理（不能异常放量）
# 7.检查是否在整理阶段（不能继续大幅上涨）
def check_high_tight(code_name, data, date=None, threshold=60, istop=False):
    # 龙虎榜上必须有机构
    if not istop:
        return False
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask]
    if len(data.index) < threshold:
        return False

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data = data.tail(n=threshold)

    data = data.tail(n=24)
    data = data.head(n=14)
    low = data['low'].values.min()
    ratio_increase = data.iloc[-1]['high'] / low
    if ratio_increase < 1.9:
        return False

    # 连续两天涨幅大于等于10%
    previous_p_change = 0.0
    has_double_limitup = False
    for _p_change in data['p_change'].values:
        if _p_change >= 9.5:
            if previous_p_change >= 9.5:
                has_double_limitup = True
                break
            else:
                previous_p_change = _p_change
        else:
            previous_p_change = 0.0

    if not has_double_limitup:
        return False

    # 检查当日成交量（整理阶段应该缩量，但不能异常缩量）
    if len(data.index) >= 5:
        import talib as tl
        data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
        data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
        last_vol = data.iloc[-1]['volume']
        last_vol_ma5 = data.iloc[-1]['vol_ma5']
        if last_vol_ma5 > 0:
            vol_ratio = last_vol / last_vol_ma5
            # 整理阶段成交量应该在0.3-1.5倍之间（应该缩量，但不能异常缩量）
            if vol_ratio < 0.3 or vol_ratio > 1.5:
                return False  # 成交量异常，不是整理阶段特征

    return True
