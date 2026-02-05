# -*- coding: utf-8 -*-
"""
深度研究 Agent - 单进程版，基于 BettaFish-Lite Query Engine
"""

import json
import os
import re
import logging
from datetime import datetime
from typing import Optional, Dict, Any

from ..core import LLMClient, State
from .nodes import (
    ReportStructureNode,
    FirstSearchNode,
    ReflectionNode,
    FirstSummaryNode,
    ReflectionSummaryNode,
    ReportFormattingNode,
)
from .tools import TavilyNewsAgency, TavilyResponse
from .utils import format_search_results_for_prompt

logger = logging.getLogger(__name__)


class DeepSearchAgent:
    def __init__(self, config=None, user_id=None, llm_provider=None):
        from ..config import get_settings_from_ai_config, get_settings
        if user_id is not None or llm_provider is not None:
            self.config = get_settings_from_ai_config(user_id=user_id, llm_provider=llm_provider)
        else:
            self.config = config or get_settings()
        self.llm_client = LLMClient(
            api_key=self.config.QUERY_ENGINE_API_KEY,
            model_name=self.config.QUERY_ENGINE_MODEL_NAME,
            base_url=self.config.QUERY_ENGINE_BASE_URL,
        )
        self.search_agency = TavilyNewsAgency(api_key=self.config.TAVILY_API_KEY)
        self.first_search_node = FirstSearchNode(self.llm_client)
        self.reflection_node = ReflectionNode(self.llm_client)
        self.first_summary_node = FirstSummaryNode(self.llm_client)
        self.reflection_summary_node = ReflectionSummaryNode(self.llm_client)
        self.report_formatting_node = ReportFormattingNode(self.llm_client)
        self.state = State()
        os.makedirs(self.config.OUTPUT_DIR, exist_ok=True)
        logger.info("Query Agent 已初始化")

    def _validate_date(self, s: str) -> bool:
        if not s:
            return False
        try:
            datetime.strptime(s, "%Y-%m-%d")
            return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", s))
        except ValueError:
            return False

    def execute_search_tool(
        self, tool_name: str, query: str, **kwargs
    ) -> TavilyResponse:
        if tool_name == "basic_search_news":
            return self.search_agency.basic_search_news(
                query, kwargs.get("max_results", 7)
            )
        if tool_name == "deep_search_news":
            return self.search_agency.deep_search_news(query)
        if tool_name == "search_news_last_24_hours":
            return self.search_agency.search_news_last_24_hours(query)
        if tool_name == "search_news_last_week":
            return self.search_agency.search_news_last_week(query)
        if tool_name == "search_images_for_news":
            return self.search_agency.search_images_for_news(query)
        if tool_name == "search_news_by_date":
            sd, ed = kwargs.get("start_date"), kwargs.get("end_date")
            if sd and ed and self._validate_date(sd) and self._validate_date(ed):
                return self.search_agency.search_news_by_date(query, sd, ed)
        return self.search_agency.basic_search_news(query)

    def _to_results(self, resp: TavilyResponse, max_n: int = 10) -> list:
        out = []
        for r in (resp.results or [])[:max_n]:
            out.append({
                "title": r.title,
                "url": r.url,
                "content": r.content,
                "score": r.score,
                "raw_content": r.raw_content,
                "published_date": r.published_date,
            })
        return out

    def research(self, query: str, save_report: bool = True) -> str:
        logger.info("开始深度研究: %s", query)
        try:
            self._generate_report_structure(query)
            self._process_paragraphs()
            final = self._generate_final_report()
            if save_report:
                self._save_report(final)
            logger.info("深度研究完成")
            return final
        except Exception as e:
            logger.exception("研究失败: %s", e)
            raise

    def _generate_report_structure(self, query: str):
        node = ReportStructureNode(self.llm_client, query)
        self.state = node.mutate_state(state=self.state)
        # 只保留前 MAX_PARAGRAPHS 段，加快分析
        max_p = max(1, getattr(self.config, "MAX_PARAGRAPHS", 2))
        if len(self.state.paragraphs) > max_p:
            self.state.paragraphs = self.state.paragraphs[:max_p]

    def _process_paragraphs(self):
        for i in range(len(self.state.paragraphs)):
            self._initial_search_and_summary(i)
            self._reflection_loop(i)
            self.state.paragraphs[i].research.mark_completed()

    def _initial_search_and_summary(self, idx: int):
        p = self.state.paragraphs[idx]
        inp = {"title": p.title, "content": p.content}
        out = self.first_search_node.run(inp)
        q, tool = out["search_query"], out.get("search_tool", "basic_search_news")
        kwargs = {}
        if tool == "search_news_by_date" and out.get("start_date") and out.get("end_date"):
            if self._validate_date(out["start_date"]) and self._validate_date(out["end_date"]):
                kwargs["start_date"] = out["start_date"]
                kwargs["end_date"] = out["end_date"]
            else:
                tool = "basic_search_news"
        resp = self.execute_search_tool(tool, q, **kwargs)
        max_results = max(3, getattr(self.config, "MAX_SEARCH_RESULTS_PER_QUERY", 5))
        results = self._to_results(resp, max_n=max_results)
        p.research.add_search_results(q, results)
        summary_inp = {
            "title": p.title,
            "content": p.content,
            "search_query": q,
            "search_results": format_search_results_for_prompt(
                results, self.config.SEARCH_CONTENT_MAX_LENGTH
            ),
        }
        self.state = self.first_summary_node.mutate_state(
            summary_inp, self.state, paragraph_index=idx
        )

    def _reflection_loop(self, idx: int):
        p = self.state.paragraphs[idx]
        for _ in range(self.config.MAX_REFLECTIONS):
            inp = {
                "title": p.title,
                "content": p.content,
                "paragraph_latest_state": p.research.latest_summary,
            }
            out = self.reflection_node.run(inp)
            q, tool = out["search_query"], out.get("search_tool", "basic_search_news")
            kwargs = {}
            if tool == "search_news_by_date" and out.get("start_date") and out.get("end_date"):
                if self._validate_date(out["start_date"]) and self._validate_date(out["end_date"]):
                    kwargs["start_date"] = out["start_date"]
                    kwargs["end_date"] = out["end_date"]
                else:
                    tool = "basic_search_news"
            resp = self.execute_search_tool(tool, q, **kwargs)
            max_results = max(3, getattr(self.config, "MAX_SEARCH_RESULTS_PER_QUERY", 5))
            results = self._to_results(resp, max_n=max_results)
            p.research.add_search_results(q, results)
            ref_inp = {
                "title": p.title,
                "content": p.content,
                "search_query": q,
                "search_results": format_search_results_for_prompt(
                    results, self.config.SEARCH_CONTENT_MAX_LENGTH
                ),
                "paragraph_latest_state": p.research.latest_summary,
            }
            self.state = self.reflection_summary_node.mutate_state(
                ref_inp, self.state, paragraph_index=idx
            )

    def _generate_final_report(self) -> str:
        data = [
            {"title": p.title, "paragraph_latest_state": p.research.latest_summary}
            for p in self.state.paragraphs
        ]
        try:
            final = self.report_formatting_node.run(data)
        except Exception:
            final = self.report_formatting_node.format_report_manually(
                data, self.state.report_title
            )
        self.state.final_report = final
        self.state.mark_completed()
        return final

    def _save_report(self, content: str):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = "".join(
            c for c in self.state.query if c.isalnum() or c in " -_"
        ).rstrip().replace(" ", "_")[:30]
        path = os.path.join(
            self.config.OUTPUT_DIR, f"deep_search_report_{safe}_{ts}.md"
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info("报告已保存: %s", path)
        if self.config.SAVE_INTERMEDIATE_STATES:
            state_path = os.path.join(
                self.config.OUTPUT_DIR, f"state_{safe}_{ts}.json"
            )
            self.state.save_to_file(state_path)
