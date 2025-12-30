#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据获取模块
封装股票数据获取功能，支持数据库优先策略、历史数据获取和持久化
"""

from .data_fetcher_service import DataFetcherService, get_data_fetcher

__all__ = [
    'DataFetcherService',
    'get_data_fetcher',
]

