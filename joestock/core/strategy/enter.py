#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：放量上涨
策略说明：筛选出当日出现温和放量上涨、且排除高位风险的标的。

1. 在项目中的用途
- 趋势确认：作为趋势启动的潜在信号，是项目中基础且核心的选股策略之一。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_enter。
- 模块集成：广泛被其他策略（如 backtrace_ma250, breakthrough_platform）作为成交量确认的辅助工具调用。

2. 算法逻辑
- 涨幅过滤：当日上涨至少 2% 且为阳线（收盘 > 开盘），但排除涨幅 >= 7% 的高位标的，秉承“宁愿错过也不被套”原则。
- 成交活跃度：当日成交额不低于 2 亿元，确保标的有足够的机构或大资金关注。
- 放量特征：当日成交量/5日平均成交量 >= 2，体现资金流入。
"""

import numpy as np
import talib as tl


__author__ = 'joe '
__date__ = '2023/3/10 '


# 放量上涨
# 1.当日比前一天上涨小于2%或收盘价小于开盘价
# 2.当日成交额不低于2亿
# 3.当日成交量/5日平均成交量>=2
# 4.排除当日涨停股票（涨幅>=9.5%），秉承"宁愿错过也不要被套"原则
def check_volume(code_name, data, date=None, threshold=60):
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
    # 排除当日涨停股票（涨幅>=9.5%），风险极高
    if p_change >= 9.5:
        return False
    # 排除接近涨停的股票（涨幅>=7%），风险很高
    if p_change >= 7.0:
        return False
    if p_change < 2 or data.iloc[-1]['close'] < data.iloc[-1]['open']:
        return False

    data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
    data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0

    data = data.tail(n=threshold + 1)
    if len(data) < threshold + 1:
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
    if vol_ratio >= 2:
        return True
    else:
        return False
