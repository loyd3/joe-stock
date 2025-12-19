#!/usr/local/bin/python
# -*- coding: utf-8 -*-

from datetime import datetime
import numpy as np
import talib as tl
from joestock.core.strategy import enter

__author__ = 'joe '
__date__ = '2023/3/10 '


# 平台突破策略
# 1.60日内某日收盘价>=60日均线>开盘价
# 2.且【1】放量上涨
# 3.且【1】间之前时间，任意一天收盘价与60日均线偏离在-5%~20%之间。
# 4.排除当日涨停股票（涨幅>=9.5%），风险极高
# 5.排除接近涨停股票（涨幅>=7%），风险很高
# 6.突破日应该是最近几日（不能是太久之前的突破）
def check(code_name, data, date=None, threshold=60):
    origin_data = data
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    if len(data.index) < threshold:
        return False

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data.loc[:, 'ma60'] = tl.MA(data['close'].values, timeperiod=60)
    data['ma60'].values[np.isnan(data['ma60'].values)] = 0.0

    data = data.tail(n=threshold)

    breakthrough_row = None
    breakthrough_idx = -1
    for idx, (_close, _open, _date, _ma60) in enumerate(zip(data['close'].values, data['open'].values, data['date'].values, data['ma60'].values)):
        if _open < _ma60 <= _close:
            if enter.check_volume(code_name, origin_data, date=datetime.date(datetime.strptime(_date, '%Y-%m-%d')), threshold=threshold):
                breakthrough_row = _date
                breakthrough_idx = idx
                break

    if breakthrough_row is None:
        return False

    # 突破日应该是最近5日内（不能是太久之前的突破）
    if breakthrough_idx < len(data.index) - 5:
        return False  # 突破日太早，可能已经失效

    data_front = data.loc[(data['date'] < breakthrough_row) & (data['ma60'] > 0)]
    for _close, _ma60 in zip(data_front['close'].values, data_front['ma60'].values):
        if not (-0.05 < ((_ma60 - _close) / _ma60) < 0.2):
            return False

    return True
