#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
K线形态识别核心模块

功能描述:
1. 封装了 TA-Lib 库的形态识别功能，用于识别 60 多种经典的 K 线形态（如两只乌鸦、十字星、锤头线等）。
2. 提供批量识别接口 (get_pattern_recognitions)，对历史 K 线序列进行滑动窗口识别。
3. 提供单点识别接口 (get_pattern_recognition)，识别指定日期或最新日期的形态特征。

项目使用情况:
1. 定时任务 (job/klinepattern_data_daily_job.py): 每日运行，计算所有股票的形态识别结果并持久化到数据库中。
2. 可视化引擎 (core/kline/visualization.py): 在生成 Bokeh 交互图表时调用，将识别出的形态标注在 K 线图上。
3. 回测系统 (core/backtest/multi_signal_backtest.py): 作为交易信号的一种来源，参与多信号组合回测。
"""

import logging

__author__ = 'joe '
__date__ = '2023/3/24 '


def get_pattern_recognitions(data, stock_column, end_date=None, threshold=120, calc_threshold=None):
    isCopy = False
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask]
        isCopy = True
    if calc_threshold is not None:
        data = data.tail(n=calc_threshold)
        isCopy = True
    if isCopy:
        data = data.copy()

    for k in stock_column:
        try:
            data.loc[:, k] = stock_column[k]['func'](data['open'].values, data['high'].values, data['low'].values, data['close'].values)
        except Exception as e:
            pass

    if data is None or len(data.index) == 0:
        return None

    if threshold is not None:
        data = data.tail(n=threshold).copy()

    return data


def get_pattern_recognition(code_name, data, stock_column, date=None, calc_threshold=12):
    try:
        # 增加空判断，如果是空返回 0 数据。
        if date is None:
            end_date = code_name[0]
        else:
            end_date = date.strftime("%Y-%m-%d")

        code = code_name[1]

        # 设置返回数组。
        # 增加空判断，如果是空返回 0 数据。
        if len(data.index) <= 1:
            return None

        stockStat = get_pattern_recognitions(data, stock_column, end_date=end_date, threshold=1,
                                             calc_threshold=calc_threshold)

        if stockStat is None:
            return None

        isHas = False
        for k in stock_column:
            if stockStat.iloc[0][k] != 0:
                isHas = True
                break

        if isHas:
            stockStat.loc[:, 'code'] = code
            return stockStat.iloc[0, -(len(stock_column) + 1):]

    except Exception as e:
        logging.error(f"pattern_recognitions.get_pattern_recognition处理异常：{code}代码{e}")

    return None
