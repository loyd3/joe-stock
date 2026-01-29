#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIAnalysis 工作流图

完全独立的实现，不依赖 tradingagents
使用 aianalysis 的服务层（AIService, DataService）
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional
from datetime import date

logger = logging.getLogger(__name__)

# 导入 aianalysis 的配置和服务
from joestock.aianalysis.default_config import DEFAULT_CONFIG as _DEFAULT_CONFIG
from joestock.aianalysis.services import AIService, DataService
from joestock.aianalysis.core.workflow.components import (
    ConditionalLogic,
    Propagator,
    Reflector,
    SignalProcessor,
    GraphSetup,
)
from joestock.aianalysis.core.workflow.agent_states import AgentState
from joestock.aianalysis.core.tools import Toolkit
from langgraph.prebuilt import ToolNode


class AnalysisWorkflow:
    """
    AI 股票分析工作流
    
    完全独立的实现，使用 aianalysis 的服务层
    """
    
    def __init__(
        self,
        analysts: List[str] = None,
        debug: bool = False,
        config: Dict[str, Any] = None,
    ):
        """
        初始化分析工作流
        
        Args:
            analysts: 分析师列表，如 ["market", "social", "news"]
            debug: 是否启用调试模式
            config: 配置字典
        """
        self.analysts = analysts or ["market", "social", "news"]
        self.debug = debug
        self.config = config or {}
        
        # 合并配置
        merged_config = _DEFAULT_CONFIG.copy()
        merged_config.update(self.config)
        self.config = merged_config
        
        # 初始化服务层
        self.data_service = DataService()
        
        # 初始化 AI 服务（使用配置中的 LLM provider）
        llm_provider = self.config.get("llm_provider", "deepseek").lower()
        
        # 按提供商选择默认模型（Ollama 用 qwen3:30b，其他用 deepseek-chat）
        default_quick_model = "qwen3:30b" if llm_provider == "ollama" else "deepseek-chat"
        default_deep_model = "qwen3:30b" if llm_provider == "ollama" else "deepseek-chat"
        # 获取快速思考 LLM（用于分析师和工具调用）
        quick_llm = self._get_llm(
            provider=llm_provider,
            model=self.config.get("quick_think_llm") or default_quick_model,
            temperature=0.1,
            max_tokens=2000
        )
        
        # 获取深度思考 LLM（用于复杂推理）
        deep_llm = self._get_llm(
            provider=llm_provider,
            model=self.config.get("deep_think_llm") or default_deep_model,
            temperature=0.1,
            max_tokens=2000
        )
        
        self.quick_thinking_llm = quick_llm
        self.deep_thinking_llm = deep_llm
        
        # 初始化工具集
        self.toolkit = Toolkit(config=self.config)
        
        # 创建工具节点
        self.tool_nodes = self._create_tool_nodes()
        
        # 初始化组件
        self.conditional_logic = ConditionalLogic()
        self.propagator = Propagator()
        
        # 初始化反思和信号处理组件
        user_id = self.config.get("user_id")
        quick_ai_service = AIService(
            provider=llm_provider,
            model=self.config.get("quick_think_llm") or default_quick_model,
            temperature=0.1,
            max_tokens=2000,
            user_id=user_id
        )
        self.reflector = Reflector(quick_ai_service)
        self.signal_processor = SignalProcessor(quick_ai_service)
        
        # 初始化记忆（如果启用）
        memory_enabled = self.config.get("memory_enabled", True)
        if memory_enabled:
            try:
                from joestock.aianalysis.utils.memory import FinancialSituationMemory
                # 使用单例ChromaDB管理器，避免并发创建冲突
                self.bull_memory = FinancialSituationMemory("bull_memory", self.config)
                self.bear_memory = FinancialSituationMemory("bear_memory", self.config)
                self.trader_memory = FinancialSituationMemory("trader_memory", self.config)
                self.invest_judge_memory = FinancialSituationMemory("invest_judge_memory", self.config)
                self.risk_manager_memory = FinancialSituationMemory("risk_manager_memory", self.config)
                logger.info("✅ 记忆系统已启用")
            except Exception as e:
                logger.warning(f"⚠️ 记忆系统初始化失败: {e}，将使用空记忆对象")
                self.bull_memory = None
                self.bear_memory = None
                self.trader_memory = None
                self.invest_judge_memory = None
                self.risk_manager_memory = None
        else:
            self.bull_memory = None
            self.bear_memory = None
            self.trader_memory = None
            self.invest_judge_memory = None
            self.risk_manager_memory = None
        
        # 初始化图设置
        self.graph_setup = GraphSetup(
            self.quick_thinking_llm,
            self.deep_thinking_llm,
            self.toolkit,
            self.tool_nodes,
            self.bull_memory,
            self.bear_memory,
            self.trader_memory,
            self.invest_judge_memory,
            self.risk_manager_memory,
            self.conditional_logic,
            self.config,
            None,  # react_llm
        )
        
        # 设置工作流图
        self.graph = self.graph_setup.setup_graph(self.analysts)
        
        # State tracking
        self.curr_state = None
        self.ticker = None
        self.log_states_dict = {}
        
        logger.info(f"✅ AnalysisWorkflow 初始化成功: analysts={self.analysts}")
    
    def propagate(self, company_name: str, trade_date: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        执行分析工作流
        
        Args:
            company_name: 股票代码或公司名称
            trade_date: 交易日期（YYYY-MM-DD 格式）
            
        Returns:
            (state, decision) 元组
            - state: 分析状态字典
            - decision: 决策字典
        """
        try:
            logger.info(f"开始分析: company_name={company_name}, trade_date={trade_date}")
            
            self.ticker = company_name
            
            # 创建初始状态
            init_state = self.propagator.create_initial_state(
                company_name, trade_date, self.config
            )
            
            # 执行工作流图
            args = self.propagator.get_graph_args()
            
            if self.debug:
                # 调试模式，使用流式输出
                trace = []
                for chunk in self.graph.stream(init_state, **args):
                    if len(chunk.get("messages", [])) > 0:
                        trace.append(chunk)
                
                if trace:
                    final_state = trace[-1]
                else:
                    final_state = init_state
            else:
                # 标准模式
                final_state = self.graph.invoke(init_state, **args)
            
            # 存储当前状态
            self.curr_state = final_state
            
            # 记录状态
            self._log_state(trade_date, final_state)
            
            # 处理信号并返回决策
            # 优先使用统一的决策分析，如果没有则尝试从旧字段获取
            final_decision_text = final_state.get("decision_analysis", "")
            if not final_decision_text:
                # 兼容旧数据：尝试从旧字段构建
                final_trade_decision = final_state.get("final_trade_decision", "")
                investment_plan = final_state.get("investment_plan", "")
                if final_trade_decision:
                    final_decision_text = final_trade_decision
                elif investment_plan:
                    final_decision_text = investment_plan
                else:
                    final_decision_text = "基于综合分析，建议持有"
            
            decision = self.process_signal(final_decision_text, company_name)
            
            logger.info(f"✅ 分析完成: company_name={company_name}")
            
            return final_state, decision
            
        except Exception as e:
            logger.error(f"❌ 分析失败: {e}", exc_info=True)
            raise
    
    def _get_llm(self, provider: str, model: str, temperature: float, max_tokens: int):
        """
        获取 LangChain LLM 实例
        
        Args:
            provider: LLM 提供商
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            LangChain LLM 实例
        """
        # 使用 AIService 获取 LangChain 适配器（传入 user_id 以支持用户级 Ollama 等配置）
        user_id = self.config.get("user_id")
        ai_service = AIService(
            provider=provider,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            user_id=user_id
        )
        return ai_service.get_langchain_adapter()
    
    def _create_tool_nodes(self) -> Dict[str, ToolNode]:
        """创建工具节点"""
        # 创建工具包装函数
        tool_wrappers = self.toolkit._create_tool_wrappers()
        
        return {
            "market": ToolNode([
                self.toolkit.get_stock_market_data_unified_tool(),
                tool_wrappers['get_YFin_data'],
                tool_wrappers['get_stockstats_indicators_report'],
            ]),
            "social": ToolNode([
                self.toolkit.get_social_media_unified_tool(),
                tool_wrappers['get_chinese_social_sentiment'],
                tool_wrappers['get_reddit_stock_info'],
            ]),
            "news": ToolNode([
                self.toolkit.get_stock_news_unified_tool(),
                tool_wrappers['get_google_news'],
                tool_wrappers['get_finnhub_news'],
                tool_wrappers['get_reddit_news'],
            ]),
            "fundamentals": ToolNode([
                self.toolkit.get_stock_fundamentals_unified_tool(),
            ]),
            "quantitative": ToolNode([
                self.toolkit.get_stock_market_data_unified_tool(),
                tool_wrappers['get_YFin_data'],
                tool_wrappers['get_stockstats_indicators_report'],
            ]),
        }
    
    def _log_state(self, trade_date: str, final_state: Dict[str, Any]):
        """记录状态到文件"""
        try:
            self.log_states_dict[str(trade_date)] = {
                "company_of_interest": final_state.get("company_of_interest", ""),
                "trade_date": final_state.get("trade_date", ""),
                "market_report": final_state.get("market_report", ""),
                "sentiment_report": final_state.get("sentiment_report", ""),
                "news_report": final_state.get("news_report", ""),
                "fundamentals_report": final_state.get("fundamentals_report", ""),
                "quantitative_report": final_state.get("quantitative_report", ""),
                "investment_plan": final_state.get("investment_plan", ""),
                "decision_analysis": final_state.get("decision_analysis", ""),
            }
            
            # 保存到文件
            directory = Path(f"eval_results/{self.ticker}/TradingAgentsStrategy_logs/")
            directory.mkdir(parents=True, exist_ok=True)
            
            with open(
                f"eval_results/{self.ticker}/TradingAgentsStrategy_logs/full_states_log.json",
                "w",
            ) as f:
                json.dump(self.log_states_dict, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"⚠️ 状态记录失败: {e}")
    
    def reflect_and_remember(self, returns_losses):
        """
        反思并更新记忆
        
        Args:
            returns_losses: 收益损失数据
        """
        if self.curr_state is None:
            logger.warning("⚠️ 当前状态为空，无法进行反思")
            return
        
        try:
            # 反思各个组件
            self.reflector.reflect_bull_researcher(
                self.curr_state, returns_losses, self.bull_memory
            )
            self.reflector.reflect_bear_researcher(
                self.curr_state, returns_losses, self.bear_memory
            )
            self.reflector.reflect_trader(
                self.curr_state, returns_losses, self.trader_memory
            )
            self.reflector.reflect_invest_judge(
                self.curr_state, returns_losses, self.invest_judge_memory
            )
            self.reflector.reflect_risk_manager(
                self.curr_state, returns_losses, self.risk_manager_memory
            )
            
            logger.info("✅ 反思和记忆更新完成")
        except Exception as e:
            logger.error(f"❌ 反思和记忆更新失败: {e}", exc_info=True)
    
    def process_signal(self, signal, company_name):
        """
        处理信号
        
        Args:
            signal: 信号数据
            company_name: 公司名称
            
        Returns:
            处理后的信号（字典格式）
        """
        if not signal:
            logger.warning("⚠️ 信号为空，返回默认决策")
            return {"action": "持有", "reasoning": "信号为空"}
        
        try:
            result = self.signal_processor.process_signal(signal, company_name)
            logger.info(f"✅ 信号处理完成: action={result.get('action')}")
            return result
        except Exception as e:
            logger.error(f"❌ 信号处理失败: {e}", exc_info=True)
            return {"action": "持有", "reasoning": f"信号处理失败: {str(e)}"}


# 为了向后兼容，提供一个别名
TradingAgentsGraph = AnalysisWorkflow

__all__ = ['AnalysisWorkflow', 'TradingAgentsGraph']
