#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新闻分析师

使用 aianalysis 的服务层进行新闻分析
"""

import logging
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from joestock.aianalysis.core.tools import Toolkit

logger = logging.getLogger(__name__)


def create_news_analyst(llm, toolkit: Toolkit):
    """
    创建新闻分析师
    
    Args:
        llm: LangChain LLM 实例
        toolkit: Toolkit 实例
        
    Returns:
        新闻分析师节点函数
    """
    def news_analyst_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        新闻分析师节点
        
        Args:
            state: 状态字典
            
        Returns:
            更新后的状态字典
        """
        logger.info("📰 [新闻分析师] 开始分析")
        
        current_date = state.get("trade_date", "")
        ticker = state.get("company_of_interest", "")
        
        logger.debug(f"📰 [新闻分析师] 参数: ticker={ticker}, date={current_date}")
        
        # 准备工具
        tools = [toolkit.get_stock_news_unified]
        
        # 构建系统提示词
        system_message = f"""你是一位专业的新闻分析师。你必须对股票代码 {ticker} 进行详细的新闻分析。

**工具调用指令：**
你有一个工具叫做get_stock_news_unified，你必须立即调用这个工具来获取股票 {ticker} 的最新新闻。
不要说你将要调用工具，直接调用工具。

**分析要求：**
1. 调用工具后，基于获取的真实新闻数据进行深入分析
2. 分析新闻对股票价格的影响
3. 识别重要新闻事件和趋势
4. 评估新闻的时效性和重要性
5. 提供具体的新闻摘要和影响分析
6. 给出基于新闻的投资建议

**输出格式：**
## 📰 新闻概览
## 📊 重要新闻分析
## 💡 新闻影响评估
## 💭 投资建议

请使用中文，基于真实新闻数据进行分析。"""
        
        # 构建提示词模板
        tool_names = ", ".join([tool.name if hasattr(tool, 'name') else str(tool) for tool in tools])
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "你是一位专业的新闻分析师，与其他分析师协作。"
                "使用提供的工具来获取和分析新闻数据。"
                f"你可以使用以下工具：{tool_names}。\n{system_message}"
                f"供你参考，当前日期是{current_date}。"
            ),
            MessagesPlaceholder(variable_name="messages"),
        ])
        
        # 绑定工具
        llm_with_tools = llm.bind_tools(tools)
        
        # 获取消息
        messages = state.get("messages", [])
        if not messages:
            messages = [HumanMessage(content=f"分析 {ticker} 的新闻")]
        
        try:
            # 调用 LLM
            response = llm_with_tools.invoke(prompt.format_messages(messages=messages))
            
            # 处理工具调用
            if hasattr(response, 'tool_calls') and response.tool_calls:
                # 执行工具调用
                from langchain_core.messages import ToolMessage
                tool_messages = []
                
                for tool_call in response.tool_calls:
                    tool_name = tool_call.get('name', '')
                    tool_args = tool_call.get('args', {})
                    
                    # 查找对应的工具
                    tool_func = None
                    for tool in tools:
                        if hasattr(tool, 'name') and tool.name == tool_name:
                            tool_func = tool
                            break
                    
                    if tool_func:
                        try:
                            # 调用工具（添加必要参数）
                            if 'curr_date' not in tool_args:
                                tool_args['curr_date'] = current_date
                            if 'ticker' not in tool_args:
                                tool_args['ticker'] = ticker
                            
                            tool_result = tool_func.invoke(tool_args)
                            tool_messages.append(
                                ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                        except Exception as e:
                            logger.error(f"❌ 工具调用失败: {e}", exc_info=True)
                            tool_messages.append(
                                ToolMessage(
                                    content=f"工具调用失败: {str(e)}",
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                
                # 添加工具消息和响应
                messages.append(response)
                messages.extend(tool_messages)
                
                # 再次调用 LLM 生成最终报告
                final_response = llm.invoke(prompt.format_messages(messages=messages))
                report = final_response.content if hasattr(final_response, 'content') else str(final_response)
            else:
                # 没有工具调用，直接使用响应
                report = response.content if hasattr(response, 'content') else str(response)
            
            logger.info(f"✅ [新闻分析师] 分析完成，报告长度: {len(report)}")
            
            return {
                "messages": messages + [AIMessage(content=report)],
                "news_report": report,
            }
            
        except Exception as e:
            logger.error(f"❌ [新闻分析师] 分析失败: {e}", exc_info=True)
            error_report = f"新闻分析失败: {str(e)}。请检查数据源配置。"
            return {
                "messages": messages + [AIMessage(content=error_report)],
                "news_report": error_report,
            }
    
    return news_analyst_node

