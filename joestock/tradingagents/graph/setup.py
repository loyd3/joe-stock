# TradingAgents/graph/setup.py

from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph, START
from langgraph.prebuilt import ToolNode
from concurrent.futures import ThreadPoolExecutor, as_completed
import copy

from joestock.tradingagents.agents import *
from joestock.tradingagents.agents.utils.agent_states import AgentState
from joestock.tradingagents.agents.utils.agent_utils import Toolkit

from .conditional_logic import ConditionalLogic

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import get_logger
logger = get_logger("default")


class GraphSetup:
    """Handles the setup and configuration of the agent graph."""

    def __init__(
        self,
        quick_thinking_llm: ChatOpenAI,
        deep_thinking_llm: ChatOpenAI,
        toolkit: Toolkit,
        tool_nodes: Dict[str, ToolNode],
        bull_memory,
        bear_memory,
        trader_memory,
        invest_judge_memory,
        risk_manager_memory,
        conditional_logic: ConditionalLogic,
        config: Dict[str, Any] = None,
        react_llm = None,
    ):
        """Initialize with required components."""
        self.quick_thinking_llm = quick_thinking_llm
        self.deep_thinking_llm = deep_thinking_llm
        self.toolkit = toolkit
        self.tool_nodes = tool_nodes
        self.bull_memory = bull_memory
        self.bear_memory = bear_memory
        self.trader_memory = trader_memory
        self.invest_judge_memory = invest_judge_memory
        self.risk_manager_memory = risk_manager_memory
        self.conditional_logic = conditional_logic
        self.config = config or {}
        self.react_llm = react_llm

    def setup_graph(
        self, selected_analysts=["market", "social", "news", "fundamentals"]
    ):
        """Set up and compile the agent workflow graph.

        Args:
            selected_analysts (list): List of analyst types to include. Options are:
                - "market": Market analyst
                - "social": Social media analyst
                - "news": News analyst
                - "fundamentals": Fundamentals analyst
        """
        if len(selected_analysts) == 0:
            raise ValueError("Trading Agents Graph Setup Error: no analysts selected!")

        # Create analyst nodes
        analyst_nodes = {}
        delete_nodes = {}
        tool_nodes = {}

        if "market" in selected_analysts:
            # 现在所有LLM都使用标准市场分析师（包括阿里百炼的OpenAI兼容适配器）
            llm_provider = self.config.get("llm_provider", "").lower()

            # 检查是否使用OpenAI兼容的阿里百炼适配器
            using_dashscope_openai = (
                "dashscope" in llm_provider and
                hasattr(self.quick_thinking_llm, '__class__') and
                'OpenAI' in self.quick_thinking_llm.__class__.__name__
            )

            if using_dashscope_openai:
                logger.debug(f"📈 [DEBUG] 使用标准市场分析师（阿里百炼OpenAI兼容模式）")
            elif "dashscope" in llm_provider or "阿里百炼" in self.config.get("llm_provider", ""):
                logger.debug(f"📈 [DEBUG] 使用标准市场分析师（阿里百炼原生模式）")
            elif "deepseek" in llm_provider:
                logger.debug(f"📈 [DEBUG] 使用标准市场分析师（DeepSeek）")
            else:
                logger.debug(f"📈 [DEBUG] 使用标准市场分析师")

            # 所有LLM都使用标准分析师
            analyst_nodes["market"] = create_market_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["market"] = create_msg_delete()
            tool_nodes["market"] = self.tool_nodes["market"]

        if "social" in selected_analysts:
            analyst_nodes["social"] = create_social_media_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["social"] = create_msg_delete()
            tool_nodes["social"] = self.tool_nodes["social"]

        if "news" in selected_analysts:
            analyst_nodes["news"] = create_news_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["news"] = create_msg_delete()
            tool_nodes["news"] = self.tool_nodes["news"]

        if "fundamentals" in selected_analysts:
            # 现在所有LLM都使用标准基本面分析师（包括阿里百炼的OpenAI兼容适配器）
            llm_provider = self.config.get("llm_provider", "").lower()

            # 检查是否使用OpenAI兼容的阿里百炼适配器
            using_dashscope_openai = (
                "dashscope" in llm_provider and
                hasattr(self.quick_thinking_llm, '__class__') and
                'OpenAI' in self.quick_thinking_llm.__class__.__name__
            )

            if using_dashscope_openai:
                logger.debug(f"📊 [DEBUG] 使用标准基本面分析师（阿里百炼OpenAI兼容模式）")
            elif "dashscope" in llm_provider or "阿里百炼" in self.config.get("llm_provider", ""):
                logger.debug(f"📊 [DEBUG] 使用标准基本面分析师（阿里百炼原生模式）")
            elif "deepseek" in llm_provider:
                logger.debug(f"📊 [DEBUG] 使用标准基本面分析师（DeepSeek）")
            else:
                logger.debug(f"📊 [DEBUG] 使用标准基本面分析师")

            # 所有LLM都使用标准分析师（包含强制工具调用机制）
            analyst_nodes["fundamentals"] = create_fundamentals_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["fundamentals"] = create_msg_delete()
            tool_nodes["fundamentals"] = self.tool_nodes["fundamentals"]

        if "quantitative" in selected_analysts:
            logger.info(f"🧮 [量化分析师] 正在初始化...")
            analyst_nodes["quantitative"] = create_quantitative_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["quantitative"] = create_msg_delete()
            tool_nodes["quantitative"] = self.tool_nodes["quantitative"]

        # Create researcher and manager nodes
        bull_researcher_node = create_bull_researcher(
            self.quick_thinking_llm, self.bull_memory
        )
        bear_researcher_node = create_bear_researcher(
            self.quick_thinking_llm, self.bear_memory
        )
        research_manager_node = create_research_manager(
            self.deep_thinking_llm, self.invest_judge_memory
        )
        trader_node = create_trader(self.quick_thinking_llm, self.trader_memory)

        # Create risk analysis nodes
        risky_analyst = create_risky_debator(self.quick_thinking_llm)
        neutral_analyst = create_neutral_debator(self.quick_thinking_llm)
        safe_analyst = create_safe_debator(self.quick_thinking_llm)
        risk_manager_node = create_risk_manager(
            self.deep_thinking_llm, self.risk_manager_memory
        )

        # Create workflow
        workflow = StateGraph(AgentState)

        # Add analyst nodes to the graph
        for analyst_type, node in analyst_nodes.items():
            workflow.add_node(f"{analyst_type.capitalize()} Analyst", node)
            workflow.add_node(
                f"Msg Clear {analyst_type.capitalize()}", delete_nodes[analyst_type]
            )
            workflow.add_node(f"tools_{analyst_type}", tool_nodes[analyst_type])

        # Add other nodes
        workflow.add_node("Bull Researcher", bull_researcher_node)
        workflow.add_node("Bear Researcher", bear_researcher_node)
        workflow.add_node("Research Manager", research_manager_node)
        workflow.add_node("Trader", trader_node)
        workflow.add_node("Risky Analyst", risky_analyst)
        workflow.add_node("Neutral Analyst", neutral_analyst)
        workflow.add_node("Safe Analyst", safe_analyst)
        workflow.add_node("Risk Judge", risk_manager_node)

        # Define edges
        # 检查是否启用并行分析师（性能优化）
        enable_parallel = self.config.get("enable_parallel_analysts", False) and len(selected_analysts) > 1
        
        enable_debates = bool(self.config.get("enable_debates", True))
        
        if enable_parallel:
            # 并行执行模式：创建并行执行包装节点
            logger.info(f"🚀 [性能优化] 启用并行分析师模式，{len(selected_analysts)} 个分析师将并行执行")
            
            # 创建并行执行节点函数
            def parallel_analysts_wrapper(state: AgentState) -> AgentState:
                """并行执行所有分析师节点（使用线程池）"""
                logger.info(f"🚀 [并行执行] 开始并行执行 {len(selected_analysts)} 个分析师")
                import time
                start_time = time.time()
                
                # 创建线程池
                executor = ThreadPoolExecutor(max_workers=len(selected_analysts))
                futures = {}
                
                # 并行执行所有分析师
                for analyst_type in selected_analysts:
                    analyst_node = analyst_nodes[analyst_type]
                    # 为每个分析师创建独立的状态副本（避免状态冲突）
                    analyst_state = copy.deepcopy(state)
                    future = executor.submit(analyst_node, analyst_state)
                    futures[future] = analyst_type
                
                # 收集所有分析师的结果
                results = {}
                for future in as_completed(futures):
                    analyst_type = futures[future]
                    try:
                        result = future.result()
                        results[analyst_type] = result
                        logger.info(f"✅ [并行执行] {analyst_type} 分析师完成")
                    except Exception as e:
                        logger.error(f"❌ [并行执行] {analyst_type} 分析师失败: {e}", exc_info=True)
                        # 即使失败也继续，使用空结果
                        results[analyst_type] = state
                
                # 合并所有结果到state
                merged_state = copy.deepcopy(state)
                for analyst_type, result in results.items():
                    if isinstance(result, dict):
                        # 合并消息
                        if "messages" in result:
                            merged_state["messages"].extend(result.get("messages", []))
                        # 合并报告
                        report_key = f"{analyst_type}_report"
                        if report_key in result:
                            merged_state[report_key] = result[report_key]
                        elif "market_report" in result:
                            merged_state["market_report"] = result.get("market_report", "")
                        elif "sentiment_report" in result:
                            merged_state["sentiment_report"] = result.get("sentiment_report", "")
                        elif "news_report" in result:
                            merged_state["news_report"] = result.get("news_report", "")
                        elif "fundamentals_report" in result:
                            merged_state["fundamentals_report"] = result.get("fundamentals_report", "")
                
                elapsed_time = time.time() - start_time
                logger.info(f"🚀 [并行执行] 所有分析师完成，总耗时: {elapsed_time:.2f}秒")
                
                return merged_state
            
            # 添加并行执行节点
            workflow.add_node("Parallel Analysts", parallel_analysts_wrapper)
            
            # 从START连接到并行节点
            workflow.add_edge(START, "Parallel Analysts")
            
            # 并行节点完成后连接到后续流程（根据是否启用辩论）
            if enable_debates:
                workflow.add_edge("Parallel Analysts", "Bull Researcher")
            else:
                workflow.add_edge("Parallel Analysts", "Research Manager")
        else:
            # 串行执行模式（原有逻辑）
            first_analyst = selected_analysts[0]
            workflow.add_edge(START, f"{first_analyst.capitalize()} Analyst")

            # Connect analysts in sequence
            for i, analyst_type in enumerate(selected_analysts):
                current_analyst = f"{analyst_type.capitalize()} Analyst"
                current_tools = f"tools_{analyst_type}"
                current_clear = f"Msg Clear {analyst_type.capitalize()}"

                # Add conditional edges for current analyst
                workflow.add_conditional_edges(
                    current_analyst,
                    getattr(self.conditional_logic, f"should_continue_{analyst_type}"),
                    [current_tools, current_clear],
                )
                workflow.add_edge(current_tools, current_analyst)

                # Connect to next analyst or to Bull Researcher if this is the last analyst
                if i < len(selected_analysts) - 1:
                    next_analyst = f"{selected_analysts[i+1].capitalize()} Analyst"
                    workflow.add_edge(current_clear, next_analyst)
                else:
                    if enable_debates:
                        workflow.add_edge(current_clear, "Bull Researcher")
                    else:
                        workflow.add_edge(current_clear, "Research Manager")

        # Add remaining edges
        if enable_debates:
            workflow.add_conditional_edges(
                "Bull Researcher",
                self.conditional_logic.should_continue_debate,
                {
                    "Bear Researcher": "Bear Researcher",
                    "Research Manager": "Research Manager",
                },
            )
            workflow.add_conditional_edges(
                "Bear Researcher",
                self.conditional_logic.should_continue_debate,
                {
                    "Bull Researcher": "Bull Researcher",
                    "Research Manager": "Research Manager",
                },
            )
            workflow.add_edge("Research Manager", "Trader")
            workflow.add_edge("Trader", "Risky Analyst")
            workflow.add_conditional_edges(
                "Risky Analyst",
                self.conditional_logic.should_continue_risk_analysis,
                {
                    "Safe Analyst": "Safe Analyst",
                    "Risk Judge": "Risk Judge",
                },
            )
            workflow.add_conditional_edges(
                "Safe Analyst",
                self.conditional_logic.should_continue_risk_analysis,
                {
                    "Neutral Analyst": "Neutral Analyst",
                    "Risk Judge": "Risk Judge",
                },
            )
            workflow.add_conditional_edges(
                "Neutral Analyst",
                self.conditional_logic.should_continue_risk_analysis,
                {
                    "Risky Analyst": "Risky Analyst",
                    "Risk Judge": "Risk Judge",
                },
            )
            workflow.add_edge("Risk Judge", END)
        else:
            workflow.add_edge("Research Manager", "Trader")
            workflow.add_edge("Trader", "Risk Judge")
            workflow.add_edge("Risk Judge", END)

        # Compile and return
        return workflow.compile()
