#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取示例（使用真实网页与 API 测试）

演示如何使用 AI 智能解析网页和 API 内容。
所有示例均使用真实可访问的网页与公开 API，无需 mock 数据。
"""

import sys
from joestock.lib.spider.intelligent import (
    extract_from_html,
    extract_from_api,
    extract_from_url,
    parse_with_ai,
)
from joestock.lib.spider.intelligent.content_extractor import scrape_with_formats


# 测试用真实 URL / API（均可公网访问，无需密钥）
URL_HTML_SAMPLE = "https://httpbin.org/html"          # 返回示例 HTML 页面
URL_PAGE_SAMPLE = "https://www.example.com"           # 极小稳定页面，用于 URL 抓取
API_JSON_SAMPLE = "https://httpbin.org/json"          # 返回示例 JSON
API_GITHUB_REPO = "https://api.github.com/repos/python/cpython"  # GitHub 公开 API（匿名 GET）


def _fetch_url(url: str, timeout: int = 15) -> str:
    """请求 URL 并返回响应文本，失败时抛出或返回空。"""
    try:
        from joestock.lib.http.http_client import request_main as req
        r = req.request("get", url, timeout=timeout)
        if r and getattr(r, "status_code", 0) == 200:
            return getattr(r, "text", "") or ""
    except Exception as e:
        print(f"   [网络] 请求失败: {url} -> {e}")
        return ""
    return ""


def _fetch_json(url: str, timeout: int = 15):
    """请求 URL 并解析为 JSON。"""
    try:
        from joestock.lib.http.http_client import request_main as req
        r = req.request("get", url, timeout=timeout)
        if r and getattr(r, "status_code", 0) == 200:
            return r.json() if hasattr(r, "json") and callable(r.json) else None
    except Exception as e:
        print(f"   [网络] 请求失败: {url} -> {e}")
        return None
    return None


def example_extract_html():
    """示例1：从真实网页 HTML 提取内容（httpbin.org/html）"""
    print("=" * 60)
    print("示例1: 从真实 HTML 提取内容（URL: httpbin.org/html）")
    print("=" * 60)

    html = _fetch_url(URL_HTML_SAMPLE)
    if not html:
        print("  跳过: 无法获取页面内容\n")
        return

    result = extract_from_html(html, use_ai=False)  # 规则提取即可，避免频繁调 AI
    print("提取结果:")
    print(f"  标题: {result.get('title', '未找到')}")
    print(f"  描述: {result.get('description', '未找到')[:80] if result.get('description') else '未找到'}...")
    content = result.get("content", "")
    print(f"  内容长度: {len(content)} 字符")
    if content:
        print(f"  内容摘要: {content[:150].strip()}...")
    print()


def example_extract_api():
    """示例2：从真实 API 响应提取内容（httpbin.org/json / GitHub API）"""
    print("=" * 60)
    print("示例2: 从真实 API 响应提取内容")
    print("=" * 60)

    # 2a：httpbin.org/json
    data = _fetch_json(API_JSON_SAMPLE)
    if data:
        result = extract_from_api(data, content_type="json", use_ai=False)
        print("(1) httpbin.org/json 提取结果:")
        print(f"  类型: {result.get('type')}")
        print(f"  数据键: {result.get('keys', [])}")
        print()

    # 2b：GitHub 公开 API
    data = _fetch_json(API_GITHUB_REPO)
    if data:
        result = extract_from_api(data, content_type="json", use_ai=False)
        print("(2) api.github.com/repos/python/cpython 提取结果:")
        print(f"  类型: {result.get('type')}")
        print(f"  数据键: {result.get('keys', [])}")
        if isinstance(result.get("data"), dict):
            d = result["data"]
            print(f"  仓库: {d.get('full_name')}, 星数: {d.get('stargazers_count')}, 语言: {d.get('language')}")
    print()


def example_extract_url():
    """示例3：从真实 URL 抓取并提取（example.com）"""
    print("=" * 60)
    print("示例3: 从真实 URL 抓取并提取（example.com）")
    print("=" * 60)

    url = URL_PAGE_SAMPLE
    try:
        result = extract_from_url(url, use_ai=False)
        if "error" in result:
            print(f"  提取失败: {result['error']}")
        else:
            print("提取结果:")
            print(f"  标题: {result.get('title')}")
            print(f"  域名: {result.get('domain')}")
            print(f"  描述: {(result.get('description') or '')[:80]}...")
            print(f"  链接数: {len(result.get('links', []))}")
    except Exception as e:
        print(f"  提取失败: {e}")
    print()


def example_scrape_with_formats():
    """示例4：按格式从真实 HTML 提取（markdown/metadata/links）"""
    print("=" * 60)
    print("示例4: scrape_with_formats（真实 HTML，多格式输出）")
    print("=" * 60)

    html = _fetch_url(URL_HTML_SAMPLE)
    if not html:
        print("  跳过: 无法获取页面内容\n")
        return

    r = scrape_with_formats(
        html,
        url=URL_HTML_SAMPLE,
        formats=["markdown", "metadata", "links"],
        use_ai=False,
    )
    if not r.get("success"):
        print(f"  失败: {r.get('error')}\n")
        return

    data = r.get("data", {})
    meta = data.get("metadata", {})
    print("metadata 摘要:")
    print(f"  title: {meta.get('title')}")
    print(f"  sourceURL: {meta.get('sourceURL')}")
    print(f"  statusCode: {meta.get('statusCode')}")
    print(f"  markdown 长度: {len(data.get('markdown', ''))} 字符")
    print(f"  links 数量: {len(data.get('links', []))}")
    print()


def example_extract_url_with_formats():
    """示例5：从真实 URL 抓取并按格式输出"""
    print("=" * 60)
    print("示例5: 从真实 URL 抓取并按格式输出（example.com）")
    print("=" * 60)

    url = URL_PAGE_SAMPLE
    html = _fetch_url(url)
    if not html:
        print("  跳过: 无法获取页面内容\n")
        return

    r = scrape_with_formats(html, url=url, formats=["markdown", "metadata"], use_ai=False)
    if not r.get("success"):
        print(f"  失败: {r.get('error')}\n")
        return

    data = r.get("data", {})
    print(f"  title: {data.get('metadata', {}).get('title')}")
    print(f"  markdown 摘要: {(data.get('markdown') or '')[:120]}...")
    print()


def example_ai_parser():
    """示例6：使用 AI 解析（可选，会调用 LLM）"""
    print("=" * 60)
    print("示例6: parse_with_ai（可选，需配置 AI 密钥）")
    print("=" * 60)

    html = _fetch_url(URL_HTML_SAMPLE)
    if not html:
        print("  跳过: 无法获取页面内容\n")
        return

    try:
        result = parse_with_ai(html, content_type="html", provider="deepseek")
        if "ai_analysis" in result:
            print("  AI 解析结果摘要:", (str(result["ai_analysis"]) or "")[:200], "...")
        else:
            print("  未返回 ai_analysis，可能未配置 AI 或调用失败")
    except Exception as e:
        print(f"  AI 解析异常: {e}")
    print()


if __name__ == "__main__":
    print("\n智能内容提取示例（使用真实网页与 API）\n")

    example_extract_html()
    example_extract_api()
    example_extract_url()
    example_scrape_with_formats()
    example_extract_url_with_formats()
    example_ai_parser()

    print("=" * 60)
    print("示例运行完成")
    print("=" * 60)
    sys.exit(0)
