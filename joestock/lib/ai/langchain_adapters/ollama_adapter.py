#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama LangChain 适配器

使用 lib/ai 的配置管理，支持本地 Ollama 服务
"""

import logging
from typing import Any, Dict, List, Optional, Sequence
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.callbacks import CallbackManagerForLLMRun

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager
from joestock.lib.ai.ollama import OllamaClient

logger = logging.getLogger(__name__)


class ChatOllama(BaseChatModel):
    """
    Ollama LangChain 适配器
    
    使用 lib/ai 的配置管理，支持本地 Ollama 服务
    """
    
    model: str = "llama2"
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    user_id: Optional[int] = None
    
    def __init__(
        self,
        model: str = "llama2",
        base_url: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        初始化 Ollama LangChain 适配器
        
        Args:
            model: 模型名称
            base_url: API 基础 URL
            temperature: 温度参数
            max_tokens: 最大 token 数
            user_id: 用户 ID
            **kwargs: 其他参数
        """
        super().__init__(**kwargs)
        
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.user_id = user_id
        
        # 创建 Ollama 客户端
        self._client = OllamaClient(
            model=model,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            user_id=user_id
        )
        
        logger.info(f"✅ Ollama LangChain 适配器初始化成功: model={model}")
    
    @property
    def _llm_type(self) -> str:
        """返回 LLM 类型"""
        return "ollama"
    
    def _generate(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        生成回复
        
        Args:
            messages: 消息列表
            stop: 停止词列表
            run_manager: 回调管理器
            **kwargs: 其他参数
            
        Returns:
            ChatResult: 聊天结果
        """
        # 转换消息格式
        langchain_messages = []
        for msg in messages:
            if hasattr(msg, 'content'):
                role = 'user'
                if hasattr(msg, 'type'):
                    if msg.type == 'system':
                        role = 'system'
                    elif msg.type == 'ai' or msg.type == 'assistant':
                        role = 'assistant'
                    elif msg.type == 'human' or msg.type == 'user':
                        role = 'user'
                
                langchain_messages.append({
                    'role': role,
                    'content': msg.content
                })
        
        # 调用 Ollama 客户端
        try:
            response = self._client.chat_completion(
                messages=langchain_messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                **kwargs
            )
            
            # 提取回复内容
            content = ""
            if response.get("choices") and len(response["choices"]) > 0:
                content = response["choices"][0].get("message", {}).get("content", "")
            
            # 创建 AI 消息
            message = AIMessage(content=content)
            
            # 创建生成结果
            generation = ChatGeneration(message=message)
            
            return ChatResult(generations=[generation])
            
        except Exception as e:
            logger.error(f"❌ Ollama 生成失败: {e}", exc_info=True)
            raise
    
    def _stream(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ):
        """
        流式生成回复
        
        Args:
            messages: 消息列表
            stop: 停止词列表
            run_manager: 回调管理器
            **kwargs: 其他参数
            
        Yields:
            AIMessage: AI 消息块
        """
        # 转换消息格式
        langchain_messages = []
        for msg in messages:
            if hasattr(msg, 'content'):
                role = 'user'
                if hasattr(msg, 'type'):
                    if msg.type == 'system':
                        role = 'system'
                    elif msg.type == 'ai' or msg.type == 'assistant':
                        role = 'assistant'
                    elif msg.type == 'human' or msg.type == 'user':
                        role = 'user'
                
                langchain_messages.append({
                    'role': role,
                    'content': msg.content
                })
        
        # 调用 Ollama 客户端（流式）
        try:
            import requests
            import json
            
            api_url = f"{self._client.base_url}/api/chat"
            
            payload = {
                "model": self.model,
                "messages": langchain_messages,
                "stream": True
            }
            
            if self.temperature is not None:
                payload["options"] = payload.get("options", {})
                payload["options"]["temperature"] = self.temperature
            
            if self.max_tokens is not None:
                payload["options"] = payload.get("options", {})
                payload["options"]["num_predict"] = self.max_tokens
            
            response = requests.post(api_url, json=payload, stream=True, timeout=300)
            response.raise_for_status()
            
            # 流式读取响应
            for line in response.iter_lines():
                if line:
                    try:
                        obj = json.loads(line.decode("utf-8"))
                        if "message" in obj and "content" in obj["message"]:
                            content = obj["message"]["content"]
                            if content:
                                yield AIMessage(content=content)
                    except Exception as e:
                        continue
                        
        except Exception as e:
            logger.error(f"❌ Ollama 流式生成失败: {e}", exc_info=True)
            raise
