#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import concurrent.futures
import joestock.core.stockfetch as stf
import joestock.core.tablestructure as tbs
import joestock.lib.trade_time as trd
from joestock.lib.singleton_type import singleton_type

__author__ = 'joe '
__date__ = '2023/3/10 '


# 读取当天股票数据
class stock_data(metaclass=singleton_type):
    """
    读取并缓存指定日期的当天股票实时/基本行情数据（单例）。

    主要用途：
    1. 在每日基础数据作业 (`joestock/job/basic_data_daily_job.py`) 中被调用。
    2. 获取当天的全市场股票数据，用于存储到 `cn_stock_spot` 表中。
    3. 为 `stock_hist_data` 提供默认的股票列表来源。

    注意：
    由于是单例模式，同一进程生命周期内只会被初始化一次。
    """
    def __init__(self, date):
        try:
            self.data = stf.fetch_stocks(date)
        except Exception as e:
            logging.error(f"singleton.stock_data处理异常：{e}")

    def get_data(self):
        return self.data


# 读取股票历史数据
class stock_hist_data(metaclass=singleton_type):
    """
    并发读取并缓存一批股票的历史交易数据（单例）。

    主要用途：
    1. 在每日指标计算作业 (`joestock/job/indicators_data_daily_job.py`) 中使用，用于计算 KDJ, MACD 等指标。
    2. 在策略选股作业 (`joestock/job/strategy_data_daily_job.py`) 中使用，用于运行选股策略。
    3. 在 K 线形态作业 (`joestock/job/klinepattern_data_daily_job.py`) 中使用。

    实现细节：
    - 如果未提供股票列表，默认使用 `stock_data(date)` 获取的当天所有股票。
    - 使用 `ThreadPoolExecutor` 并发获取数据，提高效率。
    - 使用 `trd.get_trade_hist_interval` 优化获取时间段，支持缓存。
    """
    def __init__(self, date=None, stocks=None, workers=16):
        if stocks is None:
            sd = stock_data(date).get_data()
            # sd may be None or empty DataFrame
            if sd is None or getattr(sd, 'empty', False):
                self.data = None
                return
            _subset = sd[list(tbs.TABLE_CN_STOCK_FOREIGN_KEY['columns'])]
            stocks = [tuple(x) for x in _subset.values]
        # stocks may still be empty
        if not stocks:
            self.data = None
            return
        # safe to access stocks[0]
        date_start, is_cache = trd.get_trade_hist_interval(stocks[0][0])  # 提高运行效率，只运行一次
        _data = {}
        try:
            # max_workers是None还是没有给出，将默认为机器cup个数*5
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                future_to_stock = {executor.submit(stf.fetch_stock_hist, stock, date_start, is_cache): stock for stock
                                   in stocks}
                for future in concurrent.futures.as_completed(future_to_stock):
                    stock = future_to_stock[future]
                    try:
                        __data = future.result()
                        if __data is not None:
                            _data[stock] = __data
                    except Exception as e:
                        logging.error(f"singleton.stock_hist_data处理异常：{stock[1]}代码{e}")
        except Exception as e:
            logging.error(f"singleton.stock_hist_data处理异常：{e}")
        if not _data:
            self.data = None
        else:
            self.data = _data

    def get_data(self):
        return self.data
