#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import datetime
import joestock.core.stockfetch as stf
from joestock.lib.singleton_type import singleton_type

__author__ = 'joe '
__date__ = '2023/3/10 '


# 读取股票交易日历数据
class stock_trade_date(metaclass=singleton_type):
    """
    获取并缓存股票交易日历数据（单例）。

    主要用途：
    1. 被 `joestock.lib.trade_time` 模块调用，用于提供基础的交易日判断逻辑。
    2. 支持 `is_trade_date(date)`（判断是否为交易日）和 `get_previous_trade_date(date)`（获取上个交易日）等函数的实现。
    
    特性：
    - 单例模式：确保整个进程周期内只请求一次交易日历数据，减少网络开销。
    - 容错机制：如果获取数据失败，默认回退到包含“今天”作为交易日，防止程序崩溃。
    """
    def __init__(self):
        try:
            self.data = stf.fetch_stocks_trade_date()
            # 如果获取失败，至少包含今天作为交易日
            if self.data is None or len(self.data) == 0:
                logging.warning("交易日历数据为空，使用默认值（包含今天）")
                self.data = {datetime.date.today()}
        except Exception as e:
            logging.error(f"singleton.stock_trade_date处理异常：{e}", exc_info=True)
            # 降级方案：至少包含今天作为交易日
            self.data = {datetime.date.today()}

    def get_data(self):
        return self.data
