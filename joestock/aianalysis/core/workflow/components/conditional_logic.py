#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
条件逻辑组件

处理工作流的条件判断逻辑
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class ConditionalLogic:
    """处理工作流的条件判断逻辑"""

    def __init__(self, max_debate_rounds=1, max_risk_discuss_rounds=1):
        """初始化条件逻辑组件"""
        self.max_debate_rounds = max_debate_rounds
        self.max_risk_discuss_rounds = max_risk_discuss_rounds

    def should_continue_market(self, state: Dict[str, Any]) -> str:
        """判断市场分析是否应该继续"""
        messages = state.get("messages", [])
        if not messages:
            return "Msg Clear Market"
        
        last_message = messages[-1]
        # 只有AIMessage才有tool_calls属性
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools_market"
        return "Msg Clear Market"

    def should_continue_social(self, state: Dict[str, Any]) -> str:
        """判断社交媒体分析是否应该继续"""
        messages = state.get("messages", [])
        if not messages:
            return "Msg Clear Social"
        
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools_social"
        return "Msg Clear Social"

    def should_continue_news(self, state: Dict[str, Any]) -> str:
        """判断新闻分析是否应该继续"""
        messages = state.get("messages", [])
        if not messages:
            return "Msg Clear News"
        
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools_news"
        return "Msg Clear News"

    def should_continue_fundamentals(self, state: Dict[str, Any]) -> str:
        """判断基本面分析是否应该继续"""
        messages = state.get("messages", [])
        if not messages:
            return "Msg Clear Fundamentals"
        
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools_fundamentals"
        return "Msg Clear Fundamentals"

    def should_continue_quantitative(self, state: Dict[str, Any]) -> str:
        """判断量化分析是否应该继续"""
        messages = state.get("messages", [])
        if not messages:
            return "Msg Clear Quantitative"
        
        last_message = messages[-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "tools_quantitative"
        return "Msg Clear Quantitative"

    def should_continue_debate(self, state: Dict[str, Any]) -> str:
        """判断辩论是否应该继续"""
        debate_state = state.get("investment_debate_state", {})
        count = debate_state.get("count", 0)
        
        if count >= 2 * self.max_debate_rounds:
            return "Research Manager"
        
        current_response = debate_state.get("current_response", "")
        if current_response.startswith("Bull"):
            return "Bear Researcher"
        return "Bull Researcher"

    def should_continue_risk_analysis(self, state: Dict[str, Any]) -> str:
        """判断风险分析是否应该继续"""
        risk_state = state.get("risk_debate_state", {})
        count = risk_state.get("count", 0)
        
        if count >= 3 * self.max_risk_discuss_rounds:
            return "Risk Judge"
        
        latest_speaker = risk_state.get("latest_speaker", "")
        if latest_speaker.startswith("Risky"):
            return "Safe Analyst"
        if latest_speaker.startswith("Safe"):
            return "Neutral Analyst"
        return "Risky Analyst"

