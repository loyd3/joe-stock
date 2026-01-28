#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新闻爬取过程展示示例
演示如何使用 NewsCrawlRunnerWithProgress 与 CrawlProcessReporter 展示爬取中的具体过程。
"""

import logging
from joestock.core.crawling.crawl_process_view import (
    NewsCrawlRunnerWithProgress,
    CrawlProcessReporter,
    PHASE_INIT,
    PHASE_KEYWORDS,
    PHASE_SOURCES,
    PHASE_CRAWL_SOURCE_START,
    PHASE_CRAWL_SOURCE_END,
    PHASE_DEDUP,
    PHASE_FILTER,
    PHASE_DONE,
)

# 可选：打开日志便于观察
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


def progress_listener(phase: str, message: str, extra) -> None:
    """每步回调：在控制台打印当前阶段与信息"""
    detail = extra if isinstance(extra, dict) else {}
    line = f"  [{phase}] {message}"
    if detail:
        # 只展示部分 key，避免过长
        short = {k: v for k, v in list(detail.items())[:3]}
        line += f" | {short}"
    print(line)


def main():
    # 1. 创建带过程展示的新闻爬取执行器（传入 progress_listener 即可在控制台看到每步）
    runner = NewsCrawlRunnerWithProgress(
        use_ai=False,  # 示例中可关闭 AI 以加快速度
        progress_listener=progress_listener,
    )

    # 2. 执行爬取（会依次触发：初始化 -> 关键词 -> 数据源 -> 按源抓取 -> 去重 -> 过滤 -> 完成）
    print("开始新闻爬取（过程将逐步打印）...\n")
    news = runner.run(
        stock_code="000001",
        stock_name="平安银行",
        days=7,
        max_news=10,
        sources=None,  # 使用配置中的默认数据源
    )

    # 3. 查看过程步骤与摘要
    steps = runner.get_process_steps()
    summary = runner.get_process_summary()
    print("\n--- 过程步骤（共 %d 步）---" % len(steps))
    for i, s in enumerate(steps, 1):
        print(f"  {i}. [{s['phase']}] {s['message']}")
    print("\n--- 摘要 ---")
    print(f"  成功: {summary.get('success')}")
    print(f"  耗时(秒): {summary.get('duration_seconds')}")
    print(f"  新闻条数: {len(news)}")
    if news:
        print(f"  示例标题: {news[0].get('title', '')[:60]}...")


if __name__ == "__main__":
    main()
