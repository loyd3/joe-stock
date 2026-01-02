#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取器
类似 Firecrawl，使用 AI 智能解析 HTML 和 API 内容
"""

import logging
import json
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class IntelligentContentExtractor:
    """
    智能内容提取器
    使用 AI 和规则结合的方式提取关键内容
    """
    
    def __init__(self, use_ai: bool = True, ai_provider: str = "deepseek"):
        """
        初始化智能内容提取器
        
        Args:
            use_ai: 是否使用 AI 进行智能解析
            ai_provider: AI 提供商
        """
        self.use_ai = use_ai
        self.ai_provider = ai_provider
        self.ai_parser = None
        
        if use_ai:
            try:
                from joestock.core.spider.intelligent.ai_parser import AIContentParser
                self.ai_parser = AIContentParser(provider=ai_provider)
            except Exception as e:
                logger.warning(f"AI 解析器初始化失败，将使用规则解析: {e}")
                self.use_ai = False
    
    def extract_from_html(self, html: str, url: Optional[str] = None) -> Dict[str, Any]:
        """
        从 HTML 提取内容
        
        Args:
            html: HTML 内容
            url: 页面 URL（可选）
            
        Returns:
            提取的内容字典
        """
        if not html:
            return {"error": "HTML 内容为空"}
        
        try:
            # 先使用规则提取基础信息
            basic_info = self._extract_basic_info(html, url)
            
            # 如果启用 AI，使用 AI 进行智能提取
            if self.use_ai and self.ai_parser:
                ai_info = self.ai_parser.extract_from_html(html, url)
                # 合并结果
                basic_info.update(ai_info)
            
            return basic_info
        except Exception as e:
            logger.error(f"提取 HTML 内容失败: {e}", exc_info=True)
            return {"error": f"提取失败: {str(e)}"}
    
    def extract_from_api(self, response_data: Any, content_type: str = "json") -> Dict[str, Any]:
        """
        从 API 响应提取内容
        
        Args:
            response_data: API 响应数据（可以是 dict、list、str）
            content_type: 内容类型（json、xml、text）
            
        Returns:
            提取的内容字典
        """
        if not response_data:
            return {"error": "API 响应数据为空"}
        
        try:
            # 先使用规则提取
            basic_info = self._extract_from_api_response(response_data, content_type)
            
            # 如果启用 AI，使用 AI 进行智能提取
            if self.use_ai and self.ai_parser:
                ai_info = self.ai_parser.extract_from_api(response_data, content_type)
                basic_info.update(ai_info)
            
            return basic_info
        except Exception as e:
            logger.error(f"提取 API 内容失败: {e}", exc_info=True)
            return {"error": f"提取失败: {str(e)}"}
    
    def _extract_basic_info(self, html: str, url: Optional[str] = None) -> Dict[str, Any]:
        """使用规则提取基础信息"""
        from joestock.lib.parser.html_parser import ParseHtml
        
        try:
            parser = ParseHtml(html)
            info = {
                "title": self._extract_title(parser),
                "description": self._extract_description(parser),
                "content": self._extract_main_content(parser),
                "links": self._extract_links(parser),
                "images": self._extract_images(parser),
                "metadata": self._extract_metadata(parser),
            }
            
            if url:
                info["url"] = url
                parsed_url = urlparse(url)
                info["domain"] = parsed_url.netloc
            
            return info
        except Exception as e:
            logger.error(f"基础信息提取失败: {e}")
            return {}
    
    def _extract_title(self, parser) -> Optional[str]:
        """提取标题"""
        # 尝试多种方式获取标题
        try:
            # 1. 尝试 title 标签
            title_elem = parser.find('title')
            if title_elem:
                text = parser.get_innertext(title_elem)
                if text:
                    return text[:500]
        except:
            pass
        
        try:
            # 2. 尝试 h1 标签
            h1_elem = parser.find('h1')
            if h1_elem:
                text = parser.get_innertext(h1_elem)
                if text:
                    return text[:500]
        except:
            pass
        
        try:
            # 3. 尝试 meta og:title
            meta_elem = parser.find('meta', attrs={'property': 'og:title'})
            if meta_elem:
                content = parser.get_by_attr(meta_elem, 'content')
                if content:
                    return content[:500]
        except:
            pass
        
        try:
            # 4. 尝试 meta twitter:title
            meta_elem = parser.find('meta', attrs={'name': 'twitter:title'})
            if meta_elem:
                content = parser.get_by_attr(meta_elem, 'content')
                if content:
                    return content[:500]
        except:
            pass
        
        return None
    
    def _extract_description(self, parser) -> Optional[str]:
        """提取描述"""
        try:
            # 尝试 meta description
            meta_elem = parser.find('meta', attrs={'name': 'description'})
            if meta_elem:
                content = parser.get_by_attr(meta_elem, 'content')
                if content:
                    return content[:1000]
        except:
            pass
        
        try:
            # 尝试 meta og:description
            meta_elem = parser.find('meta', attrs={'property': 'og:description'})
            if meta_elem:
                content = parser.get_by_attr(meta_elem, 'content')
                if content:
                    return content[:1000]
        except:
            pass
        
        try:
            # 尝试 meta twitter:description
            meta_elem = parser.find('meta', attrs={'name': 'twitter:description'})
            if meta_elem:
                content = parser.get_by_attr(meta_elem, 'content')
                if content:
                    return content[:1000]
        except:
            pass
        
        return None
    
    def _extract_main_content(self, parser) -> Optional[str]:
        """提取主要内容"""
        # 尝试多种内容选择器
        content_selectors = [
            'article',
            'main',
            '.content',
            '#content',
            '.post-content',
            '.article-content',
        ]
        
        for selector in content_selectors:
            try:
                elem = parser.find_by_selector(selector)
                if elem and len(elem) > 0:
                    text = elem[0].get_text(strip=True, separator='\n')
                    if len(text) > 100:  # 确保有足够的内容
                        return text[:10000]  # 限制长度
            except:
                continue
        
        # 如果都没找到，返回 body 内容
        try:
            body = parser.find('body')
            if body:
                text = parser.get_innertext(body, separator='\n')
                if text:
                    return text[:10000]
        except:
            pass
        
        return None
    
    def _extract_links(self, parser) -> List[Dict[str, str]]:
        """提取链接"""
        links = []
        try:
            elems = parser.find_all('a')
            for elem in elems[:50]:  # 限制数量
                href = parser.get_by_attr(elem, 'href', '')
                text = parser.get_innertext(elem)
                if href:
                    links.append({
                        "url": href,
                        "text": text[:200]
                    })
        except:
            pass
        return links
    
    def _extract_images(self, parser) -> List[Dict[str, str]]:
        """提取图片"""
        images = []
        try:
            elems = parser.find_all('img')
            for elem in elems[:20]:  # 限制数量
                src = parser.get_by_attr(elem, 'src', '') or parser.get_by_attr(elem, 'data-src', '')
                alt = parser.get_by_attr(elem, 'alt', '')
                if src:
                    images.append({
                        "url": src,
                        "alt": alt[:200]
                    })
        except:
            pass
        return images
    
    def _extract_metadata(self, parser) -> Dict[str, Any]:
        """提取元数据"""
        metadata = {}
        try:
            meta_tags = parser.find_all('meta')
            for meta in meta_tags:
                name = parser.get_by_attr(meta, 'name', '') or parser.get_by_attr(meta, 'property', '')
                content = parser.get_by_attr(meta, 'content', '')
                if name and content:
                    metadata[name] = content
        except:
            pass
        return metadata
    
    def _extract_from_api_response(self, response_data: Any, content_type: str) -> Dict[str, Any]:
        """从 API 响应提取内容"""
        info = {
            "type": "api",
            "content_type": content_type
        }
        
        if content_type == "json":
            if isinstance(response_data, dict):
                info["data"] = response_data
                # 尝试提取关键字段
                info["keys"] = list(response_data.keys())
            elif isinstance(response_data, list):
                info["data"] = response_data
                info["count"] = len(response_data)
                if len(response_data) > 0 and isinstance(response_data[0], dict):
                    info["keys"] = list(response_data[0].keys())
        elif content_type == "xml":
            # XML 解析
            info["data"] = str(response_data)[:5000]
        else:
            info["data"] = str(response_data)[:5000]
        
        return info


def extract_from_html(html: str, url: Optional[str] = None, use_ai: bool = True) -> Dict[str, Any]:
    """
    便捷函数：从 HTML 提取内容
    
    Args:
        html: HTML 内容
        url: 页面 URL
        use_ai: 是否使用 AI
        
    Returns:
        提取的内容
    """
    extractor = IntelligentContentExtractor(use_ai=use_ai)
    return extractor.extract_from_html(html, url)


def extract_from_api(response_data: Any, content_type: str = "json", use_ai: bool = True) -> Dict[str, Any]:
    """
    便捷函数：从 API 响应提取内容
    
    Args:
        response_data: API 响应数据
        content_type: 内容类型
        use_ai: 是否使用 AI
        
    Returns:
        提取的内容
    """
    extractor = IntelligentContentExtractor(use_ai=use_ai)
    return extractor.extract_from_api(response_data, content_type)


def extract_from_url(url: str, use_ai: bool = True) -> Dict[str, Any]:
    """
    便捷函数：从 URL 提取内容
    
    Args:
        url: 页面 URL
        use_ai: 是否使用 AI
        
    Returns:
        提取的内容
    """
    try:
        from joestock.lib.http.http_client import request_main as req
        
        response = req.request('get', url, timeout=10)
        if response and response.status_code == 200:
            extractor = IntelligentContentExtractor(use_ai=use_ai)
            return extractor.extract_from_html(response.text, url)
        else:
            return {"error": f"请求失败: {response.status_code if response else 'unknown'}"}
    except Exception as e:
        return {"error": f"提取失败: {str(e)}"}

