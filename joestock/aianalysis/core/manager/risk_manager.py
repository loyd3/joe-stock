#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
风险管理经理

使用 aianalysis 的服务层进行风险管理决策
"""

import logging
import time
from typing import Dict, Any, Optional

from joestock.aianalysis.utils.stock_utils import StockUtils

logger = logging.getLogger(__name__)


def create_risk_manager(llm, memory: Optional[Any] = None):
    """
    创建风险管理经理
    
    Args:
        llm: LangChain LLM 实例
        memory: 记忆系统（可选）
        
    Returns:
        风险管理经理节点函数
    """
    def risk_manager_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        风险管理经理节点
        
        Args:
            state: 状态字典
            
        Returns:
            更新后的状态字典
        """
        logger.info("🛡️ [风险管理经理] 开始决策")
        
        company_name = state.get("company_of_interest", "")
        risk_debate_state = state.get("risk_debate_state", {})
        history = risk_debate_state.get("history", "")
        
        market_research_report = state.get("market_report", "")
        news_report = state.get("news_report", "")
        sentiment_report = state.get("sentiment_report", "")
        trader_plan = state.get("investment_plan", "")
        
        # 获取市场信息
        market_info = StockUtils.get_market_info(company_name)
        currency = market_info['currency_name']
        currency_symbol = market_info['currency_symbol']
        
        curr_situation = f"{market_research_report}\n\n{sentiment_report}\n\n{news_report}"
        
        # 安全检查：确保memory不为None
        past_memory_str = ""
        if memory is not None:
            try:
                past_memories = memory.get_memories(curr_situation, n_matches=2)
                for i, rec in enumerate(past_memories, 1):
                    past_memory_str += rec.get("recommendation", "") + "\n\n"
            except Exception as e:
                logger.warning(f"⚠️ [风险管理经理] 记忆检索失败: {e}")
        else:
            logger.debug(f"⚠️ [风险管理经理] memory为None，跳过历史记忆检索")
        
        prompt = f"""作为风险管理委员会主席和辩论主持人，您的目标是评估三位风险分析师——激进、中性和安全/保守——之间的辩论，并确定交易员的最佳行动方案。您的决策必须产生明确的建议：买入、卖出或持有。只有在有具体论据强烈支持时才选择持有，而不是在所有方面都似乎有效时作为后备选择。力求清晰和果断。

⚠️ 重要提醒：当前分析的股票代码是 {company_name}，请使用正确的货币单位：{currency}（{currency_symbol}）

请保持辩论的角度和方向，控制字数在250-300字以内。您的决策必须产生明确的建议：买入、卖出或持有。只有在有具体论据强烈支持时才选择持有。

决策指导原则：
1. **总结关键论点**：简要提取每位分析师的最强观点
2. **提供理由**：用辩论中的关键引用支持您的建议
3. **完善交易员计划**：从交易员的原始计划**{trader_plan}**开始，根据分析师的见解进行简要调整
4. **从过去的错误中学习**：使用**{past_memory_str}**中的经验教训来改进决策

保持对话风格，但避免冗长论述。

---

**分析师辩论历史：**
{history}

---

专注于可操作的见解和持续改进。建立在过去经验教训的基础上，批判性地评估所有观点，确保每个决策都能带来更好的结果。请用中文撰写所有分析内容和建议。"""
        
        # 增强的LLM调用，包含错误处理和重试机制
        max_retries = 3
        retry_count = 0
        response_content = ""
        
        while retry_count < max_retries:
            try:
                logger.info(f"🔄 [风险管理经理] 调用LLM生成交易决策 (尝试 {retry_count + 1}/{max_retries})")
                response = llm.invoke(prompt)
                
                if response and hasattr(response, 'content') and response.content:
                    response_content = response.content.strip()
                    if len(response_content) > 10:  # 确保响应有实质内容
                        logger.info(f"✅ [风险管理经理] LLM调用成功，生成决策长度: {len(response_content)} 字符")
                        break
                    else:
                        logger.warning(f"⚠️ [风险管理经理] LLM响应内容过短: {len(response_content)} 字符")
                        response_content = ""
                else:
                    logger.warning(f"⚠️ [风险管理经理] LLM响应为空或无效")
                    response_content = ""
                    
            except Exception as e:
                logger.error(f"❌ [风险管理经理] LLM调用失败 (尝试 {retry_count + 1}): {str(e)}")
                response_content = ""
            
            retry_count += 1
            if retry_count < max_retries and not response_content:
                logger.info(f"🔄 [风险管理经理] 等待2秒后重试...")
                time.sleep(2)
        
        # 如果所有重试都失败，生成默认决策
        if not response_content:
            logger.error(f"❌ [风险管理经理] 所有LLM调用尝试失败，使用默认决策")
            response_content = f"""**默认建议：持有**

由于技术原因无法生成详细分析，基于当前市场状况和风险控制原则，建议对{company_name}采取持有策略。

**理由：**
1. 市场信息不足，避免盲目操作
2. 保持现有仓位，等待更明确的市场信号
3. 控制风险，避免在不确定性高的情况下做出激进决策

**建议：**
- 密切关注市场动态和公司基本面变化
- 设置合理的止损和止盈位
- 等待更好的入场或出场时机

注意：此为系统默认建议，建议结合人工分析做出最终决策。"""

        new_risk_debate_state = {
            "judge_decision": response_content,
            "history": risk_debate_state.get("history", ""),
            "risky_history": risk_debate_state.get("risky_history", ""),
            "safe_history": risk_debate_state.get("safe_history", ""),
            "neutral_history": risk_debate_state.get("neutral_history", ""),
            "latest_speaker": "Judge",
            "current_risky_response": risk_debate_state.get("current_risky_response", ""),
            "current_safe_response": risk_debate_state.get("current_safe_response", ""),
            "current_neutral_response": risk_debate_state.get("current_neutral_response", ""),
            "count": risk_debate_state.get("count", 0),
        }
        
        logger.info(f"📋 [风险管理经理] 最终决策生成完成，内容长度: {len(response_content)} 字符")
        
        # 构建风险管理团队辩论和最终决策部分
        risk_debate_section = f"""
## 风险管理团队辩论

### 激进观点
{risk_debate_state.get('risky_history', '暂无')}

### 保守观点
{risk_debate_state.get('safe_history', '暂无')}

### 中性观点
{risk_debate_state.get('neutral_history', '暂无')}

## 最终投资决策

{response_content}
"""
        
        # 更新决策分析（追加到现有内容）
        current_analysis = state.get("decision_analysis", "")
        if current_analysis:
            decision_analysis = f"{current_analysis}\n\n{risk_debate_section}"
        else:
            decision_analysis = risk_debate_section
        
        return {
            "risk_debate_state": new_risk_debate_state,
            "decision_analysis": decision_analysis,
        }
    
    return risk_manager_node

