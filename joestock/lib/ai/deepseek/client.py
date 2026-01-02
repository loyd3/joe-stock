"""
DeepSeek API client implementation.
"""

import json
import requests
from typing import Dict, Any, Optional, List

from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager


class DeepSeekClient(BaseAIClient):
    """Client for interacting with DeepSeek AI services."""
    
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
        Initialize the DeepSeek client.
        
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
            'deepseek',
            user_id=user_id,
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        # 确保 base_url 包含 /v1 路径
        if config.get('base_url') and not config['base_url'].endswith('/v1'):
            if not config['base_url'].endswith('/'):
                config['base_url'] = config['base_url'] + '/v1'
            else:
                config['base_url'] = config['base_url'] + 'v1'
        
        super().__init__(
            provider='deepseek',
            **config,
            **kwargs
        )
        
        self.code_model = kwargs.get('code_model', 'deepseek-coder')
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def _get_default_model(self) -> str:
        return "deepseek-chat"
    
    def _get_default_base_url(self) -> str:
        return "https://api.deepseek.com/v1"
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to DeepSeek.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            model: Model to use for completion. If None, uses default model
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum number of tokens to generate
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Dict containing the API response
        """
        endpoint = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            **kwargs
        }
        
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        elif self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
            
        response = requests.post(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        
        return response.json()
    
    def code_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a code completion request to DeepSeek using the code model.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum number of tokens to generate
            **kwargs: Additional parameters to pass to the API
            
        Returns:
            Dict containing the API response
        """
        return self.chat_completion(
            messages=messages,
            model=self.code_model,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        """
        流式获取DeepSeek回复，yield每一段内容。
        """
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "stream": True,
            **kwargs
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        elif self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
            
        response = requests.post(endpoint, headers=self.headers, json=payload, stream=True)
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                try:
                    line_str = line.decode("utf-8").strip()
                    if line_str.startswith("data: "):
                        line_str = line_str[len("data: "):]
                    if not line_str or line_str == "[DONE]":
                        continue
                    obj = json.loads(line_str)
                    if "choices" in obj and obj["choices"]:
                        delta = obj["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                except Exception as e:
                    continue

Client = DeepSeekClient
