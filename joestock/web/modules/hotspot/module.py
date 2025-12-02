#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
热点一览模块

提供热点新闻数据的展示和查询功能
"""

from typing import List
import joestock.web.hotspotOverviewHandler as hotspotOverviewHandler
from ..base import BaseModule, ModuleRoute


class HotspotModule(BaseModule):
    """
    热点一览模块
    
    提供以下功能：
    - 热点新闻一览
    - 热点搜索
    - 热门话题
    """
    
    def __init__(self):
        super().__init__(
            module_id='hotspot',
            module_name='热点一览',
            module_path='/joestock/hotspot'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取热点模块的所有路由
        
        Returns:
            路由列表
        """
        return [
            # 热点一览 API
            ModuleRoute(r"/joestock/api/hotspot/overview", hotspotOverviewHandler.HotspotOverviewHandler),
            ModuleRoute(r"/joestock/api/hotspot/search", hotspotOverviewHandler.HotspotSearchHandler),
            ModuleRoute(r"/joestock/api/hotspot/trending", hotspotOverviewHandler.TrendingTopicsHandler),
            ModuleRoute(r"/joestock/api/hotspot/date-range", hotspotOverviewHandler.HotspotDateRangeHandler),
        ]

