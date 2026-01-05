#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
研究员模块

提供看涨和看跌研究员
"""

from .bull_researcher import create_bull_researcher
from .bear_researcher import create_bear_researcher

__all__ = [
    'create_bull_researcher',
    'create_bear_researcher',
]

