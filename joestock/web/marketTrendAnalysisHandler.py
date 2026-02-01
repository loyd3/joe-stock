#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import json
import os
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from tornado.ioloop import IOLoop
import tornado.escape
import pandas as pd

import joestock.web.base as webBase
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

__author__ = 'joe'
__date__ = '2025/01/20'

# 导入 tradingagents 模块（市场趋势分析统一使用 tradingagents）
AIANALYSIS_AVAILABLE = False
AnalysisWorkflow = None
TradingAgentsGraph = None  # 向后兼容别名
DEFAULT_CONFIG = None

try:
    # 从 tradingagents 导入（统一模块）
    from joestock.tradingagents.default_config import DEFAULT_CONFIG
    from joestock.tradingagents.graph import AnalysisWorkflow, TradingAgentsGraph
    
    AIANALYSIS_AVAILABLE = True
    logging.info("✅ AIAnalysis 模块已成功导入（市场趋势分析，使用 tradingagents）")
except ImportError as e:
    AIANALYSIS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ AIAnalysis 模块导入失败: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")
    logging.error("市场趋势分析功能不可用，请检查 tradingagents 模块是否正确安装")
except Exception as e:
    AIANALYSIS_AVAILABLE = False
    import traceback
    error_detail = traceback.format_exc()
    logging.error(f"❌ AIAnalysis 模块导入时发生未知错误: {e}")
    logging.error(f"详细错误信息:\n{error_detail}")


class MarketTrendAnalysisHandler(webBase.BaseHandler, ABC):
    """AI 市场趋势分析 API Handler"""
    
    # 线程池用于执行耗时的分析任务
    _executor = None
    
    @classmethod
    def get_executor(cls):
        """获取或创建线程池"""
        if cls._executor is None:
            cls._executor = ThreadPoolExecutor(max_workers=2)
        return cls._executor
    
    @gen.coroutine
    def get(self):
        """处理市场趋势分析请求"""
        # 设置响应头
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.set_header('Pragma', 'no-cache')
        self.set_header('Expires', '0')
        
        # 获取参数
        market_type = self.get_argument("market_type", default="A股", strip=False)
        date = self.get_argument("date", default=None, strip=False)
        llm_provider = self.get_argument("llm_provider", default="deepseek", strip=False)
        llm_model = self.get_argument("llm_model", default=None, strip=False)
        research_depth = int(self.get_argument("research_depth", default="3", strip=False))
        use_cache = self.get_argument("use_cache", default="true", strip=False).lower() == "true"
        
        # 如果没有指定日期，使用今天
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            logging.info(f"开始市场趋势分析: market_type={market_type}, date={date}, "
                        f"llm_provider={llm_provider}, research_depth={research_depth}")
            
            # 检查缓存
            if use_cache:
                cached_result = self._get_cached_analysis(market_type, date)
                if cached_result:
                    logging.info(f"使用缓存的市场分析结果: market_type={market_type}, date={date}")
                    json_response = json.dumps(cached_result, ensure_ascii=False, default=str)
                    self.write(json_response)
                    self.finish()
                    return
            
            # 在线程池中执行分析
            executor = self.get_executor()
            result = yield IOLoop.current().run_in_executor(
                executor,
                self._run_market_analysis,
                market_type, date, llm_provider, llm_model, research_depth
            )
            
            # 确保返回格式统一
            if not isinstance(result, dict):
                result = {
                    "status": "error",
                    "message": "分析结果格式错误",
                    "market_type": market_type,
                    "date": date
                }
            
            # 如果分析成功，保存到数据库
            if result.get('status') == 'success':
                try:
                    # 先保存市场概览数据，获取ID
                    market_summary_id = None
                    if result.get('market_data') and result.get('market_data').get('market_summary'):
                        try:
                            market_summary_id = self._save_market_summary_to_db(
                                date=date,
                                summary_data=result.get('market_data').get('market_summary'),
                                market_type=market_type
                            )
                        except Exception as e:
                            logging.warning(f"保存市场概览数据失败: {e}", exc_info=True)
                    
                    # 保存分析结果，关联市场概览ID
                    self._save_analysis_to_db(
                        market_type=market_type,
                        date=date,
                        llm_provider=llm_provider,
                        llm_model=llm_model,
                        research_depth=research_depth,
                        result=result,
                        market_summary_id=market_summary_id
                    )
                except Exception as e:
                    logging.warning(f"保存市场分析结果到数据库失败: {e}", exc_info=True)
            
            # 返回结果
            json_response = json.dumps(result, ensure_ascii=False, default=str)
            self.write(json_response)
            self.finish()
            logging.info(f"市场趋势分析响应成功: market_type={market_type}, status={result.get('status')}")
            
        except Exception as e:
            logging.error(f"MarketTrendAnalysisHandler 处理异常：{e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"分析失败: {str(e)}",
                "market_type": market_type,
                "date": date
            }
            self.write(tornado.escape.json_encode(error_response))
            self.finish()
    
    def _get_cached_analysis(self, market_type, date):
        """从数据库获取缓存的分析结果（包含关联的市场概览数据）"""
        try:
            sql = """
                SELECT 
                    a.result,
                    a.market_summary_id,
                    s.total_stocks,
                    s.up_count,
                    s.down_count,
                    s.flat_count,
                    s.avg_change,
                    s.total_volume,
                    s.total_amount,
                    s.weekly_avg_change,
                    s.weekly_avg_volume,
                    s.weekly_avg_amount,
                    s.data_days
                FROM ai_market_analysis a
                LEFT JOIN market_summary_daily s ON a.market_summary_id = s.id
                WHERE a.market_type = %s AND a.date = %s 
                ORDER BY a.updated_at DESC 
                LIMIT 1
            """
            result = None
            try:
                result = self.db.query(sql, market_type, date)
            except Exception:
                # 回退：不使用 market_summary_id，直接读取结果
                fallback_sql = """
                    SELECT result 
                    FROM ai_market_analysis 
                    WHERE market_type = %s AND date = %s 
                    ORDER BY updated_at DESC 
                    LIMIT 1
                """
                result = self.db.query(fallback_sql, market_type, date)
            if result and len(result) > 0:
                row = result[0]
                cached_result = row.get('result')
                if cached_result:
                    if isinstance(cached_result, str):
                        analysis_data = json.loads(cached_result)
                    else:
                        analysis_data = cached_result
                    
                    # 如果有关联的市场概览数据，添加到结果中
                    if row.get('market_summary_id'):
                        if not analysis_data.get('market_data'):
                            analysis_data['market_data'] = {}
                        if not analysis_data['market_data'].get('market_summary'):
                            analysis_data['market_data']['market_summary'] = {
                                "total_stocks": row.get('total_stocks', 0),
                                "up_count": row.get('up_count', 0),
                                "down_count": row.get('down_count', 0),
                                "flat_count": row.get('flat_count', 0),
                                "avg_change": float(row.get('avg_change', 0) or 0),
                                "total_volume": float(row.get('total_volume', 0) or 0),
                                "total_amount": float(row.get('total_amount', 0) or 0),
                                "weekly_avg_change": float(row.get('weekly_avg_change', 0) or 0),
                                "weekly_avg_volume": float(row.get('weekly_avg_volume', 0) or 0),
                                "weekly_avg_amount": float(row.get('weekly_avg_amount', 0) or 0),
                                "data_days": row.get('data_days', 0)
                            }
                    
                    return analysis_data
        except Exception as e:
            logging.warning(f"获取缓存的市场分析结果失败: {e}", exc_info=True)
        return None
    
    def _save_analysis_to_db(self, market_type, date, llm_provider, llm_model, research_depth, result, market_summary_id=None):
        """保存分析结果到数据库"""
        try:
            # 表结构已在 init_all.sql 中定义，这里只进行数据保存
            # 如果没有提供 market_summary_id，尝试根据日期和市场类型查找
            if market_summary_id is None:
                try:
                    get_summary_sql = """
                        SELECT id FROM market_summary_daily 
                        WHERE date = %s AND market_type = %s
                        LIMIT 1
                    """
                    summary_result = self.db.query(get_summary_sql, date, market_type)
                    if summary_result and len(summary_result) > 0:
                        market_summary_id = summary_result[0].get('id')
                except Exception as e:
                    logging.warning(f"查找市场概览统计ID失败: {e}")
            
            # 保存或更新分析结果
            # 动态检测是否存在 market_summary_id 字段
            has_summary_col = False
            try:
                col_check = self.db.query("SHOW COLUMNS FROM ai_market_analysis LIKE 'market_summary_id'")
                has_summary_col = bool(col_check)
            except Exception:
                has_summary_col = False
            
            if has_summary_col:
                insert_sql = """
                    INSERT INTO ai_market_analysis 
                    (market_type, date, llm_provider, llm_model, research_depth, market_summary_id, result)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        llm_provider = VALUES(llm_provider),
                        llm_model = VALUES(llm_model),
                        research_depth = VALUES(research_depth),
                        market_summary_id = VALUES(market_summary_id),
                        result = VALUES(result),
                        updated_at = CURRENT_TIMESTAMP
                """
                result_json = json.dumps(result, ensure_ascii=False, default=str)
                self.db.execute(insert_sql, market_type, date, llm_provider, llm_model, research_depth, market_summary_id, result_json)
                logging.info(f"市场分析结果已保存到数据库: market_type={market_type}, date={date}, market_summary_id={market_summary_id}")
            else:
                insert_sql = """
                    INSERT INTO ai_market_analysis 
                    (market_type, date, llm_provider, llm_model, research_depth, result)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        llm_provider = VALUES(llm_provider),
                        llm_model = VALUES(llm_model),
                        research_depth = VALUES(research_depth),
                        result = VALUES(result),
                        updated_at = CURRENT_TIMESTAMP
                """
                result_json = json.dumps(result, ensure_ascii=False, default=str)
                self.db.execute(insert_sql, market_type, date, llm_provider, llm_model, research_depth, result_json)
                logging.info(f"市场分析结果已保存到数据库(无market_summary_id列): market_type={market_type}, date={date}")
        except Exception as e:
            logging.error(f"保存市场分析结果失败: {e}", exc_info=True)
            raise
    
    def _save_market_summary_to_db(self, date, summary_data, market_type='A股'):
        """保存市场概览数据到数据库，返回保存的记录ID"""
        try:
            # 表结构已在 init_all.sql 中定义
            insert_sql = """
                INSERT INTO market_summary_daily 
                (date, market_type, total_stocks, up_count, down_count, flat_count, 
                 avg_change, total_volume, total_amount, weekly_avg_change, 
                 weekly_avg_volume, weekly_avg_amount, data_days)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    total_stocks = VALUES(total_stocks),
                    up_count = VALUES(up_count),
                    down_count = VALUES(down_count),
                    flat_count = VALUES(flat_count),
                    avg_change = VALUES(avg_change),
                    total_volume = VALUES(total_volume),
                    total_amount = VALUES(total_amount),
                    weekly_avg_change = VALUES(weekly_avg_change),
                    weekly_avg_volume = VALUES(weekly_avg_volume),
                    weekly_avg_amount = VALUES(weekly_avg_amount),
                    data_days = VALUES(data_days),
                    updated_at = CURRENT_TIMESTAMP
            """
            
            self.db.execute(
                insert_sql,
                date,
                market_type,
                summary_data.get('total_stocks', 0),
                summary_data.get('up_count', 0),
                summary_data.get('down_count', 0),
                summary_data.get('flat_count', 0),
                summary_data.get('avg_change', 0),
                int(summary_data.get('total_volume', 0)),
                int(summary_data.get('total_amount', 0)),
                summary_data.get('weekly_avg_change', 0),
                int(summary_data.get('weekly_avg_volume', 0)),
                int(summary_data.get('weekly_avg_amount', 0)),
                summary_data.get('data_days', 0)
            )
            
            # 获取保存的记录ID（如果是更新，需要查询）
            get_id_sql = """
                SELECT id FROM market_summary_daily 
                WHERE date = %s AND market_type = %s
                LIMIT 1
            """
            result = self.db.query(get_id_sql, date, market_type)
            summary_id = result[0].get('id') if result and len(result) > 0 else None
            
            logging.info(f"市场概览数据已保存到数据库: date={date}, summary_id={summary_id}")
            return summary_id
        except Exception as e:
            logging.error(f"保存市场概览数据失败: {e}", exc_info=True)
            raise
    
    def _run_market_analysis(self, market_type, date, llm_provider, llm_model, research_depth):
        """执行市场趋势分析（使用tradingagents框架）"""
        try:
            # 检查 tradingagents 是否可用
            if not AIANALYSIS_AVAILABLE:
                return {
                    "status": "error",
                    "message": "tradingagents 模块不可用，请检查配置",
                    "market_type": market_type,
                    "date": date
                }
            
            # 1. 获取市场数据
            market_data = self._get_market_data(market_type, date)
            if not market_data:
                return {
                    "status": "error",
                    "message": "无法获取市场数据",
                    "market_type": market_type,
                    "date": date
                }
            
            # 2. 获取LLM配置（Ollama 不需要 API 密钥，从 AI 配置页读取 base_url 与模型）
            api_keys = self._get_api_keys(llm_provider)
            if not api_keys and llm_provider.lower() != 'ollama':
                return {
                    "status": "error",
                    "message": f"未配置 {llm_provider} API密钥",
                    "market_type": market_type,
                    "date": date
                }
            
            # 3. 创建配置
            config = DEFAULT_CONFIG.copy()
            config["llm_provider"] = llm_provider
            
            # 设置模型（Ollama 从 AI 配置页读取默认模型）
            if not llm_model:
                provider_default_models = {
                    'dashscope': 'qwen-plus',
                    'deepseek': 'deepseek-chat',
                    'openai': 'gpt-4',
                    'google': 'gemini-pro',
                    'ollama': 'qwen3:30b',
                }
                if llm_provider.lower() == 'ollama':
                    try:
                        from joestock.web.user_utils import get_user_id_from_session
                        from joestock.lib.ai.config_manager import AIConfigManager
                        uid = get_user_id_from_session(self)
                        cfg_model = AIConfigManager.get_config('ollama', 'default_model', user_id=uid)
                        if cfg_model:
                            llm_model = cfg_model
                        else:
                            llm_model = provider_default_models.get(llm_provider.lower(), 'qwen3:30b')
                    except Exception:
                        llm_model = provider_default_models.get(llm_provider.lower(), 'qwen3:30b')
                else:
                    llm_model = provider_default_models.get(llm_provider.lower(), 'qwen-plus')
            
            config["deep_think_llm"] = llm_model
            config["quick_think_llm"] = llm_model
            
            # 设置API密钥
            if api_keys:
                for key, value in api_keys.items():
                    config[key] = value
            
            # 根据研究深度调整配置
            # 根据研究深度调整配置（只支持1-3级）
            if research_depth == 1:  # 快速分析
                config["max_debate_rounds"] = 0
                config["max_risk_discuss_rounds"] = 0
            elif research_depth == 2:  # 标准分析
                config["max_debate_rounds"] = 0
                config["max_risk_discuss_rounds"] = 0
            else:  # 深度分析（3级）
                config["max_debate_rounds"] = 0
                config["max_risk_discuss_rounds"] = 0
            
            config["memory_enabled"] = True
            config["online_tools"] = True
            config["enable_parallel_analysts"] = True
            config["enable_parallel_data_fetch"] = True
            # 辩论功能始终开启
            config["enable_debates"] = True
            
            # 设置后端URL（Ollama 从 AI 配置页读取 base_url）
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
                    from joestock.web.user_utils import get_user_id_from_session
                    from joestock.lib.ai.config_manager import AIConfigManager
                    uid = get_user_id_from_session(self)
                    config["backend_url"] = AIConfigManager.get_config('ollama', 'base_url', user_id=uid) or "http://localhost:11435"
                except Exception:
                    config["backend_url"] = "http://localhost:11435"
            
            # 4. 初始化交易图（使用市场、新闻、社交媒体分析师）
            analysts = ['market', 'news', 'social']  # 市场分析使用这三个分析师
            logging.info(f"初始化市场趋势分析引擎: analysts={analysts}, market_type={market_type}")
            graph = AnalysisWorkflow(analysts=analysts, config=config, debug=False)
            
            # 5. 创建市场分析标识符（使用市场类型作为标识）
            market_identifier = self._get_market_identifier(market_type)
            
                    # 6. 执行市场分析（使用 tradingagents 框架）
            logging.info(f"开始市场趋势分析: market_identifier={market_identifier}, date={date}")
            state, decision = graph.propagate(market_identifier, date)
            
            # 7. 格式化分析结果
            formatted_result = self._format_market_analysis_result(
                state, decision, market_data, market_type, date
            )
            
            return {
                "status": "success",
                "market_type": market_type,
                "date": date,
                "market_data": market_data,
                "analysis": formatted_result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            error_msg = str(e)
            logging.error(f"市场趋势分析执行失败: {e}", exc_info=True)
            
            # 检查是否是认证错误，如果是则清除缓存并重试
            is_auth_error = False
            error_str_lower = error_msg.lower()
            auth_indicators = ['authentication', '401', 'invalid api key', 'unauthorized', 'authentication fails']
            
            for indicator in auth_indicators:
                if indicator in error_str_lower:
                    is_auth_error = True
                    break
            
            if is_auth_error:
                logging.warning(f"🔐 检测到认证错误，尝试清除缓存并重新获取 API key...")
                try:
                    from joestock.web.user_utils import get_user_id_from_session
                    # 使用项目通用的 API key 管理（从 tradingagents 工具模块，这是通用工具）
                    try:
                        from joestock.tradingagents.utils.api_key_manager import clear_api_key_cache, handle_auth_error
                    except ImportError:
                        # 仅使用 tradingagents；不可用时使用本地占位
                        def clear_api_key_cache(*args, **kwargs):
                            pass
                        def handle_auth_error(e, provider, user_id, api_key):
                            return None
                    
                    user_id = get_user_id_from_session(self)
                    # 清除缓存
                    clear_api_key_cache(provider=llm_provider.lower(), user_id=user_id)
                    # 处理认证错误（会从数据库重新获取）
                    new_key = handle_auth_error(e, llm_provider.lower(), user_id, None)
                    
                    if new_key:
                        logging.info(f"🔄 已获取新的 API key，请重试请求")
                        return {
                            "status": "error",
                            "message": f"API key 认证失败，已自动刷新。请重试请求。原始错误: {error_msg}",
                            "market_type": market_type,
                            "date": date,
                            "retry": True
                        }
                except Exception as retry_error:
                    logging.error(f"处理认证错误失败: {retry_error}", exc_info=True)
            
            return {
                "status": "error",
                "message": f"分析执行失败: {error_msg}",
                "market_type": market_type,
                "date": date
            }
    
    def _get_market_identifier(self, market_type):
        """获取市场标识符"""
        market_identifiers = {
            "A股": "中国A股市场",
            "港股": "香港股市",
            "美股": "美国股市"
        }
        return market_identifiers.get(market_type, market_type)
    
    def _format_market_analysis_result(self, state, decision, market_data, market_type, date):
        """格式化市场分析结果"""
        try:
            result = {
                "trend": "震荡",  # 默认值
                "summary": "",
                "key_points": [],
                "risk_assessment": "中",
                "recommendations": [],
                "reports": {},
                "debate": {}
            }
            
            # 提取报告
            if state.get("market_report"):
                result["reports"]["market_report"] = state.get("market_report")
            if state.get("news_report"):
                result["reports"]["news_report"] = state.get("news_report")
            if state.get("sentiment_report"):
                result["reports"]["sentiment_report"] = state.get("sentiment_report")
            
            # 提取辩论结果
            investment_debate = state.get("investment_debate_state", {})
            if investment_debate:
                result["debate"]["investment"] = {
                    "bull_view": investment_debate.get("bull_history", ""),
                    "bear_view": investment_debate.get("bear_history", ""),
                    "judge_decision": investment_debate.get("judge_decision", "")
                }
            
            risk_debate = state.get("risk_debate_state", {})
            if risk_debate:
                result["debate"]["risk"] = {
                    "risky_view": risk_debate.get("risky_history", ""),
                    "safe_view": risk_debate.get("safe_history", ""),
                    "neutral_view": risk_debate.get("neutral_history", ""),
                    "judge_decision": risk_debate.get("judge_decision", "")
                }
            
            # 提取决策
            if decision:
                decision_action = decision.get("action", "")
                decision_reasoning = decision.get("reasoning", "")
                decision_confidence = decision.get("confidence", 0.5)
                
                # 根据决策判断趋势
                if "买入" in decision_action or "看涨" in decision_action:
                    result["trend"] = "上涨"
                elif "卖出" in decision_action or "看跌" in decision_action:
                    result["trend"] = "下跌"
                else:
                    result["trend"] = "震荡"
                
                result["summary"] = decision_reasoning
                result["confidence"] = decision_confidence
            
            # 从报告中提取关键点
            all_reports = "\n".join([
                result["reports"].get("market_report", ""),
                result["reports"].get("news_report", ""),
                result["reports"].get("sentiment_report", "")
            ])
            
            # 提取关键点（简化实现）
            key_points = []
            lines = all_reports.split('\n')
            for line in lines:
                line = line.strip()
                if line and (line.startswith('-') or line.startswith('•') or line.startswith('1.') or line.startswith('2.')):
                    key_points.append(line)
                    if len(key_points) >= 5:
                        break
            result["key_points"] = key_points[:5]
            
            # 从风险辩论中提取风险评估
            if risk_debate:
                risk_decision = risk_debate.get("judge_decision", "")
                if "高风险" in risk_decision or "风险较高" in risk_decision:
                    result["risk_assessment"] = "高"
                elif "低风险" in risk_decision or "风险较低" in risk_decision:
                    result["risk_assessment"] = "低"
                else:
                    result["risk_assessment"] = "中"
            
            # 提取投资建议
            if decision and decision.get("reasoning"):
                recommendations = []
                reasoning = decision.get("reasoning", "")
                # 简化提取建议
                if "建议" in reasoning or "推荐" in reasoning:
                    recommendations.append("根据市场分析，建议关注市场动态和风险控制")
                result["recommendations"] = recommendations
            
            # 构建综合摘要
            if not result["summary"]:
                summary_parts = []
                if result["reports"].get("market_report"):
                    summary_parts.append(f"市场分析：{result['reports']['market_report'][:200]}...")
                if result["reports"].get("news_report"):
                    summary_parts.append(f"新闻分析：{result['reports']['news_report'][:200]}...")
                if result["reports"].get("sentiment_report"):
                    summary_parts.append(f"情绪分析：{result['reports']['sentiment_report'][:200]}...")
                result["summary"] = "\n\n".join(summary_parts) if summary_parts else "市场分析完成"
            
            return result
            
        except Exception as e:
            logging.error(f"格式化市场分析结果失败: {e}", exc_info=True)
            return {
                "trend": "震荡",
                "summary": f"分析完成，但格式化结果时出错: {str(e)}",
                "key_points": [],
                "risk_assessment": "中",
                "recommendations": []
            }
    
    def _get_market_data(self, market_type, date):
        """获取市场数据（最近一周）"""
        try:
            # 计算最近一周的日期范围
            from datetime import datetime, timedelta
            end_date = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
            start_date = end_date - timedelta(days=7)
            
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            market_data = {
                "market_type": market_type,
                "date": date,
                "date_range": {
                    "start": start_date_str,
                    "end": end_date_str
                },
                "indices": [],
                "sector_performance": [],
                "market_summary": {},
                "weekly_trend": {}
            }
            
            if market_type == "A股":
                # 获取A股主要指数数据
                indices = [
                    {"code": "000001", "name": "上证指数"},
                    {"code": "399001", "name": "深证成指"},
                    {"code": "399006", "name": "创业板指"},
                    {"code": "000688", "name": "科创50"},
                ]
                
                for idx in indices:
                    try:
                        # 获取最近一周的指数数据
                        idx_data = self._get_index_weekly_data(idx["code"], start_date_str, end_date_str)
                        if idx_data:
                            market_data["indices"].append({
                                "code": idx["code"],
                                "name": idx["name"],
                                **idx_data
                            })
                    except Exception as e:
                        logging.warning(f"获取指数 {idx['name']} 数据失败: {e}")
                
                # 获取市场概览（最近一周的平均值）
                market_data["market_summary"] = self._get_market_summary_weekly(start_date_str, end_date_str)
                
                # 计算一周趋势
                market_data["weekly_trend"] = self._calculate_weekly_trend(market_data["indices"])
            
            return market_data
            
        except Exception as e:
            logging.error(f"获取市场数据失败: {e}", exc_info=True)
            return None
    
    def _get_index_weekly_data(self, code, start_date, end_date):
        """获取指数最近一周的数据（使用tushare或akshare）"""
        try:
            # 指数代码映射（A股主要指数）
            index_mapping = {
                "000001": "000001.SH",  # 上证指数
                "399001": "399001.SZ",  # 深证成指
                "399006": "399006.SZ",  # 创业板指
                "000688": "000688.SH",  # 科创50
            }
            
            # 指数名称映射（用于akshare）
            index_name_mapping = {
                "000001": "sh000001",  # 上证指数
                "399001": "sz399001",  # 深证成指
                "399006": "sz399006",  # 创业板指
                "000688": "sh000688",  # 科创50
            }
            
            ts_code = index_mapping.get(code, f"{code}.SH")
            ak_symbol = index_name_mapping.get(code, code)
            
            # 优先使用tushare获取指数数据
            index_data = None
            try:
                # 使用 tushare 工具（从 tradingagents 工具模块，这是通用工具）
                try:
                    from joestock.tradingagents.dataflows.tushare_utils import get_tushare_provider
                except ImportError:
                    # 仅使用 tradingagents；不可用时使用本地 tushare 初始化
                    def get_tushare_provider():
                        try:
                            import tushare as ts
                            from joestock.lib.tushare_token import get_tushare_token
                            token = get_tushare_token()
                            if token:
                                ts.set_token(token)
                                provider = type('Provider', (), {'api': ts.pro_api(), 'connected': True})()
                                return provider
                        except Exception:
                            pass
                        return type('Provider', (), {'api': None, 'connected': False})()
                provider = get_tushare_provider()
                if provider and provider.connected:
                    # 使用tushare的index_daily接口
                    start_date_ts = start_date.replace('-', '')
                    end_date_ts = end_date.replace('-', '')
                    
                    try:
                        # tushare指数日线数据接口
                        index_data = provider.api.index_daily(
                            ts_code=ts_code,
                            start_date=start_date_ts,
                            end_date=end_date_ts
                        )
                        logging.info(f"✅ 使用Tushare获取指数{code}数据成功: {len(index_data) if index_data is not None else 0}条")
                    except Exception as e:
                        logging.warning(f"Tushare获取指数数据失败，尝试akshare: {e}")
                        index_data = None
            except Exception as e:
                logging.warning(f"Tushare不可用，尝试akshare: {e}")
                index_data = None
            
            # 如果tushare失败，使用akshare
            if index_data is None or (hasattr(index_data, 'empty') and index_data.empty):
                try:
                    import akshare as ak
                    # akshare获取指数数据
                    index_data = ak.tool_trade_date_hist_sina(symbol=ak_symbol)
                    if index_data is not None and not index_data.empty:
                        # 筛选日期范围
                        index_data['date'] = pd.to_datetime(index_data['date'])
                        start_dt = pd.to_datetime(start_date)
                        end_dt = pd.to_datetime(end_date)
                        index_data = index_data[(index_data['date'] >= start_dt) & (index_data['date'] <= end_dt)]
                        logging.info(f"✅ 使用AKShare获取指数{code}数据成功: {len(index_data)}条")
                except Exception as e:
                    logging.warning(f"AKShare获取指数数据失败: {e}")
                    index_data = None
            
            # 如果都失败，尝试从数据库获取（作为备用）
            if index_data is None or (hasattr(index_data, 'empty') and index_data.empty):
                logging.info(f"尝试从数据库获取指数{code}数据（备用方案）")
                sql = """
                    SELECT date, close, p_change, volume, amount, high, low, open
                    FROM stock_daily 
                    WHERE code = %s AND date >= %s AND date <= %s
                    ORDER BY date ASC
                """
                result = self.db.query(sql, code, start_date, end_date)
                if result and len(result) > 0:
                    # 处理数据库数据（与原来相同）
                    closes = [float(row.get('close', 0)) for row in result if row.get('close')]
                    p_changes = [float(row.get('p_change', 0)) for row in result if row.get('p_change')]
                    volumes = [float(row.get('volume', 0)) for row in result if row.get('volume')]
                    amounts = [float(row.get('amount', 0)) for row in result if row.get('amount')]
                    highs = [float(row.get('high', 0)) for row in result if row.get('high')]
                    lows = [float(row.get('low', 0)) for row in result if row.get('low')]
                    
                    latest = result[-1]
                    first_close = closes[0] if closes else 0
                    last_close = closes[-1] if closes else 0
                    weekly_change = ((last_close - first_close) / first_close * 100) if first_close > 0 else 0
                    
                    daily_data = []
                    for row in result:
                        daily_data.append({
                            "date": row.get('date'),
                            "close": float(row.get('close', 0)),
                            "p_change": float(row.get('p_change', 0)),
                            "volume": float(row.get('volume', 0)),
                            "amount": float(row.get('amount', 0)),
                            "high": float(row.get('high', 0)),
                            "low": float(row.get('low', 0)),
                            "open": float(row.get('open', 0))
                        })
                    
                    return {
                        "close": float(latest.get('close', 0)),
                        "p_change": float(latest.get('p_change', 0)),
                        "weekly_change": round(weekly_change, 2),
                        "volume": float(latest.get('volume', 0)),
                        "amount": float(latest.get('amount', 0)),
                        "high": max(highs) if highs else 0,
                        "low": min(lows) if lows else 0,
                        "open": float(result[0].get('open', 0)) if result else 0,
                        "avg_volume": sum(volumes) / len(volumes) if volumes else 0,
                        "avg_amount": sum(amounts) / len(amounts) if amounts else 0,
                        "daily_data": daily_data,
                        "data_count": len(result)
                    }
            
            # 处理tushare或akshare返回的数据
            if index_data is not None and not (hasattr(index_data, 'empty') and index_data.empty):
                import pandas as pd
                
                # 标准化列名
                if 'trade_date' in index_data.columns:
                    index_data['date'] = pd.to_datetime(index_data['trade_date'])
                elif 'date' in index_data.columns:
                    index_data['date'] = pd.to_datetime(index_data['date'])
                
                # 标准化价格列名
                close_col = None
                for col in ['close', '收盘', 'close_price']:
                    if col in index_data.columns:
                        close_col = col
                        break
                
                open_col = None
                for col in ['open', '开盘', 'open_price']:
                    if col in index_data.columns:
                        open_col = col
                        break
                
                high_col = None
                for col in ['high', '最高', 'high_price']:
                    if col in index_data.columns:
                        high_col = col
                        break
                
                low_col = None
                for col in ['low', '最低', 'low_price']:
                    if col in index_data.columns:
                        low_col = col
                        break
                
                pct_chg_col = None
                for col in ['pct_chg', '涨跌幅', 'p_change', 'change_pct']:
                    if col in index_data.columns:
                        pct_chg_col = col
                        break
                
                vol_col = None
                for col in ['vol', 'volume', '成交量', 'amount']:
                    if col in index_data.columns:
                        vol_col = col
                        break
                
                # 计算统计数据
                if close_col and len(index_data) > 0:
                    closes = index_data[close_col].astype(float).tolist()
                    first_close = closes[0] if closes else 0
                    last_close = closes[-1] if closes else 0
                    weekly_change = ((last_close - first_close) / first_close * 100) if first_close > 0 else 0
                    
                    latest = index_data.iloc[-1]
                    
                    # 构建每日数据
                    daily_data = []
                    for _, row in index_data.iterrows():
                        daily_data.append({
                            "date": row['date'].strftime('%Y-%m-%d') if hasattr(row['date'], 'strftime') else str(row['date']),
                            "close": float(row[close_col]) if close_col else 0,
                            "p_change": float(row[pct_chg_col]) if pct_chg_col and pct_chg_col in row else 0,
                            "volume": float(row[vol_col]) if vol_col and vol_col in row else 0,
                            "amount": float(row[vol_col]) if vol_col and vol_col in row else 0,
                            "high": float(row[high_col]) if high_col and high_col in row else 0,
                            "low": float(row[low_col]) if low_col and low_col in row else 0,
                            "open": float(row[open_col]) if open_col and open_col in row else 0
                        })
                    
                    highs = index_data[high_col].astype(float).tolist() if high_col and high_col in index_data.columns else []
                    lows = index_data[low_col].astype(float).tolist() if low_col and low_col in index_data.columns else []
                    volumes = index_data[vol_col].astype(float).tolist() if vol_col and vol_col in index_data.columns else []
                    
                    return {
                        "close": float(latest[close_col]) if close_col else 0,
                        "p_change": float(latest[pct_chg_col]) if pct_chg_col and pct_chg_col in latest else 0,
                        "weekly_change": round(weekly_change, 2),
                        "volume": float(latest[vol_col]) if vol_col and vol_col in latest else 0,
                        "amount": float(latest[vol_col]) if vol_col and vol_col in latest else 0,
                        "high": max(highs) if highs else 0,
                        "low": min(lows) if lows else 0,
                        "open": float(index_data.iloc[0][open_col]) if open_col and open_col in index_data.columns and len(index_data) > 0 else 0,
                        "avg_volume": sum(volumes) / len(volumes) if volumes else 0,
                        "avg_amount": sum(volumes) / len(volumes) if volumes else 0,
                        "daily_data": daily_data,
                        "data_count": len(index_data)
                    }
            
            # 如果所有方法都失败，返回空结构
            logging.warning(f"所有方法都无法获取指数{code}数据")
            return {
                "close": 0,
                "p_change": 0,
                "weekly_change": 0,
                "volume": 0,
                "amount": 0,
                "high": 0,
                "low": 0,
                "open": 0,
                "avg_volume": 0,
                "avg_amount": 0,
                "daily_data": [],
                "data_count": 0
            }
        except Exception as e:
            logging.warning(f"获取指数一周数据失败: {e}", exc_info=True)
            return None
    
    def _get_market_summary_weekly(self, start_date, end_date):
        """获取市场概览（最近一周）"""
        try:
            # 从 cn_stock_spot 表获取最近一周的涨跌统计
            sql = """
                SELECT 
                    date,
                    COUNT(*) as total,
                    SUM(CASE WHEN change_rate > 0 THEN 1 ELSE 0 END) as up_count,
                    SUM(CASE WHEN change_rate < 0 THEN 1 ELSE 0 END) as down_count,
                    SUM(CASE WHEN change_rate = 0 OR change_rate IS NULL THEN 1 ELSE 0 END) as flat_count,
                    AVG(change_rate) as avg_change,
                    SUM(volume) as total_volume,
                    SUM(deal_amount) as total_amount
                FROM cn_stock_spot 
                WHERE date >= %s AND date <= %s AND code REGEXP '^[0-9]{6}$'
                GROUP BY date
                ORDER BY date ASC
            """
            result = self.db.query(sql, start_date, end_date)
            
            if result and len(result) > 0:
                # 计算一周的平均值
                total_stocks = sum(int(row.get('total', 0)) for row in result)
                up_count = sum(int(row.get('up_count', 0)) for row in result)
                down_count = sum(int(row.get('down_count', 0)) for row in result)
                flat_count = sum(int(row.get('flat_count', 0)) for row in result)
                avg_changes = [float(row.get('avg_change', 0)) for row in result if row.get('avg_change')]
                total_volumes = [float(row.get('total_volume', 0)) for row in result if row.get('total_volume')]
                total_amounts = [float(row.get('total_amount', 0)) for row in result if row.get('total_amount')]
                
                # 最新一天的数据
                latest = result[-1]
                
                # 每日数据
                daily_summary = []
                for row in result:
                    daily_summary.append({
                        "date": row.get('date'),
                        "total_stocks": int(row.get('total', 0)),
                        "up_count": int(row.get('up_count', 0)),
                        "down_count": int(row.get('down_count', 0)),
                        "flat_count": int(row.get('flat_count', 0)),
                        "avg_change": float(row.get('avg_change', 0)),
                        "total_volume": float(row.get('total_volume', 0)),
                        "total_amount": float(row.get('total_amount', 0))
                    })
                
                summary_data = {
                    "total_stocks": int(latest.get('total', 0)),  # 最新一天的总股票数
                    "up_count": int(latest.get('up_count', 0)),  # 最新一天的上涨数
                    "down_count": int(latest.get('down_count', 0)),  # 最新一天的下跌数
                    "flat_count": int(latest.get('flat_count', 0)),  # 最新一天的平盘数
                    "avg_change": float(latest.get('avg_change', 0) or 0),  # 最新一天的平均涨跌幅
                    "total_volume": float(latest.get('total_volume', 0) or 0),  # 最新一天的总成交量
                    "total_amount": float(latest.get('total_amount', 0) or 0),  # 最新一天的总成交额
                    "weekly_avg_change": sum(avg_changes) / len(avg_changes) if avg_changes else 0,  # 一周平均涨跌幅
                    "weekly_avg_volume": sum(total_volumes) / len(total_volumes) if total_volumes else 0,  # 一周平均成交量
                    "weekly_avg_amount": sum(total_amounts) / len(total_amounts) if total_amounts else 0,  # 一周平均成交额
                    "daily_summary": daily_summary,  # 每日详细数据
                    "data_days": len(result)  # 数据天数
                }
                
                # 保存到数据库（返回ID，但不在这里使用，会在保存分析结果时关联）
                try:
                    self._save_market_summary_to_db(end_date_str, summary_data, 'A股')
                except Exception as e:
                    logging.warning(f"保存市场概览数据到数据库失败: {e}", exc_info=True)
                
                return summary_data
        except Exception as e:
            logging.warning(f"获取市场概览失败: {e}", exc_info=True)
        
        return {}
    
    def _calculate_weekly_trend(self, indices):
        """计算一周趋势"""
        try:
            if not indices or len(indices) == 0:
                return {}
            
            # 统计一周内各指数的表现
            up_count = 0
            down_count = 0
            total_weekly_change = 0
            
            for idx in indices:
                weekly_change = idx.get('weekly_change', 0)
                total_weekly_change += weekly_change
                if weekly_change > 0:
                    up_count += 1
                elif weekly_change < 0:
                    down_count += 1
            
            avg_weekly_change = total_weekly_change / len(indices) if indices else 0
            
            # 判断整体趋势
            if avg_weekly_change > 1:
                trend = "强势上涨"
            elif avg_weekly_change > 0:
                trend = "温和上涨"
            elif avg_weekly_change > -1:
                trend = "震荡整理"
            elif avg_weekly_change > -3:
                trend = "温和下跌"
            else:
                trend = "大幅下跌"
            
            return {
                "trend": trend,
                "avg_weekly_change": round(avg_weekly_change, 2),
                "up_indices": up_count,
                "down_indices": down_count,
                "total_indices": len(indices)
            }
        except Exception as e:
            logging.warning(f"计算一周趋势失败: {e}")
            return {}
    
    def _get_api_keys(self, llm_provider):
        """获取API密钥"""
        try:
            provider_config_map = {
                'dashscope': 'api_key_dashscope',
                'deepseek': 'api_key_deepseek',
                'openai': 'api_key_openai',
                'anthropic': 'api_key_anthropic',
                'google': 'api_key_google',
            }
            
            api_key_config_key = provider_config_map.get(llm_provider.lower())
            if not api_key_config_key:
                api_key_config_key = f"api_key_{llm_provider.lower()}"
            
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
                    return {'dashscope_api_key': env_val}
                elif llm_provider.lower() == 'openai':
                    return {'openai_api_key': env_val}
                elif llm_provider.lower() == 'anthropic':
                    return {'anthropic_api_key': env_val}
                elif llm_provider.lower() == 'google':
                    return {'google_api_key': env_val}
                elif llm_provider.lower() == 'deepseek':
                    return {'deepseek_api_key': env_val}
                else:
                    return {f"{llm_provider.lower()}_api_key": env_val}
            
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            # 使用统一的API key管理器（支持缓存和错误重试）
            # 注意：这是通用工具函数，不是核心分析功能
            try:
                from joestock.tradingagents.utils.api_key_manager import get_api_key_from_db
            except ImportError:
                # 仅使用 tradingagents；不可用时使用环境变量
                def get_api_key_from_db(provider, user_id=None, fallback_to_env=True, use_cache=True):
                    env_map = {
                        'dashscope': 'DASHSCOPE_API_KEY',
                        'alibaba': 'DASHSCOPE_API_KEY',
                        'openai': 'OPENAI_API_KEY',
                        'anthropic': 'ANTHROPIC_API_KEY',
                        'google': 'GOOGLE_API_KEY',
                        'deepseek': 'DEEPSEEK_API_KEY',
                    }
                    env_key = env_map.get(provider.lower())
                    return os.environ.get(env_key) if env_key else None
            
            api_key = get_api_key_from_db(
                provider=llm_provider.lower(),
                user_id=user_id,
                fallback_to_env=True,
                use_cache=True
            )
            
            if not api_key:
                logging.warning(f"未找到 {llm_provider} API密钥")
                return None
            
            # 根据提供商返回对应格式的配置
            provider_key_map = {
                'dashscope': 'dashscope_api_key',
                'alibaba': 'dashscope_api_key',
                'openai': 'openai_api_key',
                'anthropic': 'anthropic_api_key',
                'google': 'google_api_key',
                'deepseek': 'deepseek_api_key',
            }
            
            config_key = provider_key_map.get(llm_provider.lower(), f"{llm_provider.lower()}_api_key")
            return {config_key: api_key}
            
        except Exception as e:
            logging.error(f"获取API密钥失败: {e}", exc_info=True)
            return None
    
    


class SyncMarketSummaryHandler(webBase.BaseHandler, ABC):
    """同步市场概览数据到数据库"""
    
    @gen.coroutine
    def post(self):
        """触发市场概览数据的获取和保存"""
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        
        try:
            from datetime import datetime, timedelta
            
            # 获取参数
            date = self.get_argument("date", default=None, strip=False)
            market_type = self.get_argument("market_type", default="A股", strip=False)
            
            # 如果没有指定日期，使用今天
            if not date:
                date = datetime.now().strftime('%Y-%m-%d')
            
            # 计算最近一周的日期范围
            end_date = datetime.strptime(date, '%Y-%m-%d')
            start_date = end_date - timedelta(days=7)
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            logging.info(f"开始同步市场概览数据: date={date}, market_type={market_type}")
            
            # 获取市场概览数据（会自动保存到数据库）
            handler = MarketTrendAnalysisHandler(self.application, self.request)
            summary_data = handler._get_market_summary_weekly(start_date_str, end_date_str)
            
            if summary_data:
                self.write(json.dumps({
                    "status": "success",
                    "message": "市场概览数据已同步到数据库",
                    "date": date,
                    "market_type": market_type,
                    "data": summary_data
                }, ensure_ascii=False, default=str))
            else:
                self.write(json.dumps({
                    "status": "error",
                    "message": "无法获取市场概览数据，请检查数据源",
                    "date": date,
                    "market_type": market_type
                }, ensure_ascii=False, default=str))
            
        except Exception as e:
            logging.error(f"同步市场概览数据失败: {e}", exc_info=True)
            self.write(json.dumps({
                "status": "error",
                "message": f"同步失败: {str(e)}"
            }, ensure_ascii=False, default=str))
        
        self.finish()


class GetMarketAnalysisListHandler(webBase.BaseHandler, ABC):
    """获取市场分析记录列表 Handler"""
    
    @gen.coroutine
    def get(self):
        """从数据库获取市场分析记录列表"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            page = int(self.get_argument("page", default=1, strip=True))
            page_size = int(self.get_argument("page_size", default=20, strip=True))
            search = self.get_argument("search", default="", strip=True)
            market_type_filter = self.get_argument("market_type", default="", strip=True)
            
            # 计算偏移量
            offset = (page - 1) * page_size
            
            try:
                # 构建查询SQL
                where_conditions = []
                params = []
                
                if search:
                    where_conditions.append("(market_type LIKE %s OR date LIKE %s)")
                    search_pattern = f"%{search}%"
                    params.extend([search_pattern, search_pattern])
                
                if market_type_filter:
                    where_conditions.append("market_type = %s")
                    params.append(market_type_filter)
                
                where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
                
                # 总数查询
                count_sql = f"SELECT COUNT(*) as total FROM ai_market_analysis {where_clause}"
                count_result = self.db.query(count_sql, *params) if params else self.db.query(count_sql)
                
                # 列表查询
                list_sql = f"""
                    SELECT 
                        id,
                        market_type,
                        date,
                        llm_provider,
                        llm_model,
                        research_depth,
                        created_at,
                        updated_at
                    FROM ai_market_analysis 
                    {where_clause}
                    ORDER BY updated_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([page_size, offset])
                list_result = self.db.query(list_sql, *params) if params else self.db.query(list_sql, page_size, offset)
                
                # 处理查询结果
                total = 0
                if count_result and len(count_result) > 0:
                    total = count_result[0].get('total', 0)
                
                analysis_list = []
                if list_result:
                    for row in list_result:
                        analysis_item = {
                            'id': row.get('id', 0),
                            'market_type': row.get('market_type', ''),
                            'date': row.get('date', ''),
                            'llm_provider': row.get('llm_provider', ''),
                            'llm_model': row.get('llm_model', ''),
                            'research_depth': row.get('research_depth', 0),
                            'market_summary_id': row.get('market_summary_id'),
                            'created_at': row.get('created_at', '').strftime('%Y-%m-%d %H:%M:%S') if row.get('created_at') else '',
                            'updated_at': row.get('updated_at', '').strftime('%Y-%m-%d %H:%M:%S') if row.get('updated_at') else ''
                        }
                        analysis_list.append(analysis_item)
                
                # 返回结果
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "data": {
                        "list": analysis_list,
                        "total": total,
                        "page": page,
                        "page_size": page_size,
                        "total_pages": (total + page_size - 1) // page_size if total > 0 else 0
                    }
                }))
                self.finish()
                
            except Exception as e:
                logging.error(f"查询市场分析记录列表失败: {e}", exc_info=True)
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"查询失败: {str(e)}"
                }))
                self.finish()
                
        except Exception as e:
            logging.error(f"GetMarketAnalysisListHandler 处理异常：{e}", exc_info=True)
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"处理失败: {str(e)}"
            }))
            self.finish()


class DeleteMarketAnalysisHandler(webBase.BaseHandler, ABC):
    """删除市场分析记录 Handler"""
    
    @gen.coroutine
    def post(self):
        """删除市场分析记录"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取参数
            analysis_id = self.get_argument("id", default=None, strip=True)
            market_type = self.get_argument("market_type", default=None, strip=True)
            date = self.get_argument("date", default=None, strip=True)
            delete_all = self.get_argument("delete_all", default="false", strip=True).lower() == "true"
            
            if not analysis_id and not (market_type and date):
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": "请提供分析ID或市场类型和日期"
                }))
                self.finish()
                return
            
            try:
                deleted_count = 0
                
                if delete_all and market_type:
                    # 删除该市场类型的所有记录
                    delete_sql = "DELETE FROM ai_market_analysis WHERE market_type = %s"
                    if date:
                        delete_sql += " AND date = %s"
                        self.db.execute(delete_sql, market_type, date)
                    else:
                        self.db.execute(delete_sql, market_type)
                    deleted_count = self.db.cursor.rowcount if hasattr(self.db, 'cursor') else 1
                elif analysis_id:
                    # 根据ID删除
                    delete_sql = "DELETE FROM ai_market_analysis WHERE id = %s"
                    self.db.execute(delete_sql, analysis_id)
                    deleted_count = self.db.cursor.rowcount if hasattr(self.db, 'cursor') else 1
                elif market_type and date:
                    # 根据市场类型和日期删除
                    delete_sql = "DELETE FROM ai_market_analysis WHERE market_type = %s AND date = %s"
                    self.db.execute(delete_sql, market_type, date)
                    deleted_count = self.db.cursor.rowcount if hasattr(self.db, 'cursor') else 1
                
                logging.info(f"删除市场分析记录: deleted_count={deleted_count}")
                
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "message": f"成功删除 {deleted_count} 条记录",
                    "deleted_count": deleted_count
                }))
                self.finish()
                
            except Exception as e:
                logging.error(f"删除市场分析记录失败: {e}", exc_info=True)
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": f"删除失败: {str(e)}"
                }))
                self.finish()
                
        except Exception as e:
            logging.error(f"DeleteMarketAnalysisHandler 处理异常：{e}", exc_info=True)
            self.write(tornado.escape.json_encode({
                "status": "error",
                "message": f"处理失败: {str(e)}"
            }))
            self.finish()


class GetExistingMarketAnalysisHandler(webBase.BaseHandler, ABC):
    """获取已有的市场分析结果"""
    
    @gen.coroutine
    def get(self):
        """获取已有的市场分析结果"""
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        
        market_type = self.get_argument("market_type", default="A股", strip=False)
        date = self.get_argument("date", default=None, strip=False)
        
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            sql = """
                SELECT result FROM ai_market_analysis 
                WHERE market_type = %s AND date = %s 
                ORDER BY updated_at DESC 
                LIMIT 1
            """
            result = self.db.query(sql, market_type, date)
            
            if result and len(result) > 0:
                cached_result = result[0].get('result')
                if cached_result:
                    if isinstance(cached_result, str):
                        cached_result = json.loads(cached_result)
                    
                    response = {
                        "status": "success",
                        "data": cached_result
                    }
                else:
                    response = {
                        "status": "error",
                        "message": "未找到分析结果"
                    }
            else:
                response = {
                    "status": "error",
                    "message": "未找到分析结果"
                }
            
            self.write(tornado.escape.json_encode(response))
            self.finish()
            
        except Exception as e:
            logging.error(f"获取市场分析结果失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))
            self.finish()

