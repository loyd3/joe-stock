#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIAnalysis 统一服务层

提供统一的数据服务和AI服务接口，整合项目中现有的功能模块
"""

from .data_service import DataService, get_data_service
from .ai_service import AIService, get_ai_service

__all__ = [
    'DataService',
    'AIService',
    'get_data_service',
    'get_ai_service',
]

