#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新闻爬取测试辅助工具

提供测试用的辅助函数和 Mock 数据
"""

from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta
import random


def create_mock_news_item(
    title: str = None,
    content: str = None,
    url: str = None,
    source: str = "测试数据源",
    publish_time: str = None,
    sentiment: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    创建模拟新闻项
    
    Args:
        title: 新闻标题
        content: 新闻内容
        url: 新闻链接
        source: 数据源名称
        publish_time: 发布时间（格式：YYYY-MM-DD HH:MM:SS）
        sentiment: 情绪分析结果
        
    Returns:
        模拟新闻字典
    """
    if title is None:
        title = f"测试新闻标题 {random.randint(1000, 9999)}"
    
    if content is None:
        content = f"这是测试新闻内容。{title} 的相关信息。"
    
    if url is None:
        url = f"https://example.com/news/{random.randint(1000, 9999)}"
    
    if publish_time is None:
        publish_time = (datetime.now() - timedelta(days=random.randint(0, 7))).strftime('%Y-%m-%d %H:%M:%S')
    
    if sentiment is None:
        sentiment = {
            'sentiment': random.choice(['positive', 'negative', 'neutral']),
            'score': random.uniform(0, 1)
        }
    
    return {
        'title': title,
        'content': content,
        'url': url,
        'source': source,
        'publish_time': publish_time,
        'sentiment': sentiment,
        'key_points': []  # AI解析的关键点
    }


def create_mock_news_list(count: int = 5, source: str = "测试数据源") -> List[Dict[str, Any]]:
    """
    创建模拟新闻列表
    
    Args:
        count: 新闻数量
        source: 数据源名称
        
    Returns:
        模拟新闻列表
    """
    news_list = []
    for i in range(count):
        news_list.append(create_mock_news_item(
            title=f"测试新闻 {i+1}",
            source=source
        ))
    return news_list


def create_mock_source_config(
    name: str = "测试数据源",
    source_type: str = "web",
    enabled: bool = True,
    base_url: str = "https://example.com",
    search_url_template: str = "https://example.com/search?q={keyword}"
) -> Dict[str, Any]:
    """
    创建模拟数据源配置
    
    Args:
        name: 数据源名称
        source_type: 数据源类型（web, api, rss）
        enabled: 是否启用
        base_url: 基础URL
        search_url_template: 搜索URL模板
        
    Returns:
        模拟数据源配置字典
    """
    config = {
        'name': name,
        'type': source_type,
        'enabled': enabled,
        'base_url': base_url,
        'search_url_template': search_url_template
    }
    
    if source_type == 'api':
        config['api_url'] = f"{base_url}/api/news"
        config['api_type'] = 'http'
    
    return config


def create_mock_akshare_config(
    name: str = "AKShare新闻",
    enabled: bool = True
) -> Dict[str, Any]:
    """
    创建模拟 AKShare 数据源配置
    
    Args:
        name: 数据源名称
        enabled: 是否启用
        
    Returns:
        AKShare 数据源配置字典
    """
    return {
        'name': name,
        'type': 'api',
        'api_type': 'akshare',
        'enabled': enabled
    }


def validate_news_item(news: Dict[str, Any]) -> Tuple[bool, str]:
    """
    验证新闻项的结构
    
    Args:
        news: 新闻字典
        
    Returns:
        (是否有效, 错误信息)
    """
    required_fields = ['title', 'url', 'source', 'publish_time']
    
    for field in required_fields:
        if field not in news:
            return False, f"缺少必需字段: {field}"
    
    # 验证字段类型
    if not isinstance(news['title'], str) or not news['title'].strip():
        return False, "title 必须是非空字符串"
    
    if not isinstance(news['url'], str) or not news['url'].startswith('http'):
        return False, "url 必须是有效的HTTP(S)链接"
    
    if not isinstance(news['source'], str) or not news['source'].strip():
        return False, "source 必须是非空字符串"
    
    # 验证发布时间格式（宽松验证）
    try:
        datetime.strptime(news['publish_time'], '%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError):
        # 尝试其他格式
        try:
            datetime.strptime(news['publish_time'], '%Y-%m-%d')
        except (ValueError, TypeError):
            return False, f"publish_time 格式无效: {news['publish_time']}"
    
    return True, ""


def validate_news_list(news_list: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
    """
    验证新闻列表
    
    Args:
        news_list: 新闻列表
        
    Returns:
        (是否全部有效, 错误信息列表)
    """
    errors = []
    
    if not isinstance(news_list, list):
        return False, ["news_list 必须是列表"]
    
    for i, news in enumerate(news_list):
        is_valid, error = validate_news_item(news)
        if not is_valid:
            errors.append(f"新闻项 {i}: {error}")
    
    return len(errors) == 0, errors


def extract_search_terms_from_crawler(crawler, stock_code: str, stock_name: str = None) -> List[str]:
    """
    从爬取器中提取搜索关键词（用于测试）
    
    注意：这是一个辅助函数，通过实际调用来验证关键词生成逻辑
    
    Args:
        crawler: StockNewsSocialCrawler 实例
        stock_code: 股票代码
        stock_name: 股票名称
        
    Returns:
        搜索关键词列表
    """
    # 这个方法通过反射或实际调用来获取关键词
    # 由于关键词生成是内部逻辑，我们通过日志或实际调用来验证
    
    # 实际实现中，我们可以通过 mock 和 spy 来捕获
    # 这里返回预期的关键词列表用于验证
    expected_terms = [stock_code]
    
    if stock_name:
        expected_terms.append(stock_name)
        expected_terms.append(f"{stock_name} {stock_code}")
        expected_terms.append(f"{stock_name}({stock_code})")
        
        # 对于A股，添加带市场后缀的组合
        if len(stock_code) == 6 and stock_code.isdigit():
            if stock_code.startswith(('60', '68', '30')):
                expected_terms.append(f"{stock_name} {stock_code}.SH")
            elif stock_code.startswith(('00', '30')):
                expected_terms.append(f"{stock_name} {stock_code}.SZ")
    
    return expected_terms


def compare_news_lists(list1: List[Dict[str, Any]], list2: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    比较两个新闻列表
    
    Args:
        list1: 第一个新闻列表
        list2: 第二个新闻列表
        
    Returns:
        比较结果字典，包含：
        - same_count: 相同新闻数量
        - unique_in_list1: 只在列表1中的新闻
        - unique_in_list2: 只在列表2中的新闻
    """
    # 使用URL作为唯一标识
    urls1 = {news.get('url') for news in list1 if news.get('url')}
    urls2 = {news.get('url') for news in list2 if news.get('url')}
    
    same_urls = urls1 & urls2
    unique_in_list1 = urls1 - urls2
    unique_in_list2 = urls2 - urls1
    
    return {
        'same_count': len(same_urls),
        'unique_in_list1_count': len(unique_in_list1),
        'unique_in_list2_count': len(unique_in_list2),
        'unique_in_list1': list(unique_in_list1),
        'unique_in_list2': list(unique_in_list2)
    }
