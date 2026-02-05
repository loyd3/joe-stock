# -*- coding: utf-8 -*-
"""OpenAI 兼容 LLM 客户端"""

import os
from datetime import datetime
from typing import Optional, Dict, Any, Generator

from openai import OpenAI
import logging

from ..utils.retry_helper import with_retry, LLM_RETRY_CONFIG

logger = logging.getLogger(__name__)


class LLMClient:
    """OpenAI 兼容 Chat 客户端"""

    def __init__(self, api_key: str, model_name: str, base_url: Optional[str] = None):
        if not api_key:
            raise ValueError("LLM API key is required.")
        if not model_name:
            raise ValueError("Model name is required.")
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.provider = model_name
        try:
            self.timeout = float(os.getenv("LLM_REQUEST_TIMEOUT", "1800"))
        except ValueError:
            self.timeout = 1800.0
        kwargs = {"api_key": api_key, "max_retries": 0}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = OpenAI(**kwargs)

    @with_retry(LLM_RETRY_CONFIG)
    def invoke(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        t = datetime.now().strftime("%Y年%m月%d日%H时%M分")
        user_prompt = f"今天的实际时间是{t}\n{user_prompt}" if user_prompt else t
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
        extra = {k: v for k, v in kwargs.items() if k in {"temperature", "top_p"} and v is not None}
        resp = self.client.chat.completions.create(model=self.model_name, messages=messages, timeout=kwargs.get("timeout", self.timeout), **extra)
        if resp.choices and resp.choices[0].message:
            return (resp.choices[0].message.content or "").strip()
        return ""

    def stream_invoke(self, system_prompt: str, user_prompt: str, **kwargs) -> Generator[str, None, None]:
        t = datetime.now().strftime("%Y年%m月%d日%H时%M分")
        user_prompt = f"今天的实际时间是{t}\n{user_prompt}" if user_prompt else t
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
        extra = {k: v for k, v in kwargs.items() if k in {"temperature", "top_p"} and v is not None}
        extra["stream"] = True
        stream = self.client.chat.completions.create(model=self.model_name, messages=messages, timeout=kwargs.get("timeout", self.timeout), **extra)
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def stream_invoke_to_string(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        chunks = []
        for c in self.stream_invoke(system_prompt, user_prompt, **kwargs):
            chunks.append(c.encode("utf-8"))
        return b"".join(chunks).decode("utf-8", errors="replace") if chunks else ""

    def get_model_info(self) -> Dict[str, Any]:
        return {"provider": self.provider, "model": self.model_name, "api_base": self.base_url or "default"}
