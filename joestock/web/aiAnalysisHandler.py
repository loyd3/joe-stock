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

import joestock.web.base as webBase

__author__ = 'myh'
__date__ = '2025/11/16'


# 尝试导入 tradingagents，如果不存在则提供友好的错误提示
try:
    # 尝试从 joe-stock-analyze 项目导入
    analyze_project_path = Path(__file__).parent.parent.parent.parent / 'joe-stock-analyze'
    if analyze_project_path.exists():
        sys.path.insert(0, str(analyze_project_path))
    
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.utils.stock_validator import prepare_stock_data
    TRADINGAGENTS_AVAILABLE = True
    logging.info("✅ TradingAgents 模块已成功导入")
except ImportError as e:
    TRADINGAGENTS_AVAILABLE = False
    logging.warning(f"⚠️ TradingAgents 模块未找到: {e}")
    logging.warning("AI 分析功能需要 joe-stock-analyze 项目，请确保项目路径正确")


class AIAnalysisHandler(webBase.BaseHandler, ABC):
    """AI 股票分析 API Handler"""
    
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
        """处理 AI 分析请求"""
        if not TRADINGAGENTS_AVAILABLE:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "error",
                "message": "AI 分析功能不可用：TradingAgents 模块未找到。请确保 joe-stock-analyze 项目已正确配置。"
            }, ensure_ascii=False))
            return
        
        code = self.get_argument("code", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        market_type = self.get_argument("market_type", default="A股", strip=False)
        llm_provider = self.get_argument("llm_provider", default="dashscope", strip=False)
        llm_model = self.get_argument("llm_model", default="qwen-plus", strip=False)
        research_depth = int(self.get_argument("research_depth", default="3", strip=False))
        analysts_str = self.get_argument("analysts", default="market,social,news,fundamentals", strip=False)
        output_format = self.get_argument("format", default=None, strip=False)
        
        # 参数验证
        if not code:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "error",
                "message": "股票代码不能为空"
            }, ensure_ascii=False))
            return
        
        # 解析分析师列表
        analysts = [a.strip() for a in analysts_str.split(',') if a.strip()]
        if not analysts:
            analysts = ['market', 'social', 'news', 'fundamentals']
        
        # 如果没有指定日期，使用今天
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        try:
            logging.info(f"开始 AI 分析: code={code}, date={date}, market_type={market_type}")
            
            # 在线程池中执行分析
            executor = self.get_executor()
            result = yield IOLoop.current().run_in_executor(
                executor,
                self._run_analysis,
                code, date, name, market_type, llm_provider, llm_model, research_depth, analysts
            )
            
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, ensure_ascii=False, default=str))
            
        except Exception as e:
            logging.error(f"AIAnalysisHandler 处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "error",
                "message": f"分析失败: {str(e)}"
            }, ensure_ascii=False))
    
    def _run_analysis(self, code, date, name, market_type, llm_provider, llm_model, research_depth, analysts):
        """执行股票分析（在线程中运行）"""
        try:
            # 1. 数据预获取和验证
            logging.info(f"验证股票代码并预获取数据: code={code}, market_type={market_type}")
            preparation_result = prepare_stock_data(
                stock_code=code,
                market_type=market_type,
                period_days=30,
                analysis_date=date
            )
            
            if not preparation_result.is_valid:
                return {
                    "status": "error",
                    "message": f"股票数据验证失败: {preparation_result.error_message}",
                    "suggestion": preparation_result.suggestion
                }
            
            # 2. 创建配置
            config = DEFAULT_CONFIG.copy()
            config["llm_provider"] = llm_provider
            config["deep_think_llm"] = llm_model
            config["quick_think_llm"] = llm_model
            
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
            
            # 3. 格式化股票代码
            if market_type == "A股":
                formatted_symbol = code
            elif market_type == "港股":
                formatted_symbol = code.upper()
                if not formatted_symbol.endswith('.HK') and formatted_symbol.isdigit():
                    formatted_symbol = f"{formatted_symbol.zfill(4)}.HK"
            else:  # 美股
                formatted_symbol = code.upper()
            
            # 4. 初始化交易图
            logging.info(f"初始化分析引擎: analysts={analysts}")
            graph = TradingAgentsGraph(analysts, config=config, debug=False)
            
            # 5. 执行分析
            logging.info(f"开始分析: symbol={formatted_symbol}, date={date}")
            state, decision = graph.propagate(formatted_symbol, date)
            
            # 6. 格式化结果
            result = {
                "status": "success",
                "code": code,
                "name": name or preparation_result.stock_name,
                "date": date,
                "market_type": market_type,
                "decision": self._format_decision(decision),
                "state": self._format_state(state),
                "analysts": analysts,
                "research_depth": research_depth,
                "llm_provider": llm_provider,
                "llm_model": llm_model
            }
            
            logging.info(f"AI 分析完成: code={code}")
            return result
            
        except Exception as e:
            logging.error(f"分析执行失败: {e}", exc_info=True)
            return {
                "status": "error",
                "message": f"分析执行失败: {str(e)}"
            }
    
    def _format_decision(self, decision):
        """格式化决策结果"""
        if isinstance(decision, str):
            action_translation = {
                'BUY': '买入',
                'SELL': '卖出',
                'HOLD': '持有',
                'buy': '买入',
                'sell': '卖出',
                'hold': '持有'
            }
            return {
                "action": action_translation.get(decision.strip(), decision.strip()),
                "confidence": 0.7,
                "risk_score": 0.3,
                "reasoning": f"基于AI分析，建议{decision.strip().upper()}"
            }
        elif isinstance(decision, dict):
            action_translation = {
                'BUY': '买入',
                'SELL': '卖出',
                'HOLD': '持有',
                'buy': '买入',
                'sell': '卖出',
                'hold': '持有'
            }
            action = decision.get('action', 'HOLD')
            return {
                "action": action_translation.get(action, action),
                "confidence": decision.get('confidence', 0.5),
                "risk_score": decision.get('risk_score', 0.3),
                "target_price": decision.get('target_price'),
                "reasoning": decision.get('reasoning', '暂无分析推理')
            }
        else:
            return {
                "action": "持有",
                "confidence": 0.5,
                "risk_score": 0.3,
                "reasoning": f"分析结果: {str(decision)}"
            }
    
    def _format_state(self, state):
        """格式化状态信息"""
        formatted = {}
        
        # 提取关键分析报告
        analysis_keys = [
            'market_report',
            'fundamentals_report',
            'sentiment_report',
            'news_report',
            'risk_assessment',
            'investment_plan',
            'investment_debate_state',
            'trader_investment_plan',
            'risk_debate_state',
            'final_trade_decision'
        ]
        
        for key in analysis_keys:
            if key in state:
                formatted[key] = state[key]
        
        return formatted


class GetAIAnalysisStatusHandler(webBase.BaseHandler, ABC):
    """获取 AI 分析功能状态"""
    
    @gen.coroutine
    def get(self):
        """返回 AI 分析功能是否可用"""
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        self.write(json.dumps({
            "status": "success",
            "available": TRADINGAGENTS_AVAILABLE,
            "message": "AI 分析功能可用" if TRADINGAGENTS_AVAILABLE else "AI 分析功能不可用：TradingAgents 模块未找到"
        }, ensure_ascii=False))

