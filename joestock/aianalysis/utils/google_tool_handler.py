#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Google模型工具调用统一处理器

解决Google模型在工具调用时result.content为空的问题，
提供统一的工具调用处理逻辑供所有分析师使用。
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from langchain_core.messages import HumanMessage, ToolMessage, AIMessage

logger = logging.getLogger(__name__)

class GoogleToolCallHandler:
    """Google模型工具调用统一处理器"""
    
    @staticmethod
    def is_google_model(llm) -> bool:
        """检查是否为Google模型"""
        return 'Google' in llm.__class__.__name__ or 'ChatGoogleOpenAI' in llm.__class__.__name__
    
    @staticmethod
    def handle_google_tool_calls(
        result: AIMessage,
        llm: Any,
        tools: List[Any],
        state: Dict[str, Any],
        analysis_prompt_template: str,
        analyst_name: str = "分析师"
    ) -> Tuple[str, List[Any]]:
        """
        统一处理Google模型的工具调用
        
        Args:
            result: LLM的第一次调用结果
            llm: 语言模型实例
            tools: 可用工具列表
            state: 当前状态
            analysis_prompt_template: 分析提示词模板
            analyst_name: 分析师名称
            
        Returns:
            Tuple[str, List[Any]]: (分析报告, 消息列表)
        """
        
        # 验证输入参数
        logger.info(f"[{analyst_name}] 🔍 开始Google工具调用处理...")
        logger.debug(f"[{analyst_name}] 🔍 LLM类型: {llm.__class__.__name__}")
        logger.debug(f"[{analyst_name}] 🔍 工具数量: {len(tools) if tools else 0}")
        logger.debug(f"[{analyst_name}] 🔍 状态类型: {type(state).__name__ if state else None}")
        
        if not GoogleToolCallHandler.is_google_model(llm):
            logger.warning(f"[{analyst_name}] ⚠️ 非Google模型，跳过特殊处理")
            logger.debug(f"[{analyst_name}] 🔍 模型检查失败: {llm.__class__.__name__}")
            # 非Google模型，返回原始内容
            return result.content, [result]
        
        logger.info(f"[{analyst_name}] ✅ 确认为Google模型")
        logger.debug(f"[{analyst_name}] 🔍 结果类型: {type(result).__name__}")
        logger.debug(f"[{analyst_name}] 🔍 结果属性: {[attr for attr in dir(result) if not attr.startswith('_')]}")
        
        # 检查API调用是否成功
        if not hasattr(result, 'content'):
            logger.error(f"[{analyst_name}] ❌ Google模型API调用失败，无返回内容")
            logger.debug(f"[{analyst_name}] 🔍 结果对象缺少content属性")
            return "Google模型API调用失败", []
        
        # 检查是否有工具调用
        if not hasattr(result, 'tool_calls'):
            logger.warning(f"[{analyst_name}] ⚠️ 结果对象没有tool_calls属性")
            logger.debug(f"[{analyst_name}] 🔍 可用属性: {[attr for attr in dir(result) if not attr.startswith('_')]}")
            return result.content, [result]
        
        if not result.tool_calls:
            # 改进：提供更详细的诊断信息
            logger.info(f"[{analyst_name}] ℹ️ Google模型未调用工具，可能原因：")
            logger.info(f"[{analyst_name}]   - 输入消息为空或格式不正确")
            logger.info(f"[{analyst_name}]   - 模型认为不需要调用工具")
            logger.info(f"[{analyst_name}]   - 工具绑定可能存在问题")
            
            # 检查输入消息
            if "messages" in state:
                messages = state["messages"]
                if not messages:
                    logger.warning(f"[{analyst_name}] ⚠️ 输入消息列表为空")
                else:
                    logger.info(f"[{analyst_name}] 📝 输入消息数量: {len(messages)}")
                    for i, msg in enumerate(messages):
                        msg_type = type(msg).__name__
                        content_preview = str(msg.content)[:100] if hasattr(msg, 'content') else "无内容"
                        logger.info(f"[{analyst_name}]   消息 {i+1}: {msg_type} - {content_preview}...")
            
            # 检查内容是否为分析报告
            content = result.content
            logger.info(f"[{analyst_name}] 🔍 检查返回内容是否为分析报告...")
            logger.debug(f"[{analyst_name}] 🔍 内容类型: {type(content)}")
            logger.debug(f"[{analyst_name}] 🔍 内容长度: {len(content) if content else 0}")
            
            # 检查内容是否包含分析报告的特征
            is_analysis_report = False
            analysis_keywords = ["分析", "报告", "总结", "评估", "建议", "风险", "趋势", "市场", "股票", "投资"]
            
            if content:
                # 检查内容长度和关键词
                if len(content) > 200:  # 假设分析报告至少有200个字符
                    keyword_count = sum(1 for keyword in analysis_keywords if keyword in content)
                    is_analysis_report = keyword_count >= 3  # 至少包含3个关键词
                
                logger.info(f"[{analyst_name}] 🔍 内容判断为{'分析报告' if is_analysis_report else '非分析报告'}")
                
                if is_analysis_report:
                    logger.info(f"[{analyst_name}] ✅ Google模型直接返回了分析报告，长度: {len(content)} 字符")
                    return content, [result]
            
            # 返回原始内容，但添加说明
            return result.content, [result]
        
        logger.info(f"[{analyst_name}] 🔧 Google模型调用了 {len(result.tool_calls)} 个工具")
        
        # 记录工具调用详情
        for i, tool_call in enumerate(result.tool_calls):
            logger.info(f"[{analyst_name}] 工具 {i+1}:")
            logger.info(f"[{analyst_name}]   ID: {tool_call.get('id', 'N/A')}")
            logger.info(f"[{analyst_name}]   名称: {tool_call.get('name', 'N/A')}")
            logger.info(f"[{analyst_name}]   参数: {tool_call.get('args', {})}")
        
        try:
            # 执行工具调用
            tool_messages = []
            tool_results = []
            executed_tools = set()  # 防止重复调用同一工具
            
            logger.info(f"[{analyst_name}] 🔧 开始执行 {len(result.tool_calls)} 个工具调用...")
            
            # 验证工具调用格式
            valid_tool_calls = []
            for i, tool_call in enumerate(result.tool_calls):
                if GoogleToolCallHandler._validate_tool_call(tool_call, i, analyst_name):
                    valid_tool_calls.append(tool_call)
                else:
                    # 尝试修复工具调用
                    fixed_tool_call = GoogleToolCallHandler._fix_tool_call(tool_call, i, analyst_name)
                    if fixed_tool_call:
                        valid_tool_calls.append(fixed_tool_call)
            
            logger.info(f"[{analyst_name}] 🔧 有效工具调用: {len(valid_tool_calls)}/{len(result.tool_calls)}")
            
            for i, tool_call in enumerate(valid_tool_calls):
                tool_name = tool_call.get('name')
                tool_args = tool_call.get('args', {})
                tool_id = tool_call.get('id')
                
                # 防止重复调用同一工具（特别是统一市场数据工具）
                tool_signature = f"{tool_name}_{hash(str(tool_args))}"
                if tool_signature in executed_tools:
                    logger.warning(f"[{analyst_name}] ⚠️ 跳过重复工具调用: {tool_name}")
                    continue
                executed_tools.add(tool_signature)
                
                logger.info(f"[{analyst_name}] 🛠️ 执行工具 {i+1}/{len(valid_tool_calls)}: {tool_name}")
                logger.info(f"[{analyst_name}] 参数: {tool_args}")
                logger.debug(f"[{analyst_name}] 🔧 工具调用详情: {tool_call}")
                
                # 找到对应的工具并执行
                tool_result = None
                available_tools = []
                
                for tool in tools:
                    current_tool_name = GoogleToolCallHandler._get_tool_name(tool)
                    available_tools.append(current_tool_name)
                    
                    if current_tool_name == tool_name:
                        try:
                            logger.debug(f"[{analyst_name}] 🔧 找到工具: {tool.__class__.__name__}")
                            logger.debug(f"[{analyst_name}] 🔧 工具类型检查...")
                            
                            # 检查工具类型并相应调用
                            if hasattr(tool, 'invoke'):
                                # LangChain工具，使用invoke方法
                                logger.info(f"[{analyst_name}] 🚀 正在调用LangChain工具.invoke()...")
                                tool_result = tool.invoke(tool_args)
                                logger.info(f"[{analyst_name}] ✅ LangChain工具执行成功，结果长度: {len(str(tool_result))} 字符")
                                logger.debug(f"[{analyst_name}] 🔧 工具结果类型: {type(tool_result)}")
                            elif callable(tool):
                                # 普通Python函数，直接调用
                                logger.info(f"[{analyst_name}] 🚀 正在调用Python函数工具...")
                                tool_result = tool(**tool_args)
                                logger.info(f"[{analyst_name}] ✅ Python函数工具执行成功，结果长度: {len(str(tool_result))} 字符")
                                logger.debug(f"[{analyst_name}] 🔧 工具结果类型: {type(tool_result)}")
                            else:
                                logger.error(f"[{analyst_name}] ❌ 工具类型不支持: {type(tool)}")
                                tool_result = f"工具类型不支持: {type(tool)}"
                            break
                        except Exception as tool_error:
                            logger.error(f"[{analyst_name}] ❌ 工具执行失败: {tool_error}")
                            logger.error(f"[{analyst_name}] ❌ 异常类型: {type(tool_error).__name__}")
                            logger.error(f"[{analyst_name}] ❌ 异常详情: {str(tool_error)}")
                            
                            # 记录详细的异常堆栈
                            import traceback
                            error_traceback = traceback.format_exc()
                            logger.error(f"[{analyst_name}] ❌ 工具执行异常堆栈:\n{error_traceback}")
                            
                            tool_result = f"工具执行失败: {str(tool_error)}"
                
                logger.debug(f"[{analyst_name}] 🔧 可用工具列表: {available_tools}")
                
                if tool_result is None:
                    tool_result = f"未找到工具: {tool_name}"
                    logger.warning(f"[{analyst_name}] ⚠️ 未找到工具: {tool_name}")
                    logger.debug(f"[{analyst_name}] ⚠️ 工具名称不匹配，期望: {tool_name}, 可用: {available_tools}")
                
                # 创建工具消息
                tool_message = ToolMessage(
                    content=str(tool_result),
                    tool_call_id=tool_id
                )
                tool_messages.append(tool_message)
                tool_results.append(tool_result)
                logger.debug(f"[{analyst_name}] 🔧 创建工具消息，ID: {tool_message.tool_call_id}")
            
            logger.info(f"[{analyst_name}] 🔧 工具调用完成，成功: {len(tool_results)}, 总计: {len(result.tool_calls)}")
            
            # 第二次调用模型生成最终分析报告
            logger.info(f"[{analyst_name}] 🚀 基于工具结果生成最终分析报告...")
            
            # 安全地构建消息序列，确保所有消息都是有效的LangChain消息类型
            safe_messages = []
            
            # 添加历史消息（只保留有效的LangChain消息）
            if "messages" in state and state["messages"]:
                for msg in state["messages"]:
                    try:
                        if hasattr(msg, 'content') and hasattr(msg, '__class__'):
                            # 检查是否是有效的LangChain消息类型
                            msg_class_name = msg.__class__.__name__
                            if msg_class_name in ['HumanMessage', 'AIMessage', 'SystemMessage', 'ToolMessage']:
                                safe_messages.append(msg)
                            else:
                                # 转换为HumanMessage
                                logger.warning(f"[{analyst_name}] ⚠️ 转换非标准消息类型: {msg_class_name}")
                                safe_messages.append(HumanMessage(content=str(msg.content)))
                    except Exception as msg_error:
                        logger.warning(f"[{analyst_name}] ⚠️ 跳过无效消息: {msg_error}")
                        continue
            
            # 添加当前结果（确保是AIMessage）
            if hasattr(result, 'content'):
                safe_messages.append(result)
            
            # 添加工具消息
            safe_messages.extend(tool_messages)
            
            # 添加分析提示
            safe_messages.append(HumanMessage(content=analysis_prompt_template))
            
            # 检查消息序列长度，避免过长
            total_length = sum(len(str(msg.content)) for msg in safe_messages if hasattr(msg, 'content'))
            if total_length > 50000:
                logger.warning(f"[{analyst_name}] ⚠️ 消息序列过长 ({total_length} 字符)，进行优化...")
                
                # 优化策略：保留最重要的消息
                optimized_messages = []
                
                # 保留最后的用户消息
                if safe_messages and isinstance(safe_messages[0], HumanMessage):
                    optimized_messages.append(safe_messages[0])
                
                # 保留工具调用结果
                optimized_messages.append(result)
                
                # 保留工具消息（截断过长的内容）
                for tool_msg in tool_messages:
                    if len(tool_msg.content) > 5000:
                        truncated_content = tool_msg.content[:5000] + "\n\n[注：数据已截断以确保处理效率]"
                        optimized_tool_msg = ToolMessage(
                            content=truncated_content,
                            tool_call_id=tool_msg.tool_call_id
                        )
                        optimized_messages.append(optimized_tool_msg)
                    else:
                        optimized_messages.append(tool_msg)
                
                # 保留分析提示
                optimized_messages.append(HumanMessage(content=analysis_prompt_template))
                
                safe_messages = optimized_messages
                logger.info(f"[{analyst_name}] ✅ 消息序列优化完成，新长度: {sum(len(str(msg.content)) for msg in safe_messages)} 字符")
            
            logger.info(f"[{analyst_name}] 📊 最终消息序列: {len(safe_messages)} 条消息")
            
            # 检查消息序列是否为空
            if not safe_messages:
                logger.error(f"[{analyst_name}] ❌ 消息序列为空，无法生成分析报告")
                tool_summary = "\n\n".join([f"工具结果 {i+1}:\n{str(result)}" for i, result in enumerate(tool_results)])
                report = f"{analyst_name}工具调用完成，获得以下数据：\n\n{tool_summary}"
                return report, [result] + tool_messages
            
            # 生成最终分析报告
            try:
                logger.info(f"[{analyst_name}] 🔄 开始调用Google模型生成最终分析报告...")
                logger.debug(f"[{analyst_name}] 📋 LLM类型: {llm.__class__.__name__}")
                logger.debug(f"[{analyst_name}] 📋 消息数量: {len(safe_messages)}")
                
                # 记录每个消息的类型和长度
                for i, msg in enumerate(safe_messages):
                    msg_type = msg.__class__.__name__
                    msg_length = len(str(msg.content)) if hasattr(msg, 'content') else 0
                    logger.debug(f"[{analyst_name}] 📋 消息 {i+1}: {msg_type}, 长度: {msg_length}")
                
                # 记录分析提示的内容（前200字符）
                analysis_msg = safe_messages[-1] if safe_messages else None
                if analysis_msg and hasattr(analysis_msg, 'content'):
                    prompt_preview = str(analysis_msg.content)[:200] + "..." if len(str(analysis_msg.content)) > 200 else str(analysis_msg.content)
                    logger.debug(f"[{analyst_name}] 📋 分析提示预览: {prompt_preview}")
                
                logger.info(f"[{analyst_name}] 🚀 正在调用LLM.invoke()...")
                final_result = llm.invoke(safe_messages)
                logger.info(f"[{analyst_name}] ✅ LLM.invoke()调用完成")
                
                # 详细检查返回结果
                logger.debug(f"[{analyst_name}] 🔍 检查LLM返回结果...")
                logger.debug(f"[{analyst_name}] 🔍 返回结果类型: {type(final_result)}")
                logger.debug(f"[{analyst_name}] 🔍 返回结果属性: {dir(final_result)}")
                
                if hasattr(final_result, 'content'):
                    content = final_result.content
                    logger.debug(f"[{analyst_name}] 🔍 内容类型: {type(content)}")
                    logger.debug(f"[{analyst_name}] 🔍 内容长度: {len(content) if content else 0}")
                    logger.debug(f"[{analyst_name}] 🔍 内容是否为空: {not content}")
                    
                    if content:
                        content_preview = content[:200] + "..." if len(content) > 200 else content
                        logger.debug(f"[{analyst_name}] 🔍 内容预览: {content_preview}")
                        
                        report = content
                        logger.info(f"[{analyst_name}] ✅ Google模型最终分析报告生成成功，长度: {len(report)} 字符")
                        
                        # 返回完整的消息序列
                        all_messages = [result] + tool_messages + [final_result]
                        return report, all_messages
                    else:
                        logger.warning(f"[{analyst_name}] ⚠️ Google模型返回内容为空")
                        logger.debug(f"[{analyst_name}] 🔍 空内容详情: repr={repr(content)}")
                else:
                    logger.warning(f"[{analyst_name}] ⚠️ Google模型返回结果没有content属性")
                    logger.debug(f"[{analyst_name}] 🔍 可用属性: {[attr for attr in dir(final_result) if not attr.startswith('_')]}")
                
                # 如果到这里，说明内容为空或没有content属性
                logger.warning(f"[{analyst_name}] ⚠️ Google模型最终分析报告生成失败 - 内容为空")
                # 降级处理：基于工具结果生成简单报告
                tool_summary = "\n\n".join([f"工具结果 {i+1}:\n{str(result)}" for i, result in enumerate(tool_results)])
                report = f"{analyst_name}工具调用完成，获得以下数据：\n\n{tool_summary}"
                logger.info(f"[{analyst_name}] 🔄 使用降级报告，长度: {len(report)} 字符")
                return report, [result] + tool_messages
                
            except Exception as final_error:
                logger.error(f"[{analyst_name}] ❌ 最终分析报告生成失败: {final_error}")
                logger.error(f"[{analyst_name}] ❌ 异常类型: {type(final_error).__name__}")
                logger.error(f"[{analyst_name}] ❌ 异常详情: {str(final_error)}")
                
                # 记录详细的异常堆栈
                import traceback
                error_traceback = traceback.format_exc()
                logger.error(f"[{analyst_name}] ❌ 异常堆栈:\n{error_traceback}")
                
                # 降级处理：基于工具结果生成简单报告
                tool_summary = "\n\n".join([f"工具结果 {i+1}:\n{str(result)}" for i, result in enumerate(tool_results)])
                report = f"{analyst_name}工具调用完成，获得以下数据：\n\n{tool_summary}"
                logger.info(f"[{analyst_name}] 🔄 异常后使用降级报告，长度: {len(report)} 字符")
                return report, [result] + tool_messages
                
        except Exception as e:
            logger.error(f"[{analyst_name}] ❌ Google模型工具调用处理失败: {e}")
            import traceback
            traceback.print_exc()
            
            # 降级处理：返回工具调用信息
            tool_names = [tc.get('name', 'unknown') for tc in result.tool_calls]
            report = f"{analyst_name}调用了工具 {tool_names} 但处理失败: {str(e)}"
            return report, [result]
    
    @staticmethod
    def _get_tool_name(tool):
        """获取工具名称"""
        if hasattr(tool, 'name'):
            return tool.name
        elif hasattr(tool, '__name__'):
            return tool.__name__
        else:
            return str(tool)
    
    @staticmethod
    def _validate_tool_call(tool_call, index, analyst_name):
        """验证工具调用格式"""
        try:
            if not isinstance(tool_call, dict):
                logger.warning(f"[{analyst_name}] ⚠️ 工具调用 {index} 不是字典格式: {type(tool_call)}")
                return False
            
            # 检查必需字段
            required_fields = ['name', 'args', 'id']
            for field in required_fields:
                if field not in tool_call:
                    logger.warning(f"[{analyst_name}] ⚠️ 工具调用 {index} 缺少字段 '{field}': {tool_call}")
                    return False
            
            # 检查工具名称
            tool_name = tool_call.get('name')
            if not isinstance(tool_name, str) or not tool_name.strip():
                logger.warning(f"[{analyst_name}] ⚠️ 工具调用 {index} 工具名称无效: {tool_name}")
                return False
            
            # 检查参数
            tool_args = tool_call.get('args')
            if not isinstance(tool_args, dict):
                logger.warning(f"[{analyst_name}] ⚠️ 工具调用 {index} 参数不是字典格式: {type(tool_args)}")
                return False
            
            # 检查ID
            tool_id = tool_call.get('id')
            if not isinstance(tool_id, str) or not tool_id.strip():
                logger.warning(f"[{analyst_name}] ⚠️ 工具调用 {index} ID无效: {tool_id}")
                return False
            
            logger.debug(f"[{analyst_name}] ✅ 工具调用 {index} 验证通过: {tool_name}")
            return True
            
        except Exception as e:
            logger.error(f"[{analyst_name}] ❌ 工具调用 {index} 验证异常: {e}")
            return False
    
    @staticmethod
    def _fix_tool_call(tool_call, index, analyst_name):
        """尝试修复工具调用格式"""
        try:
            logger.info(f"[{analyst_name}] 🔧 尝试修复工具调用 {index}: {tool_call}")
            
            # 处理字符串格式的工具调用（如 DSML 格式）
            if isinstance(tool_call, str):
                logger.info(f"[{analyst_name}] 🔧 检测到字符串格式的工具调用，尝试解析...")
                parsed = GoogleToolCallHandler._parse_dsml_tool_call(tool_call, analyst_name)
                if parsed:
                    tool_call = parsed
                else:
                    logger.warning(f"[{analyst_name}] ❌ 无法解析字符串格式的工具调用")
                    return None
            
            if not isinstance(tool_call, dict):
                logger.warning(f"[{analyst_name}] ❌ 无法修复非字典格式的工具调用: {type(tool_call)}")
                return None
            
            fixed_tool_call = tool_call.copy()
            
            # 修复工具名称
            if 'name' not in fixed_tool_call or not isinstance(fixed_tool_call['name'], str):
                if 'function' in fixed_tool_call and isinstance(fixed_tool_call['function'], dict):
                    # OpenAI格式转换
                    function_data = fixed_tool_call['function']
                    if 'name' in function_data:
                        fixed_tool_call['name'] = function_data['name']
                        if 'arguments' in function_data:
                            import json
                            try:
                                if isinstance(function_data['arguments'], str):
                                    fixed_tool_call['args'] = json.loads(function_data['arguments'])
                                else:
                                    fixed_tool_call['args'] = function_data['arguments']
                            except json.JSONDecodeError:
                                fixed_tool_call['args'] = {}
                else:
                    logger.warning(f"[{analyst_name}] ❌ 无法确定工具名称")
                    return None
            
            # 修复参数
            if 'args' not in fixed_tool_call:
                fixed_tool_call['args'] = {}
            elif not isinstance(fixed_tool_call['args'], dict):
                try:
                    import json
                    if isinstance(fixed_tool_call['args'], str):
                        fixed_tool_call['args'] = json.loads(fixed_tool_call['args'])
                    else:
                        fixed_tool_call['args'] = {}
                except:
                    fixed_tool_call['args'] = {}
            
            # 修复ID
            if 'id' not in fixed_tool_call or not isinstance(fixed_tool_call['id'], str):
                import uuid
                fixed_tool_call['id'] = f"call_{uuid.uuid4().hex[:8]}"
            
            # 验证修复后的工具调用
            if GoogleToolCallHandler._validate_tool_call(fixed_tool_call, index, analyst_name):
                logger.info(f"[{analyst_name}] ✅ 工具调用 {index} 修复成功: {fixed_tool_call['name']}")
                return fixed_tool_call
            else:
                logger.warning(f"[{analyst_name}] ❌ 工具调用 {index} 修复失败")
                return None
                
        except Exception as e:
            logger.error(f"[{analyst_name}] ❌ 工具调用 {index} 修复异常: {e}")
            return None
    
    @staticmethod
    def create_analysis_prompt(
        ticker: str,
        company_name: str,
        analyst_type: str,
        specific_requirements: str = ""
    ) -> str:
        """
        创建标准的分析提示词
        
        Args:
            ticker: 股票代码
            company_name: 公司名称
            analyst_type: 分析师类型（如"技术分析"、"基本面分析"等）
            specific_requirements: 特定要求
            
        Returns:
            str: 分析提示词
        """
        
        base_prompt = f"""现在请基于上述工具获取的数据，生成详细的{analyst_type}报告。

**股票信息：**
- 公司名称：{company_name}
- 股票代码：{ticker}

**分析要求：**
1. 报告必须基于工具返回的真实数据进行分析
2. 包含具体的数值和专业分析
3. 提供明确的投资建议和风险提示
4. 报告长度不少于800字
5. 使用中文撰写
6. 确保在分析中正确使用公司名称"{company_name}"和股票代码"{ticker}"

{specific_requirements}

请生成专业、详细的{analyst_type}报告。"""
        
        return base_prompt
    
    @staticmethod
    def _parse_dsml_tool_call(dsml_string: str, analyst_name: str = "分析师"):
        """
        解析 DSML 格式的工具调用字符串
        
        格式示例：
        <｜DSML｜function_calls> <｜DSML｜invoke name="getstocknews_unified"> 
        <｜DSML｜parameter name="ticker" string="true">300585 
        <｜DSML｜parameter name="curr_date" string="true">2026-01-04 
        <｜DSML｜parameter name="days" string="true">7
        
        Returns:
            dict: 标准格式的工具调用字典，如果解析失败返回 None
        """
        try:
            import re
            import uuid
            
            logger.info(f"[{analyst_name}] 🔧 开始解析 DSML 格式工具调用...")
            logger.debug(f"[{analyst_name}] 🔧 DSML 字符串: {dsml_string[:200]}...")
            
            # 提取工具名称
            name_match = re.search(r'<\|DSML\|invoke\s+name="([^"]+)"', dsml_string)
            if not name_match:
                # 尝试其他可能的格式
                name_match = re.search(r'name="([^"]+)"', dsml_string)
            
            if not name_match:
                logger.warning(f"[{analyst_name}] ❌ 无法提取工具名称")
                return None
            
            tool_name = name_match.group(1)
            logger.info(f"[{analyst_name}] 🔧 提取工具名称: {tool_name}")
            
            # 标准化工具名称（处理大小写和下划线）
            tool_name_lower = tool_name.lower()
            
            # 处理常见的工具名称变体
            if 'stocknews' in tool_name_lower and 'unified' in tool_name_lower:
                # getstocknews_unified -> get_stock_news_unified
                tool_name = 'get_stock_news_unified'
            elif 'stock_news' in tool_name_lower and 'unified' in tool_name_lower:
                # get_stock_news_unified (already correct)
                tool_name = 'get_stock_news_unified'
            elif 'stockmarket' in tool_name_lower and 'unified' in tool_name_lower:
                # getstockmarket_unified -> get_stock_market_data_unified
                tool_name = 'get_stock_market_data_unified'
            elif 'stock_market' in tool_name_lower and 'unified' in tool_name_lower:
                tool_name = 'get_stock_market_data_unified'
            elif 'socialmedia' in tool_name_lower and 'unified' in tool_name_lower:
                tool_name = 'get_social_media_unified'
            elif 'social_media' in tool_name_lower and 'unified' in tool_name_lower:
                tool_name = 'get_social_media_unified'
            elif 'stockfundamentals' in tool_name_lower and 'unified' in tool_name_lower:
                tool_name = 'get_stock_fundamentals_unified'
            elif 'stock_fundamentals' in tool_name_lower and 'unified' in tool_name_lower:
                tool_name = 'get_stock_fundamentals_unified'
            else:
                # 通用处理：如果工具名称不包含下划线，尝试添加
                if 'unified' in tool_name_lower and not tool_name_lower.startswith('get_'):
                    # 尝试在 get 和 unified 之间添加下划线
                    tool_name = tool_name_lower.replace('unified', '_unified')
                    if not tool_name.startswith('get_'):
                        tool_name = f"get_{tool_name}"
                else:
                    tool_name = tool_name_lower
            
            logger.info(f"[{analyst_name}] 🔧 标准化工具名称: {tool_name}")
            
            # 提取参数
            args = {}
            
            # 方法1: 匹配标准 DSML 格式: <｜DSML｜parameter name="param_name" string="true">value
            param_pattern = r'<\|DSML\|\s*parameter\s+name="([^"]+)"[^>]*>([^<\|]+)'
            param_matches = re.findall(param_pattern, dsml_string)
            
            for param_name, param_value in param_matches:
                param_name = param_name.strip()
                param_value = param_value.strip()
                
                # 处理参数值类型转换
                if param_value.lower() in ['true', 'false']:
                    args[param_name] = param_value.lower() == 'true'
                elif param_value.isdigit():
                    args[param_name] = int(param_value)
                else:
                    args[param_name] = param_value
                
                logger.debug(f"[{analyst_name}] 🔧 标准匹配参数: {param_name} = {args[param_name]}")
            
            # 方法2: 如果没有找到参数，尝试更宽松的匹配
            if not args:
                # 尝试匹配: name="param" string="true">value（可能没有 DSML 标签）
                loose_pattern = r'name="([^"]+)"[^>]*>([^<\|\s]+)'
                loose_matches = re.findall(loose_pattern, dsml_string)
                
                for param_name, param_value in loose_matches:
                    # 只处理已知的参数名
                    if param_name.lower() in ['ticker', 'curr_date', 'days', 'start_date', 'end_date', 'code', 'date']:
                        param_value = param_value.strip()
                        # 移除可能的换行和空格
                        param_value = re.sub(r'\s+', '', param_value)
                        
                        if param_value.isdigit():
                            args[param_name] = int(param_value)
                        else:
                            args[param_name] = param_value
                        logger.debug(f"[{analyst_name}] 🔧 宽松匹配参数: {param_name} = {args[param_name]}")
            
            # 方法3: 如果还是没有找到，尝试从字符串中直接提取值
            if not args:
                # 尝试提取数字（可能是 ticker 或 days）
                numbers = re.findall(r'\d{4,6}', dsml_string)  # 4-6位数字（股票代码）
                dates = re.findall(r'\d{4}-\d{2}-\d{2}', dsml_string)  # 日期格式
                single_digits = re.findall(r'\b\d{1,2}\b', dsml_string)  # 1-2位数字（可能是 days）
                
                if numbers:
                    args['ticker'] = numbers[0]
                    logger.debug(f"[{analyst_name}] 🔧 提取 ticker: {args['ticker']}")
                
                if dates:
                    args['curr_date'] = dates[0]
                    logger.debug(f"[{analyst_name}] 🔧 提取 curr_date: {args['curr_date']}")
                
                if single_digits:
                    args['days'] = int(single_digits[-1])  # 使用最后一个数字
                    logger.debug(f"[{analyst_name}] 🔧 提取 days: {args['days']}")
            
            # 生成工具调用 ID
            tool_id = f"call_{uuid.uuid4().hex[:8]}"
            
            # 构建标准格式的工具调用
            fixed_tool_call = {
                'name': tool_name,
                'args': args,
                'id': tool_id
            }
            
            logger.info(f"[{analyst_name}] ✅ DSML 格式解析成功: {tool_name}, 参数数量: {len(args)}")
            logger.debug(f"[{analyst_name}] 🔧 解析结果: {fixed_tool_call}")
            
            return fixed_tool_call
            
        except Exception as e:
            logger.error(f"[{analyst_name}] ❌ DSML 格式解析失败: {e}")
            import traceback
            logger.debug(f"[{analyst_name}] ❌ 异常堆栈:\n{traceback.format_exc()}")
            return None

