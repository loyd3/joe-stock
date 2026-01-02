"""
Qwen (通义千问) API client implementation.
"""

import json
import requests
from typing import Dict, Any, Optional, List

from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager


class QwenClient(BaseAIClient):
    """Client for interacting with Qwen (通义千问) AI services."""
    
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        Initialize the Qwen client.
        
        Args:
            model: Model name. If not provided, will get from database or use default
            api_key: API key. If not provided, will get from database or environment
            base_url: Base URL. If not provided, will get from database or use default
            temperature: Sampling temperature
            max_tokens: Maximum tokens
            user_id: User ID for user-specific configuration
            **kwargs: Other parameters
        """
        # 从数据库获取配置
        config = AIConfigManager.get_provider_config(
            'qwen',
            user_id=user_id,
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        super().__init__(
            provider='qwen',
            **config,
            **kwargs
        )
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def _get_default_model(self) -> str:
        return "qwen-turbo"
    
    def _get_default_base_url(self) -> str:
        return "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Qwen (通义千问).
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            **kwargs: Other params
            
        Returns:
            Dict with API response
        """
        endpoint = self.base_url
        
        # 构造 parameters，排除 incremental_output
        parameters = {
            "temperature": temperature if temperature is not None else self.temperature
        }
        for k, v in kwargs.items():
            if k != "incremental_output":
                parameters[k] = v
        if max_tokens is not None:
            parameters["max_tokens"] = max_tokens
        elif self.max_tokens is not None:
            parameters["max_tokens"] = self.max_tokens
            
        payload = {
            "model": model or self.model,
            "input": {"messages": messages},
            "parameters": parameters
        }
        
        response = requests.post(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        return response.json()
    
    def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        Send a streaming chat completion request to Qwen (通义千问).
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            **kwargs: Other params
            
        Yields:
            Each chunk of the streaming response (parsed JSON)
        """
        endpoint = self.base_url
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-SSE": "enable",
        }
        parameters = {
            "temperature": temperature if temperature is not None else self.temperature,
            "result_format": "message",
            "incremental_output": True
        }
        if max_tokens:
            parameters["max_tokens"] = max_tokens
        elif self.max_tokens:
            parameters["max_tokens"] = self.max_tokens
        for k, v in kwargs.items():
            if v is not None:
                parameters[k] = v
        data = {
            "model": model or self.model,
            "input": {"messages": messages},
            "parameters": parameters,
        }
        resp = requests.post(endpoint, headers=headers, json=data, stream=True, timeout=60)
        resp.raise_for_status()
        # 解析 SSE 流
        for line in resp.iter_lines():
            if line and not line.startswith(b':'):
                try:
                    # SSE 格式：id:xxx\nevent:result\ndata:{...}\n\n
                    if line.startswith(b'data:'):
                        json_str = line[5:].strip()
                        if json_str:
                            yield json.loads(json_str)
                except Exception as e:
                    yield {"error": str(e), "raw": line.decode(errors="ignore")}

Client = QwenClient
