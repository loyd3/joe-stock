# -*- coding: utf-8 -*-
"""总结节点"""

import json
import logging
from json.decoder import JSONDecodeError
from typing import Any

from ...core import StateMutationNode, LLMClient, State
from ..prompts import SYSTEM_PROMPT_FIRST_SUMMARY, SYSTEM_PROMPT_REFLECTION_SUMMARY
from ..utils.text_processing import (
    remove_reasoning_from_output,
    clean_json_tags,
    extract_clean_response,
    fix_incomplete_json,
)

logger = logging.getLogger(__name__)


class FirstSummaryNode(StateMutationNode):
    def __init__(self, llm_client: LLMClient):
        super().__init__(llm_client, "FirstSummaryNode")

    def run(self, input_data: Any, **kwargs) -> str:
        data = input_data if isinstance(input_data, dict) else json.loads(input_data)
        message = json.dumps(data, ensure_ascii=False)
        logger.info("正在生成首次段落总结")
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_FIRST_SUMMARY, message
        )
        return self.process_output(response)

    def process_output(self, output: str) -> str:
        cleaned = remove_reasoning_from_output(output)
        cleaned = clean_json_tags(cleaned)
        try:
            result = json.loads(cleaned)
        except JSONDecodeError:
            result = extract_clean_response(cleaned)
            if "error" in result:
                fixed = fix_incomplete_json(cleaned)
                if fixed:
                    try:
                        result = json.loads(fixed)
                    except JSONDecodeError:
                        return ""
        return result.get("paragraph_latest_state", "")

    def mutate_state(
        self, input_data: Any, state: State, paragraph_index: int = 0, **kwargs
    ) -> State:
        summary = self.run(input_data, **kwargs)
        if 0 <= paragraph_index < len(state.paragraphs):
            state.paragraphs[paragraph_index].research.latest_summary = summary
        return state


class ReflectionSummaryNode(StateMutationNode):
    def __init__(self, llm_client: LLMClient):
        super().__init__(llm_client, "ReflectionSummaryNode")

    def run(self, input_data: Any, **kwargs) -> str:
        data = input_data if isinstance(input_data, dict) else json.loads(input_data)
        message = json.dumps(data, ensure_ascii=False)
        logger.info("正在生成反思总结")
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_REFLECTION_SUMMARY, message
        )
        return self.process_output(response)

    def process_output(self, output: str) -> str:
        cleaned = remove_reasoning_from_output(output)
        cleaned = clean_json_tags(cleaned)
        try:
            result = json.loads(cleaned)
        except JSONDecodeError:
            result = extract_clean_response(cleaned)
            if "error" in result:
                fixed = fix_incomplete_json(cleaned)
                if fixed:
                    try:
                        result = json.loads(fixed)
                    except JSONDecodeError:
                        return ""
                else:
                    return ""
        return result.get("updated_paragraph_latest_state", "")

    def mutate_state(
        self, input_data: Any, state: State, paragraph_index: int = 0, **kwargs
    ) -> State:
        summary = self.run(input_data, **kwargs)
        if summary and 0 <= paragraph_index < len(state.paragraphs):
            state.paragraphs[paragraph_index].research.latest_summary = summary
        return state
