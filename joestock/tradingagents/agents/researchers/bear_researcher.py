from langchain_core.messages import AIMessage
import time
import json

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import get_logger
logger = get_logger("default")


def create_bear_researcher(llm, memory):
    def bear_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bear_history = investment_debate_state.get("bear_history", "")

        current_response = investment_debate_state.get("current_response", "")
        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        # 使用统一的股票类型检测
        company_name = state.get('company_of_interest', 'Unknown')
        from joestock.tradingagents.utils.stock_utils import StockUtils
        market_info = StockUtils.get_market_info(company_name)
        is_china = market_info['is_china']
        is_hk = market_info['is_hk']
        is_us = market_info['is_us']

        currency = market_info['currency_name']
        currency_symbol = market_info['currency_symbol']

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

        prompt = f"""你是一位看跌分析师，负责论证不投资股票 {company_name} 的理由。

⚠️ 重要提醒：当前分析的是 {market_info['market_name']}，所有价格和估值请使用 {currency}（{currency_symbol}）作为单位。

你的目标是提出合理的论证，强调风险、挑战和负面指标。利用提供的研究和数据来突出潜在的不利因素并有效反驳看涨论点。

请用中文回答，保持辩论的角度和方向，但控制字数在150-200字以内。重点关注：

- 风险和挑战：简要突出可能阻碍股票表现的关键风险因素
- 竞争劣势：简要强调市场地位或创新方面的脆弱性
- 负面指标：使用关键财务数据或不利消息作为证据
- 反驳看涨观点：简要分析看涨论点的弱点或过度乐观的假设

请保持对话风格和辩论逻辑，但避免冗长论述。

可用资源（决策以市场与基本面为主；社媒与新闻仅作次要参考；社媒整体悲观时可考虑逆向思维——可能是建仓机会）：

市场研究报告：{market_research_report}
社交媒体情绪报告（参考权重较低）：{sentiment_report}
最新世界事务新闻（参考权重较低）：{news_report}
辩论对话历史：{history}
最后的看涨论点：{current_response}
类似情况的反思和经验教训：{past_memory_str}

请使用这些信息提供看跌论点，保持辩论的角度和方向，反驳看涨声明，展示投资该股票的风险和弱点。保持对话风格，但控制字数在150-200字以内。

请确保所有回答都使用中文。
"""

        response = llm.invoke(prompt)

        argument = f"Bear Analyst: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bear_history": bear_history + "\n" + argument,
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bear_node
