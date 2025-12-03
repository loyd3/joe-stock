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
