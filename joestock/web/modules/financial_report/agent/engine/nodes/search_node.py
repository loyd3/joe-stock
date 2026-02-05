# -*- coding: utf-8 -*-
"""搜索节点 - 生成搜索查询与反思查询"""

import json
import logging
from json.decoder import JSONDecodeError
from typing import Dict, Any

from ...core import BaseNode, LLMClient
from ..prompts import SYSTEM_PROMPT_FIRST_SEARCH, SYSTEM_PROMPT_REFLECTION
from ..utils.text_processing import (
    remove_reasoning_from_output,
    clean_json_tags,
    extract_clean_response,
    fix_incomplete_json,
)

logger = logging.getLogger(__name__)


class FirstSearchNode(BaseNode):
    def __init__(self, llm_client: LLMClient):
        super().__init__(llm_client, "FirstSearchNode")

    def run(self, input_data: Any, **kwargs) -> Dict[str, str]:
        if isinstance(input_data, dict):
            message = json.dumps(input_data, ensure_ascii=False)
        else:
            message = str(input_data)
        logger.info("正在生成首次搜索查询")
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_FIRST_SEARCH, message
        )
        return self.process_output(response)

    def process_output(self, output: str) -> Dict[str, str]:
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
                        return {
                            "search_query": "相关主题研究",
                            "search_tool": "basic_search_news",
                            "reasoning": "解析失败使用默认",
                        }
                else:
                    return {
                        "search_query": "相关主题研究",
                        "search_tool": "basic_search_news",
                        "reasoning": "解析失败使用默认",
                    }
        q = result.get("search_query", "")
        if not q:
            return {
                "search_query": "相关主题研究",
                "search_tool": "basic_search_news",
                "reasoning": "未找到查询",
            }
        return {
            "search_query": q,
            "search_tool": result.get("search_tool", "basic_search_news"),
            "reasoning": result.get("reasoning", ""),
            "start_date": result.get("start_date"),
            "end_date": result.get("end_date"),
        }


class ReflectionNode(BaseNode):
    def __init__(self, llm_client: LLMClient):
        super().__init__(llm_client, "ReflectionNode")

    def run(self, input_data: Any, **kwargs) -> Dict[str, str]:
        if isinstance(input_data, dict):
            message = json.dumps(input_data, ensure_ascii=False)
        else:
            message = str(input_data)
        logger.info("正在进行反思并生成新搜索查询")
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_REFLECTION, message
        )
        return self.process_output(response)

    def process_output(self, output: str) -> Dict[str, str]:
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
                        return {
                            "search_query": "深度研究补充信息",
                            "search_tool": "basic_search_news",
                            "reasoning": "解析失败",
                        }
                else:
                    return {
                        "search_query": "深度研究补充信息",
                        "search_tool": "basic_search_news",
                        "reasoning": "解析失败",
                    }
        q = result.get("search_query", "")
        if not q:
            return {
                "search_query": "深度研究补充信息",
                "search_tool": "basic_search_news",
                "reasoning": "未找到查询",
            }
        return {
            "search_query": q,
            "search_tool": result.get("search_tool", "basic_search_news"),
            "reasoning": result.get("reasoning", ""),
            "start_date": result.get("start_date"),
            "end_date": result.get("end_date"),
        }
