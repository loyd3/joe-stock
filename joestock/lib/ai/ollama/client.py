import requests
from typing import Optional, Dict, Any, List
import json

from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager


class OllamaClient(BaseAIClient):
    """Client for interacting with Ollama AI services."""
    
    def __init__(
        self,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        user_id: Optional[int] = None,
        **kwargs
    ):
        """
        Initialize the Ollama client.
        
        Args:
            model: Model name. If not provided, will get from database or use default
            base_url: Base URL. If not provided, will get from database or use default
            temperature: Sampling temperature (Ollama 通常不需要，但保留兼容性)
            max_tokens: Maximum tokens
            user_id: User ID for user-specific configuration
            **kwargs: Other parameters
        """
        # 从数据库获取配置
        config = AIConfigManager.get_provider_config(
            'ollama',
            user_id=user_id,
            model=model,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        # 合并配置，kwargs 优先级最高
        merged_config = {**config, **kwargs}
        
        super().__init__(
            provider='ollama',
            **merged_config
        )
    
    def _get_default_model(self) -> str:
        return "llama2"
    
    def _get_default_base_url(self) -> str:
        return "http://localhost:11434/api/generate"
    
    def _validate_config(self):
        """Ollama 不需要 API key，跳过验证"""
        pass
    
    def infer(self, prompt: str, options: Optional[Dict[str, Any]] = None) -> str:
        """
        调用本地 Ollama API 进行推理。
        
        Args:
            prompt: 输入文本
            options: 其他可选参数（如 temperature, top_p 等）
            
        Returns:
            生成的文本
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
        }
        if options:
            payload.update(options)
        response = requests.post(self.base_url, json=payload, stream=True)
        response.raise_for_status()
        
        result = ""
        for line in response.iter_lines():
            if line:
                try:
                    obj = json.loads(line.decode("utf-8"))
                    if "response" in obj:
                        result += obj["response"]
                except Exception as e:
                    continue
        return result
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Ollama.
        
        Note: Ollama 的 API 格式与标准 OpenAI 格式不同，
        这里提供一个兼容接口，实际调用 infer 方法。
        """
        # 将 messages 转换为 prompt
        prompt_parts = []
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':
                prompt_parts.append(f"User: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")
        
        prompt = "\n".join(prompt_parts)
        
        # 调用 infer
        result_text = self.infer(prompt, options=kwargs)
        
        # 返回标准格式
        return {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": result_text
                }
            }]
        }

Client = OllamaClient
