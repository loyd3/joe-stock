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
        
        logger.info(f"📰 [新闻分析师] 分析参数: ticker={ticker}, date={current_date}")
        logger.info(f"📰 [新闻分析师] 准备获取新闻数据...")
        
        # 准备工具 - 使用 Toolkit 的工具包装方法（国内新闻 + 百度新闻）
        tools = [toolkit.get_stock_news_unified_tool()]
        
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
                from joestock.aianalysis.utils.google_tool_handler import GoogleToolCallHandler
                
                tool_messages = []
                
                for tool_call in response.tool_calls:
                    # 验证和修复工具调用格式
                    if not isinstance(tool_call, dict):
                        # 尝试解析字符串格式的工具调用
                        fixed_tool_call = GoogleToolCallHandler._parse_dsml_tool_call(
                            str(tool_call), "新闻分析师"
                        )
                        if fixed_tool_call:
                            tool_call = fixed_tool_call
                        else:
                            logger.warning(f"⚠️ 无法解析工具调用格式: {type(tool_call)}")
                            continue
                    elif not GoogleToolCallHandler._validate_tool_call(tool_call, 0, "新闻分析师"):
                        # 尝试修复工具调用
                        fixed_tool_call = GoogleToolCallHandler._fix_tool_call(
                            tool_call, 0, "新闻分析师"
                        )
                        if fixed_tool_call:
                            tool_call = fixed_tool_call
                        else:
                            logger.warning(f"⚠️ 无法修复工具调用: {tool_call}")
                            continue
                    
                    tool_name = tool_call.get('name', '')
                    tool_args = tool_call.get('args', {})
                    
                    # 标准化工具名称（处理大小写和下划线）
                    if tool_name:
                        tool_name_lower = tool_name.lower()
                        # 处理 getstocknews_unified -> get_stock_news_unified
                        if 'stocknews' in tool_name_lower and 'unified' in tool_name_lower:
                            tool_name = 'get_stock_news_unified'
                        elif 'stock_news' in tool_name_lower and 'unified' in tool_name_lower:
                            tool_name = 'get_stock_news_unified'
                    
                    # 查找对应的工具
                    tool_func = None
                    for tool in tools:
                        tool_check_name = None
                        if hasattr(tool, 'name'):
                            tool_check_name = tool.name
                        elif hasattr(tool, '__name__'):
                            tool_check_name = tool.__name__
                        
                        if tool_check_name and tool_check_name.lower() == tool_name.lower():
                            tool_func = tool
                            break
                    
                    if tool_func:
                        try:
                            # 调用工具（添加必要参数）
                            if 'curr_date' not in tool_args:
                                tool_args['curr_date'] = current_date
                            if 'ticker' not in tool_args:
                                tool_args['ticker'] = ticker
                            
                            # 确保 days 参数是整数
                            if 'days' in tool_args:
                                try:
                                    tool_args['days'] = int(tool_args['days'])
                                except (ValueError, TypeError):
                                    tool_args['days'] = 30
                            
                            logger.info(f"📰 [新闻分析师] 调用工具: {tool_name}, 参数: {tool_args}")
                            
                            # 检查工具类型并正确调用
                            import inspect
                            if inspect.ismethod(tool_func):
                                # 实例方法，直接调用（self 已绑定）
                                logger.debug(f"📰 [新闻分析师] 调用实例方法: {tool_name}")
                                tool_result = tool_func(**tool_args)
                            elif hasattr(tool_func, 'invoke') and not inspect.ismethod(tool_func):
                                # LangChain 工具（不是实例方法），使用 invoke
                                logger.debug(f"📰 [新闻分析师] 调用 LangChain 工具: {tool_name}")
                                tool_result = tool_func.invoke(tool_args)
                            elif callable(tool_func):
                                # 普通函数
                                logger.debug(f"📰 [新闻分析师] 调用普通函数: {tool_name}")
                                tool_result = tool_func(**tool_args)
                            else:
                                raise ValueError(f"工具类型不支持: {type(tool_func)}")
                            
                            # 分析工具调用结果
                            if tool_result:
                                result_str = str(tool_result)
                                if "未找到" in result_str or "失败" in result_str or "无法获取" in result_str:
                                    logger.warning(f"⚠️ [新闻分析师] 工具返回警告信息: {tool_name}, 结果: {result_str[:200]}")
                                else:
                                    logger.info(f"✅ [新闻分析师] 工具调用成功: {tool_name}, 结果长度: {len(result_str)} 字符")
                            else:
                                logger.warning(f"⚠️ [新闻分析师] 工具返回空结果: {tool_name}")
                            
                            tool_messages.append(
                                ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                        except Exception as e:
                            error_type = type(e).__name__
                            error_msg = str(e)
                            logger.error(f"❌ [新闻分析师] 工具调用失败: {tool_name}, 错误类型: {error_type}, 错误信息: {error_msg}", exc_info=True)
                            logger.error(f"❌ [新闻分析师] 失败原因分析:")
                            logger.error(f"   1. 工具名称: {tool_name}")
                            logger.error(f"   2. 工具参数: {tool_args}")
                            logger.error(f"   3. 错误类型: {error_type}")
                            logger.error(f"   4. 错误信息: {error_msg}")
                            logger.error(f"   5. 可能原因:")
                            logger.error(f"      - 工具函数内部异常（DataService 错误、数据库错误、爬虫错误）")
                            logger.error(f"      - 参数类型或格式不正确")
                            logger.error(f"      - 网络连接问题")
                            logger.error(f"      - 数据源配置问题")
                            
                            tool_messages.append(
                                ToolMessage(
                                    content=f"工具调用失败: {error_msg}。详细错误信息请查看日志。",
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                    else:
                        logger.warning(f"⚠️ 未找到工具: {tool_name}, 可用工具: {[t.name if hasattr(t, 'name') else str(t) for t in tools]}")
                        tool_messages.append(
                            ToolMessage(
                                content=f"未找到工具: {tool_name}",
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
                # 没有工具调用时强制补救（与 joe-stock-prod tradingagents 一致）：先获取新闻再生成报告
                logger.warning(f"📰 [新闻分析师] ⚠️ LLM 未调用工具，启动强制补救：先获取新闻再生成报告")
                try:
                    forced_news = toolkit.get_stock_news_unified(
                        ticker=ticker,
                        curr_date=current_date,
                        days=30
                    )
                    if forced_news and len(forced_news.strip()) > 100 and not forced_news.startswith("❌"):
                        forced_prompt = f"""你是一位专业的新闻分析师。请基于以下已获取的最新新闻数据，对股票 {ticker} 进行详细的新闻分析。

=== 最新新闻数据 ===
{forced_news}

=== 分析要求 ===
1. 分析新闻对股票价格的影响
2. 识别重要新闻事件和趋势
3. 评估新闻的时效性和重要性
4. 提供具体的新闻摘要和影响分析
5. 给出基于新闻的投资建议

**输出格式：**
## 📰 新闻概览
## 📊 重要新闻分析
## 💡 新闻影响评估
## 💭 投资建议

请使用中文，基于上述真实新闻数据撰写详细分析报告。"""
                        final_response = llm.invoke([HumanMessage(content=forced_prompt)])
                        report = final_response.content if hasattr(final_response, 'content') else str(final_response)
                        logger.info(f"📰 [新闻分析师] ✅ 强制补救成功，报告长度: {len(report)} 字符")
                    else:
                        report = response.content if hasattr(response, 'content') else str(response)
                        logger.warning(f"📰 [新闻分析师] ⚠️ 强制获取新闻失败或为空，使用原始响应")
                except Exception as fallback_err:
                    logger.error(f"📰 [新闻分析师] ❌ 强制补救失败: {fallback_err}", exc_info=True)
                    report = response.content if hasattr(response, 'content') else str(response)
            
            # 分析报告质量
            if not report or len(report.strip()) < 50:
                logger.warning(f"⚠️ [新闻分析师] 生成的报告过短: ticker={ticker}, 长度={len(report)}")
                logger.warning(f"⚠️ [新闻分析师] 可能原因: 1) 未获取到新闻数据 2) LLM 生成失败 3) 工具调用返回空结果")
            elif "未找到" in report or "失败" in report or "无法获取" in report:
                logger.warning(f"⚠️ [新闻分析师] 报告包含错误信息: ticker={ticker}")
                logger.warning(f"⚠️ [新闻分析师] 报告内容: {report[:200]}...")
            else:
                logger.info(f"✅ [新闻分析师] 分析完成: ticker={ticker}, 报告长度: {len(report)} 字符")
            
            return {
                "messages": messages + [AIMessage(content=report)],
                "news_report": report,
            }
            
        except Exception as e:
            error_type = type(e).__name__
            error_msg = str(e)
            logger.error(f"❌ [新闻分析师] 分析失败: ticker={ticker}, 错误类型: {error_type}, 错误信息: {error_msg}", exc_info=True)
            logger.error(f"❌ [新闻分析师] 失败原因分析:")
            logger.error(f"   1. 错误类型: {error_type}")
            logger.error(f"   2. 错误信息: {error_msg}")
            logger.error(f"   3. 可能原因:")
            logger.error(f"      - LLM 调用失败（网络问题、API 限制、模型错误）")
            logger.error(f"      - 工具调用失败（新闻获取失败、数据服务错误）")
            logger.error(f"      - 提示词格式错误")
            logger.error(f"      - 状态数据格式错误")
            
            error_report = f"新闻分析失败: {error_msg}。详细错误信息请查看日志。可能原因：1) 新闻数据获取失败 2) LLM 调用失败 3) 数据源配置问题。"
            return {
                "messages": messages + [AIMessage(content=error_report)],
                "news_report": error_report,
            }
    
    return news_analyst_node

