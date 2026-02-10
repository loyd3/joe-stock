import time
import json

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import get_logger
logger = get_logger("default")


def create_research_manager(llm, memory):
    def research_manager_node(state) -> dict:
        history = state["investment_debate_state"].get("history", "")
        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        investment_debate_state = state["investment_debate_state"]

        curr_situation = f"{market_research_report}\n\n{sentiment_report}\n\n{news_report}"

        # 安全检查：确保memory不为None
        if memory is not None:
            past_memories = memory.get_memories(curr_situation, n_matches=2)
        else:
            logger.warning(f"⚠️ [DEBUG] memory为None，跳过历史记忆检索")
            past_memories = []

        past_memory_str = ""
        for i, rec in enumerate(past_memories, 1):
            past_memory_str += rec["recommendation"] + "\n\n"

        prompt = f"""作为投资组合经理和辩论主持人，您的职责是批判性地评估这轮辩论并做出明确决策：支持看跌分析师、看涨分析师，或者仅在基于所提出论点有强有力理由时选择持有。

请简洁地总结双方的关键观点（控制在250-300字以内），重点关注最有说服力的证据或推理。您的建议——买入、卖出或持有——必须明确且可操作。避免仅仅因为双方都有有效观点就默认选择持有；要基于辩论中最强有力的论点做出承诺。

此外，为交易员制定投资计划，包括：
- 您的建议：基于最有说服力论点的明确立场
- 理由：解释为什么这些论点导致您的结论
- 目标价格：提供具体价格目标（1个月、3个月、6个月）
- 关键风险点：1-2个主要风险因素

保持对话风格，但避免冗长论述。

以下是您对错误的过去反思：
\"{past_memory_str}\"

以下是综合分析报告（决策时以市场与基本面为主，社媒与新闻仅作次要参考；社媒整体悲观时可考虑逆向思维——可能是建仓机会，社媒过热时需警惕追高）：
市场研究：{market_research_report}

情绪分析（参考权重较低）：{sentiment_report}

新闻分析（参考权重较低）：{news_report}

以下是辩论：
辩论历史：
{history}

请用中文撰写所有分析内容和建议。"""
        response = llm.invoke(prompt)

        new_investment_debate_state = {
            "judge_decision": response.content,
            "history": investment_debate_state.get("history", ""),
            "bear_history": investment_debate_state.get("bear_history", ""),
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": response.content,
            "count": investment_debate_state["count"],
        }

        return {
            "investment_debate_state": new_investment_debate_state,
            "investment_plan": response.content,
        }

    return research_manager_node
