#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫模块
从 joe-spider-scrapy 迁移的爬虫功能模块，已集成 AI 智能解析功能
"""

from joestock.core.spider.base.base_scraper import BaseScraper
from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.middleware.blog_middle import BlogMiddle
from joestock.core.spider.middleware.browser_middle import BrowserMiddle
from joestock.core.spider.schedule.schedule_main import ScheduleMain
from joestock.core.spider.config_manager import SpiderConfigManager, get_config_manager

# 智能解析功能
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
from joestock.core.spider.intelligent.intelligent_middle import IntelligentMiddle

__all__ = [
    # 基础类
    'BaseScraper',
    'DataMiddle',
    'BlogMiddle',
    'BrowserMiddle',
    'ScheduleMain',
    # 配置管理
    'SpiderConfigManager',
    'get_config_manager',
    # 智能解析
    'IntelligentContentExtractor',
    'AIContentParser',
    'IntelligentMiddle',
    'extract_from_html',
    'extract_from_api',
    'extract_from_url',
    'parse_with_ai',
    'structure_content',
]

