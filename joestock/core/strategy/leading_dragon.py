#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：龙头战法 (Leading Dragon - 陈小群体系)
策略说明：基于陈小群情绪龙头理论，筛选市场中具有极高辨识度、合力强、处于主线地位的龙头标的。

1. 在项目中的用途
- 核心选股：用于捕捉市场中最强势的主线龙头和妖股。
- 情绪监控：作为市场情绪的风向标，识别当前资金最认可的进攻方向。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_leading_dragon。
- 龙头预警：识别具有龙头潜质但尚未完全爆发的标的（爆发前预警）。

2. 算法逻辑
【已爆发龙头】check() 函数：
- 辨识度核心（涨停强度）：最近 5 个交易日内至少出现 2 次涨停（涨幅 > 9.5%），或者当前处于 2 连板及以上状态。
- 市场合力（流动性）：当日成交额不低于 5 亿元（龙头必须有足够的流动性承接大资金）。
- 趋势顺势：收盘价站稳 5 日、10 日均线，且 5 日均线向上。
- 排除杂毛：排除成交额过小（< 2亿）或涨幅过弱的干扰项。
- 容错与修复：关注炸板后能快速修复、始终维持在高位震荡或持续新高的标的。

【潜在龙头预警】check_potential() 函数：
- 资金关注度：成交额连续放大，最近3天成交额呈递增趋势。
- 价格突破：突破关键均线（20日线或60日线）或突破平台整理区间。
- 相对强度：最近3-5天累计涨幅领先（10%-20%区间，还未到涨停）。
- 量价配合：放量上涨，换手率从低位开始放大（3%-8%区间）。
- 情绪升温：连续上涨天数增加，振幅加大，但还未进入疯狂阶段。
- 板块共振：所属板块开始活跃（可选）。
"""

import numpy as np
import talib as tl

def check(code_name, data, date=None, threshold=20):
    """
    龙头战法选股核心函数（优化版）

    参数:
        code_name: 股票代码和名称
        data: 股票历史数据 DataFrame
        date: 截止日期
        threshold: 最少需要的交易日数据量

    返回:
        bool: 是否符合龙头战法标准
    """
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")

    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()

    # 龙头分析至少需要 20 个交易日数据
    if len(data.index) < threshold:
        return False

    # 1. 市场合力验证：成交额 (Amount = Close * Volume)
    # 龙头股必须有足够的成交额，陈小群强调"你不买总有人买"，流动性是关键。
    last_close = data.iloc[-1]['close']
    last_vol = data.iloc[-1]['volume']
    amount = last_close * last_vol

    # 优化：动态成交额门槛
    # 主板龙头：5亿以上；创业板/科创板：3亿以上；最低门槛2亿
    code = code_name[0] if isinstance(code_name, tuple) else str(code_name)
    if code.startswith(('688', '300')):  # 科创板/创业板
        min_amount = 300000000  # 3亿
    else:  # 主板
        min_amount = 500000000  # 5亿

    if amount < min_amount:
        return False

    # 2. 辨识度验证：涨停基因（优化版）
    # 提取最近 10 天的数据，扩大观察窗口
    recent_10_days = data.tail(n=10)
    recent_5_days = data.tail(n=5)

    limit_up_count_5d = 0  # 最近5天涨停次数
    limit_up_count_10d = 0  # 最近10天涨停次数
    consecutive_limit_up = 0  # 当前连板高度

    p_changes_5d = recent_5_days['p_change'].values
    p_changes_10d = recent_10_days['p_change'].values

    # 计算最近 5 天和 10 天涨停次数
    for pc in p_changes_5d:
        if pc >= 9.5:
            limit_up_count_5d += 1

    for pc in p_changes_10d:
        if pc >= 9.5:
            limit_up_count_10d += 1

    # 计算当前连板高度
    for i in range(len(p_changes_5d) - 1, -1, -1):
        if p_changes_5d[i] >= 9.5:
            consecutive_limit_up += 1
        else:
            break

    # 优化：龙头特征判断更灵活
    # 条件1：最近5天至少2个涨停
    # 条件2：当前连板2板及以上
    # 条件3：最近10天至少3个涨停（捕捉反复活跃的龙头）
    has_limit_up_gene = (
        limit_up_count_5d >= 2 or
        consecutive_limit_up >= 2 or
        limit_up_count_10d >= 3
    )

    if not has_limit_up_gene:
        return False

    # 3. 趋势与顺势验证（优化版）
    # 计算均线
    data.loc[:, 'ma5'] = tl.MA(data['close'].values, timeperiod=5)
    data.loc[:, 'ma10'] = tl.MA(data['close'].values, timeperiod=10)
    data.loc[:, 'ma20'] = tl.MA(data['close'].values, timeperiod=20)

    curr_ma5 = data.iloc[-1]['ma5']
    curr_ma10 = data.iloc[-1]['ma10']
    curr_ma20 = data.iloc[-1]['ma20']
    prev_ma5 = data.iloc[-2]['ma5']
    prev_ma10 = data.iloc[-2]['ma10']

    # 优化：允许短期回踩，但不能破位太多
    # 价格可以略低于MA5，但必须在MA10之上，且MA5向上
    price_above_ma10 = last_close >= curr_ma10 * 0.98  # 允许2%的容错
    ma5_uptrend = curr_ma5 > prev_ma5
    ma10_uptrend = curr_ma10 >= prev_ma10

    # 多头排列：MA5 > MA10 > MA20（允许小幅偏差）
    ma_alignment = curr_ma5 >= curr_ma10 * 0.99 and curr_ma10 >= curr_ma20 * 0.98

    # 趋势验证：价格在MA10之上 + MA5向上 + 均线多头排列
    if not (price_above_ma10 and ma5_uptrend and (ma_alignment or ma10_uptrend)):
        return False

    # 4. 情绪承接验证（优化版）
    # 当日表现不能太差，但允许正常回调
    curr_p_change = data.iloc[-1]['p_change']

    # 如果当前是涨停或接近涨停，直接通过
    if curr_p_change >= 9.0:
        pass
    # 如果是回调，但回调幅度不能太大
    elif curr_p_change < -3:
        return False
    # 如果是小幅回调，检查是否有承接（成交量不能萎缩太多）
    elif curr_p_change < 0:
        prev_vol = data.iloc[-2]['volume']
        vol_ratio = last_vol / prev_vol if prev_vol > 0 else 0
        # 回调时成交量不能萎缩超过50%
        if vol_ratio < 0.5:
            return False

    # 5. 振幅验证（优化版）
    # 龙头股波动通常较大，但要有承接
    amplitude = data.iloc[-1]['amplitude']

    # 如果是涨停板，振幅可以较小
    if curr_p_change >= 9.5:
        if amplitude < 1:  # 一字板除外
            return False
    else:
        # 非涨停日，振幅不能太小（说明活跃度不够）
        if amplitude < 3:
            return False

    # 6. 新增：换手率验证
    # 龙头股需要有足够的换手，说明资金活跃
    if 'turnover' in data.columns:
        turnover = data.iloc[-1]['turnover']
        # 换手率至少要有2%，理想状态5%以上
        if turnover < 2.0:
            return False

    return True


def check_potential(code_name, data, date=None, threshold=20):
    """
    龙头预警功能：在爆发前识别潜在龙头

    核心思路：捕捉资金开始关注、价格开始启动、但还未进入疯狂涨停阶段的标的。
    这些股票往往具备：
    1. 成交额开始放大（资金关注度上升）
    2. 价格突破关键位置（技术面转强）
    3. 连续上涨但还未涨停（情绪升温但未过热）
    4. 换手率放大（筹码开始活跃）
    5. 量价配合良好（健康的上涨）

    参数:
        code_name: 股票代码和名称
        data: 股票历史数据 DataFrame
        date: 截止日期
        threshold: 最少需要的交易日数据量

    返回:
        bool: 是否符合潜在龙头标准
    """
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")

    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()

    # 至少需要 30 个交易日数据（需要更长的历史来判断突破）
    if len(data.index) < max(threshold, 30):
        return False

    code = code_name[0] if isinstance(code_name, tuple) else str(code_name)

    # 计算均线
    data.loc[:, 'ma5'] = tl.MA(data['close'].values, timeperiod=5)
    data.loc[:, 'ma10'] = tl.MA(data['close'].values, timeperiod=10)
    data.loc[:, 'ma20'] = tl.MA(data['close'].values, timeperiod=20)
    data.loc[:, 'ma60'] = tl.MA(data['close'].values, timeperiod=60)

    last_close = data.iloc[-1]['close']
    last_vol = data.iloc[-1]['volume']
    curr_p_change = data.iloc[-1]['p_change']

    # ========== 1. 排除已经爆发的龙头（已经涨停的不算预警） ==========
    recent_5_days = data.tail(n=5)
    limit_up_count = sum(1 for pc in recent_5_days['p_change'].values if pc >= 9.5)

    # 如果最近5天已经有2次以上涨停，说明已经爆发了，不是"潜在"龙头
    if limit_up_count >= 2:
        return False

    # 如果当天涨停，也不算预警（已经爆发）
    if curr_p_change >= 9.5:
        return False

    # ========== 2. 成交额门槛：资金开始关注 ==========
    amount = last_close * last_vol

    # 潜在龙头的成交额门槛可以比已爆发龙头低一些
    # 主板：2亿以上；创业板/科创板：1.5亿以上
    if code.startswith(('688', '300')):
        min_amount = 150000000  # 1.5亿
    else:
        min_amount = 200000000  # 2亿

    if amount < min_amount:
        return False

    # ========== 3. 成交额放大趋势：资金关注度上升 ==========
    recent_3_days = data.tail(n=3)
    amounts_3d = []
    for i in range(len(recent_3_days)):
        close = recent_3_days.iloc[i]['close']
        vol = recent_3_days.iloc[i]['volume']
        amounts_3d.append(close * vol)

    # 检查成交额是否呈递增趋势（至少2天递增）
    amount_increasing = 0
    for i in range(1, len(amounts_3d)):
        if amounts_3d[i] > amounts_3d[i-1] * 1.1:  # 增长10%以上
            amount_increasing += 1

    # 至少有1天成交额明显放大
    if amount_increasing < 1:
        return False

    # ========== 4. 价格突破：突破关键均线或平台 ==========
    curr_ma5 = data.iloc[-1]['ma5']
    curr_ma10 = data.iloc[-1]['ma10']
    curr_ma20 = data.iloc[-1]['ma20']
    curr_ma60 = data.iloc[-1]['ma60']

    prev_close = data.iloc[-2]['close']
    prev_ma20 = data.iloc[-2]['ma20']
    prev_ma60 = data.iloc[-2]['ma60']

    # 突破判断：
    # 1. 突破20日线（前一天在下方，今天在上方）
    breakthrough_ma20 = (prev_close < prev_ma20 * 1.02) and (last_close > curr_ma20)

    # 2. 突破60日线（前一天在下方，今天在上方）
    breakthrough_ma60 = (prev_close < prev_ma60 * 1.02) and (last_close > curr_ma60)

    # 3. 站稳20日线且20日线开始向上
    ma20_uptrend = curr_ma20 > prev_ma20
    above_ma20 = last_close > curr_ma20 * 1.02

    # 4. 价格在所有均线之上（多头排列）
    above_all_ma = (last_close > curr_ma5 and last_close > curr_ma10 and
                    last_close > curr_ma20 and curr_ma5 > curr_ma10)

    # 至少满足一个突破条件
    has_breakthrough = (breakthrough_ma20 or breakthrough_ma60 or
                       (above_ma20 and ma20_uptrend) or above_all_ma)

    if not has_breakthrough:
        return False

    # ========== 5. 相对强度：连续上涨但未过热 ==========
    recent_5_days = data.tail(n=5)
    p_changes_5d = recent_5_days['p_change'].values

    # 计算最近5天累计涨幅
    cumulative_gain_5d = sum(p_changes_5d)

    # 计算最近3天累计涨幅
    cumulative_gain_3d = sum(p_changes_5d[-3:])

    # 连续上涨天数
    consecutive_up_days = 0
    for i in range(len(p_changes_5d) - 1, -1, -1):
        if p_changes_5d[i] > 0:
            consecutive_up_days += 1
        else:
            break

    # 相对强度判断：
    # 1. 最近5天累计涨幅在10%-30%之间（太低说明不够强，太高说明已经过热）
    # 2. 最近3天累计涨幅在5%-20%之间
    # 3. 至少连续2天上涨
    strong_momentum = (10 <= cumulative_gain_5d <= 30 and
                      5 <= cumulative_gain_3d <= 20 and
                      consecutive_up_days >= 2)

    if not strong_momentum:
        return False

    # ========== 6. 换手率：筹码开始活跃 ==========
    if 'turnover' in data.columns:
        turnover = data.iloc[-1]['turnover']

        # 计算最近5天平均换手率
        avg_turnover_5d = recent_5_days['turnover'].mean()

        # 换手率要求：
        # 1. 当日换手率在3%-15%之间（太低说明不活跃，太高说明已经过热）
        # 2. 当日换手率 > 最近5天平均换手率（说明活跃度在上升）
        if not (3 <= turnover <= 15 and turnover > avg_turnover_5d * 0.8):
            return False

    # ========== 7. 量价配合：放量上涨 ==========
    # 计算最近5天平均成交量
    avg_vol_5d = recent_5_days['volume'].mean()

    # 当日成交量应该大于最近5天平均（说明资金在进场）
    vol_ratio = last_vol / avg_vol_5d if avg_vol_5d > 0 else 0

    if vol_ratio < 1.0:  # 至少要等于或大于平均量
        return False

    # ========== 8. 振幅验证：活跃但未疯狂 ==========
    amplitude = data.iloc[-1]['amplitude']

    # 振幅在3%-10%之间（太小说明不活跃，太大说明波动过于剧烈）
    if not (3 <= amplitude <= 10):
        return False

    # ========== 9. 当日表现：不能是大跌 ==========
    # 当日涨幅应该为正，或者小幅回调（不超过-2%）
    if curr_p_change < -2:
        return False

    # ========== 10. 趋势验证：均线多头排列或即将形成 ==========
    # MA5 > MA10 或者 MA5 接近 MA10（即将金叉）
    ma_trend_ok = (curr_ma5 >= curr_ma10 * 0.98)

    if not ma_trend_ok:
        return False

    return True
