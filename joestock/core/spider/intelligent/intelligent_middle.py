#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能爬虫中间件
结合 AI 功能，智能解析爬虫获取的内容
"""

import logging
from typing import Dict, Any, Optional

from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.intelligent.content_extractor import IntelligentContentExtractor

logger = logging.getLogger(__name__)


class IntelligentMiddle(DataMiddle):
    """
    智能爬虫中间件
    继承自 DataMiddle，添加 AI 智能解析功能
    """
    
    def __init__(self, params: Optional[Dict[str, Any]] = None, use_ai: bool = True, ai_provider: str = "deepseek"):
        """
        初始化智能爬虫中间件
        
        Args:
            params: 参数字典（从数据库加载）
            use_ai: 是否使用 AI 解析
            ai_provider: AI 提供商
        """
        super().__init__(params=params)
        
        self.use_ai = use_ai
        self.ai_provider = ai_provider
        self.extractor = IntelligentContentExtractor(use_ai=use_ai, ai_provider=ai_provider)
    
    def get_page_detail(self, html: str) -> Dict[str, Any]:
        """
        智能解析详情页
        使用 AI 和规则结合的方式提取内容
        
        Args:
            html: HTML 内容
            
        Returns:
            提取的内容字典
        """
        try:
            # 使用智能提取器
            extracted = self.extractor.extract_from_html(html)
            
            # 转换为原有格式（保持兼容性）
            result = {
                "title": extracted.get("title", ""),
                "content": extracted.get("content", ""),
                "description": extracted.get("description", ""),
                "metadata": extracted.get("metadata", {}),
                "links": extracted.get("links", []),
                "images": extracted.get("images", []),
            }
            
            # 添加 AI 分析结果（如果有）
            if "ai_analysis" in extracted:
                result["ai_analysis"] = extracted["ai_analysis"]
            if "key_points" in extracted:
                result["key_points"] = extracted["key_points"]
            if "structured_data" in extracted:
                result["structured_data"] = extracted["structured_data"]
            
            return result
        except Exception as e:
            logger.error(f"智能解析详情页失败: {e}", exc_info=True)
            # 降级到基础解析
            return super().get_page_detail(html) if hasattr(super(), 'get_page_detail') else {}
    
    def get_page_list(self, html: str) -> list:
        """
        智能解析列表页
        使用 AI 识别列表项结构
        
        Args:
            html: HTML 内容
            
        Returns:
            列表项列表
        """
        try:
            # 先使用基础解析
            basic_list = super().get_page_list(html) if hasattr(super(), 'get_page_list') else []
            
            # 如果启用 AI，使用 AI 增强解析
            if self.use_ai and self.extractor.ai_parser:
                ai_enhanced = self._enhance_list_with_ai(html, basic_list)
                if ai_enhanced:
                    return ai_enhanced
            
            return basic_list
        except Exception as e:
            logger.error(f"智能解析列表页失败: {e}", exc_info=True)
            return []
    
    def _enhance_list_with_ai(self, html: str, basic_list: list) -> Optional[list]:
        """使用 AI 增强列表解析"""
        try:
            from joestock.lib.parser.html_parser import ParseHtml
            parser = ParseHtml(html)
            
            # 提取列表区域的文本
            list_selectors = ['ul', 'ol', '.list', '.items', '.results']
            list_text = ""
            
            for selector in list_selectors:
                try:
                    if selector.startswith('.'):
                        # CSS 选择器
                        elems = parser.find_by_selector(selector)
                        if elems and len(elems) > 0:
                            list_text = parser.get_innertext(elems[0], separator='\n')
                            if len(list_text) > 2000:
                                list_text = list_text[:2000]
                            break
                    else:
                        # 标签名
                        elem = parser.find(selector)
                        if elem:
                            list_text = parser.get_innertext(elem, separator='\n')
                            if len(list_text) > 2000:
                                list_text = list_text[:2000]
                            break
                except Exception as e:
                    logger.debug(f"提取列表文本失败: {e}")
                    continue
            
            if not list_text:
                return None
            
            # 使用 AI 解析列表结构
            prompt = f"""请分析以下HTML列表内容，提取所有列表项的关键信息。

要求：
1. 识别每个列表项
2. 提取每个项的标题、链接、描述等
3. 返回JSON格式的列表

HTML列表内容：
{list_text}

请返回JSON格式的列表，每个项包含 title, link, description 等字段。"""
            
            messages = [
                {"role": "system", "content": "你是一个专业的网页内容解析助手。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.extractor.ai_parser.client.chat_completion(messages=messages)
            
            if isinstance(response, dict) and "choices" in response:
                content = response["choices"][0]["message"]["content"]
            else:
                return None
            
            import json
            try:
                ai_list = json.loads(content)
                if isinstance(ai_list, list):
                    return ai_list
            except:
                pass
            
            return None
        except Exception as e:
            logger.debug(f"AI 增强列表解析失败: {e}")
            return None
    
    def scrape_api_data(self, url: str, method: str = "get", **kwargs) -> Dict[str, Any]:
        """
        智能爬取 API 数据
        
        Args:
            url: API URL
            method: HTTP 方法
            **kwargs: 其他请求参数
            
        Returns:
            提取的内容
        """
        try:
            from joestock.lib.http.http_client import request_main as req
            
            response = req.request(method, url, **kwargs)
            if response and response.status_code == 200:
                # 判断响应类型
                content_type = response.headers.get('Content-Type', '').lower()
                
                if 'json' in content_type:
                    try:
                        data = response.json()
                        return self.extractor.extract_from_api(data, "json")
                    except:
                        return self.extractor.extract_from_api(response.text, "json")
                elif 'xml' in content_type:
                    return self.extractor.extract_from_api(response.text, "xml")
                else:
                    return self.extractor.extract_from_api(response.text, "text")
            else:
                return {"error": f"API 请求失败: {response.status_code if response else 'unknown'}"}
        except Exception as e:
            logger.error(f"API 数据爬取失败: {e}", exc_info=True)
            return {"error": f"爬取失败: {str(e)}"}

