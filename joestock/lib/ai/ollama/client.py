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
        return "qwen3:30b"
    
    def _get_default_base_url(self) -> str:
        return "http://localhost:11435"
    
    def _validate_config(self):
        """Ollama 不需要 API key，跳过验证"""
        pass
    
    def _post_generate(
        self,
        model: str,
        prompt: str,
        stream: bool = False,
        options: Optional[Dict[str, Any]] = None,
    ):
        """
        按与 curl 一致的格式请求 Ollama /api/generate：

          POST {base_url}/api/generate
          Header: Content-Type: application/json
          Body:  { "model": "...", "prompt": "...", "stream": false }

        仅当传入 options 时在 Body 中增加 "options" 字段。
        """
        api_url = f"{self.base_url.rstrip('/')}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
        }
        if options:
            payload["options"] = options
        return requests.post(
            api_url,
            json=payload,
            stream=stream,
            timeout=300,
            headers={"Content-Type": "application/json"},
        )

    def infer(self, prompt: str, options: Optional[Dict[str, Any]] = None, stream: bool = False) -> str:
        """
        调用本地 Ollama API 进行推理。
        请求格式：POST /api/generate，Body: { "model", "prompt", "stream" }。
        
        Args:
            prompt: 输入文本
            options: 可选参数（如 temperature, num_predict 等，放入 options）
            stream: 是否流式；False 时一次返回完整 response
            
        Returns:
            生成的文本
        """
        opts = dict(options) if options else {}
        response = self._post_generate(
            model=self.model,
            prompt=prompt,
            stream=stream,
            options=opts if opts else None,
        )
        response.raise_for_status()

        if not stream:
            data = response.json()
            return data.get("response", "")

        result = ""
        for line in response.iter_lines():
            if line:
                try:
                    obj = json.loads(line.decode("utf-8"))
                    if "response" in obj:
                        result += obj["response"]
                except Exception:
                    continue
        return result
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """将多轮消息转为 /api/generate 所需的单条 prompt 字符串。"""
        parts = []
        for m in messages:
            role = (m.get("role") or "user").lower()
            content = (m.get("content") or "").strip()
            if not content:
                continue
            if role == "system":
                parts.append(f"System: {content}")
            elif role in ("assistant", "ai"):
                parts.append(f"Assistant: {content}")
            else:
                parts.append(f"User: {content}")
        return "\n".join(parts) + "\nAssistant:"

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Ollama.
        请求格式与 curl 一致：POST /api/generate，Body: { "model", "prompt", "stream" [, "options"] }。
        """
        prompt = self._messages_to_prompt(messages)
        model_name = model or self.model
        options = {}
        if temperature is not None:
            options["temperature"] = temperature
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        if kwargs:
            options.update(kwargs)

        response = self._post_generate(
            model=model_name,
            prompt=prompt,
            stream=stream,
            options=options if options else None,
        )
        response.raise_for_status()

        if not stream:
            data = response.json()
            result_text = data.get("response", "")
        else:
            result_text = ""
            for line in response.iter_lines():
                if line:
                    try:
                        obj = json.loads(line.decode("utf-8"))
                        if "response" in obj:
                            result_text += obj["response"]
                    except Exception:
                        continue

        return {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": result_text
                }
            }]
        }

Client = OllamaClient
