# -*- coding: utf-8 -*-
"""节点基类"""

from abc import ABC, abstractmethod
from typing import Any
import logging

from .llms import LLMClient
from .state import State

logger = logging.getLogger(__name__)


class BaseNode(ABC):
    def __init__(self, llm_client: LLMClient, node_name: str = ""):
        self.llm_client = llm_client
        self.node_name = node_name or self.__class__.__name__

    @abstractmethod
    def run(self, input_data: Any, **kwargs) -> Any:
        pass

    def validate_input(self, input_data: Any) -> bool:
        return True

    def process_output(self, output: Any) -> Any:
        return output

    def log_info(self, message: str):
        logger.info("[%s] %s", self.node_name, message)

    def log_error(self, message: str):
        logger.error("[%s] 错误: %s", self.node_name, message)


class StateMutationNode(BaseNode):
    @abstractmethod
    def mutate_state(self, input_data: Any, state: State, **kwargs) -> State:
        pass
