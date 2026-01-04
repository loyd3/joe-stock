#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIAnalysis - AI 股票智能分析模块

专注于 AI 驱动的股票分析核心功能
"""

__version__ = "1.0.0"
__author__ = "Joe Stock Team"
__description__ = "AI-powered stock analysis module"

# 导入核心模块
from .core.workflow import AnalysisWorkflow, TradingAgentsGraph
from .services import DataService, AIService
from .default_config import DEFAULT_CONFIG
from .utils.stock_validator import prepare_stock_data, StockDataPreparer, StockDataPreparationResult

# 分析师模块（待迁移）
# from .core.analyst import (
#     NewsAnalyst,
#     SocialAnalyst,
#     MarketAnalyst,
#     FundamentalsAnalyst,
#     QuantitativeAnalyst,
# )

__all__ = [
    # 版本信息
    "__version__",
    "__author__",
    "__description__",
    # 工作流（主要接口）
    "AnalysisWorkflow",
    "TradingAgentsGraph",  # 向后兼容别名
    # 服务
    "DataService",
    "AIService",
    # 配置
    "DEFAULT_CONFIG",
    # 工具函数
    "prepare_stock_data",
    "StockDataPreparer",
    "StockDataPreparationResult",
    # 分析师（待迁移）
    # "NewsAnalyst",
    # "SocialAnalyst",
    # "MarketAnalyst",
    # "FundamentalsAnalyst",
    # "QuantitativeAnalyst",
]

