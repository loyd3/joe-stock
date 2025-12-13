import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import time
import random
import re
from urllib.parse import quote, urlparse, parse_qs
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    retry_if_result,
)
from functools import lru_cache

# 导入日志模块
from joestock.tradingagents.utils.logging_manager import get_logger
logger = get_logger('agents')

# 简单的内存缓存（避免短时间内重复请求）
_cache = {}
_cache_ttl = 300  # 5分钟缓存


def is_rate_limited(response):
    """Check if the response indicates rate limiting (status code 429)"""
    return response.status_code == 429


def get_random_user_agent():
    """获取随机User-Agent，避免被识别为爬虫"""
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    ]
    return random.choice(user_agents)


@retry(
    retry=(retry_if_result(is_rate_limited) | retry_if_exception_type(requests.exceptions.ConnectionError) | retry_if_exception_type(requests.exceptions.Timeout)),
    wait=wait_exponential(multiplier=1, min=3, max=30),
    stop=stop_after_attempt(3),
)
def make_request(url, headers):
    """Make a request with retry logic for rate limiting and connection issues"""
    # 随机延迟，避免被识别为爬虫
    time.sleep(random.uniform(1, 3))
    # 添加超时参数，设置连接超时和读取超时
    response = requests.get(url, headers=headers, timeout=(10, 30), allow_redirects=True)
    return response


def parse_baidu_time(time_str):
    """解析百度新闻时间字符串，转换为标准格式"""
    if not time_str:
        return None
    
    time_str = time_str.strip()
    now = datetime.now()
    
    # 处理相对时间
    if "小时前" in time_str or "分钟前" in time_str:
        try:
            num = int(re.search(r'\d+', time_str).group())
            if "小时前" in time_str:
                return (now - timedelta(hours=num)).strftime("%Y-%m-%d %H:%M:%S")
            elif "分钟前" in time_str:
                return (now - timedelta(minutes=num)).strftime("%Y-%m-%d %H:%M:%S")
        except:
            pass
    
    # 处理今天
    if "今天" in time_str or "刚刚" in time_str:
        return now.strftime("%Y-%m-%d %H:%M:%S")
    
    # 处理昨天
    if "昨天" in time_str:
        yesterday = now - timedelta(days=1)
        return yesterday.strftime("%Y-%m-%d %H:%M:%S")
    
    # 处理具体日期
    date_patterns = [
        (r'(\d{4})年(\d{1,2})月(\d{1,2})日', '%Y年%m月%d日'),
        (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
        (r'(\d{1,2})月(\d{1,2})日', '%m月%d日'),
    ]
    
    for pattern, fmt in date_patterns:
        match = re.search(pattern, time_str)
        if match:
            try:
                if len(match.groups()) == 3 and '年' in time_str:
                    date_str = match.group(0)
                    dt = datetime.strptime(date_str, fmt)
                    return dt.strftime("%Y-%m-%d %H:%M:%S")
                elif len(match.groups()) == 2:
                    # 只有月日，使用当前年份
                    date_str = match.group(0)
                    dt = datetime.strptime(date_str, fmt)
                    dt = dt.replace(year=now.year)
                    return dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                continue
    
    return time_str  # 无法解析，返回原始字符串


def extract_real_url(baidu_link):
    """从百度跳转链接中提取真实URL"""
    if not baidu_link:
        return ""
    
    # 处理相对链接
    if baidu_link.startswith("//"):
        return "https:" + baidu_link
    elif baidu_link.startswith("/"):
        return "https://www.baidu.com" + baidu_link
    
    # 处理百度跳转链接 /link?url=...
    if "/link?url=" in baidu_link:
        try:
            parsed = urlparse(baidu_link)
            params = parse_qs(parsed.query)
            if 'url' in params:
                real_url = params['url'][0]
                # URL解码
                from urllib.parse import unquote
                real_url = unquote(real_url)
                return real_url
        except:
            pass
    
    return baidu_link


def getBaiduNewsData(query, start_date, end_date, max_results=50):
    """
    从百度新闻搜索获取新闻数据（优化版）
    
    Args:
        query: str - 搜索关键词
        start_date: str - 开始日期，格式：yyyy-mm-dd
        end_date: str - 结束日期，格式：yyyy-mm-dd
        max_results: int - 最大结果数量，默认50
    
    Returns:
        list: 新闻结果列表，每个元素包含 link, title, snippet, date, source
    """
    # 检查缓存
    cache_key = f"{query}_{start_date}_{end_date}"
    if cache_key in _cache:
        cached_data, cached_time = _cache[cache_key]
        if time.time() - cached_time < _cache_ttl:
            logger.info(f"[百度新闻] 使用缓存结果: {cache_key}")
            return cached_data
    
    # 转换日期格式为百度新闻需要的格式
    if "-" in start_date:
        start_date_obj = datetime.strptime(start_date, "%Y-%m-%d")
        start_date_str = start_date_obj.strftime("%Y%m%d")
    else:
        start_date_str = start_date
    
    if "-" in end_date:
        end_date_obj = datetime.strptime(end_date, "%Y-%m-%d")
        end_date_str = end_date_obj.strftime("%Y%m%d")
    else:
        end_date_str = end_date

    # 使用随机User-Agent
    user_agent = get_random_user_agent()
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Referer": "https://www.baidu.com/",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
    }

    news_results = []
    seen_titles = set()  # 用于去重
    page = 0
    max_pages = min(10, (max_results // 10) + 1)  # 根据最大结果数计算页数
    
    while page < max_pages and len(news_results) < max_results:
        # 百度新闻搜索URL格式（优化版）
        # 使用更准确的URL参数
        encoded_query = quote(query, safe='')
        url = (
            f"https://www.baidu.com/s?tn=news&word={encoded_query}"
            f"&gpc=stf%3D{start_date_str}%7C%7Cstf%3D{end_date_str}%7C%7C"
            f"&pn={page * 10}&cl=2&ct=1"
        )

        try:
            response = make_request(url, headers)
            
            # 检查响应状态
            if response.status_code != 200:
                logger.warning(f"[百度新闻] 响应状态码异常: {response.status_code}")
                if response.status_code == 403:
                    logger.error("[百度新闻] 可能被反爬虫机制拦截，建议增加延迟或更换IP")
                    break
                page += 1
                continue
            
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.content, "html.parser")
            
            # 多种选择器策略（按优先级）
            results_on_page = []
            
            # 选择器1: 标准的百度新闻结果容器
            selectors = [
                "div.result",
                "div.c-container",
                "div[class*='result']",
                "div[class*='news']",
                "div.result-op",
                "div[data-log]",
            ]
            
            for selector in selectors:
                results_on_page = soup.select(selector)
                if results_on_page:
                    logger.debug(f"[百度新闻] 使用选择器: {selector}, 找到 {len(results_on_page)} 个结果")
                    break
            
            # 如果还是找不到，尝试查找包含新闻链接的元素
            if not results_on_page:
                # 查找包含新闻标题链接的父元素
                title_links = soup.select("h3 a, a[class*='title'], .t a, a[target='_blank']")
                for link in title_links:
                    parent = link.find_parent(['div', 'li'])
                    if parent and parent not in results_on_page:
                        results_on_page.append(parent)
            
            if not results_on_page:
                logger.warning(f"[百度新闻] 第 {page + 1} 页未找到搜索结果，可能已到最后一页")
                break

            found_news = False
            for el in results_on_page:
                try:
                    # 多种方式提取标题和链接
                    title_elem = None
                    title_selectors = [
                        "h3 a",
                        "h3 a[target='_blank']",
                        "a[class*='title']",
                        ".t a",
                        "a[href*='link']",
                        "h3",
                    ]
                    
                    for selector in title_selectors:
                        title_elem = el.select_one(selector)
                        if title_elem:
                            break
                    
                    if not title_elem:
                        continue
                    
                    # 提取链接
                    link = title_elem.get("href", "")
                    if not link and title_elem.name == "h3":
                        # 如果h3没有链接，查找其内部的a标签
                        inner_a = title_elem.find("a")
                        if inner_a:
                            link = inner_a.get("href", "")
                    
                    # 处理百度跳转链接
                    link = extract_real_url(link)
                    
                    # 提取标题
                    title = title_elem.get_text(strip=True)
                    if not title:
                        continue
                    
                    # 去重：检查标题是否已存在
                    title_normalized = re.sub(r'\s+', ' ', title.lower().strip())
                    if title_normalized in seen_titles:
                        continue
                    seen_titles.add(title_normalized)
                    
                    # 提取摘要（多种选择器）
                    snippet = ""
                    snippet_selectors = [
                        ".c-abstract",
                        ".c-span9",
                        ".c-color-text",
                        ".c-abstract-text",
                        "[class*='abstract']",
                        "[class*='summary']",
                    ]
                    
                    for selector in snippet_selectors:
                        snippet_elem = el.select_one(selector)
                        if snippet_elem:
                            snippet = snippet_elem.get_text(strip=True)
                            break
                    
                    # 提取来源（多种选择器）
                    source = "未知来源"
                    source_selectors = [
                        ".c-color-gray",
                        ".c-author",
                        ".news-source",
                        "[class*='source']",
                        "[class*='author']",
                    ]
                    
                    for selector in source_selectors:
                        source_elem = el.select_one(selector)
                        if source_elem:
                            source = source_elem.get_text(strip=True)
                            # 清理来源文本
                            source = re.sub(r'[\s\n]+', ' ', source).strip()
                            break
                    
                    # 提取时间（多种选择器）
                    date_str = ""
                    date_selectors = [
                        ".c-color-gray2",
                        ".news-time",
                        "[class*='time']",
                        "[class*='date']",
                    ]
                    
                    for selector in date_selectors:
                        date_elem = el.select_one(selector)
                        if date_elem:
                            date_str = date_elem.get_text(strip=True)
                            break
                    
                    # 解析时间
                    parsed_date = parse_baidu_time(date_str)
                    
                    # 只添加有效的新闻结果
                    if title and len(title) > 5:  # 标题至少5个字符
                        news_item = {
                            "link": link,
                            "title": title,
                            "snippet": snippet,
                            "date": parsed_date if parsed_date else date_str,
                            "source": source,
                        }
                        news_results.append(news_item)
                        found_news = True
                        
                        if len(news_results) >= max_results:
                            break
                        
                except Exception as e:
                    logger.debug(f"[百度新闻] 处理单个结果时出错: {e}")
                    continue

            if not found_news:
                logger.info(f"[百度新闻] 第 {page + 1} 页未找到有效新闻，可能已到最后一页")
                break

            # 检查是否有下一页（多种方式）
            has_next = False
            next_selectors = [
                ("a", {"class": "n"}),
                ("a", {"id": "page"}),
                ("a", {"href": lambda x: x and "pn=" in x}),
            ]
            
            for tag, attrs in next_selectors:
                next_link = soup.find(tag, attrs)
                if next_link:
                    link_text = next_link.get_text()
                    if "下一页" in link_text or "next" in link_text.lower() or ">" in link_text:
                        has_next = True
                        break
            
            if not has_next:
                break

            page += 1
            logger.info(f"[百度新闻] 已获取 {len(news_results)} 条新闻，继续获取第 {page + 1} 页...")
            
            # 如果已达到最大结果数，停止
            if len(news_results) >= max_results:
                break

        except requests.exceptions.Timeout as e:
            logger.error(f"[百度新闻] 连接超时: {e}")
            page += 1
            if page > 3:  # 如果连续多页都超时，则退出循环
                logger.error("[百度新闻] 多次连接超时，停止获取百度新闻")
                break
            time.sleep(random.uniform(2, 5))  # 超时后增加延迟
            continue
        except requests.exceptions.ConnectionError as e:
            logger.error(f"[百度新闻] 连接错误: {e}")
            page += 1
            if page > 3:  # 如果连续多页都连接错误，则退出循环
                logger.error("[百度新闻] 多次连接错误，停止获取百度新闻")
                break
            time.sleep(random.uniform(2, 5))  # 连接错误后增加延迟
            continue
        except Exception as e:
            logger.error(f"[百度新闻] 获取新闻失败: {e}")
            import traceback
            logger.debug(f"[百度新闻] 错误详情: {traceback.format_exc()}")
            break

    # 按时间排序（最新的在前）
    try:
        news_results.sort(key=lambda x: x.get('date', ''), reverse=True)
    except:
        pass  # 如果排序失败，保持原顺序
    
    # 更新缓存
    _cache[cache_key] = (news_results, time.time())
    
    logger.info(f"[百度新闻] 总共获取 {len(news_results)} 条新闻（去重后）")
    return news_results

