# -*- coding: utf-8 -*-
"""Tavily 新闻搜索工具"""

import os
from typing import List, Optional
from dataclasses import dataclass, field

from ...utils.retry_helper import with_graceful_retry, SEARCH_API_RETRY_CONFIG

try:
    from tavily import TavilyClient
except ImportError:
    raise ImportError("请安装 tavily-python: pip install tavily-python")


@dataclass
class SearchResult:
    title: str
    url: str
    content: str
    score: Optional[float] = None
    raw_content: Optional[str] = None
    published_date: Optional[str] = None


@dataclass
class TavilyResponse:
    query: str
    answer: Optional[str] = None
    results: List[SearchResult] = field(default_factory=list)
    response_time: Optional[float] = None


class TavilyNewsAgency:
    def __init__(self, api_key: Optional[str] = None):
        api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not api_key:
            raise ValueError("请设置 TAVILY_API_KEY 环境变量")
        self._client = TavilyClient(api_key=api_key)

    @with_graceful_retry(SEARCH_API_RETRY_CONFIG, default_return=TavilyResponse(query="搜索失败"))
    def _search(self, **kwargs) -> TavilyResponse:
        kwargs.setdefault("topic", "general")
        params = {k: v for k, v in kwargs.items() if v is not None}
        r = self._client.search(**params)
        results = [
            SearchResult(title=item.get("title", ""), url=item.get("url", ""), content=item.get("content", ""),
                         score=item.get("score"), raw_content=item.get("raw_content"), published_date=item.get("published_date"))
            for item in r.get("results", [])
        ]
        return TavilyResponse(query=r.get("query", ""), answer=r.get("answer"), results=results, response_time=r.get("response_time"))

    def basic_search_news(self, query: str, max_results: int = 7) -> TavilyResponse:
        return self._search(query=query, max_results=max_results, search_depth="basic", include_answer=False)

    def deep_search_news(self, query: str) -> TavilyResponse:
        return self._search(query=query, search_depth="advanced", max_results=20, include_answer="advanced")

    def search_news_last_24_hours(self, query: str) -> TavilyResponse:
        return self._search(query=query, time_range="d", max_results=10)

    def search_news_last_week(self, query: str) -> TavilyResponse:
        return self._search(query=query, time_range="w", max_results=10)

    def search_images_for_news(self, query: str) -> TavilyResponse:
        return self._search(query=query, include_images=True, include_image_descriptions=True, max_results=5)

    def search_news_by_date(self, query: str, start_date: str, end_date: str) -> TavilyResponse:
        return self._search(query=query, start_date=start_date, end_date=end_date, max_results=15)
