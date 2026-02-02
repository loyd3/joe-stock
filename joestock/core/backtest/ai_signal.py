#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 建议信号：用于信号组合回测的辅助建议，与技术信号融合时权重限制在 10%-20%。
支持基于动量/趋势的启发式建议，可选接入 LLM 给出整段趋势建议。
"""

import logging
from typing import Optional

import pandas as pd
import numpy as np

from .signals import _ensure_ohlc

logger = logging.getLogger(__name__)

# AI 建议权重合法范围
AI_SIGNAL_WEIGHT_MIN = 0.10
AI_SIGNAL_WEIGHT_MAX = 0.20


def _ai_signal_heuristic(df: pd.DataFrame) -> pd.Series:
    """
    基于动量与均线趋势的启发式建议（不依赖 LLM，可视为规则型「AI 建议」）。
    每根 K 线：近期收益为正且价格在 MA20 上方 -> 1；近期收益为负且价格在 MA20 下方 -> -1；否则 0。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ma20 = c.rolling(window=20, min_periods=1).mean()
    # 近 5 日收益率均值
    ret_5 = c.pct_change(5).fillna(0)
    out = pd.Series(0, index=df.index, dtype=float)
    bull = (ret_5 > 0) & (c > ma20)
    bear = (ret_5 < 0) & (c < ma20)
    out.loc[bull] = 1.0
    out.loc[bear] = -1.0
    return out


def _ai_signal_from_llm(df: pd.DataFrame, code: Optional[str] = None) -> Optional[pd.Series]:
    """
    可选：使用 LLM 对整段 K 线给出趋势建议（bullish/neutral/bearish），
    广播为每根 K 线相同的 -1/0/1。若未配置 LLM 或调用失败则返回 None。
    """
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage
    except ImportError:
        return None
    try:
        import os
        api_key = os.environ.get('OPENAI_API_KEY') or os.environ.get('DASHSCOPE_API_KEY')
        if not api_key:
            return None
        llm = ChatOpenAI(model='gpt-4o-mini', temperature=0, api_key=api_key)
        n = min(60, len(df))
        tail = df.tail(n)
        close = tail['Close'].tolist()
        # 简单摘要
        summary = (
            f"股票代码: {code or 'N/A'}。"
            f"最近 {n} 个交易日收盘价序列（从旧到新）: {close[:10]}...{close[-5:] if n > 15 else close}。"
            "请仅用 one word 回答：当前短期趋势是 bullish、bearish 还是 neutral？"
        )
        resp = llm.invoke([HumanMessage(content=summary)])
        text = (resp.content or "").strip().lower()
        if 'bullish' in text or '看多' in text:
            sig = 1.0
        elif 'bearish' in text or '看空' in text:
            sig = -1.0
        else:
            sig = 0.0
        return pd.Series(sig, index=df.index)
    except Exception as e:
        logger.debug("LLM AI signal 未使用: %s", e)
        return None


def get_ai_signal_series(
    df: pd.DataFrame,
    code: Optional[str] = None,
    use_llm: bool = False,
) -> pd.Series:
    """
    生成与 df 同长的 AI 建议序列，取值 -1 / 0 / 1。
    :param df: 含 OHLC 的 DataFrame（需含 Date/Close）。
    :param code: 股票代码，仅在使用 LLM 时用于上下文。
    :param use_llm: 是否尝试调用 LLM；若未配置或失败则退回启发式。
    :return: 与 df.index 同长的 Series，值为 -1.0 / 0.0 / 1.0。
    """
    if use_llm and code:
        s = _ai_signal_from_llm(df, code=code)
        if s is not None:
            return s.reindex(df.index).fillna(0)
    return _ai_signal_heuristic(df)


def clamp_ai_signal_weight(weight: float) -> float:
    """将 AI 建议权重限制在 10%-20%。"""
    return float(np.clip(weight, AI_SIGNAL_WEIGHT_MIN, AI_SIGNAL_WEIGHT_MAX))
