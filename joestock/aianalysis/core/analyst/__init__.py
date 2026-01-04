#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析师模块

提供各种股票分析师
使用 aianalysis 的服务层
"""

from .market_analyst import create_market_analyst
from .news_analyst import create_news_analyst
from .social_media_analyst import create_social_media_analyst

# 以下分析师待迁移
# from .fundamentals_analyst import create_fundamentals_analyst
# from .quantitative_analyst import create_quantitative_analyst

__all__ = [
    'create_market_analyst',
    'create_news_analyst',
    'create_social_media_analyst',
    # 'create_fundamentals_analyst',
    # 'create_quantitative_analyst',
]
