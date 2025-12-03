#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票推荐模块
"""

from typing import List
from .handlers.recommendation_handler import StockRecommendationHandler
from ..base import BaseModule, ModuleRoute


class StockRecommendationModule(BaseModule):
    """
    股票推荐模块
    
    提供以下功能：
    - 综合数据整合
    - 多维度评分
    - 股票推荐
    - 推荐结果查询
    """
    
    def __init__(self):
        super().__init__(
            module_id='stock-recommendation',
            module_name='股票推荐',
            module_path='/joestock'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取股票推荐模块的所有路由
        
        Returns:
            路由列表
        """
        return [
            # 股票推荐API
            ModuleRoute(
                r"/joestock/api/stock/recommendation",
                StockRecommendationHandler
            ),
        ]

