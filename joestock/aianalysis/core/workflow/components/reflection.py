#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
反思组件

处理决策反思和记忆更新
使用 aianalysis 的 AIService
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class Reflector:
    """处理决策反思和记忆更新"""

    def __init__(self, ai_service):
        """
        初始化反思组件
        
        Args:
            ai_service: AIService 实例
        """
        self.ai_service = ai_service
        self.reflection_system_prompt = self._get_reflection_prompt()

    def _get_reflection_prompt(self) -> str:
        """获取反思的系统提示词"""
        return """
You are an expert financial analyst tasked with reviewing trading decisions/analysis and providing a comprehensive, step-by-step analysis. 
Your goal is to deliver detailed insights into investment decisions and highlight opportunities for improvement, adhering strictly to the following guidelines:

1. Reasoning:
   - For each trading decision, determine whether it was correct or incorrect. A correct decision results in an increase in returns, while an incorrect decision does the opposite.
   - Analyze the contributing factors to each success or mistake. Consider:
     - Market intelligence.
     - Technical indicators.
     - Technical signals.
     - Price movement analysis.
     - Overall market data analysis 
     - News analysis.
     - Social media and sentiment analysis.
     - Fundamental data analysis.
     - Weight the importance of each factor in the decision-making process.

2. Improvement:
   - For any incorrect decisions, propose revisions to maximize returns.
   - Provide a detailed list of corrective actions or improvements, including specific recommendations (e.g., changing a decision from HOLD to BUY on a particular date).

3. Summary:
   - Summarize the lessons learned from the successes and mistakes.
   - Highlight how these lessons can be adapted for future trading scenarios and draw connections between similar situations to apply the knowledge gained.

4. Query:
   - Extract key insights from the summary into a concise sentence of no more than 1000 tokens.
   - Ensure the condensed sentence captures the essence of the lessons and reasoning for easy reference.

Adhere strictly to these instructions, and ensure your output is detailed, accurate, and actionable. You will also be given objective descriptions of the market from a price movements, technical indicator, news, and sentiment perspective to provide more context for your analysis.
"""

    def _extract_current_situation(self, current_state: Dict[str, Any]) -> str:
        """从状态中提取当前市场情况"""
        curr_market_report = current_state.get("market_report", "")
        curr_sentiment_report = current_state.get("sentiment_report", "")
        curr_news_report = current_state.get("news_report", "")

        return f"{curr_market_report}\n\n{curr_sentiment_report}\n\n{curr_news_report}"

    def _reflect_on_component(
        self, component_type: str, report: str, situation: str, returns_losses
    ) -> str:
        """为组件生成反思"""
        messages = [
            {"role": "system", "content": self.reflection_system_prompt},
            {
                "role": "user",
                "content": f"Returns: {returns_losses}\n\nAnalysis/Decision: {report}\n\nObjective Market Reports for Reference: {situation}",
            },
        ]

        try:
            result = self.ai_service.chat_completion(messages=messages)
            if isinstance(result, dict) and "choices" in result:
                return result["choices"][0]["message"]["content"]
            elif isinstance(result, str):
                return result
            else:
                logger.warning(f"⚠️ 反思结果格式异常: {type(result)}")
                return str(result)
        except Exception as e:
            logger.error(f"❌ 反思生成失败: {e}", exc_info=True)
            return f"反思生成失败: {str(e)}"

    def reflect_bull_researcher(self, current_state, returns_losses, bull_memory):
        """反思看涨研究员的分析并更新记忆"""
        if bull_memory is None:
            logger.warning("⚠️ Bull memory 未启用，跳过反思")
            return
            
        situation = self._extract_current_situation(current_state)
        debate_state = current_state.get("investment_debate_state", {})
        bull_debate_history = debate_state.get("bull_history", "")

        result = self._reflect_on_component(
            "BULL", bull_debate_history, situation, returns_losses
        )
        
        if hasattr(bull_memory, 'add_situations'):
            bull_memory.add_situations([(situation, result)])
        else:
            logger.warning("⚠️ Bull memory 不支持 add_situations 方法")

    def reflect_bear_researcher(self, current_state, returns_losses, bear_memory):
        """反思看跌研究员的分析并更新记忆"""
        if bear_memory is None:
            logger.warning("⚠️ Bear memory 未启用，跳过反思")
            return
            
        situation = self._extract_current_situation(current_state)
        debate_state = current_state.get("investment_debate_state", {})
        bear_debate_history = debate_state.get("bear_history", "")

        result = self._reflect_on_component(
            "BEAR", bear_debate_history, situation, returns_losses
        )
        
        if hasattr(bear_memory, 'add_situations'):
            bear_memory.add_situations([(situation, result)])
        else:
            logger.warning("⚠️ Bear memory 不支持 add_situations 方法")

    def reflect_trader(self, current_state, returns_losses, trader_memory):
        """反思交易员的决策并更新记忆"""
        if trader_memory is None:
            logger.warning("⚠️ Trader memory 未启用，跳过反思")
            return
            
        situation = self._extract_current_situation(current_state)
        trader_decision = current_state.get("trader_investment_plan", "")

        result = self._reflect_on_component(
            "TRADER", trader_decision, situation, returns_losses
        )
        
        if hasattr(trader_memory, 'add_situations'):
            trader_memory.add_situations([(situation, result)])
        else:
            logger.warning("⚠️ Trader memory 不支持 add_situations 方法")

    def reflect_invest_judge(self, current_state, returns_losses, invest_judge_memory):
        """反思投资判断的决策并更新记忆"""
        if invest_judge_memory is None:
            logger.warning("⚠️ Invest judge memory 未启用，跳过反思")
            return
            
        situation = self._extract_current_situation(current_state)
        debate_state = current_state.get("investment_debate_state", {})
        judge_decision = debate_state.get("judge_decision", "")

        result = self._reflect_on_component(
            "INVEST JUDGE", judge_decision, situation, returns_losses
        )
        
        if hasattr(invest_judge_memory, 'add_situations'):
            invest_judge_memory.add_situations([(situation, result)])
        else:
            logger.warning("⚠️ Invest judge memory 不支持 add_situations 方法")

    def reflect_risk_manager(self, current_state, returns_losses, risk_manager_memory):
        """反思风险管理员的决策并更新记忆"""
        if risk_manager_memory is None:
            logger.warning("⚠️ Risk manager memory 未启用，跳过反思")
            return
            
        situation = self._extract_current_situation(current_state)
        risk_state = current_state.get("risk_debate_state", {})
        judge_decision = risk_state.get("judge_decision", "")

        result = self._reflect_on_component(
            "RISK JUDGE", judge_decision, situation, returns_losses
        )
        
        if hasattr(risk_manager_memory, 'add_situations'):
            risk_manager_memory.add_situations([(situation, result)])
        else:
            logger.warning("⚠️ Risk manager memory 不支持 add_situations 方法")

