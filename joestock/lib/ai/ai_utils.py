#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 分析工具函数
使用新的工厂模式创建客户端
"""

import logging
from typing import Optional

from joestock.lib.ai.factory import get_client

logger = logging.getLogger(__name__)


def ai_analyze(
    data_csv: str,
    prompt: str,
    provider: str = "deepseek",
    user_id: Optional[int] = None,
    **kwargs
) -> str:
    """
    通用AI分析入口，支持所有已注册的提供商
    
    Args:
        data_csv: 数据（CSV格式字符串）
        prompt: 分析提示词
        provider: AI提供商（deepseek/qwen/ollama等），默认为 deepseek
        user_id: 用户ID（用于获取用户特定配置）
        **kwargs: 其他参数（system_prompt, user_prompt, model, api_key, base_url, temperature, max_tokens等）
    
    Returns:
        str: AI分析结果
    """
    try:
        # 提取特殊参数
        system_prompt = kwargs.pop('system_prompt', None)
        user_prompt = kwargs.pop(
            'user_prompt',
            f"你是专业数据分析师。请根据以下提供的数据进行分析，总结洞察并给出建议。\n数据：\n{data_csv}\n\n分析需求：{prompt}"
        )
        
        # 使用工厂函数创建客户端
        client = get_client(
            provider=provider,
            user_id=user_id,
            **kwargs
        )
        
        # 构建消息
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        
        # 调用客户端
        if hasattr(client, "chat_completion"):
            resp = client.chat_completion(messages=messages)
            # 兼容不同格式的响应
            if isinstance(resp, dict):
                if "choices" in resp and resp["choices"]:
                    return resp["choices"][0]["message"]["content"].strip()
                elif "output" in resp and "choices" in resp["output"]:
                    return resp["output"]["choices"][0]["message"]["content"].strip()
                elif "text" in resp:
                    return resp["text"].strip()
            # 如果 resp 是字符串，直接返回
            if isinstance(resp, str):
                return resp.strip()
            return str(resp)
        elif hasattr(client, "infer"):
            return client.infer(user_prompt, options=kwargs)
        else:
            raise AttributeError(f"{provider} client 未实现 chat_completion/infer 方法")
    except Exception as e:
        logger.error(f"AI分析失败: {e}", exc_info=True)
        raise RuntimeError(f"AI分析失败: {e}")
