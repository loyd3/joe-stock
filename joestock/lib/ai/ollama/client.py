import requests
from typing import Optional, Dict, Any, List
import json
import logging

from joestock.lib.ai.base import BaseAIClient
from joestock.lib.ai.config_manager import AIConfigManager

logger = logging.getLogger(__name__)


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
        # 保存 user_id 供后续使用
        self.user_id = user_id
        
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
        
        # 尝试自动启动 Ollama 服务
        try:
            from joestock.lib.ai.ollama.service_manager import get_ollama_service_manager
            
            # 从配置中获取端口和自动启动设置
            service_base_url = merged_config.get('base_url', self._get_default_base_url())
            # 从 base_url 中提取端口
            port = 11435  # 默认端口
            if 'localhost:' in service_base_url:
                try:
                    port_str = service_base_url.split('localhost:')[1].split('/')[0]
                    port = int(port_str)
                except:
                    pass
            
            # 获取自动启动设置（从数据库配置）
            auto_start = True
            try:
                auto_start_config = AIConfigManager.get_config('ollama', 'auto_start', user_id=user_id)
                if auto_start_config:
                    auto_start = auto_start_config.lower() in ('true', '1', 'yes', 'on')
            except:
                pass
            
            # 启动服务
            if auto_start:
                manager = get_ollama_service_manager(port=port, auto_start=True)
                if manager.is_service_running():
                    logger.info(f"✅ Ollama 服务运行正常: {service_base_url}")
                else:
                    logger.warning(f"⚠️ Ollama 服务未运行: {service_base_url}")
        except Exception as e:
            logger.warning(f"⚠️ Ollama 服务自动启动失败: {e}")
        
        super().__init__(
            provider='ollama',
            **merged_config
        )
    
    def _get_default_model(self) -> str:
        # 尝试从配置获取，否则使用默认值
        try:
            user_id = getattr(self, 'user_id', None)
            model = AIConfigManager.get_config('ollama', 'default_model', user_id=user_id)
            if model:
                return model
        except:
            pass
        return "llama2"
    
    def _get_default_base_url(self) -> str:
        return "http://localhost:11435"
    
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
        # 构建完整的 API URL
        api_url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
        }
        if options:
            payload.update(options)
        
        response = requests.post(api_url, json=payload, stream=True, timeout=300)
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
        
        使用 Ollama 的 /api/chat 端点，支持多轮对话。
        """
        # 构建完整的 API URL
        api_url = f"{self.base_url}/api/chat"
        
        # 准备请求数据
        model_name = model or self.model
        payload = {
            "model": model_name,
            "messages": messages,
        }
        
        # 添加可选参数
        if temperature is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["temperature"] = temperature
        
        if max_tokens is not None:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = max_tokens
        
        if kwargs:
            payload["options"] = payload.get("options", {})
            payload["options"].update(kwargs)
        
        # 发送请求
        response = requests.post(api_url, json=payload, stream=True, timeout=300)
        response.raise_for_status()
        
        # 流式读取响应
        result_text = ""
        for line in response.iter_lines():
            if line:
                try:
                    obj = json.loads(line.decode("utf-8"))
                    if "message" in obj and "content" in obj["message"]:
                        result_text += obj["message"]["content"]
                    elif "response" in obj:
                        # 兼容旧格式
                        result_text += obj["response"]
                except Exception as e:
                    continue
        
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
