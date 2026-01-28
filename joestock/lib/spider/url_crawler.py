#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
URL 抓取与限深爬取
基于本地智能提取，提供单页抓取、批量抓取、限深爬取与 TTL 缓存。
不依赖任何第三方爬虫服务，仅使用 joe-stock 内置 HTTP 与内容提取。
"""

import logging
import time
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# 默认缓存 2 天
DEFAULT_MAX_AGE_MS = 172800000  # 2 days


class _TTLCache:
    """简单 TTL 缓存，key -> (value, expire_ts)"""

    def __init__(self, max_age_ms: int = 0, max_size: int = 1000):
        self.max_age_ms = max_age_ms
        self.max_size = max_size
        self._data: Dict[str, tuple] = {}

    def get(self, key: str) -> Optional[Any]:
        if self.max_age_ms <= 0:
            return None
        if key not in self._data:
            return None
        val, expire = self._data[key]
        if time.monotonic() * 1000 > expire:
            del self._data[key]
            return None
        return val

    def set(self, key: str, value: Any) -> None:
        if self.max_age_ms <= 0:
            return
        while len(self._data) >= self.max_size and self._data:
            k = next(iter(self._data))
            del self._data[k]
        expire = time.monotonic() * 1000 + self.max_age_ms
        self._data[key] = (value, expire)


def _cache_key(url: str, formats: tuple, only_main: bool) -> str:
    return f"{url}|{formats}|{only_main}"


class UrlCrawler:
    """
    基于本地智能提取的 URL 抓取与限深爬取。
    - scrape(url, formats=...)：单页抓取，支持 max_age 缓存
    - batch_scrape(urls, ...)：批量抓取
    - crawl(url, limit=...)：限深爬取（从首页发现链接再逐页抓取）
    全部使用 joe-stock 内置 HTTP 与 IntelligentContentExtractor，无外部爬虫依赖。
    """

    def __init__(
        self,
        use_ai: bool = True,
        cache_max_age_ms: int = DEFAULT_MAX_AGE_MS,
        cache_max_size: int = 1000,
    ):
        self.use_ai = use_ai
        self._cache = _TTLCache(max_age_ms=cache_max_age_ms, max_size=cache_max_size)

    def scrape(
        self,
        url: str,
        formats: Optional[List[str]] = None,
        only_main_content: bool = False,
        timeout: int = 30000,
        max_age: Optional[int] = None,
        store_in_cache: bool = True,
    ) -> Dict[str, Any]:
        """
        抓取单 URL，返回 { success, data }。
        formats: ["markdown","html","links","images","metadata"]，默认 ["markdown","metadata"]。
        max_age: 毫秒，缓存有效期；0 表示强制刷新。
        """
        formats = formats or ["markdown", "metadata"]
        max_age = max_age if max_age is not None else self._cache.max_age_ms
        ckey = _cache_key(url, tuple(sorted(formats)), only_main_content)
        if store_in_cache and max_age > 0:
            hit = self._cache.get(ckey)
            if hit is not None:
                return hit
        out = self._scrape_local(url, formats, only_main_content, timeout)
        if store_in_cache and out.get("success") and max_age > 0:
            self._cache.set(ckey, out)
        return out

    def _scrape_local(
        self,
        url: str,
        formats: List[str],
        only_main_content: bool,
        timeout_ms: int,
    ) -> Dict[str, Any]:
        try:
            from joestock.lib.http.http_client import request_main as req
            from joestock.lib.spider.intelligent.content_extractor import IntelligentContentExtractor
            timeout_sec = max(1, timeout_ms // 1000)
            response = req.request("get", url, timeout=timeout_sec)
            if not response:
                return {"success": False, "error": "请求无响应"}
            status = getattr(response, "status_code", 500)
            html = getattr(response, "text", "") or ""
            ext = IntelligentContentExtractor(use_ai=self.use_ai)
            return ext.extract_with_formats(
                html,
                url=url,
                formats=formats,
                status_code=status,
                only_main_content=only_main_content,
            )
        except Exception as e:
            logger.exception("抓取失败: %s", e)
            return {"success": False, "error": str(e)}

    def batch_scrape(
        self,
        urls: List[str],
        formats: Optional[List[str]] = None,
        only_main_content: bool = False,
        max_age: Optional[int] = None,
    ) -> Dict[str, Any]:
        """批量抓取多个 URL。返回 { success, data: [ ... ] }。"""
        formats = formats or ["markdown", "metadata"]
        results = []
        for u in urls:
            r = self.scrape(u, formats=formats, only_main_content=only_main_content, max_age=max_age)
            if r.get("success") and "data" in r:
                results.append(r["data"])
            else:
                results.append({"error": r.get("error", "unknown")})
        return {"success": True, "data": results}

    def crawl(
        self,
        url: str,
        limit: int = 10,
        formats: Optional[List[str]] = None,
        only_main_content: bool = True,
        same_domain_only: bool = True,
    ) -> Dict[str, Any]:
        """
        从入口 URL 限深爬取：先抓首页拿到 links，再逐页抓取，最多 limit 页。
        same_domain_only：仅跟进同域链接。
        """
        from urllib.parse import urlparse, urljoin
        formats = formats or ["markdown", "metadata"]
        first = self.scrape(url, formats=formats + ["links"], only_main_content=only_main_content, max_age=0)
        if not first.get("success") or "data" not in first:
            return {"success": False, "error": first.get("error", "首页抓取失败"), "data": []}
        base_domain = urlparse(url).netloc
        docs = [first["data"]]
        seen = {url.rstrip("/")}
        links = first["data"].get("links") or []
        if isinstance(links, list):
            next_urls = []
            for x in links:
                u = x.get("url", x) if isinstance(x, dict) else x
                if not u or not isinstance(u, str) or not u.startswith("http"):
                    u = urljoin(url, u) if isinstance(u, str) else ""
                if not u:
                    continue
                parsed = urlparse(u)
                if same_domain_only and parsed.netloc != base_domain:
                    continue
                u_norm = u.rstrip("/")
                if u_norm not in seen:
                    seen.add(u_norm)
                    next_urls.append(u)
            for u in next_urls[: max(0, limit - 1)]:
                r = self.scrape(u, formats=formats, only_main_content=only_main_content)
                if r.get("success") and "data" in r:
                    docs.append(r["data"])
        return {"success": True, "data": docs, "total": len(docs)}


def scrape_url(
    url: str,
    formats: Optional[List[str]] = None,
    only_main_content: bool = False,
    max_age: Optional[int] = None,
    use_ai: bool = True,
) -> Dict[str, Any]:
    """便捷函数：单页抓取。"""
    c = UrlCrawler(use_ai=use_ai)
    return c.scrape(url, formats=formats, only_main_content=only_main_content, max_age=max_age)


def batch_scrape_urls(
    urls: List[str],
    formats: Optional[List[str]] = None,
    use_ai: bool = True,
) -> Dict[str, Any]:
    """便捷函数：批量抓取。"""
    c = UrlCrawler(use_ai=use_ai)
    return c.batch_scrape(urls, formats=formats)


def crawl_site(
    url: str,
    limit: int = 10,
    formats: Optional[List[str]] = None,
    same_domain_only: bool = True,
    use_ai: bool = True,
) -> Dict[str, Any]:
    """便捷函数：限深爬取。"""
    c = UrlCrawler(use_ai=use_ai)
    return c.crawl(url, limit=limit, formats=formats, same_domain_only=same_domain_only)
