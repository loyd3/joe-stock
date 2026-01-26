#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LangChain 适配器模块

为 LangGraph/LangChain 提供统一的 LLM 适配器
所有 AI 相关功能都来自 lib/ai 模块
"""

from .deepseek_adapter import ChatDeepSeek
from .dashscope_adapter import ChatDashScopeOpenAI
from .google_adapter import ChatGoogleOpenAI
from .openai_compatible_base import ChatCustomOpenAI, OpenAICompatibleBase
from .ollama_adapter import ChatOllama

__all__ = [
    'ChatDeepSeek',
    'ChatDashScopeOpenAI',
    'ChatGoogleOpenAI',
    'ChatCustomOpenAI',
    'OpenAICompatibleBase',
    'ChatOllama',
]

