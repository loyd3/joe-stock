#!/usr/local/bin/python
# -*- coding: utf-8 -*-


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
