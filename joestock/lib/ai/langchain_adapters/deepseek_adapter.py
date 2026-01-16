#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DeepSeek LLM 适配器（LangChain）

使用 lib/ai 的配置管理，不依赖 tradingagents
"""

import os
import time
import logging
from typing import Any, Dict, List, Optional, Union
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_openai import ChatOpenAI
from langchain_core.callbacks import CallbackManagerForLLMRun

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


class ChatDeepSeek(ChatOpenAI):
    """
    DeepSeek 聊天模型适配器（LangChain）
    
    继承自 ChatOpenAI，使用 lib/ai 的配置管理
    """
    
    def __init__(
        self,
        model: str = "deepseek-chat",
        api_key: Optional[str] = None,
        base_url: str = "https://api.deepseek.com",
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 DeepSeek 适配器
        
        Args:
            model: 模型名称，默认为 deepseek-chat
            api_key: API 密钥，如果不提供则从 lib/ai 配置管理器获取
            base_url: API 基础 URL
            temperature: 温度参数
            max_tokens: 最大 token 数
            user_id: 用户 ID（用于获取用户特定配置）
            **kwargs: 其他参数
        """
        
        # 获取 API 密钥（优先级：参数传入 > lib/ai 配置管理器 > 环境变量）
        if api_key is None:
            api_key = AIConfigManager.get_config(
                provider='deepseek',
                config_key='api_key',
                user_id=user_id,
                fallback_to_env=True
            )
            if not api_key:
                raise ValueError(
                    "DeepSeek API 密钥未找到。"
                    "请设置 DEEPSEEK_API_KEY 环境变量或传入 api_key 参数。"
                    "也可以在配置页面（右上角设置按钮）设置 'api_key_deepseek' 配置项。"
                )
        
        # 获取 base_url（如果未提供）
        if base_url == "https://api.deepseek.com":
            config_base_url = AIConfigManager.get_config(
                provider='deepseek',
                config_key='base_url',
                user_id=user_id,
                fallback_to_default=True
            )
            if config_base_url:
                base_url = config_base_url
        
        # 初始化父类
        # 确保不传递 max_completion_tokens，DeepSeek API 不支持
        kwargs.pop('max_completion_tokens', None)
        super().__init__(
            model=model,
            openai_api_key=api_key,
            openai_api_base=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
        
        self.model_name = model
        logger.info(f"✅ DeepSeek LangChain 适配器初始化成功: model={model}")
    
    @property
    def _default_params(self) -> Dict[str, Any]:
        """获取默认参数，过滤掉 DeepSeek API 不支持的参数"""
        params = super()._default_params.copy() if hasattr(super(), '_default_params') else {}
        # 移除 max_completion_tokens，DeepSeek API 不支持此参数
        params.pop('max_completion_tokens', None)
        return params
    
    def _get_invocation_params(self, **kwargs: Any) -> Dict[str, Any]:
        """获取调用参数，过滤掉 DeepSeek API 不支持的参数"""
        params = super()._get_invocation_params(**kwargs) if hasattr(super(), '_get_invocation_params') else kwargs.copy()
        # 移除 max_completion_tokens，DeepSeek API 不支持此参数
        params.pop('max_completion_tokens', None)
        return params
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        生成聊天响应
        """
        start_time = time.time()
        
        # 提取并移除自定义参数
        session_id = kwargs.pop('session_id', None)
        analysis_type = kwargs.pop('analysis_type', None)
        
        # 移除 DeepSeek API 不支持的参数
        # max_completion_tokens 不被支持，应该使用 max_tokens
        kwargs.pop('max_completion_tokens', None)
        
        try:
            # 调用父类方法生成响应
            result = super()._generate(messages, stop, run_manager, **kwargs)
            
            # 记录 token 使用量（简化版本）
            elapsed = time.time() - start_time
            if hasattr(result, 'llm_output') and result.llm_output:
                token_usage = result.llm_output.get('token_usage', {})
                input_tokens = token_usage.get('prompt_tokens', 0)
                output_tokens = token_usage.get('completion_tokens', 0)
                if input_tokens > 0 or output_tokens > 0:
                    logger.info(
                        f"📊 [DeepSeek] Token 使用: 输入={input_tokens}, "
                        f"输出={output_tokens}, 耗时={elapsed:.2f}s"
                    )
            
            return result
            
        except Exception as e:
            logger.error(f"❌ [DeepSeek] 调用失败: {e}", exc_info=True)
            raise
    
    def invoke(
        self,
        input: Union[str, List[BaseMessage]],
        config: Optional[Dict] = None,
        **kwargs: Any,
    ) -> AIMessage:
        """
        调用模型生成响应
        
        Args:
            input: 输入消息
            config: 配置参数
            **kwargs: 其他参数
            
        Returns:
            AI 消息响应
        """
        # 处理输入
        if isinstance(input, str):
            messages = [HumanMessage(content=input)]
        else:
            messages = input
        
        # 调用生成方法
        result = self._generate(messages, **kwargs)
        
        # 返回第一个生成结果的消息
        if result.generations:
            return result.generations[0].message
        else:
            return AIMessage(content="")


# 便捷函数
def create_deepseek_llm(
    model: str = "deepseek-chat",
    temperature: float = 0.1,
    max_tokens: Optional[int] = None,
    user_id: Optional[int] = None,
    **kwargs
) -> ChatDeepSeek:
    """
    创建 DeepSeek LLM 实例的便捷函数
    
    Args:
        model: 模型名称
        temperature: 温度参数
        max_tokens: 最大 token 数
        user_id: 用户 ID
        **kwargs: 其他参数
        
    Returns:
        ChatDeepSeek 实例
    """
    return ChatDeepSeek(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        user_id=user_id,
        **kwargs
    )


# 向后兼容别名
DeepSeekLLM = ChatDeepSeek

