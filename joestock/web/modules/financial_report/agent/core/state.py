# -*- coding: utf-8 -*-
"""状态管理 - 与 QueryEngine 兼容"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import json
from datetime import datetime


@dataclass
class Search:
    query: str = ""
    url: str = ""
    title: str = ""
    content: str = ""
    score: Optional[float] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {"query": self.query, "url": self.url, "title": self.title, "content": self.content, "score": self.score, "timestamp": self.timestamp}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Search":
        return cls(query=data.get("query", ""), url=data.get("url", ""), title=data.get("title", ""), content=data.get("content", ""), score=data.get("score"), timestamp=data.get("timestamp", datetime.now().isoformat()))


@dataclass
class Research:
    search_history: List[Search] = field(default_factory=list)
    latest_summary: str = ""
    reflection_iteration: int = 0
    is_completed: bool = False

    def add_search(self, search: Search):
        self.search_history.append(search)

    def add_search_results(self, query: str, results: List[Dict[str, Any]]):
        for result in results:
            self.add_search(Search(query=query, url=result.get("url", ""), title=result.get("title", ""), content=result.get("content", ""), score=result.get("score")))

    def mark_completed(self):
        self.is_completed = True

    def to_dict(self) -> Dict[str, Any]:
        return {"search_history": [s.to_dict() for s in self.search_history], "latest_summary": self.latest_summary, "reflection_iteration": self.reflection_iteration, "is_completed": self.is_completed}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Research":
        return cls(search_history=[Search.from_dict(s) for s in data.get("search_history", [])], latest_summary=data.get("latest_summary", ""), reflection_iteration=data.get("reflection_iteration", 0), is_completed=data.get("is_completed", False))


@dataclass
class Paragraph:
    title: str = ""
    content: str = ""
    research: Research = field(default_factory=Research)
    order: int = 0

    def is_completed(self) -> bool:
        return self.research.is_completed and bool(self.research.latest_summary)

    def get_final_content(self) -> str:
        return self.research.latest_summary or self.content

    def to_dict(self) -> Dict[str, Any]:
        return {"title": self.title, "content": self.content, "research": self.research.to_dict(), "order": self.order}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Paragraph":
        return cls(title=data.get("title", ""), content=data.get("content", ""), research=Research.from_dict(data.get("research", {})) if data.get("research") else Research(), order=data.get("order", 0))


@dataclass
class State:
    query: str = ""
    report_title: str = ""
    paragraphs: List[Paragraph] = field(default_factory=list)
    final_report: str = ""
    is_completed: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def add_paragraph(self, title: str, content: str) -> int:
        order = len(self.paragraphs)
        self.paragraphs.append(Paragraph(title=title, content=content, order=order))
        self.update_timestamp()
        return order

    def get_completed_paragraphs_count(self) -> int:
        return sum(1 for p in self.paragraphs if p.is_completed())

    def get_total_paragraphs_count(self) -> int:
        return len(self.paragraphs)

    def mark_completed(self):
        self.is_completed = True
        self.update_timestamp()

    def update_timestamp(self):
        self.updated_at = datetime.now().isoformat()

    def get_progress_summary(self) -> Dict[str, Any]:
        total = self.get_total_paragraphs_count()
        completed = self.get_completed_paragraphs_count()
        return {"total_paragraphs": total, "completed_paragraphs": completed, "progress_percentage": (completed / total * 100) if total > 0 else 0, "is_completed": self.is_completed}

    def to_dict(self) -> Dict[str, Any]:
        return {"query": self.query, "report_title": self.report_title, "paragraphs": [p.to_dict() for p in self.paragraphs], "final_report": self.final_report, "is_completed": self.is_completed, "created_at": self.created_at, "updated_at": self.updated_at}

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "State":
        return cls(query=data.get("query", ""), report_title=data.get("report_title", ""), paragraphs=[Paragraph.from_dict(p) for p in data.get("paragraphs", [])], final_report=data.get("final_report", ""), is_completed=data.get("is_completed", False), created_at=data.get("created_at", datetime.now().isoformat()), updated_at=data.get("updated_at", datetime.now().isoformat()))

    def save_to_file(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    @classmethod
    def load_from_file(cls, filepath: str) -> "State":
        with open(filepath, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
