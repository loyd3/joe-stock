#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
公司档案模块

提供公司档案的创建、查询、更新、数据归档和AI分析功能
"""

from typing import List
from ..base import BaseModule, ModuleRoute
from .handlers.profile_handler import (
    CompanyProfileHandler,
    CompanyProfileListHandler,
    CompanyProfileDataHandler,
    CompanyProfileNewsHandler,
    CompanyProfileAnalysisHandler,
    CompanyProfileSnapshotHandler
)
from .handlers.stock_tracking_handler import (
    StockTrackingHandler,
    StockTrackingAnalysisHandler
)


class DataResearchModule(BaseModule):
    """
    数据研究模块（父模块，包含公司档案等子页面）

    提供以下功能：
    - 数据驱动研究功能集合
    - 包含公司档案页面作为子模块
    """

    def __init__(self):
        super().__init__(
            module_id='data-research',
            module_name='数据研究',
            module_path='/data-research'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取公司档案模块的所有路由
        
        Returns:
            路由列表
        """
        return [
            # 父页面与公司档案相关路由
            ModuleRoute(r"/data-research", CompanyProfileHandler),
            # 保持原有后端 API 路径不变（公司档案功能）
            ModuleRoute(r"/joestock/api/company-profile", CompanyProfileHandler),
            ModuleRoute(r"/joestock/api/company-profile/list", CompanyProfileListHandler),
            ModuleRoute(r"/joestock/api/company-profile/data", CompanyProfileDataHandler),
            ModuleRoute(r"/joestock/api/company-profile/news", CompanyProfileNewsHandler),
            ModuleRoute(r"/joestock/api/company-profile/analysis", CompanyProfileAnalysisHandler),
            ModuleRoute(r"/joestock/api/company-profile/snapshot", CompanyProfileSnapshotHandler),
            # 股票追踪相关路由
            ModuleRoute(r"/joestock/api/stock-tracking", StockTrackingHandler),
            ModuleRoute(r"/joestock/api/stock-tracking/analysis", StockTrackingAnalysisHandler),
        ]
