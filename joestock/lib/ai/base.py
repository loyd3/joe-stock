#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 客户端基类
提供统一的接口和配置管理
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class BaseAIClient(ABC):
    """
    AI 客户端基类
    所有 AI 客户端都应该继承此类
    """
    
    def __init__(
        self,
        provider: str,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 AI 客户端
        
        Args:
            provider: 提供商名称（如 'deepseek', 'qwen', 'ollama'）
            model: 模型名称
            api_key: API 密钥
            base_url: API 基础 URL
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 其他参数
        """
        self.provider = provider
        self.model = model or self._get_default_model()
        self.api_key = api_key
        self.base_url = base_url or self._get_default_base_url()
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.extra_config = kwargs
        
        # 验证必需参数
        self._validate_config()
    
    @abstractmethod
    def _get_default_model(self) -> str:
        """获取默认模型名称"""
        pass
    
    @abstractmethod
    def _get_default_base_url(self) -> str:
        """获取默认 API 基础 URL"""
        pass
    
    def _validate_config(self):
        """验证配置"""
        if not self.api_key and self.provider != 'ollama':
            raise ValueError(
                f"{self.provider} API key is required. "
                "Please provide it directly, or configure it in the database (ai_config table)."
            )
    
    @abstractmethod
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        发送聊天完成请求
        
        Args:
            messages: 消息列表，每个消息包含 'role' 和 'content'
            model: 模型名称，如果为 None 则使用默认模型
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 其他参数
            
        Returns:
            API 响应字典
        """
        pass
    
    def infer(self, prompt: str, **kwargs) -> str:
        """
        推理接口（兼容性方法）
        某些客户端（如 Ollama）可能只支持此接口
        
        Args:
            prompt: 输入提示词
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        messages = [{"role": "user", "content": prompt}]
        result = self.chat_completion(messages, **kwargs)
        
        # 尝试从不同格式的响应中提取内容
        if isinstance(result, dict):
            if "choices" in result and result["choices"]:
                return result["choices"][0]["message"]["content"].strip()
            elif "output" in result and "choices" in result["output"]:
                return result["output"]["choices"][0]["message"]["content"].strip()
            elif "text" in result:
                return result["text"].strip()
        
        return str(result)
    
    def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        流式聊天完成（可选实现）
        
        Args:
            messages: 消息列表
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 其他参数
            
        Yields:
            生成的文本块
        """
        # 默认实现：调用非流式接口并返回完整结果
        result = self.chat_completion(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        # 提取内容并逐字符返回（简单实现）
        content = self.infer(messages[0]["content"] if messages else "")
        for char in content:
            yield char
    
    def get_config(self) -> Dict[str, Any]:
        """获取当前配置"""
        return {
            "provider": self.provider,
            "model": self.model,
            "base_url": self.base_url,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            **self.extra_config
        }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(provider={self.provider}, model={self.model})"

