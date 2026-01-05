#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
管理模块

提供研究经理和风险管理经理
"""

from .research_manager import create_research_manager
from .risk_manager import create_risk_manager

__all__ = [
    'create_research_manager',
    'create_risk_manager',
]
