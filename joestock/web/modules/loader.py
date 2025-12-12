#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
模块加载器
自动加载并注册所有模块
"""

from .registry import registry
from .stock_data.module import StockDataModule
from .ai_analysis.module import AIAnalysisModule
from .system_management.module import SystemManagementModule
from .user.module import UserModule
from .trade.module import TradeModule
from .hotspot.module import HotspotModule
from .stock_recommendation.module import StockRecommendationModule
from .company_profile.module import CompanyProfileModule


def load_all_modules():
    """
    加载并注册所有模块
    
    按顺序注册以下模块：
    1. StockDataModule - 股票数据模块
    2. AIAnalysisModule - AI分析模块
    3. SystemManagementModule - 系统管理模块
    4. UserModule - 用户模块
    5. TradeModule - 交易模块
    """
    registry.register(StockDataModule())
    registry.register(AIAnalysisModule())
    registry.register(UserModule())
    registry.register(TradeModule())
    registry.register(HotspotModule())
    registry.register(SystemManagementModule())
    registry.register(StockRecommendationModule())
    registry.register(CompanyProfileModule())


def get_all_routes():
    """
    获取所有已注册模块的路由
    
    Returns:
        所有模块的路由列表，用于注册到 Tornado 应用
    """
    return registry.get_all_routes()

