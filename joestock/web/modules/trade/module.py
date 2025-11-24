#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
交易模块

提供自动交易相关的API接口，包括：
- 交易配置管理
- 订单管理
- 持仓管理
- 交易统计
- 交易日志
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


class TradeModule(BaseModule):
    """
    交易模块
    
    提供基于策略选股的自动交易功能
    """
    
    def __init__(self):
        super().__init__(
            module_id='trade',
            module_name='自动交易',
            module_path='/joestock/trade'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取交易模块的所有路由
        
        Returns:
            路由列表，包含以下API端点：
            - /joestock/api/trade/config: 交易配置管理
            - /joestock/api/trade/orders: 订单管理
            - /joestock/api/trade/positions: 持仓管理
            - /joestock/api/trade/statistics: 交易统计
            - /joestock/api/trade/logs: 交易日志
        """
        return [
            ModuleRoute(r"/joestock/api/trade/config", AutoTradeConfigHandler),
            ModuleRoute(r"/joestock/api/trade/orders", AutoTradeOrdersHandler),
            ModuleRoute(r"/joestock/api/trade/positions", AutoTradePositionsHandler),
            ModuleRoute(r"/joestock/api/trade/statistics", AutoTradeStatisticsHandler),
            ModuleRoute(r"/joestock/api/trade/logs", AutoTradeLogsHandler),
        ]

