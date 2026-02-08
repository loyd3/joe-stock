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
import time
import threading
from collections import OrderedDict

import joestock.web.base as webBase
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

__author__ = 'joe'
__date__ = '2025/11/16'


# 导入 tradingagents 模块（AI 分析统一使用 tradingagents）
AIANALYSIS_AVAILABLE = False
AnalysisWorkflow = None
TradingAgentsGraph = None  # 向后兼容别名
DEFAULT_CONFIG = None
prepare_stock_data = None

try:
    # 从 tradingagents 导入（统一模块）
    from joestock.tradingagents.default_config import DEFAULT_CONFIG
    from joestock.tradingagents.graph import AnalysisWorkflow, TradingAgentsGraph
    from joestock.tradingagents.utils.stock_validator import prepare_stock_data
    
    AIANALYSIS_AVAILABLE = True
    logging.info("✅ AIAnalysis 模块已成功导入（使用 tradingagents）")
except ImportError as e:
    AIANALYSIS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ AIAnalysis 模块导入失败: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")
    logging.error("AI 分析功能不可用，请检查 tradingagents 模块是否正确安装")
except Exception as e:
    AIANALYSIS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ AIAnalysis 模块导入时发生未知错误: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")
    logging.error("AI 分析功能不可用，请检查模块是否正确安装")


def _sync_ai_result_to_stock_tracking(db, code, name, analysis_date, decision=None,
                                      current_price=None, market_report=None, fundamentals_report=None,
                                      sentiment_report=None, news_report=None):
    """将 AI 分析结果同步到 stock_tracking_analysis（供股票追踪每日分析使用）。"""
    if not decision:
        return
    action = (decision.get('action') or '').strip()
    buy_signal = 1 if action == '买入' else 0
    sell_signal = 1 if action == '卖出' else 0
    hold_signal = 1 if action == '持有' else 0
    confidence = decision.get('confidence')
    reasoning = decision.get('reasoning', '')
    target_price = decision.get('target_price')
    risk_score = decision.get('risk_score')
    if risk_score is not None:
        try:
            rs = float(risk_score)
            risk_level = 'high' if rs > 0.6 else ('medium' if rs > 0.3 else 'low')
        except (TypeError, ValueError):
            risk_level = 'medium'
    else:
        risk_level = 'medium'
    rows = db.query(
        "SELECT id, user_id FROM stock_tracking WHERE code = %s AND is_active = 1",
        code
    )
    if not rows:
        return
    for row in rows:
        tracking_id = row.get('id')
        user_id = row.get('user_id')
        try:
            db.execute("""
                INSERT INTO stock_tracking_analysis
                (tracking_id, user_id, code, name, analysis_date, current_price,
                 buy_signal, sell_signal, hold_signal, target_price, confidence, risk_level,
                 decision, reasoning, market_report, fundamentals_report, sentiment_report, news_report,
                 analysis_status, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'completed', NOW(), NOW())
                ON DUPLICATE KEY UPDATE
                current_price = VALUES(current_price), buy_signal = VALUES(buy_signal),
                sell_signal = VALUES(sell_signal), hold_signal = VALUES(hold_signal),
                target_price = VALUES(target_price), confidence = VALUES(confidence),
                risk_level = VALUES(risk_level), decision = VALUES(decision), reasoning = VALUES(reasoning),
                market_report = VALUES(market_report), fundamentals_report = VALUES(fundamentals_report),
                sentiment_report = VALUES(sentiment_report), news_report = VALUES(news_report),
                analysis_status = 'completed', updated_at = NOW()
            """, tracking_id, user_id, code, name or '', analysis_date, current_price,
                buy_signal, sell_signal, hold_signal, target_price, confidence, risk_level,
                action or 'hold', reasoning or '', market_report or '', fundamentals_report or '',
                sentiment_report or '', news_report or '')
            logging.info(f"已同步追踪分析: tracking_id={tracking_id}, code={code}, date={analysis_date}")
        except Exception as e:
            logging.warning(f"写入 stock_tracking_analysis 失败: {e}")


class AIAnalysisHandler(webBase.BaseHandler, ABC):
    """AI 股票分析 API Handler"""
    
    # 线程池用于执行耗时的分析任务
    _executor = None
    # 简单的图实例缓存（避免频繁初始化带来的开销）
    _graph_cache = OrderedDict()
    _graph_cache_lock = threading.Lock()
    _api_key_cache = {}
    _api_key_cache_lock = threading.Lock()
    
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
            try:
                cpu = os.cpu_count() or 2
            except Exception:
                cpu = 2
            # 合理放大线程池以支持并发分析请求，但限制最大值
            max_workers = min(8, max(2, cpu * 2))
            cls._executor = ThreadPoolExecutor(max_workers=max_workers)
            logging.info(f"线程池创建: max_workers={max_workers}")
        return cls._executor

    @classmethod
    def _get_cached_graph(cls, analysts, config, max_cache=4):
        """尝试返回缓存的 AnalysisWorkflow 实例（线程安全）。
        注意：若 AnalysisWorkflow 不是线程安全的，该缓存可能需要关闭。"""
        try:
            # 构建简化的缓存键，仅基于分析器列表和主要配置字段
            key = (
                tuple(sorted(analysts)),
                config.get('llm_provider'),
                config.get('deep_think_llm'),
                config.get('quick_think_llm'),
                bool(config.get('enable_parallel_analysts')),
                bool(config.get('enable_parallel_data_fetch')),
                bool(config.get('online_tools'))
            )

            with cls._graph_cache_lock:
                # 如果已缓存并且实例没有被显式标记为不可用，返回缓存
                entry = cls._graph_cache.get(key)
                if entry:
                    # 更新到最近使用
                    cls._graph_cache.move_to_end(key)
                    logging.debug("使用缓存的 AnalysisWorkflow 实例")
                    return entry

            # 未缓存：创建并缓存（在调用方线程中创建）
            graph = AnalysisWorkflow(analysts=analysts, config=config, debug=False)

            with cls._graph_cache_lock:
                cls._graph_cache[key] = graph
                # 限制缓存大小
                while len(cls._graph_cache) > max_cache:
                    cls._graph_cache.popitem(last=False)

            logging.info("已创建并缓存新的 AnalysisWorkflow 实例")
            return graph
        except Exception:
            # 如果缓存或创建失败，退回为直接创建（不缓存）
            logging.debug("创建缓存图失败，退回到直接创建实例", exc_info=True)
            return AnalysisWorkflow(analysts=analysts, config=config, debug=False)
    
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
        global AIANALYSIS_AVAILABLE, AnalysisWorkflow, TradingAgentsGraph, DEFAULT_CONFIG, prepare_stock_data
        
        # 设置响应头，禁用缓存，确保返回 JSON
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.set_header('Pragma', 'no-cache')
        self.set_header('Expires', '0')
        
        # 检查功能可用性
        if not AIANALYSIS_AVAILABLE:
            # 尝试重新导入，获取更详细的错误信息
            import traceback
            try:
                # 从 tradingagents 导入
                from joestock.tradingagents.default_config import DEFAULT_CONFIG as _DEFAULT_CONFIG
                from joestock.tradingagents.graph import AnalysisWorkflow as _AnalysisWorkflow, TradingAgentsGraph as _TradingAgentsGraph
                from joestock.tradingagents.utils.stock_validator import prepare_stock_data as _prepare_stock_data
                # 如果导入成功，更新状态（global 已在函数开头声明）
                AIANALYSIS_AVAILABLE = True
                AnalysisWorkflow = _AnalysisWorkflow
                TradingAgentsGraph = _TradingAgentsGraph
                DEFAULT_CONFIG = _DEFAULT_CONFIG
                prepare_stock_data = _prepare_stock_data
                logging.info("✅ AIAnalysis 模块重新导入成功")
            except Exception as import_error:
                error_detail = traceback.format_exc()
                logging.error(f"AIAnalysis 模块导入失败详情: {import_error}")
                logging.error(f"错误堆栈:\n{error_detail}")
                error_response = {
                    "status": "error",
                    "message": f"AI 分析功能不可用：tradingagents 模块导入失败。错误: {str(import_error)}。请检查 tradingagents 模块是否正确安装和配置。",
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
        llm_provider = self.get_argument("llm_provider", default="deepseek", strip=False)
        llm_model = self.get_argument("llm_model", default=None, strip=False)
        use_cache = self.get_argument("use_cache", default="true", strip=False).lower() == "true"
        
        # 根据提供商自动设置默认模型（如果未指定或模型不匹配）
        provider_default_models = {
            'dashscope': 'qwen-plus',
            'alibaba': 'qwen-plus',
            'deepseek': 'deepseek-chat',
            'ollama': 'qwen3:30b',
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
                'ollama': ['qwen3', 'qwen2', 'qwen2.5', 'llama', 'mistral', 'deepseek-r1'],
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
        
        # 安全解析研究深度（只支持1-3级）
        try:
            research_depth = int(self.get_argument("research_depth", default="3", strip=False))
            if research_depth < 1 or research_depth > 3:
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
        
        # 尝试从 Supermemory 获取股票上下文（用于增强AI分析）
        stock_context = ""
        try:
            from joestock.lib.storage.supermemory_integration_helper import get_stock_context_for_ai
            stock_context = get_stock_context_for_ai(
                code=code,
                query=f"{code} 股票的技术指标、基本面和投资建议",
                limit=5
            )
            if stock_context:
                logging.info(f"✅ 从 Supermemory 获取到 {code} 的上下文信息（{len(stock_context)} 字符）")
        except Exception as ctx_error:
            logging.debug(f"获取股票上下文失败（非关键）: {ctx_error}")
        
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
                
                # 获取用户ID
                from joestock.web.user_utils import get_user_id_from_session
                user_id = get_user_id_from_session(self)
                cache_key = (llm_provider.lower(), user_id if user_id else None)
                cached = None
                with AIAnalysisHandler._api_key_cache_lock:
                    cached = AIAnalysisHandler._api_key_cache.get(cache_key)
                if cached:
                    api_keys.update(cached)
                else:
                    env_map = {
                        'dashscope': 'DASHSCOPE_API_KEY',
                        'alibaba': 'DASHSCOPE_API_KEY',
                        'openai': 'OPENAI_API_KEY',
                        'anthropic': 'ANTHROPIC_API_KEY',
                        'google': 'GOOGLE_API_KEY',
                        'deepseek': 'DEEPSEEK_API_KEY',
                    }
                    env_key = env_map.get(llm_provider.lower())
                    env_val = os.environ.get(env_key) if env_key else None
                    if env_val:
                        if llm_provider.lower() in ['dashscope', 'alibaba']:
                            api_keys['dashscope_api_key'] = env_val
                        elif llm_provider.lower() == 'openai':
                            api_keys['openai_api_key'] = env_val
                        elif llm_provider.lower() == 'anthropic':
                            api_keys['anthropic_api_key'] = env_val
                        elif llm_provider.lower() == 'google':
                            api_keys['google_api_key'] = env_val
                        elif llm_provider.lower() == 'deepseek':
                            api_keys['deepseek_api_key'] = env_val
                        else:
                            api_keys[f"{llm_provider.lower()}_api_key"] = env_val
                        with AIAnalysisHandler._api_key_cache_lock:
                            AIAnalysisHandler._api_key_cache[cache_key] = api_keys.copy()
                    else:
                        if user_id:
                            api_key_sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND user_id = %s AND is_active = 1"
                            api_key_result = self.db.query(api_key_sql, api_key_config_key, user_id)
                        else:
                            api_key_sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND user_id IS NULL AND is_active = 1"
                            api_key_result = self.db.query(api_key_sql, api_key_config_key)
                        if api_key_result and len(api_key_result) > 0 and api_key_result[0].get('config_value'):
                            api_key = api_key_result[0]['config_value'].strip()
                            if api_key:
                                if llm_provider.lower() in ['dashscope', 'alibaba']:
                                    api_keys['dashscope_api_key'] = api_key
                                elif llm_provider.lower() == 'openai':
                                    api_keys['openai_api_key'] = api_key
                                elif llm_provider.lower() == 'anthropic':
                                    api_keys['anthropic_api_key'] = api_key
                                elif llm_provider.lower() == 'google':
                                    api_keys['google_api_key'] = api_key
                                elif llm_provider.lower() == 'deepseek':
                                    api_keys['deepseek_api_key'] = api_key
                                else:
                                    api_keys[f"{llm_provider.lower()}_api_key"] = api_key
                                if env_key:
                                    os.environ[env_key] = api_key
                                with AIAnalysisHandler._api_key_cache_lock:
                                    AIAnalysisHandler._api_key_cache[cache_key] = api_keys.copy()
            except Exception as e:
                logging.warning(f"⚠️ 读取配置表 API 密钥失败: {e}，将尝试从环境变量读取", exc_info=True)
            
            # 3. 从数据库读取 Tushare Token 并设置到环境变量
            try:
                if 'TUSHARE_TOKEN' not in os.environ:
                    tushare_token_sql = "SELECT config_value FROM ai_config WHERE config_key = 'tushare_token' AND is_active = 1"
                    tushare_token_result = self.db.query(tushare_token_sql)
                    if tushare_token_result and len(tushare_token_result) > 0 and tushare_token_result[0].get('config_value'):
                        tushare_token = tushare_token_result[0]['config_value'].strip()
                        if tushare_token:
                            os.environ['TUSHARE_TOKEN'] = tushare_token
            except Exception as e:
                logging.warning(f"⚠️ 读取配置表 Tushare Token 失败: {e}，将尝试从环境变量读取", exc_info=True)
            
            # 检查缓存：如果已存在相同股票和日期的分析结果，直接返回
            if use_cache:
                cached_result = self._get_cached_analysis(code, date)
                if cached_result:
                    logging.info(f"使用缓存的分析结果: code={code}, date={date}")
                    json_response = json.dumps(cached_result, ensure_ascii=False, default=str)
                    self.write(json_response)
                    self.finish()
                    return
            
            # 在线程池中执行分析（传递 API 密钥）
            executor = self.get_executor()
            # 超时控制：默认不限制；如提供正数timeout_sec则启用
            try:
                try:
                    timeout_sec = int(self.get_argument("timeout_sec", default="0", strip=False))
                except (ValueError, TypeError):
                    timeout_sec = 0
                future = IOLoop.current().run_in_executor(
                    executor,
                    self._run_analysis,
                    code, date, name, market_type, llm_provider, llm_model, research_depth, analysts, api_keys, user_id
                )
                if timeout_sec and timeout_sec > 0:
                    result = yield gen.with_timeout(IOLoop.current().time() + timeout_sec, future)
                else:
                    result = yield future
            except gen.TimeoutError:
                logging.error(f"AI分析超时: code={code}, timeout={timeout_sec}s")
                result = {
                    "status": "error",
                    "message": f"分析超时（>{timeout_sec}s），请降低分析深度或稍后重试",
                    "code": code,
                    "date": date
                }
            
            # 确保返回格式统一
            if not isinstance(result, dict):
                result = {
                    "status": "error",
                    "message": "分析结果格式错误",
                    "code": code,
                    "date": date
                }
            
            # 如果分析成功，异步保存到数据库以加快响应速度（不阻塞返回）
            if result.get('status') == 'success':
                try:
                    executor = self.get_executor()
                    IOLoop.current().run_in_executor(
                        executor,
                        self._save_analysis_to_db,
                        code, name, date, market_type, llm_provider, llm_model, research_depth, analysts, result
                    )
                    logging.info("已调度异步保存AI分析结果到数据库（后台执行）")
                except Exception as e:
                    # 调度失败不影响结果返回
                    logging.warning(f"异步保存AI分析结果调度失败: {e}", exc_info=True)
            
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
                error_message = f"未找到股票代码 {code if 'code' in locals() else '未知'} 的数据，请检查代码是否正确"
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
    
    def _get_cached_analysis(self, code, date):
        """从数据库获取缓存的分析结果"""
        try:
            if not date:
                from datetime import datetime
                date = datetime.now().strftime('%Y-%m-%d')
            
            # 查询最近的分析结果（按更新时间排序，取最新的）
            # 优先从分字段读取，如果字段为空则从 analysis_result 读取
            cache_sql = """SELECT analysis_result, decision_action, decision_confidence, decision_risk_score,
                          decision_target_price, decision_reasoning, market_report, fundamentals_report,
                          sentiment_report, news_report, risk_assessment, investment_plan,
                          trader_investment_plan, final_trade_decision, created_at, updated_at
                          FROM cn_stock_ai_analysis 
                          WHERE code = %s AND date = %s 
                          ORDER BY updated_at DESC LIMIT 1"""
            cached = self.db.query(cache_sql, code, date)
            
            if cached and len(cached) > 0:
                cached_data = cached[0]
                
                # 尝试从分字段重建分析结果
                result = None
                
                # 检查是否有分字段数据
                has_separate_fields = (
                    cached_data.get('market_report') or 
                    cached_data.get('fundamentals_report') or
                    cached_data.get('decision_risk_score') is not None
                )
                
                if has_separate_fields:
                    # 从分字段重建结果
                    result = {
                        'status': 'success',
                        'code': code,
                        'date': date,
                        'decision': {
                            'action': cached_data.get('decision_action', ''),
                            'confidence': float(cached_data.get('decision_confidence', 0)) if cached_data.get('decision_confidence') else 0,
                            'risk_score': float(cached_data.get('decision_risk_score', 0)) if cached_data.get('decision_risk_score') is not None else 0.3,
                            'target_price': cached_data.get('decision_target_price'),
                            'reasoning': cached_data.get('decision_reasoning', '')
                        },
                        'state': {
                            'market_report': cached_data.get('market_report'),
                            'fundamentals_report': cached_data.get('fundamentals_report'),
                            'sentiment_report': cached_data.get('sentiment_report'),
                            'news_report': cached_data.get('news_report'),
                            'risk_assessment': cached_data.get('risk_assessment'),
                            'investment_plan': self._merge_investment_plans(
                                cached_data.get('investment_plan'),
                                cached_data.get('trader_investment_plan')
                            ),
                            'decision_analysis': cached_data.get('final_trade_decision') or ''
                        }
                    }
                    logging.info(f"从分字段重建缓存的分析结果: code={code}, date={date}")
                else:
                    # 从 analysis_result JSON 字段读取（向后兼容）
                    analysis_result_json = cached_data.get('analysis_result', '{}')
                    try:
                        result = json.loads(analysis_result_json)
                        logging.info(f"从JSON字段读取缓存的分析结果: code={code}, date={date}")
                    except json.JSONDecodeError:
                        logging.warning(f"缓存的分析结果JSON解析失败: code={code}, date={date}")
                        return None
                
                # 确保返回格式正确
                if result and result.get('status') == 'success':
                    logging.info(f"找到缓存的分析结果: code={code}, date={date}")
                    return result
            return None
        except Exception as e:
            logging.warning(f"获取缓存分析结果失败: {e}")
            return None
    
    def _save_analysis_to_db(self, code, name, date, market_type, llm_provider, llm_model, 
                             research_depth, analysts, result):
        """保存分析结果到数据库和 Supermemory"""
        try:
            # 尝试保存到 Supermemory
            try:
                from joestock.lib.storage.supermemory_integration_helper import save_analysis_with_supermemory
                save_analysis_with_supermemory(
                    code=code,
                    name=name,
                    analysis_result=result,
                    llm_provider=llm_provider,
                    llm_model=llm_model,
                    date=date,
                    market_type=market_type,
                    research_depth=research_depth
                )
            except Exception as sm_error:
                logging.debug(f"保存分析结果到 Supermemory 失败（非关键）: {sm_error}")
            
            # 保存到数据库（原有逻辑）
            db = mdb.DB()
            # 获取股票数据信息（从数据库获取）
            stock_data_info = {}
            try:
                # 尝试从数据库获取股票基础数据
                if date and code:
                    stock_sql = "SELECT * FROM `cn_stock_spot` WHERE `code` = %s AND `date` = %s LIMIT 1"
                    stock_data = db.query(stock_sql, code, date)
                    if stock_data:
                        stock_data_info = stock_data[0] if isinstance(stock_data, list) else stock_data
            except Exception as e:
                logging.warning(f"获取股票数据失败: {e}")
            
            # 准备插入数据
            decision = result.get('decision', {})
            state = result.get('state', {})
            
            # 获取原始 state（格式化后的 state 包含 raw_state）
            raw_state = state.get('raw_state', state)  # 如果没有 raw_state，使用 state 本身
            
            # 序列化分析结果（稍后会在提取字段时更新 decision_analysis）
            analysis_result_json = json.dumps(result, ensure_ascii=False, default=str)
            stock_data_json = json.dumps(stock_data_info, ensure_ascii=False, default=str)
            
            # 提取各个报告字段（优先从格式化后的 reports 中提取，否则从 raw_state 提取）
            def get_report_content(key, use_formatted=True):
                """安全获取报告内容，转换为字符串"""
                content = None
                
                # 优先从格式化后的 reports 中提取
                if use_formatted and 'reports' in state and key in state['reports']:
                    report_obj = state['reports'][key]
                    if isinstance(report_obj, dict):
                        # 如果有 content 字段，使用它；否则使用 raw
                        content = report_obj.get('content') or report_obj.get('raw')
                    else:
                        content = report_obj
                
                # 如果格式化后的没有，从 raw_state 中提取
                if content is None:
                    content = raw_state.get(key)
                
                # 特殊处理：如果 risk_assessment 不存在，尝试从 risk_debate_state 中提取
                if content is None and key == 'risk_assessment':
                    risk_debate = raw_state.get('risk_debate_state', {})
                    if isinstance(risk_debate, dict):
                        # 从风险辩论的 judge_decision 中提取，或者合并所有风险辩论内容
                        judge_decision = risk_debate.get('judge_decision', '')
                        if judge_decision:
                            # 构建完整的风险评估报告
                            risk_parts = []
                            if risk_debate.get('risky_history'):
                                risk_parts.append(f"激进观点：\n{str(risk_debate.get('risky_history'))}")
                            if risk_debate.get('neutral_history'):
                                risk_parts.append(f"中性观点：\n{str(risk_debate.get('neutral_history'))}")
                            if risk_debate.get('safe_history'):
                                risk_parts.append(f"保守观点：\n{str(risk_debate.get('safe_history'))}")
                            if judge_decision:
                                risk_parts.append(f"风险评估结论：\n{str(judge_decision)}")
                            
                            if risk_parts:
                                content = "\n\n".join(risk_parts)
                
                if content is None:
                    return None
                if isinstance(content, dict):
                    return json.dumps(content, ensure_ascii=False, default=str)
                return str(content)
            
            # 提取投资计划（从 plans 中提取）
            def get_plan_content(key):
                """从 plans 中提取投资计划内容"""
                content = None
                
                # 从格式化后的 plans 中提取
                if 'plans' in state and key in state['plans']:
                    plan_obj = state['plans'][key]
                    if isinstance(plan_obj, dict):
                        content = plan_obj.get('content') or plan_obj.get('raw')
                    else:
                        content = plan_obj
                
                # 如果格式化后的没有，从 raw_state 中提取
                if content is None:
                    content = raw_state.get(key)
                
                if content is None:
                    return None
                if isinstance(content, dict):
                    return json.dumps(content, ensure_ascii=False, default=str)
                return str(content)
            
            # 提取各种报告
            market_report = get_report_content('market_report')
            fundamentals_report = get_report_content('fundamentals_report')
            quantitative_report = get_report_content('quantitative_report')
            sentiment_report = get_report_content('sentiment_report')
            news_report = get_report_content('news_report')
            risk_assessment = get_report_content('risk_assessment')
            
            # 记录提取结果，便于调试
            logging.info(f"📊 [报告提取] market_report: {'✓' if market_report else '✗'}, "
                       f"fundamentals_report: {'✓' if fundamentals_report else '✗'}, "
                       f"quantitative_report: {'✓' if quantitative_report else '✗'}, "
                       f"sentiment_report: {'✓' if sentiment_report else '✗'}, "
                       f"news_report: {'✓' if news_report else '✗'}, "
                       f"risk_assessment: {'✓' if risk_assessment else '✗'}")
            
            # 如果 fundamentals_report 为空，尝试从 raw_state 中直接获取
            if not fundamentals_report and 'fundamentals_report' in raw_state:
                fundamentals_report = str(raw_state['fundamentals_report']) if raw_state['fundamentals_report'] else None
                if fundamentals_report:
                    logging.info(f"📊 [报告提取] 从 raw_state 中提取 fundamentals_report，长度: {len(fundamentals_report)}")
            
            # 提取投资计划（合并分析师计划和交易员计划）
            investment_plan = get_plan_content('investment_plan')
            trader_investment_plan = get_plan_content('trader_investment_plan')
            
            # 合并投资计划和交易员计划
            if trader_investment_plan and investment_plan:
                # 如果两个计划都存在，合并它们
                investment_plan = f"{investment_plan}\n\n--- 交易员决策 ---\n\n{trader_investment_plan}"
            elif trader_investment_plan and not investment_plan:
                # 如果只有交易员计划，使用它作为投资计划
                investment_plan = trader_investment_plan
            
            # 提取决策分析（合并研究团队辩论、风险管理团队辩论和最终决策）
            # 优先从 state 或 raw_state 中获取（可能已经在前面步骤中构建）
            decision_analysis = state.get('decision_analysis', '') or raw_state.get('decision_analysis', '')
            
            # 如果没有统一的决策分析，尝试从旧字段构建（向后兼容）
            if not decision_analysis:
                investment_debate_state = raw_state.get('investment_debate_state', {}) or state.get('investment_debate_state', {})
                risk_debate_state = raw_state.get('risk_debate_state', {}) or state.get('risk_debate_state', {})
                final_trade_decision = raw_state.get('final_trade_decision', '') or state.get('final_trade_decision', '')
                
                # 如果 final_trade_decision 在 plans 中作为 final_decision
                if not final_trade_decision and 'plans' in state and 'final_decision' in state['plans']:
                    plan_obj = state['plans']['final_decision']
                    if isinstance(plan_obj, dict):
                        final_trade_decision = plan_obj.get('content') or plan_obj.get('raw')
                    else:
                        final_trade_decision = plan_obj
                    if final_trade_decision and isinstance(final_trade_decision, dict):
                        final_trade_decision = json.dumps(final_trade_decision, ensure_ascii=False, default=str)
                    elif final_trade_decision:
                        final_trade_decision = str(final_trade_decision)
                
                # 合并决策分析
                decision_analysis = self._merge_decision_analysis(
                    investment_debate_state,
                    risk_debate_state,
                    final_trade_decision
                )
            
            # 确保 decision_analysis 被包含在 result 的 state 中（用于保存到 analysis_result JSON）
            if decision_analysis:
                if 'raw_state' in state:
                    state['raw_state']['decision_analysis'] = decision_analysis
                else:
                    state['decision_analysis'] = decision_analysis
                # 更新 result 中的 state
                result['state'] = state
                # 重新序列化分析结果（包含更新后的 decision_analysis）
                analysis_result_json = json.dumps(result, ensure_ascii=False, default=str)
            
            # 处理目标价格
            target_price = decision.get('target_price')
            if target_price is not None:
                target_price = str(target_price)
            
            # 处理日期
            if not date:
                from datetime import datetime
                date = datetime.now().strftime('%Y-%m-%d')
            
            # 检查是否已存在相同记录（根据 code 和 date）
            check_sql = "SELECT id FROM cn_stock_ai_analysis WHERE code = %s AND date = %s"
            existing = db.query(check_sql, code, date)
            
            if existing:
                # 更新现有记录
                # 检查是否有 quantitative_report 字段
                try:
                    check_col_sql = "SHOW COLUMNS FROM cn_stock_ai_analysis LIKE 'quantitative_report'"
                    has_quantitative_col = db.query(check_col_sql)
                except Exception:
                    has_quantitative_col = []
                
                if has_quantitative_col:
                    # 有 quantitative_report 字段，包含在更新中
                    update_sql = """UPDATE cn_stock_ai_analysis SET
                        name = %s, market_type = %s, llm_provider = %s, llm_model = %s,
                        research_depth = %s, analysts = %s, decision_action = %s,
                        decision_confidence = %s, decision_risk_score = %s, decision_target_price = %s,
                        decision_reasoning = %s, market_report = %s, fundamentals_report = %s,
                        quantitative_report = %s, sentiment_report = %s, news_report = %s, risk_assessment = %s,
                        investment_plan = %s, trader_investment_plan = NULL, final_trade_decision = %s,
                        analysis_result = %s, stock_data = %s, updated_at = NOW()
                        WHERE code = %s AND date = %s"""
                    db.execute(update_sql, 
                        name or '', market_type or '', llm_provider or '', llm_model or '',
                        research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                        decision.get('action', ''), decision.get('confidence', 0),
                        decision.get('risk_score'), target_price,
                        decision.get('reasoning', ''), market_report, fundamentals_report,
                        quantitative_report, sentiment_report, news_report, risk_assessment,
                        investment_plan, decision_analysis or '',
                        analysis_result_json, stock_data_json,
                        code, date)
                else:
                    # 没有 quantitative_report 字段，使用原有更新语句
                    update_sql = """UPDATE cn_stock_ai_analysis SET
                        name = %s, market_type = %s, llm_provider = %s, llm_model = %s,
                        research_depth = %s, analysts = %s, decision_action = %s,
                        decision_confidence = %s, decision_risk_score = %s, decision_target_price = %s,
                        decision_reasoning = %s, market_report = %s, fundamentals_report = %s,
                        sentiment_report = %s, news_report = %s, risk_assessment = %s,
                        investment_plan = %s, trader_investment_plan = NULL, final_trade_decision = %s,
                        analysis_result = %s, stock_data = %s, updated_at = NOW()
                        WHERE code = %s AND date = %s"""
                    db.execute(update_sql, 
                        name or '', market_type or '', llm_provider or '', llm_model or '',
                        research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                        decision.get('action', ''), decision.get('confidence', 0),
                        decision.get('risk_score'), target_price,
                        decision.get('reasoning', ''), market_report, fundamentals_report,
                        sentiment_report, news_report, risk_assessment,
                        investment_plan, decision_analysis or '',
                        analysis_result_json, stock_data_json,
                        code, date)
                logging.info(f"更新AI分析结果: code={code}, date={date}")
            else:
                # 插入新记录
                # 检查是否有 quantitative_report 字段
                try:
                    check_col_sql = "SHOW COLUMNS FROM cn_stock_ai_analysis LIKE 'quantitative_report'"
                    has_quantitative_col = db.query(check_col_sql)
                except Exception:
                    has_quantitative_col = []
                
                if has_quantitative_col:
                    # 有 quantitative_report 字段，包含在插入中
                    insert_sql = """INSERT INTO cn_stock_ai_analysis 
                        (code, name, date, market_type, llm_provider, llm_model, research_depth,
                         analysts, decision_action, decision_confidence, decision_risk_score, decision_target_price,
                         decision_reasoning, market_report, fundamentals_report, quantitative_report,
                         sentiment_report, news_report, risk_assessment, investment_plan, trader_investment_plan,
                         final_trade_decision, analysis_result, stock_data, created_at, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, %s, %s, %s, NOW(), NOW())"""
                    db.execute(insert_sql,
                        code, name or '', date, market_type or '', llm_provider or '', llm_model or '',
                        research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                        decision.get('action', ''), decision.get('confidence', 0),
                        decision.get('risk_score'), target_price,
                        decision.get('reasoning', ''), market_report, fundamentals_report,
                        quantitative_report, sentiment_report, news_report, risk_assessment,
                        investment_plan, decision_analysis or '',
                        analysis_result_json, stock_data_json)
                else:
                    # 没有 quantitative_report 字段，使用原有插入语句
                    insert_sql = """INSERT INTO cn_stock_ai_analysis 
                        (code, name, date, market_type, llm_provider, llm_model, research_depth,
                         analysts, decision_action, decision_confidence, decision_risk_score, decision_target_price,
                         decision_reasoning, market_report, fundamentals_report, sentiment_report,
                         news_report, risk_assessment, investment_plan, trader_investment_plan,
                         final_trade_decision, analysis_result, stock_data, created_at, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL, %s, %s, %s, NOW(), NOW())"""
                    db.execute(insert_sql,
                        code, name or '', date, market_type or '', llm_provider or '', llm_model or '',
                        research_depth or 0, ','.join(analysts) if isinstance(analysts, list) else (analysts or ''),
                        decision.get('action', ''), decision.get('confidence', 0),
                        decision.get('risk_score'), target_price,
                        decision.get('reasoning', ''), market_report, fundamentals_report,
                        sentiment_report, news_report, risk_assessment,
                        investment_plan, decision_analysis or '',
                        analysis_result_json, stock_data_json)
                logging.info(f"保存AI分析结果: code={code}, date={date}")

            # 若该股票在追踪列表中，同步到 stock_tracking_analysis
            try:
                _sync_ai_result_to_stock_tracking(
                    db, code, name or '', date,
                    decision=decision,
                    current_price=float(stock_data_info.get('new_price') or stock_data_info.get('current_price') or 0) if stock_data_info else None,
                    market_report=market_report,
                    fundamentals_report=fundamentals_report,
                    sentiment_report=sentiment_report,
                    news_report=news_report,
                )
            except Exception as sync_err:
                logging.warning(f"同步到股票追踪分析表失败（非关键）: {sync_err}")
                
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
    
    def _run_analysis(self, code, date, name, market_type, llm_provider, llm_model, research_depth, analysts, api_keys=None, user_id=None):
        """执行股票分析（在线程中运行）。user_id 用于 Ollama 等用户级 AI 配置。"""
        try:
            start_time = time.time()
            phase_times = {}
            # 1. 数据预获取和验证
            logging.info(f"验证股票代码并预获取数据: code={code}, market_type={market_type}")
            
            # 根据研究深度调整数据获取天数，对应约 20-30 个交易日（自然日约 28-42 天）
            if research_depth == 1:  # 快速分析，约 20 个交易日
                period_days = 28
            elif research_depth == 2:  # 标准分析，约 25 个交易日
                period_days = 35
            else:  # 深度分析（3级），约 30 个交易日
                period_days = 42
            
            try:
                t0 = time.time()
                preparation_result = prepare_stock_data(
                    stock_code=code,
                    market_type=market_type,
                    period_days=period_days,
                    analysis_date=date
                )
                phase_times['data_prep'] = time.time() - t0
                logging.info(f"⌛ 数据准备耗时: {phase_times['data_prep']:.3f}s")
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
                if user_id is not None:
                    config["user_id"] = user_id
                
                # 性能优化：根据研究深度选择更快的模型
                if research_depth <= 2:
                    # 快速和基础分析使用更快的模型
                    if llm_provider.lower() in ['dashscope', 'alibaba']:
                        # 使用更快的模型
                        fast_model = 'qwen-turbo' if 'qwen' in llm_model.lower() else llm_model
                        config["deep_think_llm"] = fast_model
                        config["quick_think_llm"] = fast_model
                        logging.info(f"🚀 [性能优化] 使用快速模型: {fast_model}")
                    elif llm_provider.lower() == 'deepseek':
                        fast_model = 'deepseek-chat'  # DeepSeek的快速模型
                        config["deep_think_llm"] = fast_model
                        config["quick_think_llm"] = fast_model
                        logging.info(f"🚀 [性能优化] 使用快速模型: {fast_model}")
                    elif llm_provider.lower() == 'ollama':
                        config["deep_think_llm"] = llm_model
                        config["quick_think_llm"] = llm_model
                    else:
                        config["deep_think_llm"] = llm_model
                        config["quick_think_llm"] = llm_model
                else:
                    # 深度分析使用原始模型
                    config["deep_think_llm"] = llm_model
                    config["quick_think_llm"] = llm_model
                
                # 将从主线程读取的 API 密钥设置到配置中
                if api_keys:
                    for key, value in api_keys.items():
                        config[key] = value
                        logging.info(f"✅ 已设置 API 密钥到配置: {key} (长度: {len(value)})")
                
                # 根据研究深度调整配置（只支持1-3级）
                if research_depth == 1:  # 快速分析 - 降低外部调用与内存开销
                    config["max_debate_rounds"] = 0
                    config["max_risk_discuss_rounds"] = 0
                    config["memory_enabled"] = False
                    config["online_tools"] = False  # 禁用在线工具以节省时间
                    config["enable_parallel_analysts"] = True  # 启用并行分析师
                    config["enable_parallel_data_fetch"] = True  # 启用并行数据获取
                elif research_depth == 2:  # 标准分析
                    config["max_debate_rounds"] = 0
                    config["max_risk_discuss_rounds"] = 0
                    config["memory_enabled"] = True
                    config["online_tools"] = True
                    config["enable_parallel_analysts"] = True  # 启用并行分析师
                    config["enable_parallel_data_fetch"] = True  # 启用并行数据获取
                else:  # 深度分析（3级）
                    config["max_debate_rounds"] = 0
                    config["max_risk_discuss_rounds"] = 0
                    config["memory_enabled"] = True
                    config["online_tools"] = True
                    config["enable_parallel_analysts"] = True  # 启用并行分析师
                    config["enable_parallel_data_fetch"] = True  # 启用并行数据获取
                
                # 辩论功能始终开启
                config["enable_debates"] = True
                
                # 根据 LLM 提供商设置后端 URL（用于 memory/embedding 等）
                if llm_provider == "dashscope":
                    config["backend_url"] = "https://dashscope.aliyuncs.com/api/v1"
                elif llm_provider == "deepseek":
                    config["backend_url"] = "https://api.deepseek.com"
                elif llm_provider == "google":
                    config["backend_url"] = "https://api.openai.com/v1"
                elif llm_provider == "openai":
                    config["backend_url"] = "https://api.openai.com/v1"
                elif llm_provider == "ollama":
                    try:
                        from joestock.lib.ai.config_manager import AIConfigManager
                        config["backend_url"] = (
                            AIConfigManager.get_config('ollama', 'base_url', user_id=config.get('user_id')) or 'http://localhost:11435'
                        ).rstrip('/') + '/v1'
                    except Exception:
                        config["backend_url"] = "http://localhost:11435/v1"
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
            
            # 3.5. 从 Supermemory 获取股票上下文（用于增强AI分析）
            stock_context = ""
            try:
                from joestock.lib.storage.supermemory_integration_helper import get_stock_context_for_ai
                stock_context = get_stock_context_for_ai(
                    code=code,
                    query=f"{code} 股票的技术指标、基本面和投资建议",
                    limit=5
                )
                if stock_context and len(stock_context) > 50:  # 确保有实际内容
                    logging.info(f"✅ 从 Supermemory 获取到 {code} 的上下文信息（{len(stock_context)} 字符）")
                    # 将上下文添加到配置中，供分析工作流使用
                    if 'supermemory_context' not in config:
                        config['supermemory_context'] = stock_context
                    # 也可以添加到系统提示中
                    if 'system_prompt_suffix' not in config:
                        config['system_prompt_suffix'] = f"\n\n历史分析上下文：\n{stock_context}"
                else:
                    logging.debug(f"未获取到 {code} 的上下文信息或内容过短")
            except Exception as ctx_error:
                logging.debug(f"获取股票上下文失败（非关键）: {ctx_error}")
            
            # 4. 初始化交易图
            try:
                logging.info(f"初始化分析引擎: analysts={analysts}")
                t1 = time.time()
                # 尝试使用缓存以避免重复初始化开销
                try:
                    graph = AIAnalysisHandler._get_cached_graph(analysts, config)
                except Exception:
                    graph = AnalysisWorkflow(analysts=analysts, config=config, debug=False)
                phase_times['graph_init'] = time.time() - t1
                logging.info(f"⌛ 分析引擎初始化耗时: {phase_times['graph_init']:.3f}s")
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
                t2 = time.time()
                state, decision = graph.propagate(formatted_symbol, date)
                phase_times['propagate'] = time.time() - t2
                logging.info(f"⌛ propagate 耗时: {phase_times['propagate']:.3f}s")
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
                t3 = time.time()
                formatted_decision = self._format_decision(decision)
                formatted_state = self._format_state(state)
                phase_times['format'] = time.time() - t3
                total_elapsed = time.time() - start_time
                logging.info(f"⌛ 结果格式化耗时: {phase_times['format']:.3f}s, 总耗时: {total_elapsed:.3f}s")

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
    
    def _merge_investment_plans(self, investment_plan, trader_investment_plan):
        """合并投资计划和交易员计划"""
        if trader_investment_plan and investment_plan:
            # 如果两个计划都存在，合并它们
            return f"{investment_plan}\n\n--- 交易员决策 ---\n\n{trader_investment_plan}"
        elif trader_investment_plan and not investment_plan:
            # 如果只有交易员计划，使用它作为投资计划
            return trader_investment_plan
        else:
            # 只有投资计划或都没有
            return investment_plan or ""
    
    def _merge_decision_analysis(self, investment_debate_state, risk_debate_state, final_trade_decision):
        """合并决策分析（研究团队辩论、风险管理团队辩论和最终决策）"""
        parts = []
        
        # 研究团队辩论
        if investment_debate_state and isinstance(investment_debate_state, dict):
            debate_part = "## 研究团队辩论\n\n"
            if investment_debate_state.get('bull_history'):
                debate_part += f"### 看涨观点\n\n{self._format_debate_history(investment_debate_state.get('bull_history'))}\n\n"
            if investment_debate_state.get('bear_history'):
                debate_part += f"### 看跌观点\n\n{self._format_debate_history(investment_debate_state.get('bear_history'))}\n\n"
            if investment_debate_state.get('judge_decision'):
                debate_part += f"### 研究经理决策\n\n{str(investment_debate_state.get('judge_decision'))}\n\n"
            parts.append(debate_part)
        
        # 风险管理团队辩论
        if risk_debate_state and isinstance(risk_debate_state, dict):
            risk_part = "## 风险管理团队辩论\n\n"
            if risk_debate_state.get('risky_history'):
                risk_part += f"### 激进观点\n\n{self._format_debate_history(risk_debate_state.get('risky_history'))}\n\n"
            if risk_debate_state.get('safe_history'):
                risk_part += f"### 保守观点\n\n{self._format_debate_history(risk_debate_state.get('safe_history'))}\n\n"
            if risk_debate_state.get('neutral_history'):
                risk_part += f"### 中性观点\n\n{self._format_debate_history(risk_debate_state.get('neutral_history'))}\n\n"
            parts.append(risk_part)
        
        # 最终决策
        if final_trade_decision:
            parts.append(f"## 最终投资决策\n\n{str(final_trade_decision)}")
        
        if parts:
            return "\n\n".join(parts)
        return ""
    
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
            'quantitative_report': '量化分析报告',
            'sentiment_report': '市场情绪分析',
            'news_report': '新闻事件分析',
            'risk_assessment': '风险评估报告'
        }
        
        # 提取数据质量信息（用于前端权重调整）
        data_quality_info = {}
        if 'sentiment_data_quality' in state:
            data_quality_info['social'] = state['sentiment_data_quality']
        if 'news_data_quality' in state:
            data_quality_info['news'] = state['news_data_quality']
        
        for key, title in report_keys.items():
            content = None
            
            # 优先从 state 顶层提取
            if key in state:
                content = state[key]
                if content:
                    logging.debug(f"📊 [报告提取] 从 state.{key} 提取到内容，类型: {type(content)}")
            
            # 如果顶层没有或为空，尝试从 state.reports 中提取（兼容新格式）
            if not content and 'reports' in state and isinstance(state['reports'], dict):
                if key in state['reports']:
                    content = state['reports'][key]
                    if content:
                        logging.debug(f"📊 [报告提取] 从 state.reports.{key} 提取到内容")
            
            # 如果仍然没有，尝试从消息序列中提取（基本面分析可能存储在消息中）
            if not content and key == 'fundamentals_report':
                # 检查消息序列中是否有基本面分析内容
                messages = state.get('messages', [])
                for msg in reversed(messages):
                    if hasattr(msg, 'content') and msg.content:
                        msg_content = str(msg.content)
                        # 检查是否是基本面分析报告（包含关键词）
                        if len(msg_content.strip()) > 100 and any(keyword in msg_content for keyword in ['财务', '基本面', 'fundamental', '财务指标', '盈利能力']):
                            content = msg_content
                            logging.info(f"📊 [报告提取] 从消息序列中提取到 {key}，长度: {len(content)}")
                            break
            
            # 处理提取到的内容
            if content:
                # 确保内容是字符串格式
                if isinstance(content, dict):
                    formatted["reports"][key] = {
                        "title": title,
                        "content": json.dumps(content, ensure_ascii=False, indent=2),
                        "raw": content
                    }
                else:
                    # 如果是字符串，检查是否为空
                    content_str = str(content).strip()
                    if content_str:
                        formatted["reports"][key] = {
                            "title": title,
                                "content": content_str,
                            "raw": content
                        }
                    else:
                        logging.warning(f"📊 [报告提取] {key} 内容为空字符串")
            else:
                logging.warning(f"📊 [报告提取] 未找到 {key} 的内容")
        
        # 特殊处理：如果 risk_assessment 不存在，从 risk_debate_state 中生成
        if 'risk_assessment' not in formatted["reports"] and 'risk_debate_state' in state and state['risk_debate_state']:
            risk_debate = state['risk_debate_state']
            if isinstance(risk_debate, dict):
                # 构建完整的风险评估报告
                risk_parts = []
                if risk_debate.get('risky_history'):
                    risk_parts.append(f"## 激进观点\n\n{self._format_debate_history(risk_debate.get('risky_history'))}")
                if risk_debate.get('neutral_history'):
                    risk_parts.append(f"## 中性观点\n\n{self._format_debate_history(risk_debate.get('neutral_history'))}")
                if risk_debate.get('safe_history'):
                    risk_parts.append(f"## 保守观点\n\n{self._format_debate_history(risk_debate.get('safe_history'))}")
                if risk_debate.get('judge_decision'):
                    risk_parts.append(f"## 风险评估结论\n\n{str(risk_debate.get('judge_decision'))}")
                
                if risk_parts:
                    risk_content = "\n\n---\n\n".join(risk_parts)
                    formatted["reports"]['risk_assessment'] = {
                        "title": '风险评估报告',
                        "content": risk_content,
                        "raw": risk_debate
                    }
        
        # 2. 提取投资计划（合并分析师计划和交易员计划）
        investment_plan = state.get('investment_plan', '')
        trader_plan = state.get('trader_investment_plan', '')
        merged_plan = self._merge_investment_plans(investment_plan, trader_plan)
        
        if merged_plan:
            formatted["plans"]["investment_plan"] = {
                "title": "投资计划",
                "content": str(merged_plan) if not isinstance(merged_plan, dict) else json.dumps(merged_plan, ensure_ascii=False, indent=2),
                "raw": merged_plan
            }
        
        # 3. 提取统一的决策分析（合并研究团队辩论、风险管理团队辩论和最终决策）
        decision_analysis = state.get('decision_analysis', '')
        
        # 如果没有统一的决策分析，尝试从旧字段构建（向后兼容）
        if not decision_analysis:
            parts = []
            
            # 研究团队辩论
            if 'investment_debate_state' in state and state['investment_debate_state']:
                debate = state['investment_debate_state']
                if isinstance(debate, dict):
                    debate_part = "## 研究团队辩论\n\n"
                    if debate.get('bull_history'):
                        debate_part += f"### 看涨观点\n\n{self._format_debate_history(debate.get('bull_history'))}\n\n"
                    if debate.get('bear_history'):
                        debate_part += f"### 看跌观点\n\n{self._format_debate_history(debate.get('bear_history'))}\n\n"
                    if debate.get('judge_decision'):
                        debate_part += f"### 研究经理决策\n\n{str(debate.get('judge_decision'))}\n\n"
                    parts.append(debate_part)
            
            # 风险管理团队辩论
            if 'risk_debate_state' in state and state['risk_debate_state']:
                risk_debate = state['risk_debate_state']
                if isinstance(risk_debate, dict):
                    risk_part = "## 风险管理团队辩论\n\n"
                    if risk_debate.get('risky_history'):
                        risk_part += f"### 激进观点\n\n{self._format_debate_history(risk_debate.get('risky_history'))}\n\n"
                    if risk_debate.get('safe_history'):
                        risk_part += f"### 保守观点\n\n{self._format_debate_history(risk_debate.get('safe_history'))}\n\n"
                    if risk_debate.get('neutral_history'):
                        risk_part += f"### 中性观点\n\n{self._format_debate_history(risk_debate.get('neutral_history'))}\n\n"
                    parts.append(risk_part)
            
            # 最终决策
            if 'final_trade_decision' in state and state['final_trade_decision']:
                final_decision = state['final_trade_decision']
                parts.append(f"## 最终投资决策\n\n{str(final_decision)}")
            
            if parts:
                decision_analysis = "\n\n".join(parts)
        
        if decision_analysis:
            formatted["plans"]["decision_analysis"] = {
                "title": "决策分析",
                "content": str(decision_analysis) if not isinstance(decision_analysis, dict) else json.dumps(decision_analysis, ensure_ascii=False, indent=2),
                "raw": decision_analysis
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
        
        # 添加数据质量信息到formatted中（如果存在）
        if data_quality_info:
            formatted["data_quality"] = data_quality_info
        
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


class SaveAIAnalysisHandler(webBase.BaseHandler, ABC):
    """手动保存AI分析结果处理器"""
    
    @gen.coroutine
    def post(self):
        """手动保存分析结果到数据库"""
        try:
            # 解析请求体
            try:
                request_data = json.loads(self.request.body.decode('utf-8'))
            except:
                request_data = {}
            
            code = request_data.get('code') or self.get_argument('code', default=None, strip=False)
            name = request_data.get('name') or self.get_argument('name', default=None, strip=False)
            date = request_data.get('date') or self.get_argument('date', default=None, strip=False)
            market_type = request_data.get('market_type') or self.get_argument('market_type', default='A股', strip=False)
            llm_provider = request_data.get('llm_provider') or self.get_argument('llm_provider', default=None, strip=False)
            llm_model = request_data.get('llm_model') or self.get_argument('llm_model', default=None, strip=False)
            research_depth = request_data.get('research_depth') or self.get_argument('research_depth', default=3, strip=False)
            analysts = request_data.get('analysts') or self.get_argument('analysts', default='', strip=False)
            result = request_data.get('result')
            
            if not code:
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "缺少必要参数: code"
                }))
                self.finish()
                return
            
            if not result:
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "缺少分析结果数据"
                }))
                self.finish()
                return
            
            # 处理analysts参数
            if isinstance(analysts, str):
                analysts = [a.strip() for a in analysts.split(',') if a.strip()]
            elif not isinstance(analysts, list):
                analysts = []
            
            # 调度后台保存，快速返回响应
            try:
                handler = AIAnalysisHandler(self.application, self.request)
                executor = AIAnalysisHandler.get_executor()
                tornado.ioloop.IOLoop.current().run_in_executor(
                    executor,
                    handler._save_analysis_to_db,
                    code, name, date, market_type, llm_provider, llm_model,
                    int(research_depth) if research_depth else 3,
                    analysts, result
                )
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "message": "保存已调度，后台写入中"
                }))
                self.finish()
            except Exception as e:
                logging.error(f"调度保存失败: {e}", exc_info=True)
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"保存调度失败: {str(e)}"
                }))
                self.finish()
        except Exception as e:
            logging.error(f"保存AI分析结果失败: {e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"保存失败: {str(e)}"
            }))
            self.finish()


class GetAIAnalysisStatusHandler(webBase.BaseHandler, ABC):
    """获取 AI 分析功能状态"""
    
    @gen.coroutine
    def get(self):
        """返回 AI 分析功能是否可用"""
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        response = {
            "status": "success",
            "available": AIANALYSIS_AVAILABLE,
            "message": "AI 分析功能可用" if AIANALYSIS_AVAILABLE else "AI 分析功能不可用：tradingagents 模块未找到"
        }
        self.write(tornado.escape.json_encode(response))


class GetExistingAnalysisHandler(webBase.BaseHandler, ABC):
    """获取已有的分析结果 Handler"""
    
    def _merge_investment_plans(self, investment_plan, trader_investment_plan):
        """合并投资计划和交易员计划"""
        if trader_investment_plan and investment_plan:
            # 如果两个计划都存在，合并它们
            return f"{investment_plan}\n\n--- 交易员决策 ---\n\n{trader_investment_plan}"
        elif trader_investment_plan and not investment_plan:
            # 如果只有交易员计划，使用它作为投资计划
            return trader_investment_plan
        else:
            # 只有投资计划或都没有
            return investment_plan or ""
    
    @gen.coroutine
    def get(self):
        """从数据库获取已有的分析结果"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            code = self.get_argument("code", default=None, strip=False)
            date = self.get_argument("date", default=None, strip=False)
            
            if not code:
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "股票代码不能为空"
                }))
                return
            
            # 如果没有提供日期，查询最新的分析结果（不限制日期）
            # 直接使用 _get_cached_analysis 的逻辑
            try:
                if not date:
                    # 查询该股票最新的分析结果（按日期和更新时间排序）
                    cache_sql = """SELECT analysis_result, decision_action, decision_confidence, decision_risk_score,
                              decision_target_price, decision_reasoning, market_report, fundamentals_report,
                              sentiment_report, news_report, risk_assessment, investment_plan,
                              trader_investment_plan, final_trade_decision, date,
                              created_at, updated_at
                              FROM cn_stock_ai_analysis 
                              WHERE code = %s 
                              ORDER BY date DESC, updated_at DESC LIMIT 1"""
                    cached = self.db.query(cache_sql, code)
                    # 如果找到数据，使用该数据的日期
                    if cached and len(cached) > 0:
                        date = cached[0].get('date')
                        if isinstance(date, str):
                            pass  # 已经是字符串格式
                        elif hasattr(date, 'strftime'):
                            date = date.strftime('%Y-%m-%d')
                        else:
                            date = str(date)
                else:
                    # 查询指定日期的分析结果（按更新时间排序，取最新的）
                    cache_sql = """SELECT analysis_result, decision_action, decision_confidence, decision_risk_score,
                              decision_target_price, decision_reasoning, market_report, fundamentals_report,
                              sentiment_report, news_report, risk_assessment, investment_plan,
                              trader_investment_plan, final_trade_decision, date,
                              created_at, updated_at
                              FROM cn_stock_ai_analysis 
                              WHERE code = %s AND date = %s 
                              ORDER BY updated_at DESC LIMIT 1"""
                    cached = self.db.query(cache_sql, code, date)
                
                # 确保 cached 是一个列表，避免 None 导致的迭代错误
                if cached is None:
                    cached = []
                
                if cached and len(cached) > 0:
                    cached_data = cached[0]
                    
                    # 尝试从分字段重建分析结果
                    result = None
                    
                    # 检查是否有分字段数据
                    has_separate_fields = (
                        cached_data.get('market_report') or 
                        cached_data.get('fundamentals_report') or
                        cached_data.get('decision_risk_score') is not None
                    )
                    
                    if has_separate_fields:
                        # 从分字段重建结果
                        result = {
                            'status': 'success',
                            'code': code,
                            'date': date,
                            'decision': {
                                'action': cached_data.get('decision_action', ''),
                                'confidence': float(cached_data.get('decision_confidence', 0)) if cached_data.get('decision_confidence') else 0,
                                'risk_score': float(cached_data.get('decision_risk_score', 0)) if cached_data.get('decision_risk_score') is not None else 0.3,
                                'target_price': cached_data.get('decision_target_price'),
                                'reasoning': cached_data.get('decision_reasoning', '')
                            },
                            'state': {
                                'reports': {
                                    'market_report': cached_data.get('market_report'),
                                    'fundamentals_report': cached_data.get('fundamentals_report'),
                                    'sentiment_report': cached_data.get('sentiment_report'),
                                    'news_report': cached_data.get('news_report'),
                                    'risk_assessment': cached_data.get('risk_assessment')
                                },
                                'plans': {
                                    'investment_plan': self._merge_investment_plans(
                                        cached_data.get('investment_plan'),
                                        cached_data.get('trader_investment_plan')
                                    ),
                                    'decision_analysis': cached_data.get('final_trade_decision') or ''
                                },
                                'debates': {},
                                # 兼容旧格式
                                'market_report': cached_data.get('market_report'),
                                'fundamentals_report': cached_data.get('fundamentals_report'),
                                'sentiment_report': cached_data.get('sentiment_report'),
                                'news_report': cached_data.get('news_report'),
                                'risk_assessment': cached_data.get('risk_assessment'),
                                'investment_plan': self._merge_investment_plans(
                                    cached_data.get('investment_plan'),
                                    cached_data.get('trader_investment_plan')
                                ),
                                'decision_analysis': cached_data.get('final_trade_decision') or ''
                            }
                        }
                        
                        # 尝试从 analysis_result JSON 中提取辩论数据
                        analysis_result_json = cached_data.get('analysis_result', '{}')
                        try:
                            analysis_result_obj = json.loads(analysis_result_json) if isinstance(analysis_result_json, str) else analysis_result_json
                            if isinstance(analysis_result_obj, dict):
                                state_from_json = analysis_result_obj.get('state', {})
                                raw_state = state_from_json.get('raw_state', state_from_json)
                                if raw_state.get('investment_debate_state'):
                                    result['state']['debates']['investment_debate'] = raw_state.get('investment_debate_state')
                                    result['state']['investment_debate_state'] = raw_state.get('investment_debate_state')
                                if raw_state.get('risk_debate_state'):
                                    result['state']['debates']['risk_debate'] = raw_state.get('risk_debate_state')
                                    result['state']['risk_debate_state'] = raw_state.get('risk_debate_state')
                        except (json.JSONDecodeError, TypeError) as e:
                            logging.warning(f"从 analysis_result 提取辩论数据失败: {e}")
                        
                        logging.info(f"从分字段重建缓存的分析结果: code={code}, date={date}")
                    else:
                        # 从 analysis_result JSON 字段读取（向后兼容）
                        analysis_result_json = cached_data.get('analysis_result', '{}')
                        try:
                            result = json.loads(analysis_result_json)
                            logging.info(f"从JSON字段读取缓存的分析结果: code={code}, date={date}")
                        except json.JSONDecodeError:
                            logging.warning(f"缓存的分析结果JSON解析失败: code={code}, date={date}")
                            self.write(tornado.escape.json_encode({
                                "status": "error",
                                "message": "分析结果数据格式错误"
                            }))
                            return
                    
                    # 确保返回格式正确
                    if result and result.get('status') == 'success':
                        logging.info(f"找到缓存的分析结果: code={code}, date={date}")
                        self.write(tornado.escape.json_encode(result))
                        return
                
                # 没有找到数据
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "未找到分析结果"
                }))
            except Exception as e:
                logging.error(f"查询分析结果失败: {e}", exc_info=True)
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"查询失败: {str(e)}"
                }))
        except Exception as e:
            logging.error(f"获取已有分析结果失败: {e}", exc_info=True)
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"获取分析结果失败: {str(e)}"
            }))


class GetAIAnalysisStockListHandler(webBase.BaseHandler, ABC):
    """获取有AI分析记录的股票列表 Handler"""
    
    @gen.coroutine
    def get(self):
        """从数据库获取有AI分析记录的股票列表"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            page = int(self.get_argument("page", default=1, strip=True))
            page_size = int(self.get_argument("page_size", default=20, strip=True))
            search_code = self.get_argument("search", default="", strip=True)
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            try:
                # 构建查询SQL - 获取每个股票的最新分析记录
                if search_code:
                    # 如果有搜索条件，添加WHERE子句
                    count_sql = """SELECT COUNT(DISTINCT code) as total
                                  FROM cn_stock_ai_analysis 
                                  WHERE code LIKE %s"""
                    list_sql = """SELECT 
                                  a.code,
                                  a.name,
                                  MAX(a.date) as latest_date,
                                  MAX(a.updated_at) as latest_updated_at,
                                  COUNT(*) as analysis_count,
                                  MAX(a.decision_action) as latest_action,
                                  MAX(a.decision_confidence) as latest_confidence,
                                  (SELECT b.decision_reasoning FROM cn_stock_ai_analysis b
                                   WHERE b.code = a.code 
                                   ORDER BY b.updated_at DESC LIMIT 1) as latest_reasoning
                                FROM cn_stock_ai_analysis a
                                WHERE a.code LIKE %s
                                GROUP BY a.code, a.name
                                ORDER BY latest_updated_at DESC
                                LIMIT %s OFFSET %s"""
                    search_pattern = f"%{search_code}%"
                    count_result = self.db.query(count_sql, search_pattern)
                    list_result = self.db.query(list_sql, search_pattern, page_size, offset)
                else:
                    # 没有搜索条件
                    count_sql = """SELECT COUNT(DISTINCT code) as total
                                  FROM cn_stock_ai_analysis"""
                    list_sql = """SELECT 
                                  a.code,
                                  a.name,
                                  MAX(a.date) as latest_date,
                                  MAX(a.updated_at) as latest_updated_at,
                                  COUNT(*) as analysis_count,
                                  MAX(a.decision_action) as latest_action,
                                  MAX(a.decision_confidence) as latest_confidence,
                                  (SELECT b.decision_reasoning FROM cn_stock_ai_analysis b
                                   WHERE b.code = a.code 
                                   ORDER BY b.updated_at DESC LIMIT 1) as latest_reasoning
                                FROM cn_stock_ai_analysis a
                                GROUP BY a.code, a.name
                                ORDER BY latest_updated_at DESC
                                LIMIT %s OFFSET %s"""
                    count_result = self.db.query(count_sql)
                    list_result = self.db.query(list_sql, page_size, offset)
                
                # 处理查询结果
                total = 0
                if count_result and len(count_result) > 0:
                    total = count_result[0].get('total', 0)
                
                stock_list = []
                if list_result:
                    for row in list_result:
                        stock_item = {
                            'code': row.get('code', ''),
                            'name': row.get('name', ''),
                            'latest_date': row.get('latest_date', '').strftime('%Y-%m-%d') if row.get('latest_date') else '',
                            'latest_updated_at': row.get('latest_updated_at', '').strftime('%Y-%m-%d %H:%M:%S') if row.get('latest_updated_at') else '',
                            'analysis_count': row.get('analysis_count', 0),
                            'latest_action': row.get('latest_action', ''),
                            'latest_confidence': float(row.get('latest_confidence', 0)) if row.get('latest_confidence') else 0,
                            'latest_reasoning': row.get('latest_reasoning', '') or ''
                        }
                        stock_list.append(stock_item)
                
                # 返回结果
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "data": {
                        "list": stock_list,
                        "total": total,
                        "page": page,
                        "page_size": page_size,
                        "total_pages": (total + page_size - 1) // page_size if total > 0 else 0
                    }
                }))
                self.finish()
                
            except Exception as e:
                logging.error(f"查询AI分析股票列表失败: {e}", exc_info=True)
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"查询失败: {str(e)}"
                }))
                self.finish()
                
        except Exception as e:
            logging.error(f"获取AI分析股票列表失败: {e}", exc_info=True)
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"获取股票列表失败: {str(e)}"
            }))
            self.finish()


class DeleteAIAnalysisHandler(webBase.BaseHandler, ABC):
    """删除 AI 分析记录 Handler"""
    
    @gen.coroutine
    def post(self):
        """删除指定股票的分析记录"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取参数
            code = self.get_argument("code", default=None, strip=True)
            date = self.get_argument("date", default=None, strip=True)
            delete_all = self.get_argument("delete_all", default="false", strip=True).lower() == "true"
            
            if not code:
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "股票代码不能为空"
                }))
                self.finish()
                return
            
            try:
                if delete_all:
                    # 删除该股票的所有分析记录
                    delete_sql = "DELETE FROM cn_stock_ai_analysis WHERE code = %s"
                    result = self.db.execute(delete_sql, code)
                    message = f"已删除股票 {code} 的所有分析记录"
                elif date:
                    # 删除指定日期的分析记录
                    delete_sql = "DELETE FROM cn_stock_ai_analysis WHERE code = %s AND date = %s"
                    result = self.db.execute(delete_sql, code, date)
                    message = f"已删除股票 {code} 在 {date} 的分析记录"
                else:
                    # 如果没有指定日期，删除最新的记录
                    # MySQL 需要使用子查询来删除带 ORDER BY 和 LIMIT 的记录
                    delete_sql = """DELETE FROM cn_stock_ai_analysis 
                                   WHERE id = (
                                       SELECT id FROM (
                                           SELECT id FROM cn_stock_ai_analysis 
                                           WHERE code = %s 
                                           ORDER BY updated_at DESC 
                                           LIMIT 1
                                       ) AS temp
                                   )"""
                    result = self.db.execute(delete_sql, code)
                    message = f"已删除股票 {code} 的最新分析记录"
                
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "message": message,
                    "deleted_count": result if result else 0
                }))
                self.finish()
                
            except Exception as e:
                logging.error(f"删除AI分析记录失败: {e}", exc_info=True)
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"删除失败: {str(e)}"
                }))
                self.finish()
                
        except Exception as e:
            logging.error(f"删除AI分析记录失败: {e}", exc_info=True)
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"删除失败: {str(e)}"
            }))
            self.finish()
