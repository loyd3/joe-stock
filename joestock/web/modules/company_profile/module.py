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


class CompanyProfileModule(BaseModule):
    """
    公司档案模块
    
    提供以下功能：
    - 公司档案的创建、查询、更新
    - 按时间归档数据、信息、新闻
    - 档案数据查看和管理
    - 基于档案数据的AI分析
    """
    
    def __init__(self):
        super().__init__(
            module_id='company-profile',
            module_name='公司档案',
            module_path='/joestock'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取公司档案模块的所有路由
        
        Returns:
            路由列表
        """
        return [
            # 档案管理
            ModuleRoute(r"/joestock/api/company-profile", CompanyProfileHandler),
            ModuleRoute(r"/joestock/api/company-profile/list", CompanyProfileListHandler),
            
            # 档案数据
            ModuleRoute(r"/joestock/api/company-profile/data", CompanyProfileDataHandler),
            
            # 档案新闻
            ModuleRoute(r"/joestock/api/company-profile/news", CompanyProfileNewsHandler),
            
            # 档案分析
            ModuleRoute(r"/joestock/api/company-profile/analysis", CompanyProfileAnalysisHandler),
            
            # 档案快照
            ModuleRoute(r"/joestock/api/company-profile/snapshot", CompanyProfileSnapshotHandler),
        ]
