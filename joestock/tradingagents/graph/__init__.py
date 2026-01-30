# TradingAgents/graph/__init__.py

from .trading_graph import TradingAgentsGraph
from .conditional_logic import ConditionalLogic
from .setup import GraphSetup
from .propagation import Propagator
from .reflection import Reflector
from .signal_processing import SignalProcessor

# 向后兼容：AnalysisWorkflow 作为 TradingAgentsGraph 的别名
AnalysisWorkflow = TradingAgentsGraph

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import get_logger
logger = get_logger("default")

__all__ = [
    "TradingAgentsGraph",
    "AnalysisWorkflow",
    "ConditionalLogic",
    "GraphSetup",
    "Propagator",
    "Reflector",
    "SignalProcessor",
]
