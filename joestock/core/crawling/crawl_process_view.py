#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬取过程展示
模仿 aianalysis 搜索新闻中的爬虫流程，提供可观测的爬取阶段与进度，便于展示与依次完善爬取功能。
"""

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# 预定义阶段名，与新闻爬虫流程对应
PHASE_INIT = "init"
PHASE_KEYWORDS = "keywords"
PHASE_SOURCES = "sources"
PHASE_CRAWL_SOURCE_START = "crawl_source_start"
PHASE_CRAWL_SOURCE_END = "crawl_source_end"
PHASE_DEDUP = "dedup"
PHASE_FILTER = "filter"
PHASE_DONE = "done"


@dataclass
class CrawlStep:
    """单步记录"""
    phase: str
    message: str
    detail: Optional[Dict[str, Any]] = None
    ts: float = field(default_factory=time.monotonic)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "message": self.message,
            "detail": self.detail or {},
            "ts": self.ts,
        }


class CrawlProcessReporter:
    """
    爬取过程记录器
    记录每个阶段的 phase / message / detail，用于展示“爬取中的具体过程”，
    并可在后续依次完善（如增加阶段、接入 UI、持久化等）。
    """

    def __init__(self, listener: Optional[Callable[[str, str, Any], None]] = None):
        """
        Args:
            listener: 可选，每步会调用 listener(phase, message, extra)
        """
        self.steps: List[CrawlStep] = []
        self.current_phase: str = ""
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.result_summary: Optional[Dict[str, Any]] = None
        self.listener = listener

    def start(self, task_params: Optional[Dict[str, Any]] = None) -> None:
        """标记任务开始"""
        self.start_time = time.monotonic()
        self.steps = []
        self.current_phase = PHASE_INIT
        self.end_time = None
        self.result_summary = None
        self._step(PHASE_INIT, "开始爬取", task_params or {})

    def step(self, phase: str, message: str, detail: Optional[Dict[str, Any]] = None) -> None:
        """记录一步"""
        self._step(phase, message, detail or {})

    def _step(self, phase: str, message: str, detail: Dict[str, Any]) -> None:
        self.current_phase = phase
        s = CrawlStep(phase=phase, message=message, detail=detail)
        self.steps.append(s)
        if self.listener:
            try:
                self.listener(phase, message, detail)
            except Exception:
                pass

    def on_progress(self, phase: str, message: str, extra: Any = None) -> None:
        """
        供爬虫作为 progress_callback 调用。
        extra 可为 dict 或任意类型，会转为 dict 便于展示。
        """
        detail = extra if isinstance(extra, dict) else {"raw": extra}
        self.step(phase, message, detail)

    def finish(self, success: bool, summary: Optional[Dict[str, Any]] = None) -> None:
        """标记任务结束"""
        self.end_time = time.monotonic()
        self.result_summary = summary or {}
        self.result_summary["success"] = success
        self._step(PHASE_DONE, "完成" if success else "结束（含失败）", self.result_summary)

    def get_steps(self) -> List[Dict[str, Any]]:
        """返回所有步骤的字典列表，便于序列化或前端展示"""
        return [s.to_dict() for s in self.steps]

    def get_duration_seconds(self) -> Optional[float]:
        """返回总耗时（秒），未结束时为 None"""
        if self.start_time is None:
            return None
        end = self.end_time or time.monotonic()
        return end - self.start_time

    def get_current_phase(self) -> str:
        return self.current_phase

    def get_summary(self) -> Dict[str, Any]:
        """返回最终摘要，含 success、steps_count、duration_seconds 等"""
        out = {
            "success": self.result_summary.get("success", False) if self.result_summary else False,
            "steps_count": len(self.steps),
            "duration_seconds": self.get_duration_seconds(),
            "current_phase": self.current_phase,
        }
        if self.result_summary:
            out["result"] = self.result_summary
        return out


class NewsCrawlRunnerWithProgress:
    """
    带过程展示的新闻爬取执行器
    模仿 aianalysis 中 DataService + StockNewsSocialCrawler 的流程，
    在初始化、关键词、数据源、按源抓取、去重、过滤、完成等阶段通过 reporter 展示过程，
    便于前端或日志依次看到“爬取中的具体过程”，并在此基础上依次完善爬取功能。
    """

    def __init__(
        self,
        use_ai: bool = True,
        ai_provider: str = "deepseek",
        progress_listener: Optional[Callable[[str, str, Any], None]] = None,
    ):
        """
        Args:
            use_ai: 是否使用 AI 智能解析
            ai_provider: AI 提供商
            progress_listener: 每步会回调 (phase, message, extra)，用于 UI/日志
        """
        self.use_ai = use_ai
        self.ai_provider = ai_provider
        self.reporter = CrawlProcessReporter(listener=progress_listener)
        self._crawler = None

    def _get_crawler(self):
        if self._crawler is None:
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            self._crawler = StockNewsSocialCrawler(use_ai=self.use_ai, ai_provider=self.ai_provider)
        return self._crawler

    def run(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 30,
        max_news: int = 50,
        sources: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        执行新闻爬取，并在各阶段通过 reporter 展示过程。

        Returns:
            新闻列表；同时可通过 self.reporter.get_steps() / get_summary() 查看过程与统计。
        """
        params = {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "days": days,
            "max_news": max_news,
            "sources": sources,
        }
        self.reporter.start(params)

        try:
            # 阶段：准备参数（与 crawler 内逻辑对应）
            self.reporter.step(
                PHASE_KEYWORDS,
                "生成搜索关键词",
                {"stock_code": stock_code, "stock_name": stock_name},
            )
            crawler = self._get_crawler()
            self.reporter.step(
                PHASE_SOURCES,
                "确定数据源",
                {"sources": sources, "news_sources_count": len(getattr(crawler, "news_sources", []))},
            )

            # 阶段：按源抓取（由 crawler 内 progress_callback 上报每个源的开始/结束）
            self.reporter.step(PHASE_CRAWL_SOURCE_START, "开始按数据源抓取", {"max_news": max_news})
            news = crawler.crawl_stock_news(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                max_news=max_news,
                sources=sources,
                progress_callback=self.reporter,
            )
            self.reporter.step(
                PHASE_CRAWL_SOURCE_END,
                "按源抓取结束",
                {"total": len(news)},
            )

            # 去重、过滤在 crawler 内部完成，这里只做过程标记
            self.reporter.step(PHASE_DEDUP, "去重与排序", {"count": len(news)})
            self.reporter.step(PHASE_FILTER, "过滤乱码与无效项", {"count": len(news)})

            self.reporter.finish(True, {"total": len(news), "sample_sources": list({n.get("source") for n in news[:20] if n.get("source")})})
            return news
        except Exception as e:
            self.reporter.finish(False, {"error": str(e)})
            raise

    def get_process_steps(self) -> List[Dict[str, Any]]:
        """返回本次爬取的阶段步骤，用于展示"""
        return self.reporter.get_steps()

    def get_process_summary(self) -> Dict[str, Any]:
        """返回本次爬取的摘要"""
        return self.reporter.get_summary()
