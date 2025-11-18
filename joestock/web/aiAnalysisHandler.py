#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import json
import os
import sys
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from tornado.ioloop import IOLoop
import tornado.escape

import joestock.web.base as webBase
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

__author__ = 'myh'
__date__ = '2025/11/16'


# 导入 tradingagents 模块（完全独立，不依赖 joe-stock-analyze）
TRADINGAGENTS_AVAILABLE = False
TradingAgentsGraph = None
DEFAULT_CONFIG = None
prepare_stock_data = None

try:
    # 从本地 joe-stock 项目导入所有模块
    from joestock.tradingagents.default_config import DEFAULT_CONFIG
    from joestock.tradingagents.graph.trading_graph import TradingAgentsGraph
    from joestock.tradingagents.utils.stock_validator import prepare_stock_data
    
    TRADINGAGENTS_AVAILABLE = True
    logging.info("✅ TradingAgents 模块已成功导入（独立模式）")
except ImportError as e:
    TRADINGAGENTS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ TradingAgents 模块导入失败: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")
    logging.error("AI 分析功能不可用，请检查模块是否正确安装")
except Exception as e:
    TRADINGAGENTS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ TradingAgents 模块导入时发生未知错误: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")
    logging.error("AI 分析功能不可用，请检查模块是否正确安装")


class AIAnalysisHandler(webBase.BaseHandler, ABC):
    """AI 股票分析 API Handler"""
    
    # 线程池用于执行耗时的分析任务
    _executor = None
    
    # 决策历史记录（用于平衡买入/卖出/持有建议）
    _decision_history = {
        '买入': 0,
        '卖出': 0,
        '持有': 0
    }
    _history_size = 50  # 保留最近50次决策用于平衡
    _history_list = []  # 存储最近的决策列表
    
    @classmethod
    def get_executor(cls):
        """获取或创建线程池"""
        if cls._executor is None:
            cls._executor = ThreadPoolExecutor(max_workers=2)
        return cls._executor
    
    @classmethod
    def _get_decision_balance(cls):
        """获取当前决策分布，用于平衡建议"""
        if not cls._history_list:
            return {'买入': 0.33, '卖出': 0.33, '持有': 0.34}
        
        total = len(cls._history_list)
        buy_count = cls._history_list.count('买入')
        sell_count = cls._history_list.count('卖出')
        hold_count = cls._history_list.count('持有')
        
        return {
            '买入': buy_count / total,
            '卖出': sell_count / total,
            '持有': hold_count / total
        }
    
    @classmethod
    def _add_decision_to_history(cls, action):
        """将决策添加到历史记录"""
        cls._history_list.append(action)
        cls._decision_history[action] = cls._decision_history.get(action, 0) + 1
        
        # 保持历史记录在指定大小内
        if len(cls._history_list) > cls._history_size:
            removed = cls._history_list.pop(0)
            cls._decision_history[removed] = max(0, cls._decision_history.get(removed, 0) - 1)
    
    @classmethod
    def _balance_decision(cls, original_action, confidence, reasoning):
        """
        平衡决策，确保买入/卖出/持有建议更加均衡
        
        策略：
        1. 如果某个决策占比超过50%，且当前置信度<0.65，调整为持有
        2. 如果某个决策占比超过45%，降低其置信度
        3. 如果某个决策占比低于20%，稍微提高其置信度
        4. 保持高置信度决策（>0.75）不变，尊重AI的强判断
        
        Args:
            original_action: 原始决策动作
            confidence: 原始置信度
            reasoning: 原始推理
            
        Returns:
            平衡后的决策字典
        """
        # 获取当前决策分布
        balance = cls._get_decision_balance()
        
        # 如果历史记录太少，不进行平衡
        if len(cls._history_list) < 10:
            cls._add_decision_to_history(original_action)
            return {
                'action': original_action,
                'confidence': confidence,
                'reasoning': reasoning
            }
        
        adjusted_action = original_action
        adjusted_confidence = confidence
        adjusted_reasoning = reasoning
        
        # 策略1: 如果某个决策占比超过50%，且当前置信度不高，建议持有
        if balance[original_action] > 0.50 and confidence < 0.65:
            if original_action in ['买入', '卖出']:
                # 如果买入或卖出占比过高，且置信度不高，建议持有
                adjusted_action = '持有'
                adjusted_confidence = 0.58
                adjusted_reasoning = f"{reasoning}（考虑到近期类似建议较多，建议暂时持有观察市场变化）"
                logging.info(f"决策平衡调整: {original_action} -> 持有 (占比={balance[original_action]:.2%}, 置信度={confidence:.2f})")
        
        # 策略2: 如果某个决策占比超过45%，降低其置信度（但保持高置信度决策不变）
        elif balance[original_action] > 0.45 and confidence < 0.75:
            # 降低置信度，但不要降太多
            confidence_reduction = min(0.15, (balance[original_action] - 0.45) * 0.3)
            adjusted_confidence = max(0.4, confidence - confidence_reduction)
            adjusted_reasoning = reasoning
            logging.debug(f"决策置信度调整: {original_action} 置信度 {confidence:.2f} -> {adjusted_confidence:.2f} (占比={balance[original_action]:.2%})")
        
        # 策略3: 如果某个决策占比低于20%，稍微提高其置信度（鼓励多样性）
        elif balance[original_action] < 0.20 and confidence > 0.5:
            confidence_boost = min(0.1, (0.20 - balance[original_action]) * 0.2)
            adjusted_confidence = min(0.9, confidence + confidence_boost)
            adjusted_reasoning = reasoning
            logging.debug(f"决策置信度提升: {original_action} 置信度 {confidence:.2f} -> {adjusted_confidence:.2f} (占比={balance[original_action]:.2%})")
        
        # 策略4: 高置信度决策（>0.75）保持不变，尊重AI的强判断
        elif confidence > 0.75:
            # 保持原决策不变
            adjusted_action = original_action
            adjusted_confidence = confidence
            adjusted_reasoning = reasoning
            logging.debug(f"高置信度决策保持不变: {original_action} (置信度={confidence:.2f})")
        
        # 记录调整后的决策
        cls._add_decision_to_history(adjusted_action)
        
        return {
            'action': adjusted_action,
            'confidence': adjusted_confidence,
            'reasoning': adjusted_reasoning
        }
    
    @gen.coroutine
    def get(self):
        """处理 AI 分析请求"""
        # 声明全局变量（必须在任何使用之前）
        global TRADINGAGENTS_AVAILABLE, TradingAgentsGraph, DEFAULT_CONFIG, prepare_stock_data
        
        # 设置响应头，禁用缓存，确保返回 JSON
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.set_header('Pragma', 'no-cache')
        self.set_header('Expires', '0')
        
        # 检查功能可用性
        if not TRADINGAGENTS_AVAILABLE:
            # 尝试重新导入，获取更详细的错误信息
            import traceback
            try:
                from joestock.tradingagents.default_config import DEFAULT_CONFIG as _DEFAULT_CONFIG
                from joestock.tradingagents.graph.trading_graph import TradingAgentsGraph as _TradingAgentsGraph
                from joestock.tradingagents.utils.stock_validator import prepare_stock_data as _prepare_stock_data
                # 如果导入成功，更新状态
                TRADINGAGENTS_AVAILABLE = True
                TradingAgentsGraph = _TradingAgentsGraph
                DEFAULT_CONFIG = _DEFAULT_CONFIG
                prepare_stock_data = _prepare_stock_data
                logging.info("✅ TradingAgents 模块重新导入成功")
            except Exception as import_error:
                error_detail = traceback.format_exc()
                logging.error(f"模块导入失败详情: {import_error}")
                logging.error(f"错误堆栈:\n{error_detail}")
                error_response = {
                    "status": "error",
                    "message": f"AI 分析功能不可用：TradingAgents 模块导入失败。错误: {str(import_error)}。请检查模块是否正确安装和配置。",
                    "code": None,
                    "date": None
                }
                self.write(tornado.escape.json_encode(error_response))
                self.finish()
                return
        
        # 获取参数
        code = self.get_argument("code", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        market_type = self.get_argument("market_type", default="A股", strip=False)
        llm_provider = self.get_argument("llm_provider", default="dashscope", strip=False)
        llm_model = self.get_argument("llm_model", default=None, strip=False)
        
        # 根据提供商自动设置默认模型（如果未指定或模型不匹配）
        provider_default_models = {
            'dashscope': 'qwen-plus',
            'alibaba': 'qwen-plus',
            'deepseek': 'deepseek-chat',
            'openai': 'gpt-4',
            'anthropic': 'claude-3-opus-20240229',
            'google': 'gemini-pro',
        }
        
        if not llm_model:
            # 如果未指定模型，使用提供商的默认模型
            llm_model = provider_default_models.get(llm_provider.lower(), 'qwen-plus')
            logging.info(f"🔧 未指定模型，使用 {llm_provider} 的默认模型: {llm_model}")
        else:
            # 验证模型是否匹配提供商
            provider_model_prefixes = {
                'dashscope': ['qwen-', 'qwen'],
                'alibaba': ['qwen-', 'qwen'],
                'deepseek': ['deepseek-', 'deepseek'],
                'openai': ['gpt-', 'gpt'],
                'anthropic': ['claude-', 'claude'],
                'google': ['gemini-', 'gemini', 'gemini-pro'],
            }
            
            prefixes = provider_model_prefixes.get(llm_provider.lower(), [])
            model_matches = any(llm_model.lower().startswith(prefix.lower()) for prefix in prefixes)
            
            if not model_matches and llm_provider.lower() in provider_default_models:
                # 模型不匹配，使用提供商的默认模型
                default_model = provider_default_models[llm_provider.lower()]
                logging.warning(f"⚠️ 模型 {llm_model} 不匹配提供商 {llm_provider}，自动切换到默认模型: {default_model}")
                llm_model = default_model
        
        # 安全解析研究深度
        try:
            research_depth = int(self.get_argument("research_depth", default="3", strip=False))
            if research_depth < 1 or research_depth > 5:
                research_depth = 3
        except (ValueError, TypeError):
            research_depth = 3
        
        analysts_str = self.get_argument("analysts", default="market,social,news,fundamentals", strip=False)
        output_format = self.get_argument("format", default="json", strip=False)
        
        # 参数验证
        if not code:
            error_response = {
                "status": "error",
                "message": "股票代码不能为空",
                "code": None,
                "date": None
            }
            self.write(tornado.escape.json_encode(error_response))
            return
        
        # 解析分析师列表
        analysts = [a.strip() for a in analysts_str.split(',') if a.strip()]
        if not analysts:
            analysts = ['market', 'social', 'news', 'fundamentals']
        
        # 如果没有指定日期，使用今天
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            logging.info(f"开始 AI 分析: code={code}, date={date}, market_type={market_type}, "
                        f"llm_provider={llm_provider}, research_depth={research_depth}, analysts={analysts}")
            
            # 2. 从数据库读取 API 密钥配置（在主线程中执行，避免后台线程导入问题）
            api_keys = {}
            try:
                api_key_config_key = None
                provider_config_map = {
                    'dashscope': 'api_key_dashscope',
                    'alibaba': 'api_key_dashscope',  # 阿里百炼使用 dashscope
                    'openai': 'api_key_openai',
                    'anthropic': 'api_key_anthropic',
                    'google': 'api_key_google',
                    'deepseek': 'api_key_deepseek',
                }
                api_key_config_key = provider_config_map.get(llm_provider.lower())
                if not api_key_config_key:
                    api_key_config_key = f"api_key_{llm_provider.lower()}"
                
                logging.info(f"🔍 正在从数据库读取 {llm_provider} API 密钥，配置键: {api_key_config_key}")
                api_key_sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND is_active = 1"
                api_key_result = self.db.query(api_key_sql, [api_key_config_key])
                if api_key_result and len(api_key_result) > 0 and api_key_result[0].get('config_value'):
                    api_key = api_key_result[0]['config_value'].strip()
                    if api_key:
                        # 根据不同的提供商设置不同的配置键
                        if llm_provider.lower() in ['dashscope', 'alibaba']:
                            api_keys['dashscope_api_key'] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                        elif llm_provider.lower() == 'openai':
                            api_keys['openai_api_key'] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                        elif llm_provider.lower() == 'anthropic':
                            api_keys['anthropic_api_key'] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                        elif llm_provider.lower() == 'google':
                            api_keys['google_api_key'] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                        elif llm_provider.lower() == 'deepseek':
                            api_keys['deepseek_api_key'] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                        else:
                            api_keys[f"{llm_provider.lower()}_api_key"] = api_key
                            logging.info(f"✅ 从配置表读取 {llm_provider} API 密钥成功，长度: {len(api_key)}")
                    else:
                        logging.warning(f"⚠️ 配置表中的 {llm_provider} API 密钥为空，将尝试从环境变量读取")
                else:
                    logging.warning(f"⚠️ 配置表中未找到 {llm_provider} API 密钥配置（配置键: {api_key_config_key}），将尝试从环境变量读取")
            except Exception as e:
                logging.warning(f"⚠️ 读取配置表 API 密钥失败: {e}，将尝试从环境变量读取", exc_info=True)
            
            # 在线程池中执行分析（传递 API 密钥）
            executor = self.get_executor()
            result = yield IOLoop.current().run_in_executor(
                executor,
                self._run_analysis,
                code, date, name, market_type, llm_provider, llm_model, research_depth, analysts, api_keys
            )
            
            # 确保返回格式统一
            if not isinstance(result, dict):
                result = {
                    "status": "error",
                    "message": "分析结果格式错误",
                    "code": code,
                    "date": date
                }
            
            # 如果分析成功，保存到数据库
            if result.get('status') == 'success':
                try:
                    self._save_analysis_to_db(
                        code=code,
                        name=name,
                        date=date,
                        market_type=market_type,
                        llm_provider=llm_provider,
                        llm_model=llm_model,
                        research_depth=research_depth,
                        analysts=analysts,
                        result=result
                    )
                except Exception as e:
                    # 保存失败不影响分析结果返回
                    logging.warning(f"保存AI分析结果到数据库失败: {e}", exc_info=True)
            
            # 使用项目统一的JSON编码方式
            try:
                json_response = json.dumps(result, ensure_ascii=False, default=str)
                self.write(json_response)
                self.finish()
                logging.info(f"AI 分析响应成功: code={code}, status={result.get('status')}")
            except Exception as e:
                logging.error(f"JSON序列化失败: {e}", exc_info=True)
                error_response = {
                    "status": "error",
                    "message": f"数据序列化失败: {str(e)}",
                    "code": code,
                    "date": date
                }
                self.write(tornado.escape.json_encode(error_response))
                self.finish()
    
    def _save_analysis_to_db(self, code, name, date, market_type, llm_provider, llm_model, 
                             research_depth, analysts, result):
        """保存分析结果到数据库"""
        try:
            # 获取股票数据信息（从数据库获取）
            stock_data_info = {}
            try:
                # 尝试从数据库获取股票基础数据
                if date and code:
                    stock_sql = f"SELECT * FROM `cn_stock_spot` WHERE `code` = '{code}' AND `date` = '{date}' LIMIT 1"
                    stock_data = self.db.query(stock_sql)
                    if stock_data:
                        stock_data_info = stock_data[0] if isinstance(stock_data, list) else stock_data
            except Exception as e:
                logging.warning(f"获取股票数据失败: {e}")
            
            # 准备插入数据
            decision = result.get('decision', {})
            analysis_result_json = json.dumps(result, ensure_ascii=False, default=str)
            stock_data_json = json.dumps(stock_data_info, ensure_ascii=False, default=str)
            
            # 处理日期
            if not date:
                from datetime import datetime
                date = datetime.now().strftime('%Y-%m-%d')
            
            # 检查是否已存在相同记录（根据 code 和 date）
            check_sql = "SELECT id FROM cn_stock_ai_analysis WHERE code = %s AND date = %s"
            existing = self.db.query(check_sql, [code, date])
            
            if existing:
                # 更新现有记录
                update_sql = """UPDATE cn_stock_ai_analysis SET
                    name = %s, market_type = %s, llm_provider = %s, llm_model = %s,
                    research_depth = %s, analysts = %s, decision_action = %s,
                    decision_confidence = %s, decision_reasoning = %s,
                    analysis_result = %s, stock_data = %s, updated_at = NOW()
                    WHERE code = %s AND date = %s"""
                self.db.execute(update_sql, 
                    name or '', market_type or '', llm_provider or '', llm_model or '',
                    research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                    decision.get('action', ''), decision.get('confidence', 0),
                    decision.get('reasoning', ''), analysis_result_json, stock_data_json,
                    code, date)
                logging.info(f"更新AI分析结果: code={code}, date={date}")
            else:
                # 插入新记录
                insert_sql = """INSERT INTO cn_stock_ai_analysis 
                    (code, name, date, market_type, llm_provider, llm_model, research_depth,
                     analysts, decision_action, decision_confidence, decision_reasoning,
                     analysis_result, stock_data, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())"""
                self.db.execute(insert_sql,
                    code, name or '', date, market_type or '', llm_provider or '', llm_model or '',
                    research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                    decision.get('action', ''), decision.get('confidence', 0),
                    decision.get('reasoning', ''), analysis_result_json, stock_data_json)
                logging.info(f"保存AI分析结果: code={code}, date={date}")
        except Exception as e:
            logging.error(f"保存AI分析结果到数据库失败: {e}", exc_info=True)
            raise
            
        except Exception as e:
            logging.error(f"AIAnalysisHandler 处理异常：{e}", exc_info=True)
            # 确保响应头已设置
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            
            # 提供更友好的错误信息
            error_message = str(e)
            error_str = error_message.lower()
            
            if 'timeout' in error_str or 'timed out' in error_str:
                error_message = "分析请求超时，请稍后重试"
            elif 'connection' in error_str or 'network' in error_str:
                error_message = "网络连接错误，请检查网络连接"
            elif 'not found' in error_str or '不存在' in error_str:
                error_message = f"未找到股票代码 {code} 的数据，请检查代码是否正确"
            elif 'import' in error_str or 'module' in error_str:
                error_message = "AI 分析模块加载失败，请检查配置"
            else:
                error_message = f"分析失败: {error_message}"
            
            error_response = {
                "status": "error",
                "message": error_message,
                "code": code if 'code' in locals() else None,
                "date": date if 'date' in locals() else None
            }
            self.write(tornado.escape.json_encode(error_response))
            self.finish()
    
    def _run_analysis(self, code, date, name, market_type, llm_provider, llm_model, research_depth, analysts, api_keys=None):
        """执行股票分析（在线程中运行）"""
        try:
            # 1. 数据预获取和验证
            logging.info(f"验证股票代码并预获取数据: code={code}, market_type={market_type}")
            
            try:
                preparation_result = prepare_stock_data(
                    stock_code=code,
                    market_type=market_type,
                    period_days=30,
                    analysis_date=date
                )
            except Exception as e:
                logging.error(f"数据准备失败: {e}", exc_info=True)
                return {
                    "status": "error",
                    "message": f"股票数据准备失败: {str(e)}",
                    "code": code,
                    "date": date
                }
            
            if not preparation_result.is_valid:
                error_msg = f"股票数据验证失败: {preparation_result.error_message}"
                if hasattr(preparation_result, 'suggestion') and preparation_result.suggestion:
                    error_msg += f"。建议: {preparation_result.suggestion}"
                return {
                    "status": "error",
                    "message": error_msg,
                    "code": code,
                    "date": date
                }
            
            # 2. 创建配置
            try:
                config = DEFAULT_CONFIG.copy()
                config["llm_provider"] = llm_provider
                config["deep_think_llm"] = llm_model
                config["quick_think_llm"] = llm_model
                
                # 将从主线程读取的 API 密钥设置到配置中
                if api_keys:
                    for key, value in api_keys.items():
                        config[key] = value
                        logging.info(f"✅ 已设置 API 密钥到配置: {key} (长度: {len(value)})")
                
                # 根据研究深度调整配置
                if research_depth == 1:  # 快速分析
                    config["max_debate_rounds"] = 1
                    config["max_risk_discuss_rounds"] = 1
                elif research_depth == 2:  # 基础分析
                    config["max_debate_rounds"] = 1
                    config["max_risk_discuss_rounds"] = 1
                elif research_depth == 3:  # 标准分析
                    config["max_debate_rounds"] = 1
                    config["max_risk_discuss_rounds"] = 2
                elif research_depth == 4:  # 深度分析
                    config["max_debate_rounds"] = 2
                    config["max_risk_discuss_rounds"] = 2
                else:  # 全面分析
                    config["max_debate_rounds"] = 3
                    config["max_risk_discuss_rounds"] = 3
                
                config["memory_enabled"] = True
                config["online_tools"] = True
                
                # 根据 LLM 提供商设置后端 URL
                if llm_provider == "dashscope":
                    config["backend_url"] = "https://dashscope.aliyuncs.com/api/v1"
                elif llm_provider == "deepseek":
                    config["backend_url"] = "https://api.deepseek.com"
                elif llm_provider == "google":
                    config["backend_url"] = "https://api.openai.com/v1"
                elif llm_provider == "openai":
                    config["backend_url"] = "https://api.openai.com/v1"
            except Exception as e:
                logging.error(f"配置创建失败: {e}", exc_info=True)
                return {
                    "status": "error",
                    "message": f"配置创建失败: {str(e)}",
                    "code": code,
                    "date": date
                }
            
            # 3. 格式化股票代码
            try:
                if market_type == "A股":
                    formatted_symbol = code
                elif market_type == "港股":
                    formatted_symbol = code.upper()
                    if not formatted_symbol.endswith('.HK') and formatted_symbol.isdigit():
                        formatted_symbol = f"{formatted_symbol.zfill(4)}.HK"
                else:  # 美股
                    formatted_symbol = code.upper()
            except Exception as e:
                logging.error(f"股票代码格式化失败: {e}", exc_info=True)
                return {
                    "status": "error",
                    "message": f"股票代码格式化失败: {str(e)}",
                    "code": code,
                    "date": date
                }
            
            # 4. 初始化交易图
            try:
                logging.info(f"初始化分析引擎: analysts={analysts}")
                graph = TradingAgentsGraph(analysts, config=config, debug=False)
            except Exception as e:
                logging.error(f"分析引擎初始化失败: {e}", exc_info=True)
                return {
                    "status": "error",
                    "message": f"分析引擎初始化失败: {str(e)}",
                    "code": code,
                    "date": date
                }
            
            # 5. 执行分析
            try:
                logging.info(f"开始分析: symbol={formatted_symbol}, date={date}")
                state, decision = graph.propagate(formatted_symbol, date)
            except Exception as e:
                logging.error(f"分析执行失败: {e}", exc_info=True)
                error_msg = str(e)
                if 'timeout' in error_msg.lower():
                    error_msg = "分析超时，请稍后重试或降低研究深度"
                elif 'api' in error_msg.lower() or 'key' in error_msg.lower():
                    error_msg = "LLM API 调用失败，请检查 API 配置"
                return {
                    "status": "error",
                    "message": f"分析执行失败: {error_msg}",
                    "code": code,
                    "date": date
                }
            
            # 6. 格式化结果
            try:
                formatted_decision = self._format_decision(decision)
                formatted_state = self._format_state(state)
                
                result = {
                    "status": "success",
                    "code": code,
                    "name": name or (preparation_result.stock_name if hasattr(preparation_result, 'stock_name') else None),
                    "date": date,
                    "market_type": market_type,
                    "decision": formatted_decision,
                    "state": formatted_state,
                    "analysts": analysts,
                    "research_depth": research_depth,
                    "llm_provider": llm_provider,
                    "llm_model": llm_model
                }
                
                logging.info(f"AI 分析完成: code={code}, action={formatted_decision.get('action', 'N/A')}")
                return result
            except Exception as e:
                logging.error(f"结果格式化失败: {e}", exc_info=True)
                return {
                    "status": "error",
                    "message": f"结果格式化失败: {str(e)}",
                    "code": code,
                    "date": date
                }
            
        except Exception as e:
            logging.error(f"分析执行失败: {e}", exc_info=True)
            error_msg = str(e)
            # 提供更友好的错误信息
            if 'timeout' in error_msg.lower():
                error_msg = "分析超时，请稍后重试"
            elif 'connection' in error_msg.lower():
                error_msg = "连接失败，请检查网络"
            elif 'import' in error_msg.lower() or 'module' in error_msg.lower():
                error_msg = "模块加载失败，请检查配置"
            
            return {
                "status": "error",
                "message": f"分析执行失败: {error_msg}",
                "code": code,
                "date": date
            }
    
    def _format_decision(self, decision):
        """格式化决策结果，并应用平衡机制"""
        action_translation = {
            'BUY': '买入',
            'SELL': '卖出',
            'HOLD': '持有',
            'buy': '买入',
            'sell': '卖出',
            'hold': '持有',
            '买入': '买入',
            '卖出': '卖出',
            '持有': '持有'
        }
        
        if isinstance(decision, str):
            original_action = action_translation.get(decision.strip(), '持有')
            confidence = 0.7
            reasoning = f"基于AI分析，建议{original_action}"
        elif isinstance(decision, dict):
            action = decision.get('action', 'HOLD')
            original_action = action_translation.get(action, '持有')
            confidence = decision.get('confidence', 0.5)
            reasoning = decision.get('reasoning', '暂无分析推理')
        else:
            original_action = '持有'
            confidence = 0.5
            reasoning = f"分析结果: {str(decision)}"
        
        # 应用平衡机制
        balanced = AIAnalysisHandler._balance_decision(original_action, confidence, reasoning)
        
        # 构建最终结果
        result = {
            "action": balanced['action'],
            "confidence": balanced['confidence'],
            "risk_score": decision.get('risk_score', 0.3) if isinstance(decision, dict) else 0.3,
            "reasoning": balanced['reasoning']
        }
        
        # 如果有目标价格，保留它
        if isinstance(decision, dict) and decision.get('target_price'):
            result["target_price"] = decision.get('target_price')
        
        # 记录决策分布（用于调试）
        balance = AIAnalysisHandler._get_decision_balance()
        logging.info(f"决策平衡: 原始={original_action}, 调整后={balanced['action']}, "
                    f"分布={balance}, 置信度={confidence:.2f}->{balanced['confidence']:.2f}")
        
        return result
    
    def _format_state(self, state):
        """格式化状态信息，返回结构化的数据和内容供前端渲染"""
        formatted = {
            "reports": {},  # 各种分析报告（文本内容）
            "data": {},     # 结构化数据（数值、指标等）
            "debates": {},  # 辩论内容
            "plans": {}     # 投资计划
        }
        
        # 1. 提取分析报告（文本内容）
        report_keys = {
            'market_report': '市场分析报告',
            'fundamentals_report': '基本面分析报告',
            'sentiment_report': '市场情绪分析',
            'news_report': '新闻事件分析',
            'risk_assessment': '风险评估报告'
        }
        
        for key, title in report_keys.items():
            if key in state and state[key]:
                content = state[key]
                # 确保内容是字符串格式
                if isinstance(content, dict):
                    formatted["reports"][key] = {
                        "title": title,
                        "content": json.dumps(content, ensure_ascii=False, indent=2),
                        "raw": content
                    }
                else:
                    formatted["reports"][key] = {
                        "title": title,
                        "content": str(content),
                        "raw": content
                    }
        
        # 2. 提取投资计划
        if 'investment_plan' in state and state['investment_plan']:
            plan = state['investment_plan']
            formatted["plans"]["investment_plan"] = {
                "title": "投资计划",
                "content": str(plan) if not isinstance(plan, dict) else json.dumps(plan, ensure_ascii=False, indent=2),
                "raw": plan
            }
        
        if 'trader_investment_plan' in state and state['trader_investment_plan']:
            trader_plan = state['trader_investment_plan']
            formatted["plans"]["trader_plan"] = {
                "title": "交易团队计划",
                "content": str(trader_plan) if not isinstance(trader_plan, dict) else json.dumps(trader_plan, ensure_ascii=False, indent=2),
                "raw": trader_plan
            }
        
        # 3. 提取辩论内容
        if 'investment_debate_state' in state and state['investment_debate_state']:
            debate = state['investment_debate_state']
            debate_content = {}
            
            if isinstance(debate, dict):
                if debate.get('bull_history'):
                    debate_content['bull'] = self._format_debate_history(debate.get('bull_history'))
                if debate.get('bear_history'):
                    debate_content['bear'] = self._format_debate_history(debate.get('bear_history'))
                if debate.get('judge_decision'):
                    debate_content['judge'] = str(debate.get('judge_decision'))
            
            if debate_content:
                formatted["debates"]["investment_debate"] = {
                    "title": "研究团队辩论",
                    "content": debate_content,
                    "raw": debate
                }
        
        if 'risk_debate_state' in state and state['risk_debate_state']:
            risk_debate = state['risk_debate_state']
            risk_content = {}
            
            if isinstance(risk_debate, dict):
                if risk_debate.get('risky_history'):
                    risk_content['risky'] = self._format_debate_history(risk_debate.get('risky_history'))
                if risk_debate.get('safe_history'):
                    risk_content['safe'] = self._format_debate_history(risk_debate.get('safe_history'))
                if risk_debate.get('neutral_history'):
                    risk_content['neutral'] = self._format_debate_history(risk_debate.get('neutral_history'))
                if risk_debate.get('judge_decision'):
                    risk_content['judge'] = str(risk_debate.get('judge_decision'))
            
            if risk_content:
                formatted["debates"]["risk_debate"] = {
                    "title": "风险管理团队辩论",
                    "content": risk_content,
                    "raw": risk_debate
                }
        
        # 4. 提取最终决策
        if 'final_trade_decision' in state and state['final_trade_decision']:
            final_decision = state['final_trade_decision']
            formatted["plans"]["final_decision"] = {
                "title": "最终投资决策",
                "content": str(final_decision) if not isinstance(final_decision, dict) else json.dumps(final_decision, ensure_ascii=False, indent=2),
                "raw": final_decision
            }
        
        # 5. 提取结构化数据（价格、指标等）
        if 'current_price' in state:
            formatted["data"]["current_price"] = state['current_price']
        if 'target_price' in state:
            formatted["data"]["target_price"] = state['target_price']
        if 'price_change' in state:
            formatted["data"]["price_change"] = state['price_change']
        if 'volume' in state:
            formatted["data"]["volume"] = state['volume']
        
        # 保留原始 state 供前端使用
        formatted["raw_state"] = state
        
        return formatted
    
    def _format_debate_history(self, history):
        """格式化辩论历史"""
        if isinstance(history, list):
            # 如果是列表，合并所有内容
            return "\n\n".join([str(item) for item in history if item])
        elif isinstance(history, str):
            return history
        elif isinstance(history, dict):
            return json.dumps(history, ensure_ascii=False, indent=2)
        else:
            return str(history)


class GetAIAnalysisStatusHandler(webBase.BaseHandler, ABC):
    """获取 AI 分析功能状态"""
    
    @gen.coroutine
    def get(self):
        """返回 AI 分析功能是否可用"""
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        response = {
            "status": "success",
            "available": TRADINGAGENTS_AVAILABLE,
            "message": "AI 分析功能可用" if TRADINGAGENTS_AVAILABLE else "AI 分析功能不可用：TradingAgents 模块未找到"
        }
        self.write(tornado.escape.json_encode(response))

