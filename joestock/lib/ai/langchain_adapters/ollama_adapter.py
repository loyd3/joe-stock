#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama LangChain 适配器

使用 lib/ai 的配置管理，支持本地 Ollama 服务
"""

import json
import logging
from typing import Any, Dict, List, Optional, Sequence, Union
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, AIMessageChunk, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult, ChatGenerationChunk
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool

# 使用 lib/ai 的配置管理
from joestock.lib.ai.config_manager import AIConfigManager
from joestock.lib.ai.ollama import OllamaClient

logger = logging.getLogger(__name__)


class ChatOllama(BaseChatModel):
    """
    Ollama LangChain 适配器
    
    使用 lib/ai 的配置管理，支持本地 Ollama 服务
    """
    
    model: str = "qwen3:30b"
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    user_id: Optional[int] = None
    
    def __init__(
        self,
        model: str = "qwen3:30b",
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

    def bind_tools(
        self,
        tools: Sequence[Union[Dict[str, Any], BaseTool]],
        **kwargs: Any,
    ) -> "ChatOllama":
        """绑定工具，返回新实例；有工具时分析流程将使用 Ollama /api/chat 以支持 tool_calls。"""
        formatted: List[Dict[str, Any]] = []
        for t in tools:
            if isinstance(t, dict) and t.get("type") == "function":
                formatted.append(t)
            elif hasattr(t, "name") and hasattr(t, "description"):
                formatted.append(convert_to_openai_tool(t))
            else:
                try:
                    formatted.append(convert_to_openai_tool(t))
                except Exception:
                    pass
        out = ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            user_id=self.user_id,
        )
        out._client = self._client
        out._tools = formatted
        return out

    def _messages_to_ollama_chat(self, messages: Sequence[BaseMessage]) -> List[Dict[str, Any]]:
        """将 LangChain 消息转为 Ollama /api/chat 的 messages 格式。"""
        out: List[Dict[str, Any]] = []
        for msg in messages:
            if not hasattr(msg, "content"):
                continue
            role = "user"
            if hasattr(msg, "type"):
                if msg.type == "system":
                    role = "system"
                elif msg.type in ("ai", "assistant"):
                    role = "assistant"
                elif msg.type in ("human", "user"):
                    role = "user"
            if isinstance(msg, ToolMessage):
                role = "user"
                content = msg.content if isinstance(msg.content, str) else str(msg.content)
                out.append({"role": role, "content": f"[Tool result] {content}"})
                continue
            content = msg.content if isinstance(msg.content, str) else str(msg.content)
            entry: Dict[str, Any] = {"role": role, "content": content}
            if hasattr(msg, "tool_calls") and getattr(msg, "tool_calls", None):
                entry["tool_calls"] = [
                    {
                        "id": tc.get("id", ""),
                        "type": "function",
                        "function": {"name": tc.get("name", ""), "arguments": json.dumps(tc.get("args", {}))},
                    }
                    for tc in (msg.tool_calls or [])
                ]
            out.append(entry)
        return out

    def _generate(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """
        生成回复。若已 bind_tools，则调用 /api/chat 以支持 tool_calls；否则走 /api/generate。
        """
        tools_bound = getattr(self, "_tools", None)
        if tools_bound:
            return self._generate_with_tools(messages, run_manager=run_manager, **kwargs)
        # 无工具：走原有 /api/generate 路径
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
                langchain_messages.append({'role': role, 'content': msg.content})
        try:
            response = self._client.chat_completion(
                messages=langchain_messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=False,
                **kwargs
            )
            content = ""
            if response.get("choices") and len(response["choices"]) > 0:
                content = response["choices"][0].get("message", {}).get("content", "")
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])
        except Exception as e:
            logger.error(f"❌ Ollama 生成失败: {e}", exc_info=True)
            raise

    def _generate_with_tools(
        self,
        messages: Sequence[BaseMessage],
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """使用 /api/chat 调用 Ollama，支持 tools 与 tool_calls。"""
        import requests
        tools_bound = getattr(self, "_tools", [])
        ollama_messages = self._messages_to_ollama_chat(messages)
        base = (self._client.base_url or "").rstrip("/")
        url = f"{base}/api/chat"
        payload = {
            "model": self.model,
            "messages": ollama_messages,
            "tools": tools_bound,
            "stream": False,
        }
        options: Dict[str, Any] = {}
        if self.temperature is not None:
            options["temperature"] = self.temperature
        if self.max_tokens is not None:
            options["num_predict"] = self.max_tokens
        if options:
            payload["options"] = options
        try:
            resp = requests.post(url, json=payload, timeout=300, headers={"Content-Type": "application/json"})
            resp.raise_for_status()
            data = resp.json()
            msg = data.get("message") or {}
            content = msg.get("content") or ""
            tool_calls_raw = msg.get("tool_calls") or []
            tool_calls: List[Dict[str, Any]] = []
            for tc in tool_calls_raw:
                fn = tc.get("function") or {}
                name = fn.get("name") or ""
                args_raw = fn.get("arguments")
                if isinstance(args_raw, str):
                    try:
                        args = json.loads(args_raw)
                    except Exception:
                        args = {}
                else:
                    args = args_raw if isinstance(args_raw, dict) else {}
                tool_calls.append({"id": tc.get("id", ""), "name": name, "args": args})
            ai_message = AIMessage(content=content, tool_calls=tool_calls if tool_calls else [])
            return ChatResult(generations=[ChatGeneration(message=ai_message)])
        except Exception as e:
            logger.error(f"❌ Ollama /api/chat 调用失败: {e}", exc_info=True)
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
        
        # 调用 Ollama /api/generate（流式），格式与 curl 一致：{ "model", "prompt", "stream": true }
        try:
            prompt = self._client._messages_to_prompt(langchain_messages)
            options = {}
            if self.temperature is not None:
                options["temperature"] = self.temperature
            if self.max_tokens is not None:
                options["num_predict"] = self.max_tokens
            
            response = self._client._post_generate(
                model=self.model,
                prompt=prompt,
                stream=True,
                options=options if options else None,
            )
            if response.status_code == 404:
                logger.error(
                    "Ollama 返回 404，请确认：\n"
                    "  (1) 本应用使用端口 11435，请先运行 start-ollama.bat 启动 Ollama；\n"
                    "  (2) AI 配置中的 Ollama 地址应为 http://localhost:11435。"
                )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    try:
                        obj = json.loads(line.decode("utf-8"))
                        if "response" in obj:
                            content = obj["response"]
                            if content:
                                yield ChatGenerationChunk(message=AIMessageChunk(content=content))
                    except Exception:
                        continue
                        
        except Exception as e:
            logger.error(f"❌ Ollama 流式生成失败: {e}", exc_info=True)
            raise
