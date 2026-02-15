"""
每日数据概况模块定义
"""

from typing import List
from ..base import BaseModule, ModuleRoute
from .handlers import overview_handler


class DailyOverviewModule(BaseModule):
    """每日数据概况模块"""

    def __init__(self):
        super().__init__(
            module_id='daily_overview',
            module_name='每日数据概况',
            module_path='/joestock/daily-overview'
        )

    def get_routes(self) -> List[ModuleRoute]:
        """获取模块路由"""
        return [
            ModuleRoute(
                r"/joestock/api/daily-overview",
                overview_handler.DailyOverviewHandler
            ),
            ModuleRoute(
                r"/joestock/api/daily-overview/refresh",
                overview_handler.RefreshCacheHandler
            ),
            ModuleRoute(
                r"/joestock/api/daily-overview/history",
                overview_handler.HistoryHandler
            ),
            ModuleRoute(
                r"/joestock/api/daily-overview/trend",
                overview_handler.HistoryTrendHandler
            ),
        ]
