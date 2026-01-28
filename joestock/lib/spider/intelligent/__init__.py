#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取模块
使用 AI 与规则结合解析网页和 API 内容，支持多格式输出与强化内容过滤
"""

from joestock.lib.spider.intelligent.content_extractor import (
    IntelligentContentExtractor,
    extract_from_html,
    extract_from_api,
    extract_from_url
)
from joestock.lib.spider.intelligent.ai_parser import (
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

