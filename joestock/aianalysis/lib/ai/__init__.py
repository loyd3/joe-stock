#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI相关模块"""

from .dashscope_adapter import DashscopeAdapter
from .dashscope_openai_adapter import DashscopeOpenAIAdapter
from .deepseek_adapter import DeepseekAdapter
from .deepseek_direct_adapter import DeepseekDirectAdapter
from .google_openai_adapter import GoogleOpenAIAdapter
from .openai_compatible_base import OpenAICompatibleBase

__all__ = [
    'DashscopeAdapter',
    'DashscopeOpenAIAdapter',
    'DeepseekAdapter',
    'DeepseekDirectAdapter',
    'GoogleOpenAIAdapter',
    'OpenAICompatibleBase'
]
