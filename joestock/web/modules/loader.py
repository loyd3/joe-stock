#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
模块加载器
自动加载并注册所有模块
"""

import logging
from .registry import registry
from .stock_data.module import StockDataModule
from .ai_analysis.module import AIAnalysisModule
from .system_management.module import SystemManagementModule
from .user.module import UserModule
from .trade.module import TradeModule
from .hotspot.module import HotspotModule
from .stock_recommendation.module import StockRecommendationModule
from .financial_report.module import FinancialReportModule
from .daily_overview.module import DailyOverviewModule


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
    logging.error("开始加载所有模块")
    
    stock_data_module = StockDataModule()
    logging.error(f"创建 StockDataModule 实例: {stock_data_module}")
    registry.register(stock_data_module)
    logging.error("已注册 StockDataModule")
    
    registry.register(AIAnalysisModule())
    logging.error("已注册 AIAnalysisModule")
    
    registry.register(UserModule())
    logging.error("已注册 UserModule")
    
    registry.register(TradeModule())
    logging.error("已注册 TradeModule")
    
    registry.register(HotspotModule())
    logging.error("已注册 HotspotModule")
    
    registry.register(SystemManagementModule())
    logging.error("已注册 SystemManagementModule")
    
    registry.register(StockRecommendationModule())
    logging.error("已注册 StockRecommendationModule")

    registry.register(FinancialReportModule())
    logging.error("已注册 FinancialReportModule")

    registry.register(DailyOverviewModule())
    logging.error("已注册 DailyOverviewModule")

    logging.error(f"总共注册了 {len(registry._modules)} 个模块")


def get_all_routes():
    """
    获取所有已注册模块的路由
    
    Returns:
        所有模块的路由列表，用于注册到 Tornado 应用
    """
    return registry.get_all_routes()

