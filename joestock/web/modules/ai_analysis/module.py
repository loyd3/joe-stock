#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
AI分析模块

提供基于大语言模型的股票智能分析和策略筛选功能
"""

from typing import List
import joestock.web.aiAnalysisHandler as aiAnalysisHandler
import joestock.web.aiConfigHandler as aiConfigHandler
import joestock.web.marketTrendAnalysisHandler as marketTrendAnalysisHandler
import joestock.web.chatbotHandler as chatbotHandler
from .handlers.strategy_screening_handler import StrategyScreeningHandler
from ..base import BaseModule, ModuleRoute


class AIAnalysisModule(BaseModule):
    """
    AI分析模块
    
    提供以下功能：
    - 股票AI智能分析
    - 策略筛选分析
    - AI配置管理
    """
    
    def __init__(self):
        super().__init__(
            module_id='ai-analysis',
            module_name='AI分析',
            module_path='/joestock/ai'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取AI分析模块的所有路由
        
        Returns:
            路由列表，包含：
            - AI分析API
            - 策略筛选API
            - AI配置管理API
        """
        return [
            # AI 分析 API
            ModuleRoute(r"/joestock/api/ai/analysis", aiAnalysisHandler.AIAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/analysis/existing", aiAnalysisHandler.GetExistingAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/analysis/stock-list", aiAnalysisHandler.GetAIAnalysisStockListHandler),
            ModuleRoute(r"/joestock/api/ai/analysis/delete", aiAnalysisHandler.DeleteAIAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/save", aiAnalysisHandler.SaveAIAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/status", aiAnalysisHandler.GetAIAnalysisStatusHandler),
            
            # 策略筛选 API
            ModuleRoute(r"/joestock/api/ai/strategy-screening", StrategyScreeningHandler),
            
            # 市场趋势分析 API
            ModuleRoute(r"/joestock/api/ai/market-trend", marketTrendAnalysisHandler.MarketTrendAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/market-trend/existing", marketTrendAnalysisHandler.GetExistingMarketAnalysisHandler),
            ModuleRoute(r"/joestock/api/ai/market-trend/sync-summary", marketTrendAnalysisHandler.SyncMarketSummaryHandler),
            ModuleRoute(r"/joestock/api/ai/market-trend/list", marketTrendAnalysisHandler.GetMarketAnalysisListHandler),
            ModuleRoute(r"/joestock/api/ai/market-trend/delete", marketTrendAnalysisHandler.DeleteMarketAnalysisHandler),
            
            # AI 配置管理
            ModuleRoute(r"/joestock/ai/config", aiConfigHandler.AIConfigHandler),
            ModuleRoute(r"/joestock/api/ai/config/list", aiConfigHandler.GetAIConfigListHandler),
            ModuleRoute(r"/joestock/api/ai/config", aiConfigHandler.GetAIConfigHandler),
            ModuleRoute(r"/joestock/api/ai/config/save", aiConfigHandler.SaveAIConfigHandler),
            ModuleRoute(r"/joestock/api/ai/config/delete", aiConfigHandler.DeleteAIConfigHandler),
            ModuleRoute(r"/joestock/api/ai/config/categories", aiConfigHandler.GetAIConfigCategoriesHandler),
            ModuleRoute(r"/joestock/api/ai/config/by-category", aiConfigHandler.GetAIConfigByCategoryHandler),
            
            # AI Chatbot
            ModuleRoute(r"/joestock/api/chatbot/message", chatbotHandler.ChatbotHandler),
        ]

