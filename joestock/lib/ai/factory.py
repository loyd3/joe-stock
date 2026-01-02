#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 客户端工厂
提供统一的客户端创建接口，支持动态注册新模型
"""

import logging
from typing import Dict, Any, Optional, Type

from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


# 客户端注册表
_CLIENT_REGISTRY: Dict[str, Type[BaseAIClient]] = {}


def register_client(provider: str, client_class: Type[BaseAIClient]):
    """
    注册新的 AI 客户端
    
    Args:
        provider: 提供商名称（如 'deepseek', 'qwen'）
        client_class: 客户端类（必须继承 BaseAIClient）
    """
    if not issubclass(client_class, BaseAIClient):
        raise TypeError(f"{client_class} must be a subclass of BaseAIClient")
    
    _CLIENT_REGISTRY[provider.lower()] = client_class
    logger.info(f"✅ 注册 AI 客户端: {provider} -> {client_class.__name__}")


def get_client(
    provider: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    user_id: Optional[int] = None,
    **kwargs
) -> BaseAIClient:
    """
    获取 AI 客户端实例（工厂函数）
    
    Args:
        provider: 提供商名称（如 'deepseek', 'qwen', 'ollama'）
        model: 模型名称
        api_key: API 密钥（可选，会从数据库读取）
        base_url: API 基础 URL（可选，会从数据库读取）
        temperature: 温度参数
        max_tokens: 最大 token 数
        user_id: 用户ID（用于获取用户特定配置）
        **kwargs: 其他参数
        
    Returns:
        AI 客户端实例
        
    Raises:
        ValueError: 如果提供商未注册
    """
    provider_lower = provider.lower()
    
    # 查找已注册的客户端类
    client_class = _CLIENT_REGISTRY.get(provider_lower)
    if not client_class:
        raise ValueError(
            f"未注册的 AI 提供商: {provider}. "
            f"已注册的提供商: {list(_CLIENT_REGISTRY.keys())}. "
            f"请使用 register_client() 注册新的提供商。"
        )
    
    # 创建客户端实例
    try:
        client = client_class(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            user_id=user_id,
            **kwargs
        )
        logger.debug(f"✅ 创建 AI 客户端: {provider} ({client.model})")
        return client
    except Exception as e:
        logger.error(f"❌ 创建 AI 客户端失败: {provider} - {e}", exc_info=True)
        raise


def list_providers() -> list:
    """
    列出所有已注册的提供商
    
    Returns:
        提供商名称列表
    """
    return list(_CLIENT_REGISTRY.keys())


def is_provider_registered(provider: str) -> bool:
    """
    检查提供商是否已注册
    
    Args:
        provider: 提供商名称
        
    Returns:
        是否已注册
    """
    return provider.lower() in _CLIENT_REGISTRY


# 自动注册内置客户端
def _register_builtin_clients():
    """注册内置的 AI 客户端"""
    try:
        from joestock.lib.ai.deepseek import DeepSeekClient
        register_client('deepseek', DeepSeekClient)
    except ImportError:
        logger.warning("DeepSeek 客户端未找到")
    
    try:
        from joestock.lib.ai.qwen import QwenClient
        register_client('qwen', QwenClient)
        register_client('dashscope', QwenClient)  # Qwen 使用 DashScope API
    except ImportError:
        logger.warning("Qwen 客户端未找到")
    
    try:
        from joestock.lib.ai.ollama import OllamaClient
        register_client('ollama', OllamaClient)
    except ImportError:
        logger.warning("Ollama 客户端未找到")


# 初始化时自动注册
_register_builtin_clients()

