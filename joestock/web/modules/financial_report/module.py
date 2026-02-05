# -*- coding: utf-8 -*-
"""
财务报告模块

提供基于深度搜索与 LLM 的财务/主题深度研究报告生成（BettaFish-Lite 迁移）
"""

from typing import List

from .handlers import (
    FinancialReportResearchHandler,
    FinancialReportStockReportHandler,
    FinancialReportStockReportListHandler,
    FinancialReportGetReportHandler,
    FinancialReportDownloadHandler,
)
from ..base import BaseModule, ModuleRoute


class FinancialReportModule(BaseModule):
    """
    财务报告模块

    - 深度研究：根据 query 生成多段落研究报告（Markdown）
    - 股票高级分析：根据 code/name 生成报告并导出 PDF、入库
    - 报告下载：按 report_id 下载 PDF
    """

    def __init__(self):
        super().__init__(
            module_id="financial-report",
            module_name="财务报告",
            module_path="/joestock/financial-report",
        )

    def get_routes(self) -> List[ModuleRoute]:
        return [
            ModuleRoute(
                r"/joestock/api/financial-report/research",
                FinancialReportResearchHandler,
            ),
            ModuleRoute(
                r"/joestock/api/financial-report/stock-report",
                FinancialReportStockReportHandler,
            ),
            ModuleRoute(
                r"/joestock/api/financial-report/stock-reports",
                FinancialReportStockReportListHandler,
            ),
            ModuleRoute(
                r"/joestock/api/financial-report/report/([0-9]+)",
                FinancialReportGetReportHandler,
            ),
            ModuleRoute(
                r"/joestock/api/financial-report/download/([0-9]+)",
                FinancialReportDownloadHandler,
            ),
        ]
