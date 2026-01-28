#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能内容提取器
使用 AI 与规则结合解析 HTML 和 API 内容，支持多格式输出与强化内容过滤。
输出格式：markdown、html、links、images、metadata，便于爬虫抓取与下游消费。
"""

import logging
import re
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse, urljoin

logger = logging.getLogger(__name__)

# 支持的输出格式
EXTRACT_FORMATS = ("markdown", "html", "rawHtml", "links", "images", "metadata")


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
                from joestock.lib.spider.intelligent.ai_parser import AIContentParser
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
    
    def extract_with_formats(
        self,
        html: str,
        url: Optional[str] = None,
        formats: Optional[List[str]] = None,
        status_code: int = 200,
        only_main_content: bool = False,
    ) -> Dict[str, Any]:
        """
        按指定格式提取，用于强化抓取与内容过滤。
        
        Args:
            html: HTML 内容
            url: 页面 URL
            formats: 输出格式列表，如 ["markdown","html","links","images","metadata"]
            status_code: HTTP 状态码，用于 metadata
            only_main_content: 为 True 时 markdown/html 仅包含主体内容（过滤导航/广告等）
        
        Returns:
            {"success": True, "data": { markdown?, html?, metadata?, links?, images? }}
            或 {"success": False, "error": "..."}
        """
        if not html:
            return {"success": False, "error": "HTML 内容为空"}
        formats = formats or ["markdown", "metadata"]
        out: Dict[str, Any] = {}
        try:
            raw = self._extract_basic_info(html, url)
            if "error" in raw:
                return {"success": False, "error": raw["error"]}
            meta = self._build_page_metadata(raw, url, status_code)
            if "metadata" in formats:
                out["metadata"] = meta
            body_html = raw.get("content") or ""
            full_html = html
            if only_main_content and body_html:
                content_html = f"<div class=\"main-content\">{self._escape_html_body(body_html)}</div>"
            else:
                content_html = full_html
            for fmt in formats:
                if fmt == "markdown":
                    out["markdown"] = self._html_to_markdown(content_html or full_html, raw)
                elif fmt == "html":
                    out["html"] = content_html if only_main_content else self._snippet_html(full_html)
                elif fmt == "rawHtml":
                    out["rawHtml"] = full_html
                elif fmt == "links":
                    out["links"] = self._normalize_links(raw.get("links", []), url)
                elif fmt == "images":
                    out["images"] = self._normalize_images(raw.get("images", []), url)
            return {"success": True, "data": out}
        except Exception as e:
            logger.error(f"extract_with_formats 失败: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    def _build_page_metadata(
        self, raw: Dict[str, Any], url: Optional[str], status_code: int
    ) -> Dict[str, Any]:
        """构建页面元数据（title、description、og 等），便于抓取过滤与下游消费"""
        m = raw.get("metadata") or {}
        meta = {
            "title": raw.get("title") or m.get("og:title") or "",
            "description": raw.get("description") or m.get("og:description") or "",
            "keywords": m.get("keywords", ""),
            "robots": m.get("robots", ""),
            "ogTitle": m.get("og:title") or raw.get("title") or "",
            "ogDescription": m.get("og:description") or raw.get("description") or "",
            "ogUrl": m.get("og:url") or url or "",
            "ogImage": m.get("og:image") or "",
            "ogSiteName": m.get("og:site_name") or "",
            "sourceURL": url or "",
            "statusCode": status_code,
        }
        if isinstance(m.get("og:locale:alternate"), list):
            meta["ogLocaleAlternate"] = m["og:locale:alternate"]
        else:
            meta["ogLocaleAlternate"] = []
        return meta
    
    def _html_to_markdown(self, html: str, raw: Dict[str, Any]) -> str:
        """将 HTML 转为 Markdown，优先使用 markdownify，否则用主体文本"""
        try:
            from markdownify import markdownify as md
            return (md(html) or "")[:100_000]
        except ImportError:
            pass
        # 回退：用已提取的 content 或从 html 取文本
        text = raw.get("content")
        if text:
            return text[:100_000]
        try:
            from joestock.lib.parser.html_parser import ParseHtml
            p = ParseHtml(html)
            b = p.find("body")
            if b:
                return p.get_innertext(b, "\n")[:100_000]
        except Exception:
            pass
        return re.sub(r"<[^>]+>", "", html)[:100_000]
    
    def _snippet_html(self, html: str, max_len: int = 500_000) -> str:
        """返回可用的 HTML 片段"""
        return html[:max_len] if html else ""
    
    def _escape_html_body(self, text: str) -> str:
        """对纯文本做简单转义后放入 HTML"""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
    
    def _normalize_links(
        self, links: List[Dict[str, str]], base_url: Optional[str]
    ) -> List[Dict[str, str]]:
        """归一化链接列表（补全相对 URL、限制字段长度）"""
        result = []
        for item in links[:100]:
            u = item.get("url") or item.get("href") or ""
            if base_url and u and not u.startswith(("http://", "https://")):
                u = urljoin(base_url, u)
            result.append({"url": u, "text": (item.get("text") or "")[:500]})
        return result
    
    def _normalize_images(
        self, images: List[Dict[str, str]], base_url: Optional[str]
    ) -> List[str]:
        """归一化图片为 URL 列表（补全相对 URL），便于过滤与去重"""
        result = []
        for img in images[:50]:
            u = img.get("url") or img.get("src") or ""
            if base_url and u and not u.startswith(("http://", "https://")):
                u = urljoin(base_url, u)
            if u:
                result.append(u)
        return result
    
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
        except Exception:
            pass

        # 回退：无 meta description 时用正文首段作为描述（如 httpbin.org/html 等无 meta 的页面）
        try:
            body = parser.find('body')
            if body:
                text = parser.get_innertext(body, '\n').strip()
                if text:
                    first_para = (text.split('\n\n')[0].strip() if '\n\n' in text else text)
                    return first_para[:500]
        except Exception:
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


def scrape_with_formats(
    html: str,
    url: Optional[str] = None,
    formats: Optional[List[str]] = None,
    use_ai: bool = True,
    status_code: int = 200,
    only_main_content: bool = False,
) -> Dict[str, Any]:
    """
    按格式从 HTML 提取内容，用于强化抓取与过滤。
    
    Args:
        html: HTML 内容
        url: 页面 URL
        formats: 如 ["markdown","html","links","images","metadata"]
        use_ai: 是否使用 AI 增强
        status_code: 用于 metadata.statusCode
        only_main_content: 是否仅主体内容
    
    Returns:
        {"success": True, "data": {...}} 或 {"success": False, "error": "..."}
    """
    ext = IntelligentContentExtractor(use_ai=use_ai)
    return ext.extract_with_formats(
        html, url=url, formats=formats, status_code=status_code, only_main_content=only_main_content
    )

