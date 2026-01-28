#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token 用量与成本追踪（Token Tracker）

用途：
    本模块为 aianalysis 中的 AI 调用（DeepSeek、DashScope、Google、OpenAI 等）提供统一的
    Token 用量记录与成本估算，便于监控与成本控制。

主要职责：
    1. 用量记录：在每次 LLM 调用后，记录 input_tokens / output_tokens、provider、model，
       并按「每千 Token 单价」估算本次调用的成本（cost）。
    2. 成本映射：维护各厂商的单价表（cost_map），按 provider 取 input/output 单价，
       计算 cost = input_tokens/1000 * input_rate + output_tokens/1000 * output_rate。
    3. 日志与结果：将单次用量写入 TokenTracker 日志，并返回 UsageRecord 供上层汇总或持久化。

使用场景：
    - AI 分析流程中，在调用 LLM 的返回处调用 token_tracker.track_usage(...)；
    - 通过返回的 UsageRecord 做按会话、按分析类型的用量汇总或写入数据库。
"""

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class UsageRecord:
    """
    单次 LLM 调用的用量与成本记录。

    Attributes:
        cost: 估算成本（按 cost_map 单价计算，单位与单价一致，通常为元/美元）
        input_tokens: 输入 Token 数
        output_tokens: 输出 Token 数
        provider: 厂商标识（如 deepseek、dashscope、openai、google）
        model: 模型名称（如 deepseek-chat、gpt-3.5-turbo）
    """
    cost: float
    input_tokens: int
    output_tokens: int
    provider: str
    model: str


class TokenTracker:
    """
    Token 用量与成本追踪器。

    根据各厂商的「每千 Token 单价」估算单次调用的成本，并记录用量与日志。
    单价为近似默认值，实际计费以厂商账单为准。
    """

    def __init__(self):
        self.logger = logging.getLogger("TokenTracker")

        # 各厂商「每 1k Token」的输入/输出单价（近似默认，单位通常为元或美元）
        self.cost_map = {
            "deepseek": {"input": 0.001, "output": 0.002},
            "dashscope": {"input": 0.008, "output": 0.024},  # Qwen-Turbo 档
            "google": {"input": 0.0, "output": 0.0},         # 免费档或未知时按 0
            "openai": {"input": 0.005, "output": 0.015},    # GPT-3.5 档
        }

    def track_usage(
        self,
        provider: str,
        model_name: str,
        input_tokens: int,
        output_tokens: int,
        session_id: str,
        analysis_type: str,
    ) -> UsageRecord:
        """
        记录一次 LLM 调用的用量并估算成本。

        Args:
            provider: 厂商标识（如 deepseek、dashscope、openai、google）
            model_name: 模型名称
            input_tokens: 输入 Token 数
            output_tokens: 输出 Token 数
            session_id: 会话 ID，用于日志与按会话统计
            analysis_type: 分析类型，用于日志与按类型统计

        Returns:
            包含 cost、input_tokens、output_tokens、provider、model 的 UsageRecord
        """
        cost = 0.0
        provider_key = provider.lower()
        if provider_key in self.cost_map:
            rates = self.cost_map[provider_key]
            cost = (input_tokens / 1000 * rates["input"]) + (output_tokens / 1000 * rates["output"])

        self.logger.info(
            f"Token usage: {provider}/{model_name} - Input: {input_tokens}, Output: {output_tokens}, "
            f"Cost: {cost:.6f}, Session: {session_id}"
        )

        return UsageRecord(
            cost=cost,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider=provider,
            model=model_name,
        )


# 全局单例，供各模块统一调用 token_tracker.track_usage(...)
token_tracker = TokenTracker()
