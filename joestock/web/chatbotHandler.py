#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
AI Chatbot Handler
提供 AI 聊天助手功能
"""

from abc import ABC
import logging
import json
import os
import sys
from pathlib import Path
from datetime import datetime

import joestock.web.base as webBase

__author__ = 'joe'
__date__ = '2025/01/04'

# 导入 aianalysis 模块（用于 AI 对话）
TRADINGAGENTS_AVAILABLE = False
TradingAgentsGraph = None
DEFAULT_CONFIG = None

try:
    from joestock.aianalysis.default_config import DEFAULT_CONFIG
    from joestock.aianalysis.core.workflow import TradingAgentsGraph
    
    TRADINGAGENTS_AVAILABLE = True
    logging.info("✅ AIAnalysis 模块已成功导入（Chatbot）")
except ImportError as e:
    TRADINGAGENTS_AVAILABLE = False
    logging.warning(f"⚠️ AIAnalysis 模块导入失败（Chatbot）: {e}")
except Exception as e:
    TRADINGAGENTS_AVAILABLE = False
    logging.error(f"❌ AIAnalysis 模块导入时发生未知错误（Chatbot）: {e}")


class ChatbotHandler(webBase.BaseHandler, ABC):
    """AI Chatbot API Handler"""
    
    def post(self):
        """处理聊天消息"""
        try:
            # 获取请求数据
            request_data = json.loads(self.request.body.decode('utf-8'))
            message = request_data.get('message', '').strip()
            history = request_data.get('history', [])
            
            if not message:
                self.write({
                    'status': 'error',
                    'message': '消息内容不能为空',
                    'content': '抱歉，您发送的消息为空，请重新输入。'
                })
                return
            
            # 检查 TradingAgents 是否可用
            if not TRADINGAGENTS_AVAILABLE:
                self.write({
                    'status': 'error',
                    'message': 'AI 功能不可用',
                    'content': '抱歉，AI 聊天功能当前不可用。请检查 TradingAgents 模块是否正确安装和配置。'
                })
                return
            
            # 构建对话历史
            messages = []
            
            # 添加系统提示词
            system_prompt = """你是一个专业的股票投资分析助手，可以帮助用户：
1. 分析股票行情和趋势
2. 解答投资相关问题
3. 提供股票筛选建议
4. 解释技术指标和财务数据
5. 回答关于股票市场的一般性问题

请用专业、友好、易懂的方式回答用户的问题。如果问题涉及具体股票，请提供客观的分析，并提醒用户投资有风险。"""
            
            messages.append({
                'role': 'system',
                'content': system_prompt
            })
            
            # 添加历史对话（最多保留最近10轮）
            if history:
                recent_history = history[-10:] if len(history) > 10 else history
                for msg in recent_history:
                    if msg.get('role') in ['user', 'assistant'] and msg.get('content'):
                        messages.append({
                            'role': msg['role'],
                            'content': msg['content']
                        })
            
            # 添加当前用户消息
            messages.append({
                'role': 'user',
                'content': message
            })
            
            # 使用默认配置或从环境变量获取配置
            config = DEFAULT_CONFIG.copy() if DEFAULT_CONFIG else {}
            
            # 从环境变量或配置中获取 LLM 配置（默认使用 deepseek，因为通常更便宜）
            llm_provider = os.getenv('LLM_PROVIDER', config.get('llm_provider', 'deepseek'))
            api_key = None
            
            # 使用系统的 AIConfigManager 获取 API Key（与系统其他部分保持一致）
            try:
                from joestock.web.user_utils import get_user_id_from_session
                from joestock.lib.ai.config_manager import AIConfigManager
                user_id = get_user_id_from_session(self)
                
                # 使用 AIConfigManager 获取 API Key
                api_key = AIConfigManager.get_config(
                    provider=llm_provider.lower(),
                    config_key='api_key',
                    user_id=user_id,
                    fallback_to_env=True
                )
                
                logging.info(f"✅ 成功使用 AIConfigManager 获取 {llm_provider} API Key")
            except Exception as e:
                logging.warning(f"⚠️ 使用 AIConfigManager 获取 API Key 失败: {e}，尝试从默认配置读取")
                
                # 如果 AIConfigManager 失败，尝试从默认配置读取
                if not api_key and config:
                    if llm_provider.lower() == 'openai':
                        api_key = config.get('openai_api_key')
                    elif llm_provider.lower() == 'deepseek':
                        api_key = config.get('deepseek_api_key')
                    elif llm_provider.lower() == 'anthropic':
                        api_key = config.get('anthropic_api_key')
                    elif llm_provider.lower() in ['dashscope', 'alibaba']:
                        api_key = config.get('dashscope_api_key')
            
            if not api_key:
                self.write({
                    'status': 'error',
                    'message': '未配置 API Key',
                    'content': f'抱歉，AI 聊天功能需要配置 {llm_provider} 的 API Key。请在系统配置页面（右上角设置按钮）设置相应的 API Key，或设置环境变量。'
                })
                return
            
            # 更新配置
            config['llm_provider'] = llm_provider
            
            # 设置模型（使用快速模型以加快响应速度）
            model_map = {
                'openai': 'gpt-3.5-turbo',
                'deepseek': 'deepseek-chat',
                'anthropic': 'claude-3-haiku-20240307'
            }
            config['llm_model'] = model_map.get(llm_provider.lower(), 'gpt-3.5-turbo')
            
            # 创建简单的对话图（不使用复杂的分析流程）
            try:
                # 使用 LangChain 的 LLM adapter
                from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
                from joestock.aianalysis.llm_adapters.openai_compatible_base import ChatDeepSeekOpenAI, ChatDashScopeOpenAIUnified
                from langchain_openai import ChatOpenAI
                
                # 尝试导入 Anthropic（可能未安装）
                try:
                    from langchain_anthropic import ChatAnthropic
                    ANTHROPIC_AVAILABLE = True
                except ImportError:
                    ANTHROPIC_AVAILABLE = False
                    logging.warning("langchain_anthropic 未安装，Anthropic 功能不可用")
                
                # 转换消息格式为 LangChain 格式
                langchain_messages = []
                for msg in messages:
                    if msg['role'] == 'system':
                        langchain_messages.append(SystemMessage(content=msg['content']))
                    elif msg['role'] == 'user':
                        langchain_messages.append(HumanMessage(content=msg['content']))
                    elif msg['role'] == 'assistant':
                        langchain_messages.append(AIMessage(content=msg['content']))
                
                # 根据 provider 创建对应的 LLM 实例
                llm = None
                if llm_provider.lower() == 'deepseek':
                    llm = ChatDeepSeekOpenAI(
                        model=config.get('llm_model', 'deepseek-chat'),
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000
                    )
                elif llm_provider.lower() in ['dashscope', 'alibaba']:
                    llm = ChatDashScopeOpenAIUnified(
                        model=config.get('llm_model', 'qwen-turbo'),
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000
                    )
                elif llm_provider.lower() == 'openai':
                    llm = ChatOpenAI(
                        model=config.get('llm_model', 'gpt-3.5-turbo'),
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000
                    )
                elif llm_provider.lower() == 'anthropic':
                    if ANTHROPIC_AVAILABLE:
                        llm = ChatAnthropic(
                            model=config.get('llm_model', 'claude-3-haiku-20240307'),
                            api_key=api_key,
                            temperature=0.7,
                            max_tokens=1000
                        )
                    else:
                        raise ValueError("Anthropic 支持未安装，请安装 langchain_anthropic 或使用其他 LLM 提供商")
                else:
                    # 默认使用 DeepSeek
                    llm = ChatDeepSeekOpenAI(
                        model='deepseek-chat',
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000
                    )
                
                # 调用 LLM
                response = llm.invoke(langchain_messages)
                assistant_content = response.content if hasattr(response, 'content') else str(response)
                
                # 保存对话和消息到数据库
                try:
                    from joestock.web.user_utils import get_user_id_from_session
                    user_id = get_user_id_from_session(self)
                    
                    # 生成对话 ID（如果没有）
                    conversation_id = request_data.get('conversation_id')
                    if not conversation_id:
                        conversation_id = f"conv_{datetime.now().timestamp()}_{user_id or 'guest'}"
                    
                    # 保存对话到数据库
                    now = datetime.now()
                    
                    # 检查对话是否已存在
                    check_conversation_sql = "SELECT id FROM chat_conversation WHERE id = %s"
                    conversation_exists = self.db.query(check_conversation_sql, conversation_id)
                    
                    if not conversation_exists or len(conversation_exists) == 0:
                        # 创建新对话
                        insert_conversation_sql = """
                        INSERT INTO chat_conversation (id, user_id, title, created_at, updated_at, is_active)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """
                        # 使用第一条用户消息作为标题
                        conversation_title = message[:50] + '...' if len(message) > 50 else message
                        self.db.execute(insert_conversation_sql, 
                                      conversation_id, 
                                      user_id, 
                                      conversation_title, 
                                      now, 
                                      now, 
                                      1)
                    else:
                        # 更新对话时间
                        update_conversation_sql = """
                        UPDATE chat_conversation 
                        SET updated_at = %s 
                        WHERE id = %s
                        """
                        self.db.execute(update_conversation_sql, now, conversation_id)
                    
                    # 保存用户消息
                    user_message_id = f"msg_{datetime.now().timestamp()}_user"
                    insert_user_message_sql = """
                    INSERT INTO chat_message (id, conversation_id, user_id, role, content, timestamp, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """
                    self.db.execute(insert_user_message_sql, 
                                  user_message_id, 
                                  conversation_id, 
                                  user_id, 
                                  'user', 
                                  message, 
                                  now, 
                                  now)
                    
                    # 保存助手消息
                    assistant_message_id = f"msg_{datetime.now().timestamp()}_assistant"
                    insert_assistant_message_sql = """
                    INSERT INTO chat_message (id, conversation_id, user_id, role, content, timestamp, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """
                    self.db.execute(insert_assistant_message_sql, 
                                  assistant_message_id, 
                                  conversation_id, 
                                  user_id, 
                                  'assistant', 
                                  assistant_content, 
                                  now, 
                                  now)
                    
                    logging.info(f"✅ 对话已保存到数据库: {conversation_id}")
                except Exception as db_error:
                    logging.warning(f"⚠️ 保存对话到数据库失败: {db_error}")
                    # 数据库保存失败不影响消息发送
                
                self.write({
                    'status': 'success',
                    'content': assistant_content,
                    'conversation_id': conversation_id
                })
                
            except ImportError as e:
                logging.error(f"Chatbot 导入 LLM 模块失败: {str(e)}")
                import traceback
                logging.error(traceback.format_exc())
                
                self.write({
                    'status': 'error',
                    'message': f'LLM 模块导入失败: {str(e)}',
                    'content': '抱歉，AI 聊天功能需要安装相应的 LLM 依赖。请检查环境配置。'
                })
            except Exception as e:
                logging.error(f"Chatbot 调用 LLM 失败: {str(e)}")
                import traceback
                logging.error(traceback.format_exc())
                
                self.write({
                    'status': 'error',
                    'message': f'AI 响应失败: {str(e)}',
                    'content': '抱歉，AI 助手暂时无法响应。请稍后重试或检查配置。'
                })
                
        except json.JSONDecodeError:
            self.write({
                'status': 'error',
                'message': '请求数据格式错误',
                'content': '抱歉，请求数据格式不正确。'
            })
        except Exception as e:
            logging.error(f"Chatbot Handler 处理失败: {str(e)}")
            import traceback
            logging.error(traceback.format_exc())
            
            self.write({
                'status': 'error',
                'message': f'处理失败: {str(e)}',
                'content': '抱歉，发生了未知错误。请稍后重试。'
            })

