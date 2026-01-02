#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取示例
演示如何使用 AI 智能解析网页和 API 内容
"""

from joestock.core.spider.intelligent import (
    IntelligentContentExtractor,
    extract_from_html,
    extract_from_api,
    extract_from_url,
    parse_with_ai
)


def example_extract_html():
    """示例1：从 HTML 提取内容"""
    print("=" * 60)
    print("示例1: 从 HTML 提取内容")
    print("=" * 60)
    
    html = """
    <html>
    <head>
        <title>股票分析报告 - 贵州茅台</title>
        <meta name="description" content="深度分析贵州茅台的投资价值">
    </head>
    <body>
        <article>
            <h1>贵州茅台投资分析</h1>
            <p>贵州茅台（600519）是中国白酒行业的龙头企业。</p>
            <p>公司财务状况优秀，ROE持续保持在30%以上。</p>
            <p>建议长期持有，适合稳健型投资者。</p>
        </article>
    </body>
    </html>
    """
    
    # 方式1：使用便捷函数
    result = extract_from_html(html, use_ai=True)
    print("提取结果:")
    print(f"标题: {result.get('title', '未找到')}")
    print(f"描述: {result.get('description', '未找到')}")
    content = result.get('content', '')
    if content:
        print(f"内容: {content[:200]}...")
    else:
        print("内容: 未找到")
    print()


def example_extract_api():
    """示例2：从 API 响应提取内容"""
    print("=" * 60)
    print("示例2: 从 API 响应提取内容")
    print("=" * 60)
    
    api_response = {
        "code": 200,
        "data": {
            "stock_code": "600519",
            "stock_name": "贵州茅台",
            "price": 100.5,
            "change": 2.5,
            "volume": 1000000
        },
        "message": "success"
    }
    
    result = extract_from_api(api_response, content_type="json", use_ai=True)
    print("提取结果:")
    print(f"类型: {result.get('type')}")
    print(f"数据键: {result.get('keys', [])}")
    if "ai_analysis" in result:
        print(f"AI 分析: {result['ai_analysis']}")
    print()


def example_extract_url():
    """示例3：从 URL 提取内容"""
    print("=" * 60)
    print("示例3: 从 URL 提取内容")
    print("=" * 60)
    
    # 注意：这里使用示例 URL，实际使用时替换为真实 URL
    url = "https://example.com/article"
    
    try:
        result = extract_from_url(url, use_ai=True)
        if "error" in result:
            print(f"提取失败: {result['error']}")
        else:
            print("提取结果:")
            print(f"标题: {result.get('title')}")
            print(f"域名: {result.get('domain')}")
            print(f"链接数: {len(result.get('links', []))}")
    except Exception as e:
        print(f"提取失败: {e}")
    print()


def example_intelligent_middleware():
    """示例4：使用智能中间件"""
    print("=" * 60)
    print("示例4: 使用智能中间件")
    print("=" * 60)
    
    from joestock.core.spider.intelligent.intelligent_middle import IntelligentMiddle
    
    # 需要从数据库加载配置
    try:
        from joestock.core.spider.config_manager import get_config_manager
        
        config_manager = get_config_manager()
        config = config_manager.get_config('stock')  # 假设有 stock 配置
        
        if config:
            # 创建智能中间件
            middleware = IntelligentMiddle(
                params=config,
                use_ai=True,
                ai_provider="deepseek"
            )
            
            html = "<html><body><h1>测试内容</h1></body></html>"
            result = middleware.get_page_detail(html)
            print("智能解析结果:")
            print(f"标题: {result.get('title')}")
            print(f"内容: {result.get('content', '')[:100]}...")
        else:
            print("未找到配置，跳过示例")
    except Exception as e:
        print(f"示例失败: {e}")
    print()


def example_ai_parser():
    """示例5：直接使用 AI 解析器"""
    print("=" * 60)
    print("示例5: 直接使用 AI 解析器")
    print("=" * 60)
    
    html_content = """
    <html>
    <head><title>股票新闻</title></head>
    <body>
        <article>
            <h1>市场分析：A股今日上涨</h1>
            <p>今日A股市场表现强劲，主要指数均上涨。</p>
            <p>科技股领涨，金融股表现稳定。</p>
        </article>
    </body>
    </html>
    """
    
    result = parse_with_ai(html_content, content_type="html", provider="deepseek")
    print("AI 解析结果:")
    if "ai_analysis" in result:
        print(result["ai_analysis"])
    print()


if __name__ == "__main__":
    print("\n智能内容提取示例\n")
    
    example_extract_html()
    example_extract_api()
    # example_extract_url()  # 需要真实 URL
    # example_intelligent_middleware()  # 需要数据库配置
    example_ai_parser()
    
    print("=" * 60)
    print("示例运行完成")
    print("=" * 60)

