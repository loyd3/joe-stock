#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票数据模块
"""

from typing import List
import joestock.web.dataTableHandler as dataTableHandler
import joestock.web.dataIndicatorsHandler as dataIndicatorsHandler
import joestock.web.dataManagementHandler as dataManagementHandler
from .handlers.integration_handler import StockDataIntegrationHandler, ExportIntegratedDataHandler
from ..base import BaseModule, ModuleRoute


class StockDataModule(BaseModule):
    """股票数据模块"""
    
    def __init__(self):
        super().__init__(
            module_id='stock-data',
            module_name='股票数据',
            module_path='/joestock'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """获取股票数据模块的所有路由"""
        return [
            # 数据表相关
            ModuleRoute(r"/joestock/api_data", dataTableHandler.GetStockDataHandler),
            ModuleRoute(r"/joestock/api/data/simple", dataTableHandler.GetStockDataSimpleHandler),
            ModuleRoute(r"/joestock/data", dataTableHandler.GetStockHtmlHandler),
            
            # 技术指标相关
            ModuleRoute(r"/joestock/data/indicators", dataIndicatorsHandler.GetDataIndicatorsHandler),
            ModuleRoute(r"/joestock/control/attention", dataIndicatorsHandler.SaveCollectHandler),
            ModuleRoute(r"/joestock/api/favorites", dataIndicatorsHandler.GetFavoritesHandler),
            
            # 数据管理相关
            ModuleRoute(r"/joestock/data/management", dataManagementHandler.DataManagementHandler),
            ModuleRoute(r"/joestock/api/database/info", dataManagementHandler.GetDatabaseInfoHandler),
            ModuleRoute(r"/joestock/api/table/data", dataManagementHandler.GetTableDataHandler),
            ModuleRoute(r"/joestock/api/task/execute", dataManagementHandler.ExecuteTaskHandler),
            ModuleRoute(r"/joestock/api/task/status", dataManagementHandler.GetTaskStatusHandler),
            ModuleRoute(r"/joestock/api/data/latest", dataManagementHandler.GetLatestDataDateHandler),
            ModuleRoute(r"/joestock/api/data/export", dataManagementHandler.ExportDataHandler),
            ModuleRoute(r"/joestock/api/data/statistics", dataManagementHandler.GetStatisticsHandler),
            
            # 数据整合相关
            ModuleRoute(r"/joestock/api/stock-data/integrate", StockDataIntegrationHandler),
            ModuleRoute(r"/joestock/api/stock-data/export-integrated", ExportIntegratedDataHandler),
        ]

