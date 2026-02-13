#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：停机坪 (Parking Apron)
策略说明：筛选出放量涨停后，在高位进行窄幅缩量整理的标的，形态类似飞机在停机坪整装待发。

1. 在项目中的用途
- 强势股中继：捕获强势上涨过程中的整理中继形态，寻找二次爆发机会。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_parking_apron。
- 模块集成：通过调用 turtle_trade.check_enter 确保涨停日伴随有效的突破特征。

2. 算法逻辑
- 爆发要求：最近 15 日内必须有放量涨停（涨幅 > 9.5%）。
- 整理特征：涨停后的接连 3 个交易日，收盘价和开盘价必须始终维持在涨停日收盘价之上，且单日振幅限制在 3% 以内。
- 稳定性：整理期间股价运行平稳，涨跌幅维持在 -5% 到 5% 之间，体现出极强的控盘特征。
"""

from datetime import datetime
from joestock.core.strategy import turtle_trade

__author__ = 'joe '
__date__ = '2023/3/10 '


# 停机坪
# 1.最近15日有涨幅大于9.5%，且必须是放量上涨
# 2.紧接的下个交易日必须高开，收盘价必须上涨，且与开盘价不能大于等于相差3%
# 3.接下2、3个交易日必须高开，收盘价必须上涨，且与开盘价不能大于等于相差3%，且每天涨跌幅在5%间
# 4.排除当日涨停股票（买入点应该在涨停后第4天，而不是当日涨停时）
def check(code_name, data, date=None, threshold=15):
    origin_data = data
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask]
    if len(data.index) < threshold:
        return False

    # 排除当日涨停股票（买入点应该在涨停后，而不是当日涨停时）
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            # 当日涨停，买入点错误，排除
            return False
        if last_p_change >= 7.0:
            # 接近涨停，风险很高，排除
            return False

    data = data.tail(n=threshold)

    limitup_row = [1000000, '']
    # 找出涨停日
    for _close, _p_change, _date in zip(data['close'].values, data['p_change'].values, data['date'].values):
        if _p_change > 9.5:
            if turtle_trade.check_enter(code_name, origin_data, date=datetime.date(datetime.strptime(_date, '%Y-%m-%d')), threshold=threshold):
                limitup_row[0] = _close
                limitup_row[1] = _date
                if check_internal(data, limitup_row):
                    return True
    return False

def check_internal(data, limitup_row):
    limitup_price = limitup_row[0]
    limitup_end = data.loc[(data['date'] > limitup_row[1])]
    limitup_end = limitup_end.head(n=3)
    if len(limitup_end.index) < 3:
        return False

    consolidation_day1 = limitup_end.iloc[0]
    consolidation_day23 = limitup_end.tail(n=2)

    if not (consolidation_day1['close'] > limitup_price and consolidation_day1['open'] > limitup_price and
            0.97 < consolidation_day1['close'] / consolidation_day1['open'] < 1.03):
        return False

    for _close, _p_change, _open in zip(consolidation_day23['close'].values, consolidation_day23['p_change'].values, consolidation_day23['open'].values):
        if not (0.97 < (_close / _open) < 1.03 and -5 < _p_change < 5
                and _close > limitup_price and _open > limitup_price):
            return False

    return True
