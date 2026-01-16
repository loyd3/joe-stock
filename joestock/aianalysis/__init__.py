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
from .config import config_manager, token_tracker
from .utils.stock_validator import prepare_stock_data, StockDataPreparer, StockDataPreparationResult

# 分析师模块
from .core.analyst import (
    create_news_analyst,
    create_social_media_analyst,
    create_market_analyst,
    create_fundamentals_analyst,
    create_quantitative_analyst,
)

# 研究员模块
from .core.researchers import (
    create_bull_researcher,
    create_bear_researcher,
)

# 管理模块
from .core.manager import (
    create_research_manager,
    create_risk_manager,
)

# 交易员模块
from .core.trader import (
    create_trader,
)

# 工具函数
from .utils import (
    StockUtils,
    StockMarket,
    GoogleToolCallHandler,
    is_china_stock,
    is_hk_stock,
    is_us_stock,
    get_stock_market_info,
)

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
    "config_manager",
    "token_tracker",
    # 工具函数
    "prepare_stock_data",
    "StockDataPreparer",
    "StockDataPreparationResult",
    # 分析师
    "create_news_analyst",
    "create_social_media_analyst",
    "create_market_analyst",
    "create_fundamentals_analyst",
    "create_quantitative_analyst",
    # 研究员
    "create_bull_researcher",
    "create_bear_researcher",
    # 管理模块
    "create_research_manager",
    "create_risk_manager",
    # 交易员
    "create_trader",
    # 工具函数
    "StockUtils",
    "StockMarket",
    "GoogleToolCallHandler",
    "is_china_stock",
    "is_hk_stock",
    "is_us_stock",
    "get_stock_market_info",
]  

