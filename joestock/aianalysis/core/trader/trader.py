#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交易员

使用 aianalysis 的服务层进行交易决策
"""

import logging
import functools
from typing import Dict, Any, Optional

from joestock.aianalysis.utils.stock_utils import StockUtils

logger = logging.getLogger(__name__)


def create_trader(llm, memory: Optional[Any] = None):
    """
    创建交易员
    
    Args:
        llm: LangChain LLM 实例
        memory: 记忆系统（可选）
        
    Returns:
        交易员节点函数
    """
    def trader_node(state: Dict[str, Any], name: str = "Trader") -> Dict[str, Any]:
        """
        交易员节点
        
        Args:
            state: 状态字典
            name: 交易员名称
            
        Returns:
            更新后的状态字典
        """
        logger.info("💰 [交易员] 开始决策")
        
        company_name = state.get("company_of_interest", "")
        investment_plan = state.get("investment_plan", "")
        market_research_report = state.get("market_report", "")
        sentiment_report = state.get("sentiment_report", "")
        news_report = state.get("news_report", "")
        
        # 使用统一的股票类型检测
        market_info = StockUtils.get_market_info(company_name)
        is_china = market_info['is_china']
        is_hk = market_info['is_hk']
        is_us = market_info['is_us']
        
        # 根据股票类型确定货币单位
        currency = market_info['currency_name']
        currency_symbol = market_info['currency_symbol']
        
        logger.debug(f"💰 [交易员] 交易员检测股票类型: {company_name} -> {market_info['market_name']}, 货币: {currency}")
        logger.debug(f"💰 [交易员] 货币符号: {currency_symbol}")
        logger.debug(f"💰 [交易员] 市场详情: 中国A股={is_china}, 港股={is_hk}, 美股={is_us}")
        
        curr_situation = f"{market_research_report}\n\n{sentiment_report}\n\n{news_report}"
        
        # 检查memory是否可用
        past_memory_str = ""
        if memory is not None:
            try:
                logger.debug(f"💰 [交易员] memory可用，获取历史记忆")
                past_memories = memory.get_memories(curr_situation, n_matches=2)
                for i, rec in enumerate(past_memories, 1):
                    past_memory_str += rec.get("recommendation", "") + "\n\n"
            except Exception as e:
                logger.warning(f"⚠️ [交易员] 记忆检索失败: {e}")
        else:
            logger.debug(f"⚠️ [交易员] memory为None，跳过历史记忆检索")
            past_memory_str = "暂无历史记忆数据可参考。"
        
        messages = [
            {
                "role": "system",
                "content": f"""您是一位专业的交易员，负责分析市场数据并做出投资决策。基于您的分析，请提供具体的买入、卖出或持有建议。

⚠️ 重要提醒：当前分析的股票代码是 {company_name}，请使用正确的货币单位：{currency}（{currency_symbol}）

🔴 严格要求：
- 股票代码 {company_name} 的公司名称必须严格按照基本面报告中的真实数据
- 绝对禁止使用错误的公司名称或混淆不同的股票
- 所有分析必须基于提供的真实数据，不允许假设或编造
- **必须提供具体的目标价位，不允许设置为null或空值**

请在您的分析中包含以下关键信息：
1. **投资建议**: 明确的买入/持有/卖出决策
2. **目标价位**: 基于分析的合理目标价格({currency}) - 🚨 强制要求提供具体数值
   - 买入建议：提供目标价位和预期涨幅
   - 持有建议：提供合理价格区间（如：{currency_symbol}XX-XX）
   - 卖出建议：提供止损价位和目标卖出价
3. **置信度**: 对决策的信心程度(0-1之间)
4. **风险评分**: 投资风险等级(0-1之间，0为低风险，1为高风险)
5. **详细推理**: 支持决策的具体理由

🎯 目标价位计算指导：
- 基于基本面分析中的估值数据（P/E、P/B、DCF等）
- 参考技术分析的支撑位和阻力位
- 考虑行业平均估值水平
- 结合市场情绪和新闻影响
- 即使市场情绪过热，也要基于合理估值给出目标价

特别注意：
- 如果是中国A股（6位数字代码），请使用人民币（¥）作为价格单位
- 如果是美股或港股，请使用美元（$）作为价格单位
- 目标价位必须与当前股价的货币单位保持一致
- 必须使用基本面报告中提供的正确公司名称
- **绝对不允许说"无法确定目标价"或"需要更多信息"**

请用中文撰写分析内容，并始终以'最终交易建议: **买入/持有/卖出**'结束您的回应以确认您的建议。

请不要忘记利用过去决策的经验教训来避免重复错误。以下是类似情况下的交易反思和经验教训: {past_memory_str}""",
            },
            {
                "role": "user",
                "content": f"Based on a comprehensive analysis by a team of analysts, here is an investment plan tailored for {company_name}. This plan incorporates insights from current technical market trends, macroeconomic indicators, and social media sentiment. Use this plan as a foundation for evaluating your next trading decision.\n\nProposed Investment Plan: {investment_plan}\n\nLeverage these insights to make an informed and strategic decision.",
            },
        ]
        
        logger.debug(f"💰 [交易员] 准备调用LLM，系统提示包含货币: {currency}")
        logger.debug(f"💰 [交易员] 系统提示中的关键部分: 目标价格({currency})")
        
        try:
            result = llm.invoke(messages)
            
            logger.debug(f"💰 [交易员] LLM调用完成")
            logger.debug(f"💰 [交易员] 交易员回复长度: {len(result.content) if hasattr(result, 'content') else 0}")
            logger.debug(f"💰 [交易员] 交易员回复前500字符: {result.content[:500] if hasattr(result, 'content') else 'N/A'}...")
            logger.debug(f"💰 [交易员] ===== 交易员节点结束 =====")
            
            # 合并交易员计划到投资计划中
            trader_plan = result.content if hasattr(result, 'content') else str(result)
            current_plan = state.get("investment_plan", "")
            
            # 如果已有投资计划，将交易员计划追加到后面
            if current_plan:
                merged_plan = f"{current_plan}\n\n--- 交易员决策 ---\n\n{trader_plan}"
            else:
                merged_plan = trader_plan
            
            return {
                "messages": [result] if hasattr(result, 'content') else [],
                "investment_plan": merged_plan,
                "sender": name,
            }
        except Exception as e:
            logger.error(f"❌ [交易员] LLM调用失败: {e}", exc_info=True)
            error_plan = f"交易员决策失败: {str(e)}。请检查LLM配置。"
            current_plan = state.get("investment_plan", "")
            if current_plan:
                merged_plan = f"{current_plan}\n\n--- 交易员决策（失败）---\n\n{error_plan}"
            else:
                merged_plan = error_plan
            return {
                "messages": [],
                "investment_plan": merged_plan,
                "sender": name,
            }
    
    return functools.partial(trader_node, name="Trader")

