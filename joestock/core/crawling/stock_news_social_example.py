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
    
    # 显示前3条新闻的详细信息
    print(f"\n前3条新闻详细信息:")
    for i, news in enumerate(result['news'][:3], 1):
        print(f"\n[新闻 {i}]")
        print(f"  {'-'*58}")
        title = news.get('title', '无标题')
        if len(title) > 80:
            title = title[:80] + "..."
        print(f"  标题: {title}")
        print(f"  来源: {news.get('source', '未知')}")
        print(f"  时间: {news.get('publish_time', '未知')}")
        url = news.get('url', '无链接')
        if len(url) > 70:
            url = url[:70] + "..."
        print(f"  链接: {url}")
        
        # 内容预览
        content = news.get('content', '')
        if content:
            content_preview = content[:150] if len(content) > 150 else content
            print(f"  内容: {content_preview}")
            if len(content) > 150:
                print(f"        ... (共 {len(content)} 字符)")
        
        # 情绪分析
        if news.get('sentiment'):
            sentiment = news['sentiment']
            print(f"  情绪: {sentiment.get('sentiment', '未知')} "
                  f"(得分: {sentiment.get('score', 0):.2f}, "
                  f"置信度: {sentiment.get('confidence', 0):.2f})")
        print(f"  {'-'*58}")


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
    
    print(f"\n{'='*60}")
    print(f"抓取统计信息")
    print(f"{'='*60}")
    print(f"总新闻数: {len(news)}")
    
    # 按来源分组显示
    from collections import defaultdict
    by_source = defaultdict(list)
    for item in news:
        by_source[item.get('source', 'unknown')].append(item)
    
    print(f"\n按来源分组统计:")
    for source, items in by_source.items():
        print(f"  - {source}: {len(items)} 条")
    
    # 显示有情绪分析的新闻详细信息
    sentiment_news = [n for n in news if n.get('sentiment')]
    percentage = (len(sentiment_news)/len(news)*100) if len(news) > 0 else 0
    print(f"\n有情绪分析的新闻: {len(sentiment_news)} 条 ({percentage:.1f}%)")
    
    if sentiment_news:
        print(f"\n{'='*60}")
        print(f"前3条有情绪分析的新闻详细信息")
        print(f"{'='*60}")
        for i, item in enumerate(sentiment_news[:3], 1):
            print(f"\n[新闻 {i}]")
            print(f"  {'-'*58}")
            title = item.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            print(f"  来源: {item.get('source', '未知')}")
            print(f"  时间: {item.get('publish_time', '未知')}")
            sentiment = item.get('sentiment', {})
            print(f"  情绪: {sentiment.get('sentiment', '未知')} "
                  f"(得分: {sentiment.get('score', 0):.2f}, "
                  f"置信度: {sentiment.get('confidence', 0):.2f})")
            if item.get('url'):
                url = item.get('url', '')
                if len(url) > 70:
                    url = url[:70] + "..."
                print(f"  链接: {url}")
            print(f"  {'-'*58}")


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


def example_social_media_crawl():
    """社交媒体爬取示例 - 显示详细信息"""
    print("\n" + "=" * 60)
    print("示例5: 爬取社交媒体信息（详细信息）")
    print("=" * 60)
    
    crawler = StockNewsSocialCrawler(
        use_ai=True,
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    # 爬取社交媒体信息
    # 注意：需要配置文件中包含社交媒体数据源配置
    posts = crawler.crawl_social_media(
        stock_code="000001",
        stock_name="平安银行",
        days=7,
        max_posts=20,
        sources=None  # None表示使用所有启用的社交媒体源
    )
    
    print(f"\n{'='*60}")
    print(f"抓取统计信息")
    print(f"{'='*60}")
    print(f"总帖子数: {len(posts)}")
    
    if posts:
        # 按来源分组显示
        from collections import defaultdict
        by_source = defaultdict(list)
        for post in posts:
            by_source[post.get('source', 'unknown')].append(post)
        
        print(f"\n按来源分组统计:")
        for source, items in by_source.items():
            print(f"  - {source}: {len(items)} 条")
        
        # 统计有各种信息的帖子
        posts_with_author = [p for p in posts if p.get('author')]
        posts_with_url = [p for p in posts if p.get('url')]
        posts_with_time = [p for p in posts if p.get('publish_time')]
        posts_with_likes = [p for p in posts if p.get('likes', 0) > 0]
        posts_with_comments = [p for p in posts if p.get('comments', 0) > 0]
        posts_with_content = [p for p in posts if p.get('content')]
        
        print(f"\n数据完整性统计:")
        total = len(posts)
        if total > 0:
            print(f"  - 有作者信息: {len(posts_with_author)} 条 ({len(posts_with_author)/total*100:.1f}%)")
            print(f"  - 有URL链接: {len(posts_with_url)} 条 ({len(posts_with_url)/total*100:.1f}%)")
            print(f"  - 有时间信息: {len(posts_with_time)} 条 ({len(posts_with_time)/total*100:.1f}%)")
            print(f"  - 有点赞数据: {len(posts_with_likes)} 条 ({len(posts_with_likes)/total*100:.1f}%)")
            print(f"  - 有评论数据: {len(posts_with_comments)} 条 ({len(posts_with_comments)/total*100:.1f}%)")
            print(f"  - 有内容详情: {len(posts_with_content)} 条 ({len(posts_with_content)/total*100:.1f}%)")
        else:
            print(f"  - 有作者信息: {len(posts_with_author)} 条 (0.0%)")
            print(f"  - 有URL链接: {len(posts_with_url)} 条 (0.0%)")
            print(f"  - 有时间信息: {len(posts_with_time)} 条 (0.0%)")
            print(f"  - 有点赞数据: {len(posts_with_likes)} 条 (0.0%)")
            print(f"  - 有评论数据: {len(posts_with_comments)} 条 (0.0%)")
            print(f"  - 有内容详情: {len(posts_with_content)} 条 (0.0%)")
        
        # 显示所有帖子的详细信息
        print(f"\n{'='*60}")
        print(f"帖子详细信息（共 {len(posts)} 条）")
        print(f"{'='*60}")
        
        for i, post in enumerate(posts, 1):
            print(f"\n[帖子 {i}/{len(posts)}]")
            print(f"  {'-'*58}")
            
            # 标题
            title = post.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            
            # 来源
            source = post.get('source', '未知')
            print(f"  来源: {source}")
            
            # 作者
            author = post.get('author', '')
            if author:
                print(f"  作者: {author}")
            else:
                print(f"  作者: (未获取)")
            
            # 时间
            publish_time = post.get('publish_time', '')
            if publish_time:
                print(f"  时间: {publish_time}")
            else:
                print(f"  时间: (未获取)")
            
            # URL
            url = post.get('url', '')
            if url:
                if len(url) > 70:
                    url_display = url[:70] + "..."
                else:
                    url_display = url
                print(f"  链接: {url_display}")
            else:
                print(f"  链接: (无)")
            
            # 互动数据
            likes = post.get('likes', 0)
            comments = post.get('comments', 0)
            if likes > 0 or comments > 0:
                print(f"  互动: ", end="")
                if likes > 0:
                    print(f"点赞 {likes}", end="")
                if likes > 0 and comments > 0:
                    print(f", ", end="")
                if comments > 0:
                    print(f"评论 {comments}", end="")
                print()
            
            # 内容
            content = post.get('content', '')
            if content:
                # 如果内容和标题相同，不重复显示
                if content != title:
                    content_preview = content[:200] if len(content) > 200 else content
                    print(f"  内容: {content_preview}")
                    if len(content) > 200:
                        print(f"        ... (共 {len(content)} 字符)")
            else:
                print(f"  内容: (无)")
            
            # 情绪分析（如果有）
            sentiment = post.get('sentiment')
            if sentiment:
                sentiment_type = sentiment.get('sentiment', '未知')
                score = sentiment.get('score', 0)
                confidence = sentiment.get('confidence', 0)
                print(f"  情绪: {sentiment_type} (得分: {score:.2f}, 置信度: {confidence:.2f})")
            
            print(f"  {'-'*58}")
    else:
        print("\n未获取到社交媒体帖子，可能原因：")
        print("1. 配置文件中未配置社交媒体数据源")
        print("2. 配置的社交媒体数据源暂时不可用")
        print("3. 该股票在指定时间范围内没有相关社交媒体讨论")


def example_social_media_with_sources():
    """指定社交媒体源的爬取示例"""
    print("\n" + "=" * 60)
    print("示例6: 指定社交媒体源爬取")
    print("=" * 60)
    
    crawler = StockNewsSocialCrawler(
        use_ai=True,
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    # 指定特定的社交媒体源（需要根据实际配置文件中的源名称）
    # 注意：源名称需要与配置文件中的名称完全匹配
    posts = crawler.crawl_social_media(
        stock_code="600519",
        stock_name="贵州茅台",
        days=14,
        max_posts=30,
        sources=["雪球", "微博"]  # 指定社交媒体源（需要根据实际配置调整）
    )
    
    print(f"\n{'='*60}")
    print(f"抓取统计信息")
    print(f"{'='*60}")
    print(f"总帖子数: {len(posts)}")
    
    # 显示有作者信息的帖子详细信息
    posts_with_author = [p for p in posts if p.get('author')]
    percentage = (len(posts_with_author)/len(posts)*100) if len(posts) > 0 else 0
    print(f"\n有作者信息的帖子: {len(posts_with_author)} 条 ({percentage:.1f}%)")
    
    if posts_with_author:
        print(f"\n{'='*60}")
        print(f"前3条有作者信息的帖子详细信息")
        print(f"{'='*60}")
        for i, post in enumerate(posts_with_author[:3], 1):
            print(f"\n[帖子 {i}]")
            print(f"  {'-'*58}")
            title = post.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            print(f"  作者: {post.get('author', '未知')}")
            print(f"  来源: {post.get('source', '未知')}")
            if post.get('publish_time'):
                print(f"  时间: {post.get('publish_time')}")
            if post.get('url'):
                url = post.get('url', '')
                if len(url) > 70:
                    url = url[:70] + "..."
                print(f"  链接: {url}")
            likes = post.get('likes', 0)
            comments = post.get('comments', 0)
            if likes > 0 or comments > 0:
                print(f"  互动: ", end="")
                if likes > 0:
                    print(f"点赞 {likes}", end="")
                if likes > 0 and comments > 0:
                    print(f", ", end="")
                if comments > 0:
                    print(f"评论 {comments}", end="")
                print()
            print(f"  {'-'*58}")


def example_combined_crawl():
    """新闻和社交媒体综合爬取示例"""
    print("\n" + "=" * 60)
    print("示例7: 综合爬取 - 新闻 + 社交媒体")
    print("=" * 60)
    
    crawler = StockNewsSocialCrawler(
        use_ai=True,
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    # 使用 crawl_all 方法同时爬取新闻和社交媒体
    result = crawler.crawl_all(
        stock_code="000001",
        stock_name="平安银行",
        days=7,
        max_news=20,
        max_social=20
    )
    
    print(f"\n爬取结果:")
    print(f"- 股票代码: {result['stock_code']}")
    print(f"- 股票名称: {result['stock_name']}")
    print(f"- 新闻数量: {len(result['news'])}")
    print(f"- 社交媒体数量: {len(result['social_media'])}")
    print(f"- 爬取时间: {result.get('crawl_time', '未知')}")
    
    print(f"\n摘要:")
    summary = result.get('summary', {})
    print(f"- 总新闻数: {summary.get('total_news', 0)}")
    print(f"- 总社交媒体数: {summary.get('total_social', 0)}")
    print(f"- 新闻来源分布: {summary.get('news_sources', {})}")
    print(f"- 情绪分布: {summary.get('sentiment_distribution', {})}")
    
    # 显示前3条新闻的详细信息
    if result['news']:
        print(f"\n{'='*60}")
        print(f"前3条新闻详细信息")
        print(f"{'='*60}")
        for i, news in enumerate(result['news'][:3], 1):
            print(f"\n[新闻 {i}]")
            print(f"  {'-'*58}")
            title = news.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            print(f"  来源: {news.get('source', '未知')}")
            print(f"  时间: {news.get('publish_time', '未知')}")
            url = news.get('url', '')
            if url:
                if len(url) > 70:
                    url = url[:70] + "..."
                print(f"  链接: {url}")
            if news.get('sentiment'):
                sentiment = news['sentiment']
                print(f"  情绪: {sentiment.get('sentiment', '未知')} "
                      f"(得分: {sentiment.get('score', 0):.2f})")
            print(f"  {'-'*58}")
    
    # 显示前3条社交媒体帖子的详细信息
    if result['social_media']:
        print(f"\n{'='*60}")
        print(f"前3条社交媒体帖子详细信息")
        print(f"{'='*60}")
        for i, post in enumerate(result['social_media'][:3], 1):
            print(f"\n[帖子 {i}]")
            print(f"  {'-'*58}")
            title = post.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            print(f"  来源: {post.get('source', '未知')}")
            if post.get('author'):
                print(f"  作者: {post.get('author')}")
            if post.get('publish_time'):
                print(f"  时间: {post.get('publish_time')}")
            if post.get('url'):
                url = post.get('url', '')
                if len(url) > 70:
                    url = url[:70] + "..."
                print(f"  链接: {url}")
            likes = post.get('likes', 0)
            comments = post.get('comments', 0)
            if likes > 0 or comments > 0:
                print(f"  互动: ", end="")
                if likes > 0:
                    print(f"点赞 {likes}", end="")
                if likes > 0 and comments > 0:
                    print(f", ", end="")
                if comments > 0:
                    print(f"评论 {comments}", end="")
                print()
            print(f"  {'-'*58}")


def example_social_media_analysis():
    """社交媒体数据分析示例"""
    print("\n" + "=" * 60)
    print("示例8: 社交媒体数据分析")
    print("=" * 60)
    
    crawler = StockNewsSocialCrawler(
        use_ai=True,
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    posts = crawler.crawl_social_media(
        stock_code="600519",
        stock_name="贵州茅台",
        days=7,
        max_posts=50
    )
    
    if not posts:
        print("未获取到社交媒体帖子")
        return
    
    print(f"\n获取到 {len(posts)} 条帖子")
    
    # 统计分析
    from collections import defaultdict
    
    # 按来源统计
    source_stats = defaultdict(int)
    for post in posts:
        source_stats[post.get('source', 'unknown')] += 1
    
    print(f"\n来源分布:")
    for source, count in source_stats.items():
        print(f"- {source}: {count} 条")
    
    # 统计有互动数据的帖子
    posts_with_likes = [p for p in posts if p.get('likes', 0) > 0]
    posts_with_comments = [p for p in posts if p.get('comments', 0) > 0]
    
    print(f"\n互动统计:")
    print(f"- 有点赞数据的帖子: {len(posts_with_likes)} 条")
    if posts_with_likes:
        total_likes = sum(p.get('likes', 0) for p in posts_with_likes)
        avg_likes = total_likes / len(posts_with_likes)
        print(f"  总点赞数: {total_likes}")
        print(f"  平均点赞数: {avg_likes:.1f}")
    
    print(f"- 有评论数据的帖子: {len(posts_with_comments)} 条")
    if posts_with_comments:
        total_comments = sum(p.get('comments', 0) for p in posts_with_comments)
        avg_comments = total_comments / len(posts_with_comments)
        print(f"  总评论数: {total_comments}")
        print(f"  平均评论数: {avg_comments:.1f}")
    
    # 显示热门帖子（按点赞数排序）的详细信息
    if posts_with_likes:
        top_posts = sorted(posts_with_likes, key=lambda x: x.get('likes', 0), reverse=True)[:3]
        print(f"\n{'='*60}")
        print(f"热门帖子（按点赞数，前3条）")
        print(f"{'='*60}")
        for i, post in enumerate(top_posts, 1):
            print(f"\n[热门帖子 {i}]")
            print(f"  {'-'*58}")
            title = post.get('title', '无标题')
            if len(title) > 80:
                title = title[:80] + "..."
            print(f"  标题: {title}")
            print(f"  来源: {post.get('source', '未知')}")
            if post.get('author'):
                print(f"  作者: {post.get('author')}")
            print(f"  点赞: {post.get('likes', 0)}")
            comments = post.get('comments', 0)
            if comments > 0:
                print(f"  评论: {comments}")
            if post.get('url'):
                url = post.get('url', '')
                if len(url) > 70:
                    url = url[:70] + "..."
                print(f"  链接: {url}")
            if post.get('publish_time'):
                print(f"  时间: {post.get('publish_time')}")
            print(f"  {'-'*58}")


if __name__ == "__main__":
    try:
        # 运行示例
        # example_basic_usage()
        example_advanced_usage()
        # example_without_ai()
        # example_batch_crawl()
        
        # 社交媒体爬取示例（推荐运行这个查看详细信息）
        # example_social_media_crawl()
        # example_social_media_with_sources()
        # example_combined_crawl()
        # example_social_media_analysis()
        
        print("\n" + "=" * 60)
        print("所有示例运行完成！")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"示例运行失败: {e}", exc_info=True)

