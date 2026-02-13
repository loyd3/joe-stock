#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：低 ATR 成长
策略说明：筛选出波动率（ATR）较低、趋势稳健且处于温和上涨阶段的标的，适合低风险偏好的稳健投资。

1. 在项目中的用途
- 稳健选股：寻找“慢牛”形态的股票，侧重于长期趋势的稳定性而非短期爆发力。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_low_atr。
- 风险控制：通过 ATR 指标过滤掉剧烈波动的个股，降低回撤风险。

2. 算法逻辑
- 波动率控制：过去 10 个交易日的平均真实波幅（ATR）必须小于 10，确保股价运行平稳。
- 趋势向上：过去 10 个交易日中，上涨的天数必须多于下跌的天数。
- 适度涨幅：最近 10 日的最高价与最低价之比需大于 1.1，确保标的有一定的向上动能，而非横盘死水。
"""

import numpy as np
import talib as tl
__date__ = '2023/3/10 '


# 低ATR成长
# 1.必须至少上市交易250日
# 2.最近10个交易日的最高收盘价必须比最近10个交易日的最低收盘价高1.1倍
# 3.排除当日涨停股票（涨幅>=9.5%），风险极高
# 4.排除接近涨停股票（涨幅>=7%），风险很高
# 5.当日成交量应该合理（不能异常放量）
# 6.检查趋势是否向上（上涨天数应该多于下跌天数）
def check_low_increase(code_name, data, date=None, ma_short=30, ma_long=250, threshold=10):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask]
    if len(data.index) < ma_long:
        return False

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data = data.tail(n=threshold)
    inc_days = 0
    dec_days = 0
    days_count = len(data.index)
    if days_count < threshold:
        return False

    # 区间最低点
    lowest_row = 1000000
    # 区间最高点
    highest_row = 0

    total_change = 0.0
    for _close, _p_change in zip(data['close'].values, data['p_change'].values):
        if _p_change > 0:
            total_change += abs(_p_change)
            inc_days = inc_days + 1
        elif _p_change < 0:
            total_change += abs(_p_change)
            dec_days = dec_days + 1

        if _close > highest_row:
            highest_row = _close
        elif _close < lowest_row:
            lowest_row = _close

    atr = total_change / days_count
    if atr > 10:
        return False

    ratio = (highest_row - lowest_row) / lowest_row

    if ratio <= 1.1:
        return False

    # 检查趋势是否向上（上涨天数应该多于下跌天数）
    if inc_days <= dec_days:
        return False  # 上涨天数不多于下跌天数，趋势可能转弱

    # 检查当日成交量（不能异常放量）
    if len(data.index) >= 5:
        import talib as tl
        data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
        data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
        last_vol = data.iloc[-1]['volume']
        last_vol_ma5 = data.iloc[-1]['vol_ma5']
        if last_vol_ma5 > 0:
            vol_ratio = last_vol / last_vol_ma5
            # 成交量应该在0.5-3倍之间（避免异常放量或缩量）
            if vol_ratio < 0.5 or vol_ratio > 3.0:
                return False  # 成交量异常，风险较高

    return True
