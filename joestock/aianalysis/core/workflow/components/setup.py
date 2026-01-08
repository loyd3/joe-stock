#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图设置组件

设置和配置工作流图
使用 aianalysis 的组件和服务
"""

import logging
from typing import Dict, Any, List
from langgraph.graph import END, StateGraph, START
from langgraph.prebuilt import ToolNode

from joestock.aianalysis.core.workflow.agent_states import AgentState
from joestock.aianalysis.core.tools import Toolkit, create_msg_delete
from joestock.aianalysis.core.analyst import (
    create_market_analyst,
    create_news_analyst,
    create_social_media_analyst,
    create_fundamentals_analyst,
    create_quantitative_analyst,
)
from joestock.aianalysis.core.researchers import (
    create_bull_researcher,
    create_bear_researcher,
)
from joestock.aianalysis.core.manager import (
    create_research_manager,
    create_risk_manager,
)
from joestock.aianalysis.core.trader import create_trader
from joestock.aianalysis.core.workflow.components import ConditionalLogic

logger = logging.getLogger(__name__)


class GraphSetup:
    """处理工作流图的设置和配置"""

    def __init__(
        self,
        quick_thinking_llm,
        deep_thinking_llm,
        toolkit: Toolkit,
        tool_nodes: Dict[str, ToolNode],
        bull_memory,
        bear_memory,
        trader_memory,
        invest_judge_memory,
        risk_manager_memory,
        conditional_logic: ConditionalLogic,
        config: Dict[str, Any] = None,
        react_llm=None,
    ):
        """初始化图设置组件"""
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
        self, selected_analysts: List[str] = None
    ):
        """
        设置并编译工作流图

        Args:
            selected_analysts: 要包含的分析师类型列表

        Returns:
            编译后的工作流图
        """
        if not selected_analysts or len(selected_analysts) == 0:
            raise ValueError("工作流图设置错误：未选择任何分析师！")

        # 创建分析师节点
        analyst_nodes = {}
        delete_nodes = {}
        tool_nodes_dict = {}

        if "market" in selected_analysts:
            analyst_nodes["market"] = create_market_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["market"] = create_msg_delete()
            tool_nodes_dict["market"] = self.tool_nodes.get("market")

        if "social" in selected_analysts:
            analyst_nodes["social"] = create_social_media_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["social"] = create_msg_delete()
            tool_nodes_dict["social"] = self.tool_nodes.get("social")

        if "news" in selected_analysts:
            analyst_nodes["news"] = create_news_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["news"] = create_msg_delete()
            tool_nodes_dict["news"] = self.tool_nodes.get("news")

        if "fundamentals" in selected_analysts:
            analyst_nodes["fundamentals"] = create_fundamentals_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["fundamentals"] = create_msg_delete()
            tool_nodes_dict["fundamentals"] = self.tool_nodes.get("fundamentals")

        if "quantitative" in selected_analysts:
            analyst_nodes["quantitative"] = create_quantitative_analyst(
                self.quick_thinking_llm, self.toolkit
            )
            delete_nodes["quantitative"] = create_msg_delete()
            tool_nodes_dict["quantitative"] = self.tool_nodes.get("quantitative")

        # 创建研究员和经理节点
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
        risk_manager_node = create_risk_manager(
            self.deep_thinking_llm, self.risk_manager_memory
        )

        # 创建工作流图
        workflow = StateGraph(AgentState)

        # 添加分析师节点到图中
        for analyst_type, node in analyst_nodes.items():
            workflow.add_node(f"{analyst_type.capitalize()} Analyst", node)
            workflow.add_node(
                f"Msg Clear {analyst_type.capitalize()}", delete_nodes[analyst_type]
            )
            if tool_nodes_dict.get(analyst_type):
                workflow.add_node(f"tools_{analyst_type}", tool_nodes_dict[analyst_type])

        # 添加其他节点（研究员、交易员、风险管理等）
        workflow.add_node("Bull Researcher", bull_researcher_node)
        workflow.add_node("Bear Researcher", bear_researcher_node)
        workflow.add_node("Research Manager", research_manager_node)
        workflow.add_node("Trader", trader_node)
        workflow.add_node("Risk Judge", risk_manager_node)

        # 确保只使用已创建的分析师节点
        valid_analysts = [a for a in selected_analysts if a in analyst_nodes]
        if not valid_analysts:
            raise ValueError(f"工作流图设置错误：没有有效的分析师节点！请求的分析师: {selected_analysts}")

        # 定义边（简化版本，仅包含分析师流程）
        workflow.add_edge(START, f"{valid_analysts[0].capitalize()} Analyst")

        # 添加分析师之间的连接
        for i in range(len(valid_analysts) - 1):
            current_analyst = valid_analysts[i]
            next_analyst = valid_analysts[i + 1]
            
            # 当前分析师 -> 工具节点 -> 清理消息 -> 下一个分析师
            if tool_nodes_dict.get(current_analyst):
                workflow.add_edge(
                    f"{current_analyst.capitalize()} Analyst",
                    f"tools_{current_analyst}"
                )
                
                # 创建条件边函数（避免闭包问题）
                def make_conditional_func(analyst_type):
                    if analyst_type == "market":
                        return lambda state: self.conditional_logic.should_continue_market(state)
                    elif analyst_type == "social":
                        return lambda state: self.conditional_logic.should_continue_social(state)
                    elif analyst_type == "news":
                        return lambda state: self.conditional_logic.should_continue_news(state)
                    elif analyst_type == "fundamentals":
                        return lambda state: self.conditional_logic.should_continue_fundamentals(state)
                    elif analyst_type == "quantitative":
                        return lambda state: self.conditional_logic.should_continue_quantitative(state)
                    else:
                        return lambda state: f"Msg Clear {analyst_type.capitalize()}"
                
                workflow.add_conditional_edges(
                    f"tools_{current_analyst}",
                    make_conditional_func(current_analyst),
                    {
                        f"tools_{current_analyst}": f"tools_{current_analyst}",
                        f"Msg Clear {current_analyst.capitalize()}": f"Msg Clear {current_analyst.capitalize()}",
                    }
                )
                workflow.add_edge(
                    f"Msg Clear {current_analyst.capitalize()}",
                    f"{next_analyst.capitalize()} Analyst"
                )
            else:
                workflow.add_edge(
                    f"{current_analyst.capitalize()} Analyst",
                    f"{next_analyst.capitalize()} Analyst"
                )

        # 检查是否启用辩论模式
        enable_debates = bool(self.config.get("enable_debates", True))
        
        # 最后一个分析师 -> 研究员/研究经理
        last_analyst = valid_analysts[-1]
        if tool_nodes_dict.get(last_analyst):
            workflow.add_edge(
                f"{last_analyst.capitalize()} Analyst",
                f"tools_{last_analyst}"
            )
            
            # 创建条件边函数（避免闭包问题）
            def make_conditional_func(analyst_type):
                if analyst_type == "market":
                    return lambda state: self.conditional_logic.should_continue_market(state)
                elif analyst_type == "social":
                    return lambda state: self.conditional_logic.should_continue_social(state)
                elif analyst_type == "news":
                    return lambda state: self.conditional_logic.should_continue_news(state)
                elif analyst_type == "fundamentals":
                    return lambda state: self.conditional_logic.should_continue_fundamentals(state)
                elif analyst_type == "quantitative":
                    return lambda state: self.conditional_logic.should_continue_quantitative(state)
                else:
                    return lambda state: f"Msg Clear {analyst_type.capitalize()}"
            
            workflow.add_conditional_edges(
                f"tools_{last_analyst}",
                make_conditional_func(last_analyst),
                {
                    f"tools_{last_analyst}": f"tools_{last_analyst}",
                    f"Msg Clear {last_analyst.capitalize()}": f"Msg Clear {last_analyst.capitalize()}",
                }
            )
            
            if enable_debates:
                workflow.add_edge(f"Msg Clear {last_analyst.capitalize()}", "Bull Researcher")
            else:
                workflow.add_edge(f"Msg Clear {last_analyst.capitalize()}", "Research Manager")
        else:
            if enable_debates:
                workflow.add_edge(f"{last_analyst.capitalize()} Analyst", "Bull Researcher")
            else:
                workflow.add_edge(f"{last_analyst.capitalize()} Analyst", "Research Manager")
        
        # 添加辩论和研究流程的边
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
        
        # 研究经理 -> 交易员 -> 风险判断 -> END
        workflow.add_edge("Research Manager", "Trader")
        workflow.add_edge("Trader", "Risk Judge")
        workflow.add_edge("Risk Judge", END)

        # 编译图
        graph = workflow.compile()
        
        logger.info(f"✅ 工作流图设置完成: {selected_analysts}")
        logger.info(f"✅ 工作流包含: {len(analyst_nodes)} 个分析师, 研究员, 交易员, 风险管理")
        
        return graph

