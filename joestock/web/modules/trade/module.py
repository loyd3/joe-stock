#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
交易模块
"""

from typing import List
from ..base import BaseModule, ModuleRoute
from .handlers.auto_trade_handler import (
    AutoTradeConfigHandler,
    AutoTradeOrdersHandler,
    AutoTradePositionsHandler,
    AutoTradeStatisticsHandler,
    AutoTradeLogsHandler
)

__author__ = 'myh'
__date__ = '2024/12/20'


class TradeModule(BaseModule):
    """交易模块"""
    
    def __init__(self):
        super().__init__(
            module_id='trade',
            module_name='自动交易',
            module_path='/joestock/trade'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """获取交易模块的所有路由"""
        return [
            ModuleRoute(r"/joestock/api/trade/config", AutoTradeConfigHandler),
            ModuleRoute(r"/joestock/api/trade/orders", AutoTradeOrdersHandler),
            ModuleRoute(r"/joestock/api/trade/positions", AutoTradePositionsHandler),
            ModuleRoute(r"/joestock/api/trade/statistics", AutoTradeStatisticsHandler),
            ModuleRoute(r"/joestock/api/trade/logs", AutoTradeLogsHandler),
        ]

