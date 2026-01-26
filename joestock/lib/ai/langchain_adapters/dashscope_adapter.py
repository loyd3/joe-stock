#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里百炼 DashScope OpenAI 兼容适配器（LangChain）

使用 lib/ai 的配置管理，不依赖 tradingagents
"""

import os
import logging
from typing import Any, Dict, List, Optional, Union, Sequence
from langchain_openai import ChatOpenAI
from langchain_core.tools import BaseTool

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


class ChatDashScopeOpenAI(ChatOpenAI):
    """
    阿里百炼 OpenAI 兼容适配器（LangChain）
    
    继承 ChatOpenAI，通过 OpenAI 兼容接口调用百炼模型
    使用 lib/ai 的配置管理
    """
    
    def __init__(
        self,
        model: str = "qwen-turbo",
        api_key: Optional[str] = None,
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
        temperature: float = 0.1,
        max_tokens: int = 2000,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 DashScope OpenAI 兼容客户端
        
        Args:
            model: 模型名称
            api_key: API 密钥
            base_url: API 基础 URL
            temperature: 温度参数
            max_tokens: 最大 token 数
            user_id: 用户 ID
            **kwargs: 其他参数
        """
        
        # 获取 API key（优先级：参数传入 > lib/ai 配置管理器 > 环境变量）
        if api_key is None:
            api_key = AIConfigManager.get_config(
                provider='dashscope',
                config_key='api_key',
                user_id=user_id,
                fallback_to_env=True
            )
        
        if not api_key:
            raise ValueError(
                "DashScope API key not found. Please set DASHSCOPE_API_KEY environment variable "
                "or pass api_key parameter. You can also set it in the configuration page "
                "(top right settings button) as 'api_key_dashscope'."
            )
        
        # 获取 base_url（如果未提供）
        # 注意：DashScope 必须使用 OpenAI 兼容模式 URL，不能使用旧的 API 路径
        if base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1":
            config_base_url = AIConfigManager.get_config(
                provider='dashscope',
                config_key='base_url',
                user_id=user_id,
                fallback_to_default=False  # 不使用默认值，因为默认值可能是错误的旧路径
            )
            # 只有当配置的 base_url 是 OpenAI 兼容模式 URL 时才使用
            if config_base_url and 'compatible-mode' in config_base_url:
                base_url = config_base_url
            # 否则保持使用默认的兼容模式 URL
        
        # 设置默认参数
        kwargs.setdefault("api_key", api_key)
        kwargs.setdefault("base_url", base_url)
        kwargs.setdefault("model", model)
        kwargs.setdefault("temperature", temperature)
        kwargs.setdefault("max_tokens", max_tokens)
        
        # 调用父类初始化
        super().__init__(**kwargs)
        
        logger.info(f"✅ 阿里百炼 OpenAI 兼容适配器初始化成功")
        logger.info(f"   模型: {model}")
        logger.info(f"   API Base: {base_url}")
    
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        """重写生成方法，添加 token 使用量追踪"""
        
        try:
            # 调用父类的生成方法
            result = super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
            
            # 追踪 token 使用量（简化版本）
            try:
                if hasattr(result, 'llm_output') and result.llm_output:
                    token_usage = result.llm_output.get('token_usage', {})
                    input_tokens = token_usage.get('prompt_tokens', 0)
                    output_tokens = token_usage.get('completion_tokens', 0)
                    
                    if input_tokens > 0 or output_tokens > 0:
                        model_name = getattr(self, 'model_name', None) or getattr(self, 'model', 'qwen-turbo')
                        logger.info(
                            f"📊 [DashScope] Token 使用: 输入={input_tokens}, "
                            f"输出={output_tokens}, 模型={model_name}"
                        )
            except Exception as track_error:
                logger.debug(f"Token 追踪失败: {track_error}")
            
            return result
            
        except Exception as e:
            # 处理 DashScope 特定的错误
            error_str = str(e).lower()
            
            # 检查是否是内容审核失败
            if 'data_inspection_failed' in error_str or 'inappropriate content' in error_str:
                logger.error(f"❌ DashScope 内容审核失败: {e}")
                logger.error(f"   建议：检查输入内容，移除可能的敏感词汇")
            
            raise


# 支持的模型列表
DASHSCOPE_OPENAI_MODELS = {
    "qwen-turbo": {
        "description": "通义千问 Turbo - 快速响应，适合日常对话",
        "context_length": 8192,
        "supports_function_calling": True,
    },
    "qwen-plus": {
        "description": "通义千问 Plus - 平衡性能和成本",
        "context_length": 32768,
        "supports_function_calling": True,
    },
    "qwen-max": {
        "description": "通义千问 Max - 最强性能，适合复杂任务",
        "context_length": 32768,
        "supports_function_calling": True,
    },
}


def create_dashscope_openai_llm(
    model: str = "qwen-plus",
    api_key: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    user_id: Optional[int] = None,
    **kwargs
) -> ChatDashScopeOpenAI:
    """创建 DashScope OpenAI 兼容 LLM 实例的便捷函数"""
    return ChatDashScopeOpenAI(
        model=model,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        user_id=user_id,
        **kwargs
    )

