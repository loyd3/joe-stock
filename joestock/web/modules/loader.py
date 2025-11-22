#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
模块加载器
自动加载并注册所有模块
"""

from .registry import registry
from .stock_data import StockDataModule
from .ai_analysis import AIAnalysisModule
from .system_management import SystemManagementModule
from .user import UserModule
from .trade import TradeModule


def load_all_modules():
    """加载所有模块"""
    # 注册所有模块
    registry.register(StockDataModule())
    registry.register(AIAnalysisModule())
    registry.register(SystemManagementModule())
    registry.register(UserModule())
    registry.register(TradeModule())


def get_all_routes():
    """获取所有模块的路由"""
    return registry.get_all_routes()

