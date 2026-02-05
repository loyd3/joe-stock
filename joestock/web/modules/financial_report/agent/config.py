# -*- coding: utf-8 -*-
"""财务报告 Agent 配置，从 AI 配置（ai_config）读取 LLM 与 Tavily"""

import os
from types import SimpleNamespace
from typing import Optional


def get_settings_from_ai_config(
    user_id: Optional[int] = None,
    llm_provider: Optional[str] = None,
) -> SimpleNamespace:
    """
    从 AI 配置（ai_config 表）读取 LLM 与 Tavily 配置。
    优先用户级配置，其次全局配置，最后回退到环境变量。

    Args:
        user_id: 用户 ID，None 时使用全局配置
        llm_provider: LLM 提供商（如 deepseek、openai），None 时使用默认提供商

    Returns:
        配置对象，包含 QUERY_ENGINE_API_KEY、TAVILY_API_KEY 等
    """
    from joestock.lib.ai.config_manager import AIConfigManager

    provider = (llm_provider or AIConfigManager.get_default_llm_provider(user_id) or "deepseek").lower()

    api_key = AIConfigManager.get_config(provider, "api_key", user_id=user_id)
    base_url = AIConfigManager.get_config(provider, "base_url", user_id=user_id)
    model = AIConfigManager.get_config(provider, "default_model", user_id=user_id)

    tavily_key = AIConfigManager.get_config("tavily", "api_key", user_id=user_id)

    # 输出目录：放在 joe-stock 项目下
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
    output_dir = os.environ.get("FINANCIAL_REPORT_OUTPUT_DIR") or os.path.join(
        root, "financial_report_output", "query_engine_streamlit_reports"
    )
    reports_dir = os.environ.get("FINANCIAL_REPORT_REPORTS_DIR") or os.path.join(
        root, "financial_report_output", "final_reports"
    )

    return SimpleNamespace(
        QUERY_ENGINE_API_KEY=api_key,
        QUERY_ENGINE_BASE_URL=base_url or "https://api.deepseek.com",
        QUERY_ENGINE_MODEL_NAME=model or "deepseek-chat",
        TAVILY_API_KEY=tavily_key,
        SEARCH_CONTENT_MAX_LENGTH=int(os.environ.get("SEARCH_CONTENT_MAX_LENGTH", "15000")),
        MAX_REFLECTIONS=int(os.environ.get("MAX_REFLECTIONS", "2")),
        MAX_PARAGRAPHS=int(os.environ.get("MAX_PARAGRAPHS", "4")),
        MAX_SEARCH_RESULTS_PER_QUERY=int(os.environ.get("MAX_SEARCH_RESULTS_PER_QUERY", "8")),
        OUTPUT_DIR=output_dir,
        REPORTS_DIR=reports_dir,
        SAVE_INTERMEDIATE_STATES=os.environ.get("SAVE_INTERMEDIATE_STATES", "1").strip().lower() in ("1", "true", "yes"),
    )


def get_settings() -> SimpleNamespace:
    """
    兼容旧接口：无 user_id 时从环境变量构建配置（回退方案）。
    推荐使用 get_settings_from_ai_config(user_id, llm_provider)。
    """
    return get_settings_from_ai_config(user_id=None, llm_provider=None)
