#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
优化的网络搜索功能
支持多引擎并行搜索、结果去重、缓存、结果验证等功能
"""

import requests
import os
import logging
import hashlib
import time
from typing import Dict, Any, Optional, List, Set
from urllib.parse import quote, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
import json

logger = logging.getLogger(__name__)

# API 配置（从环境变量读取）
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')
GOOGLE_CX = os.getenv('GOOGLE_CX', '')
BING_API_KEY = os.getenv('BING_SEARCH_API_KEY', '')

# 支持的搜索引擎列表
SUPPORTED_ENGINES = ['duckduckgo', 'bing', 'google', 'baidu', 'searx']

# 结果缓存（内存缓存，可扩展为持久化）
_search_cache: Dict[str, Dict[str, Any]] = {}
_cache_ttl = 3600  # 缓存1小时


def search_web(
    query: str,
    engine: str = "duckduckgo",
    num_results: int = 5,
    use_cache: bool = True,
    timeout: int = 10,
    **kwargs
) -> Dict[str, Any]:
    """
    优化的网页搜索功能
    
    Args:
        query: 搜索关键词
        engine: 搜索引擎类型，可选:
               - "duckduckgo": 免费，无需API key（推荐）
               - "bing": 需要API key
               - "google": 需要API key和CX
               - "baidu": 免费（可能不稳定）
               - "multi": 多引擎并行搜索（推荐）
        num_results: 返回结果数量
        use_cache: 是否使用缓存
        timeout: 请求超时时间（秒）
        **kwargs: 其他参数（language, region等）
    
    Returns:
        dict: 搜索结果，包含 "items" 列表或 "error" 字段
    """
    if not query or not query.strip():
        return {"error": "搜索关键词不能为空", "items": []}
    
    query = query.strip()
    engine_lower = engine.lower()
    
    # 检查缓存
    if use_cache:
        cache_key = _get_cache_key(query, engine_lower, num_results)
        cached_result = _get_from_cache(cache_key)
        if cached_result:
            logger.info(f"📦 [缓存] 使用缓存结果: {query}")
            return cached_result
    
    # 多引擎并行搜索
    if engine_lower == "multi":
        result = search_multi_engine(query, num_results=num_results, timeout=timeout, **kwargs)
    else:
        # 单引擎搜索
        if engine_lower == "duckduckgo":
            result = search_duckduckgo(query, num_results=num_results, timeout=timeout)
        elif engine_lower == "bing":
            result = search_bing(query, num_results=num_results, timeout=timeout)
        elif engine_lower == "google":
            result = search_google(query, num_results=num_results, timeout=timeout)
        elif engine_lower == "baidu":
            result = search_baidu(query, num_results=num_results, timeout=timeout)
        elif engine_lower == "searx":
            result = search_searx(query, num_results=num_results, timeout=timeout)
        else:
            result = {
                "error": f"不支持的搜索引擎: {engine}",
                "suggestion": f"支持的搜索引擎: {', '.join(SUPPORTED_ENGINES)}, multi",
                "items": []
            }
    
    # 结果后处理
    if "items" in result and result["items"]:
        result["items"] = _process_search_results(result["items"], num_results)
    
    # 保存到缓存
    if use_cache and "items" in result:
        _save_to_cache(cache_key, result)
    
    return result


def search_multi_engine(
    query: str,
    engines: Optional[List[str]] = None,
    num_results: int = 5,
    timeout: int = 10,
    **kwargs
) -> Dict[str, Any]:
    """
    多引擎并行搜索（推荐使用）
    
    Args:
        query: 搜索关键词
        engines: 要使用的搜索引擎列表，如果为None则使用所有可用引擎
        num_results: 每个引擎返回的结果数
        timeout: 超时时间
    
    Returns:
        合并后的搜索结果
    """
    if engines is None:
        engines = get_available_engines()
    
    logger.info(f"🔍 [多引擎搜索] 查询: {query}, 引擎: {engines}")
    
    all_results = []
    errors = []
    
    # 并行搜索
    with ThreadPoolExecutor(max_workers=min(len(engines), 5)) as executor:
        future_to_engine = {
            executor.submit(search_web, query, engine, num_results, False, timeout, **kwargs): engine
            for engine in engines
        }
        
        for future in as_completed(future_to_engine):
            engine = future_to_engine[future]
            try:
                result = future.result(timeout=timeout + 5)
                if "items" in result and result["items"]:
                    # 标记结果来源
                    for item in result["items"]:
                        item["source_engine"] = engine
                    all_results.extend(result["items"])
                elif "error" in result:
                    errors.append(f"{engine}: {result['error']}")
            except Exception as e:
                logger.warning(f"⚠️ [{engine}] 搜索失败: {e}")
                errors.append(f"{engine}: {str(e)}")
    
    # 去重和排序
    if all_results:
        unique_results = _deduplicate_results(all_results)
        sorted_results = _sort_results(unique_results, query)
        
        logger.info(f"✅ [多引擎搜索] 找到 {len(sorted_results)} 条去重后的结果")
        return {
            "items": sorted_results[:num_results],
            "total_found": len(sorted_results),
            "engines_used": engines,
            "errors": errors if errors else None
        }
    else:
        error_msg = "所有搜索引擎均未返回结果"
        if errors:
            error_msg += f": {', '.join(errors)}"
        logger.warning(f"⚠️ [多引擎搜索] {error_msg}")
        return {"error": error_msg, "items": []}


def search_duckduckgo(query: str, num_results: int = 5, timeout: int = 10) -> Dict[str, Any]:
    """
    DuckDuckGo 搜索（改进版）
    优先尝试使用 duckduckgo-search 库，如果不可用则回退到 HTML 解析
    """
    try:
        logger.info(f"🔍 [DuckDuckGo] 查询: {query}")
        
        # 方法1：尝试使用 duckduckgo-search 库（最可靠）
        try:
            import duckduckgo_search
            logger.info("尝试使用 duckduckgo_search 库进行搜索")
            
            # 尝试新版本 API (DDGS)
            try:
                from duckduckgo_search import DDGS
                with DDGS() as ddgs:
                    results = list(ddgs.text(query, max_results=num_results))
                    if results:
                        items = []
                        for r in results[:num_results]:
                            items.append({
                                "title": r.get('title', '无标题')[:200],
                                "link": r.get('href', ''),
                                "snippet": r.get('body', '')[:300]
                            })
                        if items:
                            logger.info(f"✅ [DuckDuckGo] 使用 duckduckgo_search (DDGS) 库找到 {len(items)} 条结果")
                            return {"items": items}
            except (ImportError, AttributeError):
                # 尝试旧版本 API (ddg)
                try:
                    from duckduckgo_search import ddg
                    results = ddg(query, max_results=num_results)
                    if results:
                        items = []
                        for r in results[:num_results]:
                            items.append({
                                "title": r.get('title', '无标题')[:200],
                                "link": r.get('href', ''),
                                "snippet": r.get('body', '')[:300]
                            })
                        if items:
                            logger.info(f"✅ [DuckDuckGo] 使用 duckduckgo_search (ddg) 库找到 {len(items)} 条结果")
                            return {"items": items}
                except (ImportError, AttributeError) as e2:
                    logger.debug(f"duckduckgo_search 旧版本 API 也不可用: {e2}")
        except ImportError:
            logger.debug("duckduckgo_search 库未安装，使用备用方法")
        except Exception as e:
            logger.warning(f"duckduckgo_search 库搜索失败: {e}，尝试备用方法")
        
        # 方法2：尝试使用 Instant Answer API（更快，但结果有限）
        try:
            ia_url = "https://api.duckduckgo.com/"
            ia_params = {
                'q': query,
                'format': 'json',
                'no_html': '1',
                'skip_disambig': '1'
            }
            ia_resp = requests.get(ia_url, params=ia_params, timeout=5)
            if ia_resp.status_code == 200:
                ia_data = ia_resp.json()
                if ia_data.get('AbstractText'):
                    items = [{
                        "title": ia_data.get('Heading', query),
                        "link": ia_data.get('AbstractURL', ''),
                        "snippet": ia_data.get('AbstractText', '')[:300]
                    }]
                    logger.info(f"✅ [DuckDuckGo] 从 Instant Answer 获取结果")
                    return {"items": items}
        except Exception as e:
            logger.debug(f"DuckDuckGo Instant Answer 失败: {e}")
        
        # 方法3：使用 HTML 解析（最后备用，但可能不稳定）
        # 注意：DuckDuckGo HTML 接口可能不稳定，如果连接超时则跳过
        try:
            url = "https://html.duckduckgo.com/html/"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
            params = {'q': query}
            
            # 使用较短的超时时间，避免长时间等待
            resp = requests.get(url, params=params, headers=headers, timeout=min(timeout, 8))
            resp.raise_for_status()
        except requests.exceptions.Timeout:
            logger.warning("DuckDuckGo HTML 解析连接超时，跳过此方法")
            return {"error": "DuckDuckGo 连接超时", "items": []}
        except requests.exceptions.RequestException as e:
            logger.warning(f"DuckDuckGo HTML 解析请求失败: {e}")
            return {"error": f"网络请求失败: {str(e)}", "items": []}
        
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        items = []
        # 尝试多种选择器
        selectors = [
            ('div', 'result'),
            ('div', 'web-result'),
            ('div', {'class': 'result'}),
        ]
        
        results = []
        for tag, selector in selectors:
            if isinstance(selector, dict):
                results = soup.find_all(tag, selector)
            else:
                results = soup.find_all(tag, class_=selector)
            if results:
                break
        
        for result in results[:num_results * 2]:  # 多取一些以便过滤
            try:
                # 尝试多种方式获取标题和链接
                title_elem = (result.find('a', class_='result__a') or 
                             result.find('a', class_='web-result__a') or
                             result.find('h2') or
                             result.find('a'))
                
                snippet_elem = (result.find('a', class_='result__snippet') or
                               result.find('div', class_='result__snippet') or
                               result.find('span', class_='result__snippet') or
                               result.find('p'))
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '')
                    
                    # 处理 DuckDuckGo 的重定向链接
                    if link.startswith('/l/?kh='):
                        # 提取真实URL
                        try:
                            redirect_resp = requests.head(link, allow_redirects=True, timeout=5)
                            link = redirect_resp.url if redirect_resp.url else link
                        except:
                            pass
                    
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ''
                    
                    if title and link:
                        items.append({
                            "title": title[:200],
                            "link": link,
                            "snippet": snippet[:300] if snippet else ""
                        })
            except Exception as e:
                logger.debug(f"解析单个结果失败: {e}")
                continue
        
        if items:
            logger.info(f"✅ [DuckDuckGo] 找到 {len(items)} 条结果")
            return {"items": items[:num_results]}
        else:
            logger.warning(f"⚠️ [DuckDuckGo] 未找到结果")
            return {"error": "未找到搜索结果", "items": []}
            
    except requests.exceptions.RequestException as e:
        error_msg = f"网络请求失败: {str(e)}"
        logger.error(f"❌ [DuckDuckGo] {error_msg}")
        return {"error": error_msg, "items": []}
    except Exception as e:
        error_msg = f"搜索失败: {str(e)}"
        logger.error(f"❌ [DuckDuckGo] {error_msg}", exc_info=True)
        return {"error": error_msg, "items": []}


def search_bing(query: str, num_results: int = 5, timeout: int = 10) -> Dict[str, Any]:
    """Bing 搜索 API"""
    if not BING_API_KEY:
        error_msg = "Bing API Key 未配置，请设置环境变量 BING_SEARCH_API_KEY"
        logger.warning(error_msg)
        return {"error": error_msg, "items": []}
    
    try:
        logger.info(f"🔍 [Bing] 查询: {query}")
        
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {'Ocp-Apim-Subscription-Key': BING_API_KEY}
        params = {
            'q': query,
            'count': min(num_results, 50),  # Bing最多50条
            'mkt': 'zh-CN',
            'responseFilter': 'Webpages'
        }
        
        resp = requests.get(url, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        result = resp.json()
        
        if "webPages" in result and "value" in result["webPages"]:
            items = []
            for item in result["webPages"]["value"]:
                items.append({
                    "title": item.get("name", "")[:200],
                    "link": item.get("url", ""),
                    "snippet": item.get("snippet", "")[:300],
                    "datePublished": item.get("datePublished")
                })
            
            if items:
                logger.info(f"✅ [Bing] 找到 {len(items)} 条结果")
                return {"items": items}
        
        logger.warning(f"⚠️ [Bing] 未找到结果")
        return {"error": "未找到搜索结果", "items": []}
        
    except requests.exceptions.RequestException as e:
        error_msg = f"网络请求失败: {str(e)}"
        logger.error(f"❌ [Bing] {error_msg}")
        return {"error": error_msg, "items": []}
    except Exception as e:
        error_msg = f"搜索失败: {str(e)}"
        logger.error(f"❌ [Bing] {error_msg}", exc_info=True)
        return {"error": error_msg, "items": []}


def search_google(query: str, num_results: int = 5, timeout: int = 10) -> Dict[str, Any]:
    """Google 自定义搜索"""
    if not GOOGLE_API_KEY or not GOOGLE_CX:
        error_msg = "Google API Key 或 CX 未配置"
        logger.warning(error_msg)
        return {"error": error_msg, "items": []}
    
    try:
        logger.info(f"🔍 [Google] 查询: {query}")
        
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": GOOGLE_API_KEY,
            "cx": GOOGLE_CX,
            "q": query,
            "num": min(num_results, 10)  # Google最多10条
        }
        
        resp = requests.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        result = resp.json()
        
        if "items" in result and len(result["items"]) > 0:
            items = []
            for item in result["items"]:
                items.append({
                    "title": item.get("title", "")[:200],
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", "")[:300]
                })
            logger.info(f"✅ [Google] 找到 {len(items)} 条结果")
            return {"items": items}
        else:
            logger.warning(f"⚠️ [Google] 未找到结果")
            return {"error": "未找到搜索结果", "items": []}
    except requests.exceptions.RequestException as e:
        error_msg = f"网络请求失败: {str(e)}"
        logger.error(f"❌ [Google] {error_msg}")
        return {"error": error_msg, "items": []}
    except Exception as e:
        error_msg = f"搜索失败: {str(e)}"
        logger.error(f"❌ [Google] {error_msg}", exc_info=True)
        return {"error": error_msg, "items": []}


def search_baidu(query: str, num_results: int = 5, timeout: int = 10) -> Dict[str, Any]:
    """百度搜索（改进版）"""
    try:
        logger.info(f"🔍 [百度] 查询: {query}")
        
        search_url = f"https://www.baidu.com/s?wd={quote(query)}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
        
        resp = requests.get(search_url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        items = []
        # 尝试多种选择器
        selectors = [
            ('div', 'result'),
            ('div', 'c-container'),
            ('div', {'id': 'content_left'}),
        ]
        
        results = []
        for tag, selector in selectors:
            if isinstance(selector, dict):
                results = soup.find_all(tag, selector)
            else:
                results = soup.find_all(tag, class_=selector)
            if results:
                break
        
        for result in results[:num_results * 2]:
            try:
                title_elem = (result.find('h3') or 
                             result.find('a', class_='c-title-text') or
                             result.find('a'))
                
                link_elem = result.find('a')
                snippet_elem = (result.find('span', class_='content-right_8Zs40') or
                               result.find('div', class_='c-abstract') or
                               result.find('span', class_='c-abstract'))
                
                if title_elem and link_elem:
                    title = title_elem.get_text(strip=True)
                    link = link_elem.get('href', '')
                    
                    if link and not link.startswith('http'):
                        link = 'https://www.baidu.com' + link
                    
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ''
                    
                    if title:
                        items.append({
                            "title": title[:200],
                            "link": link,
                            "snippet": snippet[:300] if snippet else ""
                        })
            except Exception as e:
                logger.debug(f"解析单个结果失败: {e}")
                continue
        
        if items:
            logger.info(f"✅ [百度] 找到 {len(items)} 条结果")
            return {"items": items[:num_results]}
        else:
            logger.warning(f"⚠️ [百度] 未找到结果")
            return {"error": "未找到搜索结果", "items": []}
            
    except requests.exceptions.RequestException as e:
        error_msg = f"网络请求失败: {str(e)}"
        logger.error(f"❌ [百度] {error_msg}")
        return {"error": error_msg, "items": []}
    except Exception as e:
        error_msg = f"搜索失败: {str(e)}"
        logger.error(f"❌ [百度] {error_msg}", exc_info=True)
        return {"error": error_msg, "items": []}


def search_searx(query: str, num_results: int = 5, timeout: int = 10) -> Dict[str, Any]:
    """
    Searx 元搜索引擎（需要公开实例）
    使用公共 Searx 实例进行搜索
    """
    # 公共 Searx 实例列表（可能不稳定）
    searx_instances = [
        "https://searx.be",
        "https://searx.org",
        "https://search.sapti.me",
    ]
    
    for instance_url in searx_instances:
        try:
            logger.info(f"🔍 [Searx] 查询: {query}, 实例: {instance_url}")
            
            url = f"{instance_url}/search"
            params = {
                'q': query,
                'format': 'json',
                'engines': 'google,bing,duckduckgo'
            }
            
            resp = requests.get(url, params=params, timeout=timeout)
            resp.raise_for_status()
            result = resp.json()
            
            if "results" in result and len(result["results"]) > 0:
                items = []
                for item in result["results"][:num_results]:
                    items.append({
                        "title": item.get("title", "")[:200],
                        "link": item.get("url", ""),
                        "snippet": item.get("content", "")[:300],
                        "engine": item.get("engine", "")
                    })
                
                if items:
                    logger.info(f"✅ [Searx] 找到 {len(items)} 条结果")
                    return {"items": items}
        except Exception as e:
            logger.debug(f"Searx 实例 {instance_url} 失败: {e}")
            continue
    
    return {"error": "所有 Searx 实例均不可用", "items": []}


def _process_search_results(items: List[Dict], num_results: int) -> List[Dict]:
    """处理搜索结果：去重、排序、验证"""
    # 去重
    unique_items = _deduplicate_results(items)
    
    # 排序
    sorted_items = _sort_results(unique_items, "")
    
    # 验证链接（可选，可能较慢）
    # validated_items = _validate_links(sorted_items)
    
    return sorted_items[:num_results]


def _deduplicate_results(items: List[Dict]) -> List[Dict]:
    """去重搜索结果"""
    seen_urls: Set[str] = set()
    unique_items = []
    
    for item in items:
        link = item.get("link", "").strip()
        if not link:
            continue
        
        # 规范化URL
        normalized_url = _normalize_url(link)
        
        if normalized_url not in seen_urls:
            seen_urls.add(normalized_url)
            unique_items.append(item)
    
    return unique_items


def _normalize_url(url: str) -> str:
    """规范化URL用于去重"""
    try:
        parsed = urlparse(url)
        # 移除 fragment 和部分 query 参数
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            # 保留重要的查询参数
            important_params = ['id', 'article', 'page']
            params = {}
            for param in parsed.query.split('&'):
                if '=' in param:
                    key, value = param.split('=', 1)
                    if key in important_params:
                        params[key] = value
            if params:
                normalized += "?" + "&".join([f"{k}={v}" for k, v in params.items()])
        return normalized.lower()
    except:
        return url.lower()


def _sort_results(items: List[Dict], query: str) -> List[Dict]:
    """按相关性排序结果"""
    def score_item(item: Dict) -> float:
        score = 0.0
        title = item.get("title", "").lower()
        snippet = item.get("snippet", "").lower()
        query_lower = query.lower()
        
        # 标题匹配权重更高
        if query_lower in title:
            score += 10
        if any(word in title for word in query_lower.split()):
            score += 5
        
        # 摘要匹配
        if query_lower in snippet:
            score += 3
        if any(word in snippet for word in query_lower.split()):
            score += 1
        
        # 来源引擎权重（API结果通常更准确）
        source = item.get("source_engine", "")
        if source in ["bing", "google"]:
            score += 2
        elif source == "duckduckgo":
            score += 1
        
        return score
    
    return sorted(items, key=score_item, reverse=True)


def _get_cache_key(query: str, engine: str, num_results: int) -> str:
    """生成缓存键"""
    key_str = f"{query}_{engine}_{num_results}"
    return hashlib.md5(key_str.encode('utf-8')).hexdigest()


def _get_from_cache(cache_key: str) -> Optional[Dict[str, Any]]:
    """从缓存获取结果"""
    if cache_key in _search_cache:
        cached = _search_cache[cache_key]
        if time.time() - cached.get('timestamp', 0) < _cache_ttl:
            return cached.get('result')
        else:
            del _search_cache[cache_key]
    return None


def _save_to_cache(cache_key: str, result: Dict[str, Any]):
    """保存结果到缓存"""
    _search_cache[cache_key] = {
        'result': result,
        'timestamp': time.time()
    }
    # 限制缓存大小
    if len(_search_cache) > 100:
        # 删除最旧的缓存
        oldest_key = min(_search_cache.keys(), 
                        key=lambda k: _search_cache[k].get('timestamp', 0))
        del _search_cache[oldest_key]


def clear_search_cache():
    """清空搜索缓存"""
    global _search_cache
    _search_cache.clear()
    logger.info("✅ 搜索缓存已清空")


def get_available_engines() -> List[str]:
    """获取可用的搜索引擎列表"""
    engines = ["duckduckgo"]  # 总是可用
    
    if BING_API_KEY:
        engines.append("bing")
    
    if GOOGLE_API_KEY and GOOGLE_CX:
        engines.append("google")
    
    engines.extend(["baidu", "searx"])  # 可以尝试
    
    return engines


def get_recommended_engine() -> str:
    """获取推荐的搜索引擎"""
    # 优先使用多引擎搜索
    if len(get_available_engines()) > 1:
        return "multi"
    elif True:  # DuckDuckGo 总是可用
        return "duckduckgo"
    elif BING_API_KEY:
        return "bing"
    elif GOOGLE_API_KEY and GOOGLE_CX:
        return "google"
    else:
        return "baidu"
