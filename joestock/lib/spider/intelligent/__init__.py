#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取模块
类似 Firecrawl 的功能，使用 AI 智能解析网页和 API 内容
"""

from joestock.core.spider.intelligent.content_extractor import (
    IntelligentContentExtractor,
    extract_from_html,
    extract_from_api,
    extract_from_url
)
from joestock.core.spider.intelligent.ai_parser import (
    AIContentParser,
    parse_with_ai,
    structure_content
)

__all__ = [
    'IntelligentContentExtractor',
    'AIContentParser',
    'extract_from_html',
    'extract_from_api',
    'extract_from_url',
    'parse_with_ai',
    'structure_content',
]

