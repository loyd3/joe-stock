#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
传播组件

处理状态的初始化和传播
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class Propagator:
    """处理状态的初始化和传播"""

    def __init__(self, max_recur_limit=100):
        """初始化传播组件"""
        self.max_recur_limit = max_recur_limit

    def create_initial_state(
        self, company_name: str, trade_date: str, config: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """创建初始状态"""
        from langchain_core.messages import HumanMessage
        
        # 初始化投资辩论状态
        investment_debate_state = {
            "history": "",
            "current_response": "",
            "count": 0,
            "bull_history": "",
            "bear_history": "",
            "judge_decision": "",
        }
        
        # 初始化风险辩论状态
        risk_debate_state = {
            "history": "",
            "risky_history": "",
            "safe_history": "",
            "neutral_history": "",
            "latest_speaker": "",
            "current_risky_response": "",
            "current_safe_response": "",
            "current_neutral_response": "",
            "judge_decision": "",
            "count": 0,
        }
        
        state = {
            "messages": [HumanMessage(content=company_name)],
            "company_of_interest": company_name,
            "trade_date": str(trade_date),
            "investment_debate_state": investment_debate_state,
            "risk_debate_state": risk_debate_state,
            "market_report": "",
            "fundamentals_report": "",
            "sentiment_report": "",
            "news_report": "",
            "quantitative_report": "",
            "investment_plan": "",
            "trader_investment_plan": "",
            "final_trade_decision": "",
        }
        
        # 将配置添加到state中
        if config:
            state["config"] = config
        
        return state

    def get_graph_args(self) -> Dict[str, Any]:
        """获取图调用的参数"""
        return {
            "stream_mode": "values",
            "config": {"recursion_limit": self.max_recur_limit},
        }

