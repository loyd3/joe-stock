#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：海龟交易法则 (Turtle Trade - 突破系统)
策略说明：经典的右侧突破策略，筛选出价格创下 60 日新高且伴随成交量确认的标的。

1. 在项目中的用途
- 趋势捕捉：识别市场中的新高标的，捕获主升浪。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_turtle_trade。
- 基础组件：作为“突破型”策略的基石，其 check_enter 方法常被其他复杂策略（如 parking_apron）复用。

2. 算法逻辑
- 新高确认：当日收盘价必须 >= 过去 60 个交易日的最高收盘价。
- 有效性验证：突破幅度应至少达到 2%，以过滤虚假的窄幅波动。
- 成交量确认：突破时成交量应在 5 日均量的 1.2-3 倍之间，体现出真实的资金推动而非散户行为。
"""

__author__ = 'joe '
__date__ = '2023/3/10 '

# 总市值
BALANCE = 200000

# 海龟交易法则
# 最后一个交易日收市价为指定区间内最高价
# 1.当日收盘价>=最近60日最高收盘价
# 2.排除当日涨停股票（涨幅>=9.5%），风险极高
# 3.排除接近涨停股票（涨幅>=7%），风险很高
# 4.突破时应该伴随放量（但不能异常放量）
# 5.突破应该有效（不能是假突破）
def check_enter(code_name, data, date=None, threshold=60):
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

    max_price = 0
    max_price_idx = -1
    for i, _close in enumerate(data['close'].values):
        if _close > max_price:
            max_price = _close
            max_price_idx = i

    last_close = data.iloc[-1]['close']

    if last_close < max_price:
        return False

    # 检查突破是否有效（突破幅度应该至少2%）
    if max_price > 0:
        breakthrough_ratio = (last_close - max_price) / max_price
        if breakthrough_ratio < 0.02:
            return False  # 突破幅度太小，可能是假突破

    # 检查成交量（突破时应该放量，但不能异常放量）
    if len(data.index) >= 5:
        import talib as tl
        data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
        data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
        last_vol = data.iloc[-1]['volume']
        last_vol_ma5 = data.iloc[-1]['vol_ma5']
        if last_vol_ma5 > 0:
            vol_ratio = last_vol / last_vol_ma5
            # 突破时成交量应该在1.2-3倍之间（应该放量，但不能异常放量）
            if vol_ratio < 1.2:
                return False  # 突破时没有放量，可能是假突破
            if vol_ratio > 3.0:
                return False  # 异常放量，风险较高

    return True
