# -*- coding: utf-8 -*-
"""报告格式化节点"""

import json
from typing import List, Dict, Any

from ...core import BaseNode, LLMClient
from ..prompts import SYSTEM_PROMPT_REPORT_FORMATTING
from ..utils.text_processing import remove_reasoning_from_output, clean_markdown_tags


class ReportFormattingNode(BaseNode):
    def __init__(self, llm_client: LLMClient):
        super().__init__(llm_client, "ReportFormattingNode")

    def run(self, input_data: Any, **kwargs) -> str:
        message = (
            json.dumps(input_data, ensure_ascii=False)
            if isinstance(input_data, list)
            else str(input_data)
        )
        response = self.llm_client.stream_invoke_to_string(
            SYSTEM_PROMPT_REPORT_FORMATTING, message
        )
        return self.process_output(response)

    def process_output(self, output: str) -> str:
        cleaned = remove_reasoning_from_output(output)
        cleaned = clean_markdown_tags(cleaned)
        if not cleaned.strip():
            return "# 报告生成失败\n\n无法生成有效的报告内容。"
        if not cleaned.strip().startswith("#"):
            cleaned = "# 深度研究报告\n\n" + cleaned
        return cleaned.strip()

    def format_report_manually(
        self,
        paragraphs_data: List[Dict[str, str]],
        report_title: str = "深度研究报告",
    ) -> str:
        lines = [f"# {report_title}", "", "---", ""]
        for p in paragraphs_data:
            title = p.get("title", "段落")
            content = p.get("paragraph_latest_state", "")
            if content:
                lines.extend([f"## {title}", "", content, "", "---", ""])
        return "\n".join(lines)
