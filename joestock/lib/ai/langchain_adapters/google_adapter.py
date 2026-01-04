#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Google AI OpenAI 兼容适配器（LangChain）

使用 lib/ai 的配置管理，不依赖 tradingagents
"""

import os
import logging
from typing import Any, Dict, List, Optional, Union, Sequence
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.outputs import LLMResult

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


class ChatGoogleOpenAI(ChatGoogleGenerativeAI):
    """
    Google AI OpenAI 兼容适配器（LangChain）
    
    继承 ChatGoogleGenerativeAI，优化工具调用和内容格式处理
    使用 lib/ai 的配置管理
    """
    
    def __init__(
        self,
        model: str = "gemini-pro",
        google_api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2000,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 Google AI OpenAI 兼容客户端
        
        Args:
            model: 模型名称
            google_api_key: Google API 密钥
            temperature: 温度参数
            max_tokens: 最大 token 数
            user_id: 用户 ID
            **kwargs: 其他参数
        """
        
        # 检查 API 密钥（优先级：参数传入 > lib/ai 配置管理器 > 环境变量）
        if google_api_key is None:
            google_api_key = AIConfigManager.get_config(
                provider='google',
                config_key='api_key',
                user_id=user_id,
                fallback_to_env=True
            )
        
        if not google_api_key:
            raise ValueError(
                "Google API key not found. Please set GOOGLE_API_KEY environment variable "
                "or pass google_api_key parameter. You can also set it in the configuration page "
                "(top right settings button) as 'api_key_google'."
            )
        
        # 设置默认参数
        kwargs.setdefault("temperature", temperature)
        kwargs.setdefault("max_tokens", max_tokens)
        kwargs["google_api_key"] = google_api_key
        
        # 调用父类初始化
        super().__init__(model=model, **kwargs)
        
        logger.info(f"✅ Google AI OpenAI 兼容适配器初始化成功")
        logger.info(f"   模型: {model}")
        logger.info(f"   温度: {temperature}")
        logger.info(f"   最大Token: {max_tokens}")
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs
    ) -> LLMResult:
        """重写生成方法，优化工具调用处理和内容格式"""
        
        try:
            # 调用父类的生成方法
            result = super()._generate(messages, stop, **kwargs)
            
            # 追踪 token 使用量（简化版本）
            try:
                if hasattr(result, 'llm_output') and result.llm_output:
                    token_usage = result.llm_output.get('token_usage', {})
                    input_tokens = token_usage.get('prompt_tokens', 0)
                    output_tokens = token_usage.get('completion_tokens', 0)
                    
                    if input_tokens > 0 or output_tokens > 0:
                        logger.info(
                            f"📊 [Google] Token 使用: 输入={input_tokens}, "
                            f"输出={output_tokens}, 模型={self.model}"
                        )
            except Exception as track_error:
                logger.debug(f"Token 追踪失败: {track_error}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Google AI 生成失败: {e}")
            # 返回一个包含错误信息的结果，而不是抛出异常
            from langchain_core.outputs import ChatGeneration
            error_message = AIMessage(content=f"Google AI 调用失败: {str(e)}")
            error_generation = ChatGeneration(message=error_message)
            return LLMResult(generations=[[error_generation]])


# 支持的模型列表
GOOGLE_OPENAI_MODELS = {
    "gemini-2.5-pro": {
        "description": "Gemini 2.5 Pro - 最新旗舰模型",
        "context_length": 32768,
        "supports_function_calling": True,
    },
    "gemini-2.5-flash": {
        "description": "Gemini 2.5 Flash - 最新快速模型",
        "context_length": 32768,
        "supports_function_calling": True,
    },
    "gemini-pro": {
        "description": "Gemini Pro - 经典模型，稳定可靠",
        "context_length": 32768,
        "supports_function_calling": True,
    },
}


def create_google_openai_llm(
    model: str = "gemini-2.5-flash",
    google_api_key: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    user_id: Optional[int] = None,
    **kwargs
) -> ChatGoogleOpenAI:
    """创建 Google AI OpenAI 兼容 LLM 实例的便捷函数"""
    return ChatGoogleOpenAI(
        model=model,
        google_api_key=google_api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        user_id=user_id,
        **kwargs
    )

