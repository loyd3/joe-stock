#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
研究经理

使用 aianalysis 的服务层进行投资决策
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


def create_research_manager(llm, memory: Optional[Any] = None):
    """
    创建研究经理
    
    Args:
        llm: LangChain LLM 实例
        memory: 记忆系统（可选）
        
    Returns:
        研究经理节点函数
    """
    def research_manager_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        研究经理节点
        
        Args:
            state: 状态字典
            
        Returns:
            更新后的状态字典
        """
        logger.info("📋 [研究经理] 开始决策")
        
        investment_debate_state = state.get("investment_debate_state", {})
        history = investment_debate_state.get("history", "")
        
        market_research_report = state.get("market_report", "")
        sentiment_report = state.get("sentiment_report", "")
        news_report = state.get("news_report", "")
        
        curr_situation = f"{market_research_report}\n\n{sentiment_report}\n\n{news_report}"
        
        # 安全检查：确保memory不为None
        past_memory_str = ""
        if memory is not None:
            try:
                past_memories = memory.get_memories(curr_situation, n_matches=2)
                for i, rec in enumerate(past_memories, 1):
                    past_memory_str += rec.get("recommendation", "") + "\n\n"
            except Exception as e:
                logger.warning(f"⚠️ [研究经理] 记忆检索失败: {e}")
        else:
            logger.debug(f"⚠️ [研究经理] memory为None，跳过历史记忆检索")
        
        prompt = f"""作为投资组合经理和辩论主持人，您的职责是批判性地评估这轮辩论并做出明确决策：支持看跌分析师、看涨分析师，或者仅在基于所提出论点有强有力理由时选择持有。

请简洁地总结双方的关键观点（控制在250-300字以内），重点关注最有说服力的证据或推理。您的建议——买入、卖出或持有——必须明确且可操作。避免仅仅因为双方都有有效观点就默认选择持有；要基于辩论中最强有力的论点做出承诺。

此外，为交易员制定投资计划，包括：
- 您的建议：基于最有说服力论点的明确立场
- 理由：解释为什么这些论点导致您的结论
- 目标价格：提供具体价格目标（1个月、3个月、6个月）
- 关键风险点：1-2个主要风险因素

保持对话风格，但避免冗长论述。

以下是您对错误的过去反思：
"{past_memory_str}"

以下是综合分析报告：
市场研究：{market_research_report}

情绪分析：{sentiment_report}

新闻分析：{news_report}

以下是辩论：
辩论历史：
{history}

请用中文撰写所有分析内容和建议。"""
        
        try:
            response = llm.invoke(prompt)
            decision = response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            logger.error(f"❌ [研究经理] LLM调用失败: {e}", exc_info=True)
            decision = f"研究经理决策失败: {str(e)}"
        
        new_investment_debate_state = {
            "judge_decision": decision,
            "history": investment_debate_state.get("history", ""),
            "bear_history": investment_debate_state.get("bear_history", ""),
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": decision,
            "count": investment_debate_state.get("count", 0),
        }
        
        logger.info(f"✅ [研究经理] 决策完成，长度: {len(decision)}")
        
        # 构建研究团队辩论部分
        research_debate_section = f"""## 研究团队辩论

### 看涨观点
{investment_debate_state.get('bull_history', '暂无')}

### 看跌观点
{investment_debate_state.get('bear_history', '暂无')}

### 研究经理决策
{decision}
"""
        
        # 更新决策分析（如果已有内容则追加，否则创建）
        current_analysis = state.get("decision_analysis", "")
        if current_analysis:
            decision_analysis = f"{current_analysis}\n\n{research_debate_section}"
        else:
            decision_analysis = research_debate_section
        
        return {
            "investment_debate_state": new_investment_debate_state,
            "investment_plan": decision,
            "decision_analysis": decision_analysis,
        }
    
    return research_manager_node

