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
    丰富后的启发式建议：
    结合价格动量、均线趋势、成交量变化和 RSI 强弱。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    v = df.get('Volume', df.get('volume', pd.Series(0, index=df.index)))
    
    # 均线趋势
    ma20 = c.rolling(window=20, min_periods=1).mean()
    ma60 = c.rolling(window=60, min_periods=1).mean()
    
    # 动量：近 5 日和 10 日收益率
    ret_5 = c.pct_change(5).fillna(0)
    ret_10 = c.pct_change(10).fillna(0)
    
    # 成交量：近 5 日平均成交量对比
    v_ma5 = v.rolling(window=5).mean()
    v_ma10 = v.rolling(window=10).mean()
    v_up = v > v_ma5  # 放量
    
    # 简单的 RSI 计算
    delta = c.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs)).fillna(50)

    out = pd.Series(0, index=df.index, dtype=float)
    
    # 看多条件：
    # 1. 价格在 MA20 和 MA60 上方（趋势向上）
    # 2. 近期收益为正
    # 3. RSI 不处于超买区（避免追高）
    bull = (c > ma20) & (ma20 > ma60) & (ret_5 > 0) & (rsi < 75)
    
    # 看空条件：
    # 1. 价格在 MA20 或 MA60 下方（趋势向下或破位）
    # 2. 近期收益为负
    # 3. RSI 不处于超卖区（避免杀跌）
    bear = (c < ma20) & (ret_5 < 0) & (rsi > 25)
    
    # 权重微调：放量时信号增强
    out.loc[bull] = 1.0
    out.loc[bear] = -1.0
    
    # 额外逻辑：如果放量上涨/下跌，增强信心（暂不改变 -1/1 范围，仅保留逻辑扩展性）
    return out


def _get_llm_instance(provider: str, model: str, api_key: str, base_url: Optional[str] = None):
    """根据 provider 创建对应的 LLM 实例"""
    try:
        if provider.lower() == 'deepseek':
            from joestock.lib.ai.langchain_adapters.deepseek_adapter import ChatDeepSeek
            return ChatDeepSeek(model=model, api_key=api_key, base_url=base_url or "https://api.deepseek.com", temperature=0)
        elif provider.lower() == 'dashscope' or provider.lower() == 'alibaba':
            from joestock.lib.ai.langchain_adapters import ChatDashScopeOpenAI
            return ChatDashScopeOpenAI(model=model, api_key=api_key, temperature=0)
        else:
            logger.warning(f"不支持的供应商: {provider}")
            return None
    except Exception as e:
        logger.error(f"创建 LLM 实例失败 ({provider}): {e}")
        return None


def _ai_signal_from_llm(df: pd.DataFrame, code: Optional[str] = None) -> Optional[pd.Series]:
    """
    增强后的 LLM 建议：支持多模型、丰富 Prompt 上下文（已移除 OpenAI 支持）。
    """
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from joestock.lib.ai.config_manager import AIConfigManager
    except ImportError:
        return None

    try:
        # 1. 获取系统配置的模型（优先从 AIConfigManager 获取）
        import os
        provider = os.environ.get('LLM_PROVIDER', 'deepseek').lower()
        
        # 尝试获取对应 provider 的配置
        api_key = AIConfigManager.get_config(provider=provider, config_key='api_key', fallback_to_env=True)
        if not api_key:
            # 备选：尝试常用的（不包含 openai）
            for p in ['deepseek', 'dashscope']:
                api_key = AIConfigManager.get_config(provider=p, config_key='api_key', fallback_to_env=True)
                if api_key:
                    provider = p
                    break
        
        if not api_key:
            return None

        # 默认模型名
        model_map = {
            'deepseek': 'deepseek-chat',
            'dashscope': 'qwen-plus'
        }
        model = os.environ.get('LLM_MODEL', model_map.get(provider, 'deepseek-chat'))
        base_url = os.environ.get(f'{provider.upper()}_BASE_URL')

        llm = _get_llm_instance(provider, model, api_key, base_url)
        if not llm:
            return None

        # 2. 构建丰富的 Prompt
        n = min(60, len(df))
        tail = df.tail(n).copy()
        
        # 计算一些辅助指标供 LLM 参考
        tail['MA20'] = tail['Close'].rolling(window=20).mean()
        tail['RSI'] = 50 # 简略
        
        recent_data = []
        for _, row in tail.tail(10).iterrows():
            recent_data.append(f"{str(row.name)[:10]}: 收盘={row['Close']:.2f}, 成交量={row.get('Volume', 0)}")

        system_prompt = (
            "你是一个专业的股票量化分析师。"
            "请分析提供的股票价格序列及技术背景，判断短期（未来5-10个交易日）趋势。"
            "仅返回一个单词：bullish (看多), bearish (看空), 或 neutral (中性)。"
        )
        
        summary = (
            f"股票代码: {code or 'N/A'}\n"
            f"最近 {n} 交易日价格区间: {tail['Low'].min():.2f} - {tail['High'].max():.2f}\n"
            f"当前价格: {tail['Close'].iloc[-1]:.2f}, 20日均线: {tail['MA20'].iloc[-1]:.2f}\n"
            f"最近10日明细:\n" + "\n".join(recent_data)
        )

        resp = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=summary)
        ])
        
        text = (resp.content or "").strip().lower()
        if 'bullish' in text or '看多' in text:
            sig = 1.0
        elif 'bearish' in text or '看空' in text:
            sig = -1.0
        else:
            sig = 0.0
        return pd.Series(sig, index=df.index)
    except Exception as e:
        logger.debug("LLM AI signal 调用失败: %s", e)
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
