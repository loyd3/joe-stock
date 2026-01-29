#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一AI服务

整合项目中现有的AI功能：
- lib/ai/ - 统一的AI客户端
- tradingagents/llm_adapters/ - LangChain适配器（保留作为适配层）
"""

import logging
from typing import Dict, Any, Optional, List
from langchain_core.language_models import BaseChatModel

logger = logging.getLogger(__name__)


class AIService:
    """
    统一AI服务
    
    封装 lib/ai 的功能，提供统一的AI接口
    同时支持 LangChain 兼容的接口
    """
    
    def __init__(
        self,
        provider: str = "deepseek",
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None
    ):
        """
        初始化AI服务
        
        Args:
            provider: AI提供商（deepseek, qwen, ollama等）
            model: 模型名称（可选）
            temperature: 温度参数
            max_tokens: 最大token数
            user_id: 用户ID（用于获取用户特定配置）
        """
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.user_id = user_id
        
        # lib/ai 客户端（原生接口）
        self._ai_client = None
        
        # LangChain 适配器（用于兼容现有代码）
        self._langchain_adapter = None
        
        logger.info(f"AI服务初始化: provider={provider}, model={model}")
    
    def get_ai_client(self):
        """
        获取 lib/ai 的AI客户端（原生接口）
        
        Returns:
            BaseAIClient 实例
        """
        if self._ai_client is None:
            try:
                from joestock.lib.ai import get_client
                
                self._ai_client = get_client(
                    provider=self.provider,
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    user_id=self.user_id
                )
                
                logger.info(f"✅ 创建AI客户端成功: {self.provider}")
            except Exception as e:
                logger.error(f"❌ 创建AI客户端失败: {e}", exc_info=True)
                raise
        
        return self._ai_client
    
    def get_langchain_adapter(self) -> BaseChatModel:
        """
        获取 LangChain 适配器（用于兼容现有代码）
        
        Returns:
            LangChain BaseChatModel 实例
        """
        if self._langchain_adapter is None:
            try:
                # 根据provider选择对应的LangChain适配器
                # 使用 lib/ai/langchain_adapters，确保所有 AI 功能来自同一个模块
                if self.provider.lower() == "deepseek":
                    from joestock.lib.ai.langchain_adapters.deepseek_adapter import ChatDeepSeek
                    self._langchain_adapter = ChatDeepSeek(
                        model=self.model or "deepseek-chat",
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        user_id=self.user_id
                    )
                elif self.provider.lower() in ["dashscope", "qwen"]:
                    from joestock.lib.ai.langchain_adapters.dashscope_adapter import ChatDashScopeOpenAI
                    self._langchain_adapter = ChatDashScopeOpenAI(
                        model=self.model or "qwen-turbo",
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        user_id=self.user_id
                    )
                elif self.provider.lower() == "google":
                    from joestock.lib.ai.langchain_adapters.google_adapter import ChatGoogleOpenAI
                    self._langchain_adapter = ChatGoogleOpenAI(
                        model=self.model or "gemini-pro",
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        user_id=self.user_id
                    )
                elif self.provider.lower() == "ollama":
                    # Ollama 本地模型，从 AI 配置管理读取 base_url 和模型
                    from joestock.lib.ai.langchain_adapters.ollama_adapter import ChatOllama
                    from joestock.lib.ai.config_manager import AIConfigManager
                    base_url = AIConfigManager.get_config('ollama', 'base_url', user_id=self.user_id)
                    model = self.model or AIConfigManager.get_config('ollama', 'default_model', user_id=self.user_id) or 'qwen3:30b'
                    self._langchain_adapter = ChatOllama(
                        model=model,
                        base_url=base_url,
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        user_id=self.user_id
                    )
                else:
                    # 默认使用OpenAI兼容适配器
                    from joestock.lib.ai.langchain_adapters.openai_compatible_base import ChatCustomOpenAI
                    self._langchain_adapter = ChatCustomOpenAI(
                        model=self.model or "default",
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                        user_id=self.user_id
                    )
                
                logger.info(f"✅ 创建LangChain适配器成功: {self.provider} (来自 lib/ai)")
            except Exception as e:
                logger.error(f"❌ 创建LangChain适配器失败: {e}", exc_info=True)
                raise
        
        return self._langchain_adapter
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        发送聊天完成请求（使用 lib/ai 原生接口）
        
        Args:
            messages: 消息列表，每个消息包含 'role' 和 'content'
            model: 模型名称（可选）
            temperature: 温度参数（可选）
            max_tokens: 最大token数（可选）
            **kwargs: 其他参数
            
        Returns:
            API响应字典
        """
        client = self.get_ai_client()
        
        return client.chat_completion(
            messages=messages,
            model=model or self.model,
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            **kwargs
        )
    
    def infer(
        self,
        prompt: str,
        **kwargs
    ) -> str:
        """
        推理接口（使用 lib/ai 原生接口）
        
        Args:
            prompt: 提示词
            **kwargs: 其他参数
            
        Returns:
            推理结果字符串
        """
        client = self.get_ai_client()
        
        return client.infer(prompt, **kwargs)
    
    def analyze_with_rag(
        self,
        prompt: str,
        collection_name: Optional[str] = None,
        top_k: int = 5,
        **kwargs
    ) -> str:
        """
        使用RAG增强的分析（使用 lib/ai/rag_utils）
        
        Args:
            prompt: 提示词
            collection_name: RAG集合名称（可选）
            top_k: 检索top_k个相关文档
            **kwargs: 其他参数
            
        Returns:
            分析结果字符串
        """
        try:
            from joestock.lib.ai.rag_utils import enhance_prompt_with_rag, get_global_rag_store
            
            # 获取RAG存储
            rag_store = get_global_rag_store(collection_name=collection_name)
            
            # 使用RAG增强提示词
            enhanced_prompt = enhance_prompt_with_rag(
                prompt=prompt,
                rag_store=rag_store,
                top_k=top_k
            )
            
            # 调用AI分析
            result = self.infer(enhanced_prompt, **kwargs)
            
            logger.info(f"✅ RAG增强分析完成")
            return result
            
        except Exception as e:
            logger.warning(f"⚠️ RAG增强失败，使用原始提示词: {e}")
            return self.infer(prompt, **kwargs)


# 全局单例实例
_ai_service_instances: Dict[str, AIService] = {}


def get_ai_service(
    provider: str = "deepseek",
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    user_id: Optional[int] = None
) -> AIService:
    """
    获取AI服务实例（单例模式，按provider缓存）
    
    Args:
        provider: AI提供商
        model: 模型名称
        temperature: 温度参数
        max_tokens: 最大token数
        user_id: 用户ID
        
    Returns:
        AIService 实例
    """
    # 使用provider+model作为缓存键
    cache_key = f"{provider}_{model or 'default'}_{temperature}_{max_tokens}_{user_id}"
    
    if cache_key not in _ai_service_instances:
        _ai_service_instances[cache_key] = AIService(
            provider=provider,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            user_id=user_id
        )
    
    return _ai_service_instances[cache_key]

