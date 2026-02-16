#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：动量三线买卖策略
策略说明：VIP 分批买 + 动量三线卖出的组合策略

1. 在项目中的用途
- 核心选股：基于7/13/40均线系统，捕捉回踩买点
- 买入时机：金叉后回踩7日线附近买入
- 卖出时机：配合动量三线三步卖出法（30分钟死叉、跌破13日线、跌破通道中线）
- 策略选股：作为每日定时任务的一部分，筛选结果存入数据库表 cn_stock_strategy_momentum_three_line

2. 算法逻辑
【买入信号】check() 函数：
- 均线系统：计算7日、13日、40日均线
- 金叉判断：7日线上穿13日线
- 回踩买点：
  * 买点1：金叉当日或金叉后价格站上40日线附近
  * 买点2（权重最高）：金叉后首次回踩7日线附近
  * 买点3：再次回踩7日线附近
- 趋势确认：价格在40日线上方，7日线向上
- 成交量确认：成交量放大，说明资金关注

【卖出信号】在自动交易引擎中实现：
- 第一步：30分钟级别7/13死叉（预警卖出）
- 第二步：跌破日线13日均线（减仓卖出）
- 第三步：跌破13日和40日均线通道的1/2处（清仓卖出）
"""

import numpy as np
import pandas as pd
import talib as tl


def check(code_name, data, date=None, threshold=40):
    """
    动量三线买入策略核心函数

    参数:
        code_name: 股票代码和名称
        data: 股票历史数据 DataFrame
        date: 截止日期
        threshold: 最少需要的交易日数据量

    返回:
        bool: 是否符合动量三线买入标准
    """
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")

    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()

    # 动量三线分析至少需要 40 个交易日数据
    if len(data.index) < threshold:
        return False

    # 计算均线
    data.loc[:, 'ma7'] = tl.MA(data['close'].values, timeperiod=7)
    data.loc[:, 'ma13'] = tl.MA(data['close'].values, timeperiod=13)
    data.loc[:, 'ma40'] = tl.MA(data['close'].values, timeperiod=40)

    # 获取最新数据
    last_close = data.iloc[-1]['close']
    last_vol = data.iloc[-1]['volume']
    curr_ma7 = data.iloc[-1]['ma7']
    curr_ma13 = data.iloc[-1]['ma13']
    curr_ma40 = data.iloc[-1]['ma40']
    prev_ma7 = data.iloc[-2]['ma7']
    prev_ma13 = data.iloc[-2]['ma13']

    # 1. 基本趋势验证：7日线向上，价格在40日线上方
    ma7_uptrend = curr_ma7 > prev_ma7
    price_above_ma40 = last_close > curr_ma40 * 0.95  # 允许5%的容错

    if not (ma7_uptrend and price_above_ma40):
        return False

    # 2. 金叉判断：7日线上穿13日线
    recent_10_days = data.tail(n=10)
    ma7_series = recent_10_days['ma7']
    ma13_series = recent_10_days['ma13']

    # 检查最近10天内是否有金叉
    golden_cross_found = False
    golden_cross_index = -1

    for i in range(len(recent_10_days) - 1):
        if ma7_series.iloc[i] <= ma13_series.iloc[i] and ma7_series.iloc[i+1] > ma13_series.iloc[i+1]:
            golden_cross_found = True
            golden_cross_index = i + 1
            break

    if not golden_cross_found:
        return False

    # 3. 回踩买点判断
    retrace_tolerance = 0.05  # 回踩容差5%

    # 买点1：金叉当日或金叉后价格站上40日线附近
    if golden_cross_index == len(recent_10_days) - 1:
        # 金叉当日
        if last_close > curr_ma40 * (1 - retrace_tolerance):
            return True

    # 买点2/3：回踩7日线附近
    # 检查当前价格是否在7日线附近
    near_ma7 = (last_close >= curr_ma7 * (1 - retrace_tolerance) and
                last_close <= curr_ma7 * (1 + retrace_tolerance * 1.5))

    # 检查最低价是否触及7日线
    last_low = data.iloc[-1]['low']
    touch_ma7 = last_low <= curr_ma7 * (1 + retrace_tolerance)

    if not (near_ma7 or touch_ma7):
        return False

    # 4. 成交量验证：当日成交量应该大于最近5天平均
    recent_5_days = data.tail(n=5)
    avg_vol_5d = recent_5_days['volume'].mean()

    if last_vol < avg_vol_5d * 0.8:  # 至少要达到平均量的80%
        return False

    # 5. 多头排列验证：7日线 > 13日线
    if curr_ma7 <= curr_ma13:
        return False

    return True


def check_sell_signal(code_name, data, date=None, df_30m=None):
    """
    动量三线卖出信号检查（三步卖出法）

    注意：这个函数主要用于回测和分析，实际自动交易中的卖出逻辑
    在 auto_strategy_trade.py 的 _check_positions_for_sell() 中实现

    参数:
        code_name: 股票代码和名称
        data: 股票历史数据 DataFrame（日线）
        date: 截止日期
        df_30m: 30分钟K线数据（可选）

    返回:
        int: 卖出步骤（0=不卖出，1=预警卖出，2=减仓卖出，3=清仓卖出）
    """
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")

    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()

    if len(data.index) < 40:
        return 0

    # 计算均线
    data.loc[:, 'ma7'] = tl.MA(data['close'].values, timeperiod=7)
    data.loc[:, 'ma13'] = tl.MA(data['close'].values, timeperiod=13)
    data.loc[:, 'ma40'] = tl.MA(data['close'].values, timeperiod=40)

    # 通道中线（黑线）
    data.loc[:, 'ma_mid_channel'] = (data['ma13'] + data['ma40']) / 2

    last_close = data.iloc[-1]['close']
    prev_close = data.iloc[-2]['close']
    curr_ma7 = data.iloc[-1]['ma7']
    prev_ma7 = data.iloc[-2]['ma7']
    curr_ma13 = data.iloc[-1]['ma13']
    prev_ma13 = data.iloc[-2]['ma13']
    curr_ma_mid = data.iloc[-1]['ma_mid_channel']
    prev_ma_mid = data.iloc[-2]['ma_mid_channel']

    # 第三步：跌破通道中线（最严重，清仓）
    if prev_close >= prev_ma_mid and last_close < curr_ma_mid:
        return 3

    # 第二步：跌破13日均线（减仓）
    if prev_close >= prev_ma13 and last_close < curr_ma13:
        return 2

    # 第一步：7日线死叉13日线（预警）
    # 如果有30分钟数据，使用30分钟死叉；否则使用日线死叉
    if df_30m is not None and not df_30m.empty:
        # 30分钟死叉逻辑（简化版）
        # 实际应用中需要更复杂的逻辑
        pass
    else:
        # 日线死叉
        if prev_ma7 >= prev_ma13 and curr_ma7 < curr_ma13:
            # 同时要求13日线向上（预防性卖出）
            if curr_ma13 > prev_ma13:
                return 1

    return 0
