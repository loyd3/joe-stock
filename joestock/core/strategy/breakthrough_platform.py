#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：突破平台
策略说明：筛选出在 60 日均线（MA60）附近进行长期横盘整理后，出现向上突破迹象的标的。

1. 在项目中的用途
- 爆发点捕捉：识别长期蓄势后的放量起涨点。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_breakthrough_platform。
- 模块集成：通过 tablestructure.py 注册，并调用 enter.check_volume 进行放量验证。

2. 算法逻辑
- 整理周期：要求标的至少有 60 个交易日的数据。
- 突破识别：股价从 MA60 下方以"穿透式"阳线向上突破。
- 成交量确认：突破日必须伴随显著的成交量放大（通过 enter.check_volume 验证）。
- 时效性：突破行为应发生在最近 5 个交易日内，确保信号的有效性。
"""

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
