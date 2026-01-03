#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票新闻和社交媒体爬取示例
"""

import logging
from joestock.core.crawling.stock_news_social_crawler import (
    StockNewsSocialCrawler,
    crawl_stock_news_social
)

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def example_basic_usage():
    """基础使用示例"""
    print("=" * 60)
    print("示例1: 基础使用 - 爬取股票新闻")
    print("=" * 60)
    
    # 使用便捷函数
    result = crawl_stock_news_social(
        stock_code="000001",
        stock_name="平安银行",
        days=7,
        max_news=20,
        use_ai=True,
        ai_provider="deepseek"
    )
    
    print(f"\n爬取结果:")
    print(f"- 股票代码: {result['stock_code']}")
    print(f"- 股票名称: {result['stock_name']}")
    print(f"- 新闻数量: {len(result['news'])}")
    print(f"- 社交媒体数量: {len(result['social_media'])}")
    print(f"\n摘要:")
    print(f"- 总新闻数: {result['summary']['total_news']}")
    print(f"- 新闻来源分布: {result['summary']['news_sources']}")
    print(f"- 情绪分布: {result['summary']['sentiment_distribution']}")
    
    # 显示前3条新闻
    print(f"\n前3条新闻:")
    for i, news in enumerate(result['news'][:3], 1):
        print(f"\n{i}. {news.get('title', '无标题')}")
        print(f"   来源: {news.get('source', '未知')}")
        print(f"   时间: {news.get('publish_time', '未知')}")
        print(f"   链接: {news.get('url', '无链接')}")
        if news.get('sentiment'):
            print(f"   情绪: {news['sentiment'].get('sentiment', '未知')}")


def example_advanced_usage():
    """高级使用示例"""
    print("\n" + "=" * 60)
    print("示例2: 高级使用 - 自定义配置")
    print("=" * 60)
    
    # 创建爬取器实例
    crawler = StockNewsSocialCrawler(
        use_ai=True,
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    # 只爬取新闻（不爬社交媒体）
    # 注意：某些数据源可能暂时不可用（如雪球、同花顺等），系统会自动跳过并继续尝试其他源
    news = crawler.crawl_stock_news(
        stock_code="600519",
        stock_name="贵州茅台",
        days=14,
        max_news=30,
        sources=["东方财富", "新浪财经", "AKShare新闻"]  # 指定数据源（推荐使用可用的源）
    )
    
    print(f"\n获取到 {len(news)} 条新闻")
    
    # 按来源分组显示
    from collections import defaultdict
    by_source = defaultdict(list)
    for item in news:
        by_source[item.get('source', 'unknown')].append(item)
    
    print(f"\n按来源分组:")
    for source, items in by_source.items():
        print(f"- {source}: {len(items)} 条")
    
    # 显示有情绪分析的新闻
    sentiment_news = [n for n in news if n.get('sentiment')]
    print(f"\n有情绪分析的新闻: {len(sentiment_news)} 条")
    for item in sentiment_news[:3]:
        sentiment = item.get('sentiment', {})
        print(f"- {item.get('title', '')[:50]}...")
        print(f"  情绪: {sentiment.get('sentiment', '未知')}, "
              f"得分: {sentiment.get('score', 0):.2f}")


def example_without_ai():
    """不使用AI的示例（更快，但解析精度较低）"""
    print("\n" + "=" * 60)
    print("示例3: 不使用AI - 快速爬取")
    print("=" * 60)
    
    crawler = StockNewsSocialCrawler(
        use_ai=False,  # 不使用AI
        config_file="stock_news_social.json"
    )
    
    news = crawler.crawl_stock_news(
        stock_code="000002",
        stock_name="万科A",
        days=7,
        max_news=20
    )
    
    print(f"\n获取到 {len(news)} 条新闻（未使用AI解析）")
    for item in news[:5]:
        print(f"- {item.get('title', '无标题')} ({item.get('source', '未知')})")


def example_batch_crawl():
    """批量爬取示例"""
    print("\n" + "=" * 60)
    print("示例4: 批量爬取多个股票")
    print("=" * 60)
    
    stocks = [
        ("000001", "平安银行"),
        ("600519", "贵州茅台"),
        ("000002", "万科A"),
    ]
    
    crawler = StockNewsSocialCrawler(use_ai=True, ai_provider="deepseek")
    
    all_results = {}
    for code, name in stocks:
        print(f"\n正在爬取 {code} {name}...")
        try:
            result = crawler.crawl_all(code, name, days=7, max_news=10)
            all_results[code] = result
            print(f"✓ 完成: {len(result['news'])} 条新闻")
        except Exception as e:
            print(f"✗ 失败: {e}")
            all_results[code] = None
    
    # 汇总统计
    print(f"\n汇总统计:")
    total_news = sum(len(r['news']) if r else 0 for r in all_results.values())
    print(f"- 总新闻数: {total_news}")
    for code, result in all_results.items():
        if result:
            print(f"- {code}: {len(result['news'])} 条新闻")


if __name__ == "__main__":
    try:
        # 运行示例
        example_basic_usage()
        # example_advanced_usage()
        # example_without_ai()
        # example_batch_crawl()
        
        print("\n" + "=" * 60)
        print("所有示例运行完成！")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}", exc_info=True)

