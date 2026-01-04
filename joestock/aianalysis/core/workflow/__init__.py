#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作流模块

协调多个分析师的工作流
"""

from .graph import AnalysisWorkflow, TradingAgentsGraph

__all__ = [
    'AnalysisWorkflow',
    'TradingAgentsGraph',  # 向后兼容别名
]
