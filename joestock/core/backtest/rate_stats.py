#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略收益统计工具模块：
用于计算股票在策略信号触发后，未来一段时间内的累计收益率序列。
主要为离线回测任务提供数据支持，帮助评估策略触发后的表现路径。
"""

import logging
import numpy as np
import pandas as pd

__author__ = 'joe '
__date__ = '2023/3/10 '


def get_rates(code_name, data, stock_column, threshold=101):
    """
    计算给定日期后每一天的累计收益率百分比。
    
    :param code_name: 元组 (触发日期, 股票代码)
    :param data: 该股票的历史行情 DataFrame (需包含 date 和 close 列)
    :param stock_column: 返回结果的列名定义 (通常对应数据库中的 1天, 3天...100天列)
    :param threshold: 计算的最大天数跨度，默认 101 天
    :return: 包含收益率序列的 pd.Series，若数据不足则返回 None
    """
    try:
        # 增加空判断，如果是空返回 None。
        if data is None:
            return None

        start_date = code_name[0]
        code = code_name[1]
        
        # 初始化返回数组，前两位固定为日期和代码
        stock_data_list = [start_date, code]

        # 过滤出触发日期之后的数据
        mask = (data['date'] >= start_date)
        data = data.loc[mask].copy()
        
        # 仅取 threshold 指定跨度内的数据
        data = data.head(n=threshold)

        if len(data.index) <= 1:
            return None

        # 以信号触发当天的收盘价作为基准价格
        close1 = data.iloc[0]['close']
        
        # 计算每一天相对于基准日的累计收益率百分比
        # 公式: (当前价格 - 基准价格) / 基准价格 * 100
        data.loc[:, 'sum_pct_change'] = np.around(100 * (data['close'].values - close1) / close1, decimals=2)

        # 遍历计算好的收益率，跳过基准日当天（收益率为0），将后续数值存入结果列表
        first = True
        col_len = len(data.columns)
        for row in data.values:
            if first:
                first = False
            else:
                stock_data_list.append(row[col_len-1])

        # 如果实际交易天数少于要求的列数，用 None 填充剩余部分
        _l = len(stock_column) - len(stock_data_list)
        for i in range(0, _l):
            stock_data_list.append(None)

    except Exception as e:
        logging.error(f"rate_stats.get_rates处理异常：{code}代码{e}")

    # 返回以 stock_column 为索引的 Series，方便直接更新到数据库
    return pd.Series(stock_data_list, index=stock_column)
