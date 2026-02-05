# -*- coding: utf-8 -*-
"""报告结构节点"""

import json
import logging
from json.decoder import JSONDecodeError
from typing import Any, List, Dict

from ...core import StateMutationNode, LLMClient, State
from ..prompts import SYSTEM_PROMPT_REPORT_STRUCTURE
from ..utils.text_processing import (
    remove_reasoning_from_output,
    clean_json_tags,
    extract_clean_response,
    fix_incomplete_json,
)

logger = logging.getLogger(__name__)


class ReportStructureNode(StateMutationNode):
    def __init__(self, llm_client: LLMClient, query: str):
        super().__init__(llm_client, "ReportStructureNode")
        self.query = query

    def run(self, input_data: Any = None, **kwargs) -> List[Dict[str, str]]:
        logger.info("正在为查询生成报告结构: %s", self.query)
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_REPORT_STRUCTURE, self.query
        )
        return self.process_output(response)

    def process_output(self, output: str) -> List[Dict[str, str]]:
        cleaned = remove_reasoning_from_output(output)
        cleaned = clean_json_tags(cleaned)
        try:
            structure = json.loads(cleaned)
        except JSONDecodeError:
            structure = extract_clean_response(cleaned)
            if "error" in structure:
                fixed = fix_incomplete_json(cleaned)
                if fixed:
                    try:
                        structure = json.loads(fixed)
                    except JSONDecodeError:
                        return self._default_structure()
                else:
                    return self._default_structure()
        if not isinstance(structure, list):
            structure = [structure] if isinstance(structure, dict) else []
        validated = []
        for p in structure:
            if isinstance(p, dict) and p.get("title") and p.get("content"):
                validated.append({"title": p["title"], "content": p["content"]})
        return validated if validated else self._default_structure()

    def _default_structure(self) -> List[Dict[str, str]]:
        return [
            {"title": "经营与财务概况", "content": "公司/行业基本面与财务表现总体概述"},
            {"title": "关键财务指标分析", "content": "营收、利润、现金流、负债等核心指标及同比环比"},
            {"title": "盈利能力与成长性", "content": "毛利率、净利率、ROE、增速及与同业对比"},
            {"title": "风险与估值", "content": "主要风险点、估值水平（PE/PB等）及市场观点"},
            {"title": "结论与展望", "content": "综合结论与后续关注要点"},
        ]

    def mutate_state(
        self, input_data: Any = None, state: State = None, **kwargs
    ) -> State:
        state = state or State()
        structure = self.run(input_data, **kwargs)
        state.query = self.query
        if not state.report_title:
            state.report_title = f"关于'{self.query}'的深度研究报告"
        for p in structure:
            state.add_paragraph(p["title"], p["content"])
        return state
