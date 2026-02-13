#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：放量跌停
策略说明：筛选出当日出现放量跌停特征的股票，通常用于风险警示或超跌反弹机会的储备观察。

1. 在项目中的用途
- 风险识别：识别市场中极度弱势的标的，作为反面教材或极端行情的研究样本。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_climax_limitdown。
- 模块集成：通过 tablestructure.py 注册，由 strategy_data_daily_job.py 统一调度。

2. 算法逻辑
- 跌幅要求：当日跌幅必须超过 9.5%（接近或达到跌停）。
- 成交活跃度：当日成交额不低于 2 亿元，确保有充足的流动性参与。
- 放量特征：当日成交量至少是过去 5 日平均成交量的 4 倍以上，体现恐慌性抛售。
"""

import numpy as np
import talib as tl

__author__ = 'joe '
__date__ = '2023/3/10 '

# 放量跌停
# 1.跌>9.5%
# 2.成交额不低于2亿
# 3.成交量至少是5日平均成交量的4倍
def check(code_name, data, date=None, threshold=60):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    if len(data.index) < threshold:
        return False

    p_change = data.iloc[-1]['p_change']
    if p_change > -9.5:
        return False

    data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
    data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0

    data = data.tail(n=threshold + 1)
    if len(data.index) < threshold + 1:
        return False

    # 最后一天收盘价
    last_close = data.iloc[-1]['close']
    # 最后一天成交量
    last_vol = data.iloc[-1]['volume']

    amount = last_close * last_vol

    # 成交额不低于2亿
    if amount < 200000000:
        return False

    data = data.head(n=threshold)

    mean_vol = data.iloc[-1]['vol_ma5']

    vol_ratio = last_vol / mean_vol
    if vol_ratio >= 4:
        return True
    else:
        return False
