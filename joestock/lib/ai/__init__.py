#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 模块
提供多种 LLM 客户端和 AI 工具
"""

# 导入基类和配置管理器
from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager
from joestock.lib.ai.factory import (
    get_client,
    register_client,
    list_providers,
    is_provider_registered
)

# 导入具体客户端（向后兼容）
from joestock.lib.ai.deepseek import DeepSeekClient
from joestock.lib.ai.ollama import OllamaClient
from joestock.lib.ai.qwen import QwenClient

# 导入工具函数
from joestock.lib.ai.ai_utils import ai_analyze
from joestock.lib.ai.rag_utils import (
    BaseRAGStore,
    RAGVectorStore,  # 向后兼容
    TfidfRAGStore,
    ChromaDBRAGStore,
    HybridRAGStore,
    create_rag_store,
    enhance_prompt_with_rag,
    get_global_rag_store,
    load_documents_to_rag,
    chunk_documents
)
from joestock.lib.ai.web_search import search_web, get_available_engines, get_recommended_engine

# 导入 LangChain 适配器（用于 LangGraph/LangChain）
from joestock.lib.ai.langchain_adapters import (
    ChatDeepSeek,
    ChatDashScopeOpenAI,
    ChatGoogleOpenAI,
    ChatCustomOpenAI,
    OpenAICompatibleBase,
)

__all__ = [
    # 基类和配置
    'BaseAIClient',
    'AIConfigManager',
    # 工厂函数
    'get_client',
    'register_client',
    'list_providers',
    'is_provider_registered',
    # 客户端（向后兼容）
    'DeepSeekClient',
    'OllamaClient',
    'QwenClient',
    # 工具函数
    'ai_analyze',
    # RAG 相关
    'BaseRAGStore',
    'RAGVectorStore',  # 向后兼容（TF-IDF实现）
    'TfidfRAGStore',
    'ChromaDBRAGStore',
    'HybridRAGStore',
    'create_rag_store',
    'enhance_prompt_with_rag',
    'get_global_rag_store',
    'load_documents_to_rag',
    'chunk_documents',
    # 网络搜索
    'search_web',
    'get_available_engines',
    'get_recommended_engine',
    # LangChain 适配器
    'ChatDeepSeek',
    'ChatDashScopeOpenAI',
    'ChatGoogleOpenAI',
    'ChatCustomOpenAI',
    'OpenAICompatibleBase',
]
