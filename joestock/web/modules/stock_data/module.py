#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票数据模块

提供股票数据查询、技术指标计算、数据管理等功能
"""

import logging
from typing import List
import joestock.web.dataTableHandler as dataTableHandler
import joestock.web.dataIndicatorsHandler as dataIndicatorsHandler
import joestock.web.dataManagementHandler as dataManagementHandler
from .handlers.integration_handler import StockDataIntegrationHandler, ExportIntegratedDataHandler
from .handlers.stock_detail_handler import StockDetailHandler
from .handlers.stock_tracking_handler import (
    StockTrackingHandler,
    StockTrackingAnalysisHandler,
    StockTrackingDailyAnalysisHandler,
    StockTrackingTriggerAnalysisHandler,
)
from .handlers.backtest_handler import StockBacktestHandler
from .handlers.signals_handler import StockSignalsHandler
from ..base import BaseModule, ModuleRoute


class StockDataModule(BaseModule):
    """
    股票数据模块
    
    提供以下功能：
    - 股票数据表查询
    - 技术指标计算和展示
    - 数据管理和导出
    - 数据整合
    """
    
    def __init__(self):
        super().__init__(
            module_id='stock-data',
            module_name='股票数据',
            module_path='/joestock'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取股票数据模块的所有路由
        
        Returns:
            路由列表，包含：
            - 数据表查询API
            - 技术指标API
            - 数据管理API
            - 数据整合API
        """
        routes = [
            # 数据表相关
            ModuleRoute(r"/joestock/api_data", dataTableHandler.GetStockDataHandler),
            ModuleRoute(r"/joestock/api/data/simple", dataTableHandler.GetStockDataSimpleHandler),
            ModuleRoute(r"/joestock/data", dataTableHandler.GetStockHtmlHandler),
            
            # 收藏功能相关（保留，因为其他页面使用）
            ModuleRoute(r"/joestock/control/attention", dataIndicatorsHandler.SaveCollectHandler),
            ModuleRoute(r"/joestock/api/favorites", dataIndicatorsHandler.GetFavoritesHandler),
            
            # 数据管理相关
            ModuleRoute(r"/joestock/data/management", dataManagementHandler.DataManagementHandler),
            ModuleRoute(r"/joestock/api/database/info", dataManagementHandler.GetDatabaseInfoHandler),
            ModuleRoute(r"/joestock/api/table/data", dataManagementHandler.GetTableDataHandler),
            ModuleRoute(r"/joestock/api/task/execute", dataManagementHandler.ExecuteTaskHandler),
            ModuleRoute(r"/joestock/api/task/status", dataManagementHandler.GetTaskStatusHandler),
            ModuleRoute(r"/joestock/api/data/execute-daily-job", dataManagementHandler.ExecuteDailyJobHandler),
            ModuleRoute(r"/joestock/api/data/latest", dataManagementHandler.GetLatestDataDateHandler),
            ModuleRoute(r"/joestock/api/data/export", dataManagementHandler.ExportDataHandler),
            ModuleRoute(r"/joestock/api/data/statistics", dataManagementHandler.GetStatisticsHandler),
            # 数据刷新专用接口（封装execute_daily_job.py）
            # ModuleRoute(r"/joestock/api/data/refresh", dataManagementHandler.ExecuteDailyJobAPIHandler),
            
            # 数据整合相关
            ModuleRoute(r"/joestock/api/stock-data/integrate", StockDataIntegrationHandler),
            ModuleRoute(r"/joestock/api/stock-data/export-integrated", ExportIntegratedDataHandler),
            
            # 股票详情相关
            ModuleRoute(r"/joestock/api/stock-detail/save", StockDetailHandler),
            ModuleRoute(r"/joestock/data/stock", StockDetailHandler),
            
            # 股票追踪相关
            ModuleRoute(r"/joestock/api/stock-tracking", StockTrackingHandler),
            ModuleRoute(r"/joestock/api/stock-tracking/analysis", StockTrackingAnalysisHandler),
            ModuleRoute(r"/joestock/api/stock-tracking/analysis/trigger-one", StockTrackingTriggerAnalysisHandler),
            ModuleRoute(r"/joestock/api/stock-tracking/analysis/run-daily", StockTrackingDailyAnalysisHandler),
            # 信号组合回测
            ModuleRoute(r"/joestock/api/stock-data/backtest", StockBacktestHandler),
            # 统一信号点（与回测同一套算法，供图表使用）
            ModuleRoute(r"/joestock/api/stock-data/signals", StockSignalsHandler),
        ]
        
        for route in routes:
            try:
                logging.error(f"路由: {route.pattern} -> {route.handler_class.__name__}")
            except Exception as e:
                logging.error(f"路由: {route.pattern} -> <unknown>: {e}")
        
        return routes

