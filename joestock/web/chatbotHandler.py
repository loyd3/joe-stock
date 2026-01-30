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
import time
from pathlib import Path
from datetime import datetime

import joestock.web.base as webBase

__author__ = 'joe'
__date__ = '2025/01/04'

# 导入 tradingagents 模块（用于 AI 对话）
TRADINGAGENTS_AVAILABLE = False
TradingAgentsGraph = None
DEFAULT_CONFIG = None

try:
    from joestock.tradingagents.default_config import DEFAULT_CONFIG
    from joestock.tradingagents.graph import TradingAgentsGraph
    
    TRADINGAGENTS_AVAILABLE = True
    logging.info("✅ AIAnalysis 模块已成功导入（Chatbot，使用 tradingagents）")
except ImportError as e:
    TRADINGAGENTS_AVAILABLE = False
    logging.warning(f"⚠️ AIAnalysis 模块导入失败（Chatbot）: {e}")
except Exception as e:
    TRADINGAGENTS_AVAILABLE = False
    logging.error(f"❌ AIAnalysis 模块导入时发生未知错误（Chatbot）: {e}")


class ChatbotHandler(webBase.BaseHandler, ABC):
    """AI Chatbot API Handler"""
    
    def get(self):
        """获取对话列表或对话消息"""
        try:
            # 设置响应头
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            # 获取参数
            conversation_id = self.get_argument('conversation_id', default=None, strip=True)
            
            if conversation_id:
                # 获取指定对话的消息
                messages_sql = """
                    SELECT id, role, content, timestamp, created_at
                    FROM chat_message
                    WHERE conversation_id = %s
                    ORDER BY timestamp ASC, created_at ASC
                """
                messages = self.db.query(messages_sql, conversation_id)
                
                # 转换为前端格式
                formatted_messages = []
                for msg in messages:
                    timestamp = msg.get('timestamp') or msg.get('created_at')
                    if isinstance(timestamp, str):
                        # 如果是字符串，转换为时间戳
                        try:
                            dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                            timestamp_ms = int(dt.timestamp() * 1000)
                        except:
                            timestamp_ms = int(time.time() * 1000)
                    elif timestamp:
                        # 如果是 datetime 对象
                        if hasattr(timestamp, 'timestamp'):
                            timestamp_ms = int(timestamp.timestamp() * 1000)
                        else:
                            timestamp_ms = int(time.time() * 1000)
                    else:
                        timestamp_ms = int(time.time() * 1000)
                    
                    formatted_messages.append({
                        'role': msg.get('role'),
                        'content': msg.get('content', ''),
                        'timestamp': timestamp_ms
                    })
                
                self.write({
                    'status': 'success',
                    'data': {
                        'conversation_id': conversation_id,
                        'messages': formatted_messages
                    }
                })
            else:
                # 获取对话列表
                conversations_sql = """
                    SELECT id, title, created_at, updated_at, is_active
                    FROM chat_conversation
                    WHERE (user_id = %s OR (user_id IS NULL AND %s IS NULL))
                    AND is_active = 1
                    ORDER BY updated_at DESC
                    LIMIT 50
                """
                conversations = self.db.query(conversations_sql, user_id, user_id)
                
                # 转换为前端格式
                formatted_conversations = []
                for conv in conversations:
                    created_at = conv.get('created_at')
                    updated_at = conv.get('updated_at')
                    
                    # 转换时间戳
                    def to_timestamp(dt):
                        if not dt:
                            return int(time.time() * 1000)
                        if isinstance(dt, str):
                            try:
                                dt_obj = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S')
                                return int(dt_obj.timestamp() * 1000)
                            except:
                                return int(time.time() * 1000)
                        elif hasattr(dt, 'timestamp'):
                            return int(dt.timestamp() * 1000)
                        else:
                            return int(time.time() * 1000)
                    
                    formatted_conversations.append({
                        'id': conv.get('id'),
                        'title': conv.get('title', '新对话'),
                        'createdAt': to_timestamp(created_at),
                        'updatedAt': to_timestamp(updated_at)
                    })
                
                self.write({
                    'status': 'success',
                    'data': {
                        'conversations': formatted_conversations
                    }
                })
                
        except Exception as e:
            logging.error(f"获取对话历史失败: {str(e)}", exc_info=True)
            self.write({
                'status': 'error',
                'message': f'获取对话历史失败: {str(e)}'
            })
    
    def delete(self):
        """删除对话或清除对话消息"""
        try:
            # 设置响应头
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            # 获取参数
            conversation_id = self.get_argument('conversation_id', default=None, strip=True)
            action = self.get_argument('action', default='clear_messages', strip=True)  # clear_messages 或 delete_conversation
            
            if not conversation_id:
                self.write({
                    'status': 'error',
                    'message': '对话ID不能为空'
                })
                return
            
            if action == 'delete_conversation':
                # 删除整个对话（包括消息）
                # 先删除消息
                delete_messages_sql = "DELETE FROM chat_message WHERE conversation_id = %s"
                self.db.execute(delete_messages_sql, conversation_id)
                
                # 再删除对话
                delete_conversation_sql = "DELETE FROM chat_conversation WHERE id = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))"
                result = self.db.execute(delete_conversation_sql, conversation_id, user_id, user_id)
                
                self.write({
                    'status': 'success',
                    'message': '对话已删除',
                    'deleted_count': result if result else 0
                })
            else:
                # 默认：只清除消息，保留对话
                delete_messages_sql = "DELETE FROM chat_message WHERE conversation_id = %s"
                result = self.db.execute(delete_messages_sql, conversation_id)
                
                # 更新对话的更新时间
                update_conversation_sql = """
                    UPDATE chat_conversation 
                    SET updated_at = NOW() 
                    WHERE id = %s AND (user_id = %s OR (user_id IS NULL AND %s IS NULL))
                """
                self.db.execute(update_conversation_sql, conversation_id, user_id, user_id)
                
                self.write({
                    'status': 'success',
                    'message': '消息已清除',
                    'deleted_count': result if result else 0
                })
                
        except Exception as e:
            logging.error(f"删除对话/清除消息失败: {str(e)}", exc_info=True)
            self.write({
                'status': 'error',
                'message': f'操作失败: {str(e)}'
            })
    
    def post(self):
        """处理聊天消息（支持流式传输）"""
        try:
            # 获取请求数据
            request_data = json.loads(self.request.body.decode('utf-8'))
            message = request_data.get('message', '').strip()
            history = request_data.get('history', [])
            conversation_id = request_data.get('conversation_id')
            enable_web_search = request_data.get('enable_web_search', False)
            requested_model = request_data.get('model', '').strip()
            requested_provider = request_data.get('provider', '').strip().lower()
            stream = request_data.get('stream', True)  # 默认启用流式传输
            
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
            
            # 如果启用了网络搜索，先进行搜索
            web_search_results = None
            search_summary = ""
            if enable_web_search:
                try:
                    from joestock.lib.ai.web_search import search_web
                    logging.info(f"🔍 [Chatbot] 启用网络搜索，查询: {message}")
                    
                    # 尝试多种搜索引擎，按优先级顺序
                    # 由于 DuckDuckGo 可能连接超时，优先使用 multi 引擎（会尝试多个引擎，包括百度等）
                    search_engines = ["multi", "duckduckgo"]  # multi 优先，因为它会尝试多个引擎
                    search_result = None
                    last_error = None
                    
                    for engine in search_engines:
                        try:
                            logging.info(f"🔍 [Chatbot] 尝试使用 {engine} 搜索引擎")
                            search_result = search_web(
                                query=message,
                                engine=engine,
                                num_results=5,
                                use_cache=True,
                                timeout=10  # 使用合理的超时时间
                            )
                            
                            if search_result and "items" in search_result and search_result["items"]:
                                logging.info(f"✅ [Chatbot] {engine} 搜索成功，找到 {len(search_result['items'])} 条结果")
                                break
                            else:
                                error_msg = search_result.get('error', '未找到结果') if search_result else '搜索失败'
                                logging.warning(f"⚠️ [Chatbot] {engine} 搜索未返回结果: {error_msg}")
                                last_error = error_msg
                                search_result = None
                        except Exception as engine_error:
                            logging.warning(f"⚠️ [Chatbot] {engine} 搜索引擎失败: {engine_error}")
                            last_error = str(engine_error)
                            search_result = None
                            continue
                    
                    if search_result and "items" in search_result and search_result["items"]:
                        web_search_results = search_result["items"]
                        logging.info(f"✅ [Chatbot] 网络搜索成功，共找到 {len(web_search_results)} 条结果")
                        
                        # 构建搜索结果摘要
                        search_summary = "\n\n以下是从网络搜索到的相关信息：\n\n"
                        for idx, item in enumerate(web_search_results[:5], 1):
                            title = item.get('title', '无标题')
                            snippet = item.get('snippet', '无摘要')
                            link = item.get('link', '')
                            search_summary += f"{idx}. 【{title}】\n   {snippet}\n   来源: {link}\n\n"
                        search_summary += "请基于以上搜索结果，结合你的知识，为用户提供准确、全面的回答。如果搜索结果与问题相关，请优先引用搜索结果中的信息。"
                    else:
                        error_msg = last_error or '所有搜索引擎均未返回结果'
                        logging.warning(f"⚠️ [Chatbot] 网络搜索最终失败: {error_msg}")
                        # 即使搜索失败，也继续处理，只是不添加搜索结果
                        # 可以在系统提示词中说明搜索失败，让 AI 基于自身知识回答
                        search_summary = "\n\n注意：网络搜索功能暂时不可用，请基于你的知识库回答用户的问题。"
                except Exception as e:
                    logging.error(f"❌ [Chatbot] 网络搜索异常: {e}", exc_info=True)
                    # 搜索失败不影响正常对话流程
                    search_summary = "\n\n注意：网络搜索功能出现异常，请基于你的知识库回答用户的问题。"
            
            # 添加系统提示词
            system_prompt = """你是一个专业的股票投资分析助手，可以帮助用户：
1. 分析股票行情和趋势
2. 解答投资相关问题
3. 提供股票筛选建议
4. 解释技术指标和财务数据
5. 回答关于股票市场的一般性问题

请用专业、友好、易懂的方式回答用户的问题。如果问题涉及具体股票，请提供客观的分析，并提醒用户投资有风险。""" + search_summary
            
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
            
            # 提前获取用户ID（用于从 AI 配置页读取默认提供商等）
            user_id = None
            try:
                from joestock.web.user_utils import get_user_id_from_session
                user_id = get_user_id_from_session(self)
            except Exception as e:
                logging.debug(f"获取用户ID失败: {e}")
            
            # 从请求中获取 LLM 配置，如果没有则使用默认值
            # 优先请求参数，其次 AI 配置页默认提供商（llm_provider_default），再环境变量与默认配置
            try:
                from joestock.lib.ai.config_manager import AIConfigManager
                config_default_provider = AIConfigManager.get_default_llm_provider(user_id=user_id)
            except Exception:
                config_default_provider = None
            if requested_provider:
                llm_provider = requested_provider
            elif requested_model:
                # 根据模型名称推断提供商
                if requested_model.startswith('deepseek'):
                    llm_provider = 'deepseek'
                elif requested_model.startswith('qwen') and not requested_model.startswith('qwen2'):
                    llm_provider = 'dashscope'
                elif requested_model.startswith('claude'):
                    llm_provider = 'anthropic'
                elif requested_model.startswith(('llama', 'qwen2', 'mistral', 'deepseek-r1')):
                    llm_provider = 'ollama'
                else:
                    llm_provider = os.getenv('LLM_PROVIDER', config_default_provider or config.get('llm_provider', 'deepseek'))
            else:
                llm_provider = os.getenv('LLM_PROVIDER', config_default_provider or config.get('llm_provider', 'deepseek'))
            
            api_key = None
            
            # 优先使用 api_key_manager 获取 API Key（更可靠，带缓存）
            try:
                from joestock.tradingagents.utils.api_key_manager import get_api_key
                
                # 使用 get_api_key 获取 API Key（支持数据库、环境变量等多种来源）
                api_key = get_api_key(
                    provider=llm_provider.lower(),
                    user_id=user_id,
                    fallback_to_env=True,
                    fallback_to_config=config
                )
                
                if api_key:
                    logging.info(f"✅ 成功使用 api_key_manager 获取 {llm_provider} API Key")
            except Exception as e:
                logging.warning(f"⚠️ 使用 api_key_manager 获取 API Key 失败: {e}，尝试使用 AIConfigManager")
                
                # 回退到 AIConfigManager
                try:
                    from joestock.lib.ai.config_manager import AIConfigManager
                    
                    api_key = AIConfigManager.get_config(
                        provider=llm_provider.lower(),
                        config_key='api_key',
                        user_id=user_id,
                        fallback_to_env=True
                    )
                    
                    if api_key:
                        logging.info(f"✅ 成功使用 AIConfigManager 获取 {llm_provider} API Key")
                except Exception as e2:
                    logging.warning(f"⚠️ 使用 AIConfigManager 获取 API Key 失败: {e2}")
            
            # 如果还是没有获取到，尝试从 config 字典直接读取（Ollama 不需要 API Key，跳过）
            if not api_key and config and llm_provider.lower() != 'ollama':
                provider_key_map = {
                    'deepseek': 'deepseek_api_key',
                    'anthropic': 'anthropic_api_key',
                    'dashscope': 'dashscope_api_key',
                    'alibaba': 'dashscope_api_key',
                    'qwen': 'dashscope_api_key',
                }
                config_key = provider_key_map.get(llm_provider.lower())
                if config_key:
                    api_key = config.get(config_key)
                    if api_key:
                        logging.info(f"✅ 从默认配置获取 {llm_provider} API Key")
            
            env_var_map = {
                'deepseek': 'DEEPSEEK_API_KEY',
                'anthropic': 'ANTHROPIC_API_KEY',
                'dashscope': 'DASHSCOPE_API_KEY',
                'alibaba': 'DASHSCOPE_API_KEY',
                'qwen': 'DASHSCOPE_API_KEY',
            }
            # 最后尝试从环境变量直接读取（Ollama 不需要 API Key）
            if not api_key and llm_provider.lower() != 'ollama':
                env_var = env_var_map.get(llm_provider.lower())
                if env_var:
                    api_key = os.getenv(env_var)
                    if api_key:
                        logging.info(f"✅ 从环境变量获取 {llm_provider} API Key")
            
            # Ollama 本地模型不需要 API Key，其他提供商需要
            if not api_key and llm_provider.lower() != 'ollama':
                self.write({
                    'status': 'error',
                    'message': '未配置 API Key',
                    'content': f'抱歉，AI 聊天功能需要配置 {llm_provider} 的 API Key。请在系统配置页面（右上角设置按钮）设置相应的 API Key，或设置环境变量 {env_var_map.get(llm_provider.lower(), "相应的环境变量")}。'
                })
                return
            
            # 更新配置
            config['llm_provider'] = llm_provider
            
            # 设置模型（优先使用请求的模型，否则使用默认值）
            if requested_model:
                config['llm_model'] = requested_model
            else:
                model_map = {
                    'deepseek': 'deepseek-chat',
                    'anthropic': 'claude-3-haiku-20240307',
                    'dashscope': 'qwen-turbo',
                    'alibaba': 'qwen-turbo',
                    'qwen': 'qwen-turbo',
                    'ollama': 'qwen3:30b',
                }
                config['llm_model'] = model_map.get(llm_provider.lower(), 'deepseek-chat')
            
            # 创建简单的对话图（不使用复杂的分析流程）
            try:
                # 使用 LangChain 的 LLM adapter
                from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
                from joestock.lib.ai.langchain_adapters import ChatDeepSeek, ChatDashScopeOpenAI, ChatOllama
                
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
                    llm = ChatDeepSeek(
                        model=config.get('llm_model', 'deepseek-chat'),
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000,
                        user_id=user_id
                    )
                elif llm_provider.lower() in ['dashscope', 'alibaba', 'qwen']:
                    llm = ChatDashScopeOpenAI(
                        model=config.get('llm_model', 'qwen-turbo'),
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000,
                        user_id=user_id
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
                elif llm_provider.lower() == 'ollama':
                    # Ollama 本地模型（不需要 API key），从 AI 配置管理读取 base_url 和模型
                    try:
                        from joestock.lib.ai.config_manager import AIConfigManager
                        ollama_base_url = AIConfigManager.get_config('ollama', 'base_url', user_id=user_id) or config.get('base_url') or 'http://localhost:11435'
                        ollama_model = config.get('llm_model') or AIConfigManager.get_config('ollama', 'default_model', user_id=user_id) or 'qwen3:30b'
                    except Exception:
                        ollama_base_url = config.get('base_url') or 'http://localhost:11435'
                        ollama_model = config.get('llm_model', 'qwen3:30b')
                    llm = ChatOllama(
                        model=ollama_model,
                        base_url=ollama_base_url,
                        temperature=0.7,
                        max_tokens=1000,
                        user_id=user_id
                    )
                else:
                    # 默认使用 DeepSeek
                    llm = ChatDeepSeek(
                        model='deepseek-chat',
                        api_key=api_key,
                        temperature=0.7,
                        max_tokens=1000,
                        user_id=user_id
                    )
                
                # 获取用户ID和对话ID（在流式传输前准备）
                from joestock.web.user_utils import get_user_id_from_session
                user_id = get_user_id_from_session(self)
                
                # 生成对话 ID（如果没有）
                if not conversation_id:
                    conversation_id = f"conv_{datetime.now().timestamp()}_{user_id or 'guest'}"
                
                # 保存用户消息到数据库（在流式传输前）
                now = datetime.now()
                try:
                    # 检查对话是否已存在
                    check_conversation_sql = "SELECT id FROM chat_conversation WHERE id = %s"
                    conversation_exists = self.db.query(check_conversation_sql, conversation_id)
                    
                    if not conversation_exists or len(conversation_exists) == 0:
                        # 创建新对话
                        insert_conversation_sql = """
                        INSERT INTO chat_conversation (id, user_id, title, created_at, updated_at, is_active)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """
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
                except Exception as db_error:
                    logging.warning(f"⚠️ 保存用户消息到数据库失败: {db_error}")
                
                # 流式传输
                if stream:
                    # 设置 SSE 响应头
                    self.set_header('Content-Type', 'text/event-stream; charset=utf-8')
                    self.set_header('Cache-Control', 'no-cache')
                    self.set_header('Connection', 'keep-alive')
                    self.set_header('X-Accel-Buffering', 'no')  # 禁用 Nginx 缓冲
                    
                    # 发送初始消息（包含 conversation_id）
                    initial_data = json.dumps({
                        'type': 'start',
                        'conversation_id': conversation_id
                    }, ensure_ascii=False)
                    self.write(f"data: {initial_data}\n\n")
                    self.flush()
                    
                    # 流式调用 LLM
                    assistant_content = ""
                    try:
                        for chunk in llm.stream(langchain_messages):
                            # 提取内容
                            chunk_content = ""
                            if hasattr(chunk, 'content'):
                                chunk_content = chunk.content
                            elif isinstance(chunk, str):
                                chunk_content = chunk
                            elif isinstance(chunk, dict):
                                chunk_content = chunk.get('content', '')
                            else:
                                chunk_content = str(chunk)
                            
                            if chunk_content:
                                assistant_content += chunk_content
                                
                                # 发送数据块
                                chunk_data = json.dumps({
                                    'type': 'chunk',
                                    'content': chunk_content
                                }, ensure_ascii=False)
                                self.write(f"data: {chunk_data}\n\n")
                                self.flush()
                    except Exception as stream_error:
                        logging.error(f"流式传输错误: {stream_error}", exc_info=True)
                        error_data = json.dumps({
                            'type': 'error',
                            'message': f'流式传输失败: {str(stream_error)}'
                        }, ensure_ascii=False)
                        self.write(f"data: {error_data}\n\n")
                        self.flush()
                    
                    # 发送结束消息
                    end_data = json.dumps({
                        'type': 'end',
                        'conversation_id': conversation_id
                    }, ensure_ascii=False)
                    self.write(f"data: {end_data}\n\n")
                    self.flush()
                    
                    # 保存助手消息到数据库（流式传输完成后，异步执行，不阻塞响应）
                    try:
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
                        logging.warning(f"⚠️ 保存助手消息到数据库失败: {db_error}")
                    
                    # 完成流式响应
                    self.finish()
                else:
                    # 非流式传输（兼容旧版本）
                    response = llm.invoke(langchain_messages)
                    assistant_content = response.content if hasattr(response, 'content') else str(response)
                    
                    # 保存助手消息
                    try:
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

