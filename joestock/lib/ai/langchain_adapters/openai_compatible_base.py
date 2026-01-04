#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OpenAI 兼容适配器基类（LangChain）

为所有支持 OpenAI 接口的 LLM 提供商提供统一的基础实现
使用 lib/ai 的配置管理，不依赖 tradingagents
"""

import os
import time
import logging
from typing import Any, Dict, List, Optional, Union
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI
from langchain_core.callbacks import CallbackManagerForLLMRun

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


class OpenAICompatibleBase(ChatOpenAI):
    """
    OpenAI 兼容适配器基类（LangChain）
    
    为所有支持 OpenAI 接口的 LLM 提供商提供统一实现
    使用 lib/ai 的配置管理
    """
    
    def __init__(
        self,
        provider_name: str,
        model: str,
        api_key_env_var: str,
        base_url: str,
        api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 OpenAI 兼容适配器
        
        Args:
            provider_name: 提供商名称 (如: "deepseek", "dashscope")
            model: 模型名称
            api_key_env_var: API 密钥环境变量名
            base_url: API 基础 URL
            api_key: API 密钥，如果不提供则从 lib/ai 配置管理器获取
            temperature: 温度参数
            max_tokens: 最大 token 数
            user_id: 用户 ID
            **kwargs: 其他参数
        """
        
        # 在父类初始化前先缓存元信息到私有属性
        object.__setattr__(self, "_provider_name", provider_name)
        object.__setattr__(self, "_model_name_alias", model)
        
        # 获取 API 密钥（优先级：参数传入 > lib/ai 配置管理器 > 环境变量）
        if api_key is None:
            # 根据环境变量名推断 provider 名称
            provider_map = {
                'DEEPSEEK_API_KEY': 'deepseek',
                'DASHSCOPE_API_KEY': 'dashscope',
                'QIANFAN_API_KEY': 'qianfan',
                'CUSTOM_OPENAI_API_KEY': 'custom_openai',
            }
            provider = provider_map.get(api_key_env_var, api_key_env_var.replace('_API_KEY', '').lower())
            
            api_key = AIConfigManager.get_config(
                provider=provider,
                config_key='api_key',
                user_id=user_id,
                fallback_to_env=True
            )
            
            if not api_key:
                raise ValueError(
                    f"{provider_name} API 密钥未找到。"
                    f"请设置 {api_key_env_var} 环境变量或传入 api_key 参数。"
                    f"也可以在配置页面（右上角设置按钮）设置相应的配置项。"
                )
        
        # 设置 OpenAI 兼容参数
        openai_kwargs = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }
        
        # 根据 LangChain 版本使用不同的参数名
        try:
            # 新版本 LangChain
            openai_kwargs.update({
                "api_key": api_key,
                "base_url": base_url
            })
        except:
            # 旧版本 LangChain
            openai_kwargs.update({
                "openai_api_key": api_key,
                "openai_api_base": base_url
            })
        
        # 初始化父类
        super().__init__(**openai_kwargs)
        
        # 再次确保元信息存在
        object.__setattr__(self, "_provider_name", provider_name)
        object.__setattr__(self, "_model_name_alias", model)
        
        logger.info(f"✅ {provider_name} OpenAI 兼容适配器初始化成功")
        logger.info(f"   模型: {model}")
        logger.info(f"   API Base: {base_url}")
    
    @property
    def provider_name(self) -> Optional[str]:
        return getattr(self, "_provider_name", None)
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        生成聊天响应，并记录 token 使用量
        """
        start_time = time.time()
        
        # 调用父类生成方法
        result = super()._generate(messages, stop, run_manager, **kwargs)
        
        # 记录 token 使用（简化版本）
        elapsed = time.time() - start_time
        try:
            usage = getattr(result, "usage_metadata", None)
            total_tokens = usage.get("total_tokens") if usage else None
            prompt_tokens = usage.get("input_tokens") if usage else None
            completion_tokens = usage.get("output_tokens") if usage else None
            
            if total_tokens:
                logger.info(
                    f"📊 Token 使用 - Provider: {self.provider_name}, "
                    f"Model: {getattr(self, 'model_name', 'unknown')}, "
                    f"总tokens: {total_tokens}, 提示: {prompt_tokens}, "
                    f"补全: {completion_tokens}, 用时: {elapsed:.2f}s"
                )
        except Exception as e:
            logger.debug(f"Token 跟踪记录失败: {e}")
        
        return result


class ChatCustomOpenAI(OpenAICompatibleBase):
    """自定义 OpenAI 端点适配器（代理/聚合平台）"""
    
    def __init__(
        self,
        model: str = "gpt-3.5-turbo",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        if base_url is None:
            base_url = os.getenv("CUSTOM_OPENAI_BASE_URL", "https://api.openai.com/v1")
        
        super().__init__(
            provider_name="custom_openai",
            model=model,
            api_key_env_var="CUSTOM_OPENAI_API_KEY",
            base_url=base_url,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            user_id=user_id,
            **kwargs
        )

