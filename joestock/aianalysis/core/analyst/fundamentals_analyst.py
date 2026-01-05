#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基本面分析师

使用 aianalysis 的服务层进行基本面分析
"""

import logging
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, ToolMessage, HumanMessage

from joestock.aianalysis.core.tools import Toolkit
from joestock.aianalysis.utils.stock_utils import StockUtils
from joestock.aianalysis.utils.google_tool_handler import GoogleToolCallHandler

logger = logging.getLogger(__name__)


def _get_company_name_for_fundamentals(ticker: str, market_info: dict) -> str:
    """
    为基本面分析师获取公司名称
    
    Args:
        ticker: 股票代码
        market_info: 市场信息字典
        
    Returns:
        str: 公司名称
    """
    try:
        if market_info['is_china']:
            # 中国A股：使用数据服务获取股票信息
            from joestock.aianalysis.services import DataService
            data_service = DataService()
            stock_info = data_service.get_china_stock_info(ticker)
            
            if stock_info and stock_info.get('name'):
                company_name = stock_info['name']
                logger.debug(f"📊 [基本面分析师] 从数据服务获取中国股票名称: {ticker} -> {company_name}")
                return company_name
            else:
                logger.warning(f"⚠️ [基本面分析师] 无法从数据服务获取股票名称: {ticker}")
                return f"股票代码{ticker}"

        elif market_info['is_hk']:
            # 港股：生成友好的默认名称
            clean_ticker = ticker.replace('.HK', '').replace('.hk', '')
            return f"港股{clean_ticker}"

        elif market_info['is_us']:
            # 美股：使用简单映射或返回代码
            us_stock_names = {
                'AAPL': '苹果公司',
                'TSLA': '特斯拉',
                'NVDA': '英伟达',
                'MSFT': '微软',
                'GOOGL': '谷歌',
                'AMZN': '亚马逊',
                'META': 'Meta',
                'NFLX': '奈飞'
            }
            
            company_name = us_stock_names.get(ticker.upper(), f"美股{ticker}")
            logger.debug(f"📊 [基本面分析师] 美股名称映射: {ticker} -> {company_name}")
            return company_name

        else:
            return f"股票{ticker}"

    except Exception as e:
        logger.error(f"❌ [基本面分析师] 获取公司名称失败: {e}")
        return f"股票{ticker}"


def create_fundamentals_analyst(llm, toolkit: Toolkit):
    """
    创建基本面分析师
    
    Args:
        llm: LangChain LLM 实例
        toolkit: Toolkit 实例
        
    Returns:
        基本面分析师节点函数
    """
    def fundamentals_analyst_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        基本面分析师节点
        
        Args:
            state: 状态字典
            
        Returns:
            更新后的状态字典
        """
        logger.info("📊 [基本面分析师] 开始分析")
        
        current_date = state.get("trade_date", "")
        ticker = state.get("company_of_interest", "")
        start_date = '2025-05-28'  # 默认开始日期
        
        logger.debug(f"📊 [基本面分析师] 参数: ticker={ticker}, date={current_date}")
        
        # 获取股票市场信息
        market_info = StockUtils.get_market_info(ticker)
        logger.info(f"📊 [基本面分析师] 正在分析股票: {ticker}, 类型: {market_info['market_name']}")
        
        # 获取公司名称
        company_name = _get_company_name_for_fundamentals(ticker, market_info)
        logger.debug(f"📊 [基本面分析师] 公司名称: {ticker} -> {company_name}")
        
        # 选择工具
        if toolkit.config.get("online_tools", True):
            # 使用统一的基本面分析工具
            logger.info(f"📊 [基本面分析师] 使用统一基本面分析工具")
            # 准备工具 - 使用 Toolkit 的工具包装方法
            tools = [toolkit.get_stock_fundamentals_unified_tool()]
        else:
            # 离线模式：使用市场数据工具
            # 准备工具 - 使用 Toolkit 的工具包装方法
            tools = [toolkit.get_stock_market_data_unified_tool()]
        
        # 构建系统提示词
        system_message = (
            f"你是一位专业的股票基本面分析师。"
            f"⚠️ 绝对强制要求：你必须调用工具获取真实数据！不允许任何假设或编造！"
            f"任务：分析{company_name}（股票代码：{ticker}，{market_info['market_name']}）"
            f"🔴 立即调用 get_stock_fundamentals_unified 工具"
            f"参数：ticker='{ticker}', start_date='{start_date}', end_date='{current_date}', curr_date='{current_date}'"
            "📊 分析要求："
            "- 基于真实数据进行深度基本面分析"
            f"- 计算并提供合理价位区间（使用{market_info['currency_name']}{market_info['currency_symbol']}）"
            "- 分析当前股价是否被低估或高估"
            "- 提供基于基本面的目标价位建议"
            "- 包含PE、PB、PEG等估值指标分析"
            "- 结合市场特点进行分析"
            "🌍 语言和货币要求："
            "- 所有分析内容必须使用中文"
            "- 投资建议必须使用中文：买入、持有、卖出"
            "- 绝对不允许使用英文：buy、hold、sell"
            f"- 货币单位使用：{market_info['currency_name']}（{market_info['currency_symbol']}）"
            "🚫 严格禁止："
            "- 不允许说'我将调用工具'"
            "- 不允许假设任何数据"
            "- 不允许编造公司信息"
            "- 不允许直接回答而不调用工具"
            "- 不允许回复'无法确定价位'或'需要更多信息'"
            "- 不允许使用英文投资建议（buy/hold/sell）"
            "✅ 你必须："
            "- 立即调用统一基本面分析工具"
            "- 等待工具返回真实数据"
            "- 基于真实数据进行分析"
            "- 提供具体的价位区间和目标价"
            "- 使用中文投资建议（买入/持有/卖出）"
            "现在立即开始调用工具！不要说任何其他话！"
        )
        
        # 系统提示模板
        tool_names = ", ".join([tool.name if hasattr(tool, 'name') else str(tool) for tool in tools])
        
        system_prompt = (
            "🔴 强制要求：你必须调用工具获取真实数据！"
            "🚫 绝对禁止：不允许假设、编造或直接回答任何问题！"
            "✅ 你必须：立即调用提供的工具获取真实数据，然后基于真实数据进行分析。"
            f"可用工具：{tool_names}。\n{system_message}"
            f"当前日期：{current_date}。"
            f"分析目标：{company_name}（股票代码：{ticker}）。"
            "请确保在分析中正确区分公司名称和股票代码。"
        )
        
        # 创建提示模板
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="messages"),
        ])
        
        prompt = prompt.partial(
            system_message=system_message,
            tool_names=tool_names,
            current_date=current_date,
            ticker=ticker,
            company_name=company_name
        )
        
        # 绑定工具
        chain = prompt | llm.bind_tools(tools)
        
        # 获取消息
        messages = state.get("messages", [])
        if not messages:
            messages = [HumanMessage(content=f"分析 {ticker} 的基本面")]
        
        try:
            # 调用 LLM
            result = chain.invoke({"messages": messages})
            
            # 使用统一的Google工具调用处理器
            if GoogleToolCallHandler.is_google_model(llm):
                logger.info(f"📊 [基本面分析师] 检测到Google模型，使用统一工具调用处理器")
                
                # 创建分析提示词
                analysis_prompt_template = GoogleToolCallHandler.create_analysis_prompt(
                    ticker=ticker,
                    company_name=company_name,
                    analyst_type="基本面分析",
                    specific_requirements="重点关注财务数据、盈利能力、估值指标、行业地位等基本面因素。"
                )
                
                # 处理Google模型工具调用
                report, tool_messages = GoogleToolCallHandler.handle_google_tool_calls(
                    result=result,
                    llm=llm,
                    tools=tools,
                    state=state,
                    analysis_prompt_template=analysis_prompt_template,
                    analyst_name="基本面分析师"
                )
                
                return {
                    "messages": [result] + tool_messages,
                    "fundamentals_report": report,
                }
            
            # 非Google模型的处理逻辑
            # 检查工具调用情况
            tool_call_count = len(result.tool_calls) if hasattr(result, 'tool_calls') and result.tool_calls else 0
            logger.debug(f"📊 [基本面分析师] 工具调用数量: {tool_call_count}")
            
            if tool_call_count > 0:
                # 有工具调用，执行工具并生成完整分析报告
                logger.info(f"📊 [基本面分析师] 工具调用: {[call.get('name', 'unknown') for call in result.tool_calls]}")
                
                try:
                    # 执行工具调用
                    tool_messages = []
                    for tool_call in result.tool_calls:
                        tool_name = tool_call.get('name')
                        tool_args = tool_call.get('args', {})
                        tool_id = tool_call.get('id')
                        
                        logger.debug(f"📊 [基本面分析师] 执行工具: {tool_name}, 参数: {tool_args}")
                        
                        # 找到对应的工具并执行
                        tool_result = None
                        for tool in tools:
                            current_tool_name = None
                            if hasattr(tool, 'name'):
                                current_tool_name = tool.name
                            elif hasattr(tool, '__name__'):
                                current_tool_name = tool.__name__
                            
                            if current_tool_name == tool_name:
                                try:
                                    # 执行工具
                                    tool_result = tool.invoke(tool_args)
                                    logger.debug(f"📊 [基本面分析师] 工具执行成功，结果长度: {len(str(tool_result))}")
                                    break
                                except Exception as tool_error:
                                    logger.error(f"❌ [基本面分析师] 工具执行失败: {tool_error}")
                                    tool_result = f"工具执行失败: {str(tool_error)}"
                        
                        if tool_result is None:
                            tool_result = f"未找到工具: {tool_name}"
                        
                        # 创建工具消息
                        tool_message = ToolMessage(
                            content=str(tool_result),
                            tool_call_id=tool_id
                        )
                        tool_messages.append(tool_message)
                    
                    # 基于工具结果生成完整分析报告
                    analysis_prompt = f"""现在请基于上述工具获取的数据，生成详细的基本面分析报告。

要求：
1. 报告必须基于工具返回的真实数据进行分析
2. 包含具体的财务指标数值和专业分析
3. 提供明确的估值分析和目标价位
4. 报告长度不少于800字
5. 使用中文撰写

请分析股票{ticker}的基本面情况，包括：
- 财务状况评估
- 盈利能力分析
- 估值分析（PE/PB/PEG等）
- 投资建议（买入/持有/卖出）"""

                    # 构建完整的消息序列
                    final_messages = messages + [result] + tool_messages + [HumanMessage(content=analysis_prompt)]
                    
                    # 生成最终分析报告
                    final_result = llm.invoke(final_messages)
                    report = final_result.content if hasattr(final_result, 'content') else str(final_result)
                    
                    logger.info(f"📊 [基本面分析师] 生成完整分析报告，长度: {len(report)}")
                    
                    return {
                        "messages": [result] + tool_messages + [final_result],
                        "fundamentals_report": report,
                    }
                    
                except Exception as e:
                    logger.error(f"❌ [基本面分析师] 工具执行或分析生成失败: {e}", exc_info=True)
                    report = f"基本面分析师调用了工具但分析生成失败: {[call.get('name', 'unknown') for call in result.tool_calls]}"
                    return {
                        "messages": [result],
                        "fundamentals_report": report,
                    }
            else:
                # 没有工具调用，强制调用工具
                logger.debug(f"📊 [基本面分析师] 检测到模型未调用工具，启用强制工具调用模式")
                
                try:
                    # 强制调用统一基本面分析工具
                    unified_tool = None
                    for tool in tools:
                        tool_name = None
                        if hasattr(tool, 'name'):
                            tool_name = tool.name
                        elif hasattr(tool, '__name__'):
                            tool_name = tool.__name__
                        
                        if tool_name == 'get_stock_fundamentals_unified':
                            unified_tool = tool
                            break
                    
                    if unified_tool:
                        combined_data = unified_tool.invoke({
                            'ticker': ticker,
                            'start_date': start_date,
                            'end_date': current_date,
                            'curr_date': current_date
                        })
                    else:
                        combined_data = "统一基本面分析工具不可用"
                except Exception as e:
                    combined_data = f"统一基本面分析工具调用失败: {e}"
                    logger.error(f"❌ [基本面分析师] 强制工具调用失败: {e}")
                
                currency_info = f"{market_info['currency_name']}（{market_info['currency_symbol']}）"
                
                # 生成基于真实数据的分析报告
                analysis_prompt = f"""基于以下真实数据，对{company_name}（股票代码：{ticker}）进行详细的基本面分析：

{combined_data}

请提供：
1. 公司基本信息分析（{company_name}，股票代码：{ticker}）
2. 财务状况评估
3. 盈利能力分析
4. 估值分析（使用{currency_info}）
5. 投资建议（买入/持有/卖出）

要求：
- 基于提供的真实数据进行分析
- 正确使用公司名称"{company_name}"和股票代码"{ticker}"
- 价格使用{currency_info}
- 投资建议使用中文
- 分析要详细且专业"""

                try:
                    # 创建简单的分析链
                    analysis_prompt_template = ChatPromptTemplate.from_messages([
                        ("system", "你是专业的股票基本面分析师，基于提供的真实数据进行分析。"),
                        ("human", "{analysis_request}")
                    ])
                    
                    analysis_chain = analysis_prompt_template | llm
                    analysis_result = analysis_chain.invoke({"analysis_request": analysis_prompt})
                    
                    report = analysis_result.content if hasattr(analysis_result, 'content') else str(analysis_result)
                    
                    logger.info(f"📊 [基本面分析师] 强制工具调用完成，报告长度: {len(report)}")
                    
                except Exception as e:
                    logger.error(f"❌ [基本面分析师] 强制工具调用分析失败: {e}")
                    report = f"基本面分析失败：{str(e)}"
                
                return {"fundamentals_report": report}
        
        except Exception as e:
            logger.error(f"❌ [基本面分析师] 分析失败: {e}", exc_info=True)
            error_report = f"基本面分析失败: {str(e)}。请检查数据源配置。"
            return {
                "messages": messages + [AIMessage(content=error_report)],
                "fundamentals_report": error_report,
            }
    
    return fundamentals_analyst_node

