#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 内容解析器
使用 AI 智能理解和提取内容
"""

import logging
import json
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class AIContentParser:
    """
    AI 内容解析器
    使用 AI 理解内容结构并提取关键信息
    """
    
    def __init__(self, provider: str = "deepseek"):
        """
        初始化 AI 解析器
        
        Args:
            provider: AI 提供商
        """
        self.provider = provider
        self.client = None
        
        try:
            from joestock.lib.ai import get_client
            self.client = get_client(provider=provider)
        except Exception as e:
            logger.warning(f"AI 客户端初始化失败: {e}")
    
    def extract_from_html(self, html: str, url: Optional[str] = None) -> Dict[str, Any]:
        """
        使用 AI 从 HTML 提取内容
        
        Args:
            html: HTML 内容
            url: 页面 URL
            
        Returns:
            提取的内容
        """
        if not self.client:
            return {}
        
        try:
            # 清理 HTML，只保留文本内容
            from joestock.lib.parser.html_parser import ParseHtml
            parser = ParseHtml(html)
            body_elem = parser.find('body')
            if body_elem:
                clean_text = parser.get_innertext(body_elem, separator='\n')
            else:
                # 如果没有 body，尝试获取整个文档的文本
                clean_text = parser.soup.get_text(strip=True, separator='\n')
            
            # 限制长度
            if len(clean_text) > 5000:
                clean_text = clean_text[:5000]
            
            # 构建 AI 提示词
            prompt = self._build_extraction_prompt(clean_text, url, "html")
            
            # 调用 AI
            messages = [
                {"role": "system", "content": "你是一个专业的内容提取助手，能够从网页和API响应中提取关键信息。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.client.chat_completion(messages=messages)
            
            # 解析 AI 响应
            if isinstance(response, dict) and "choices" in response:
                content = response["choices"][0]["message"]["content"]
            elif isinstance(response, dict) and "output" in response:
                content = response["output"]["choices"][0]["message"]["content"]
            else:
                content = str(response)
            
            # 尝试解析 JSON
            try:
                ai_result = json.loads(content)
                return ai_result
            except:
                # 如果不是 JSON，返回文本
                return {"ai_analysis": content}
                
        except Exception as e:
            logger.error(f"AI 提取 HTML 内容失败: {e}", exc_info=True)
            return {}
    
    def extract_from_api(self, response_data: Any, content_type: str = "json") -> Dict[str, Any]:
        """
        使用 AI 从 API 响应提取内容
        
        Args:
            response_data: API 响应数据
            content_type: 内容类型
            
        Returns:
            提取的内容
        """
        if not self.client:
            return {}
        
        try:
            # 转换为文本
            if isinstance(response_data, (dict, list)):
                data_text = json.dumps(response_data, ensure_ascii=False, indent=2)[:5000]
            else:
                data_text = str(response_data)[:5000]
            
            # 构建提示词
            prompt = self._build_extraction_prompt(data_text, None, "api", content_type)
            
            # 调用 AI
            messages = [
                {"role": "system", "content": "你是一个专业的数据分析助手，能够从API响应中提取关键信息和结构。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.client.chat_completion(messages=messages)
            
            # 解析响应
            if isinstance(response, dict) and "choices" in response:
                content = response["choices"][0]["message"]["content"]
            elif isinstance(response, dict) and "output" in response:
                content = response["output"]["choices"][0]["message"]["content"]
            else:
                content = str(response)
            
            try:
                ai_result = json.loads(content)
                return ai_result
            except:
                return {"ai_analysis": content}
                
        except Exception as e:
            logger.error(f"AI 提取 API 内容失败: {e}", exc_info=True)
            return {}
    
    def _build_extraction_prompt(self, content: str, url: Optional[str], source_type: str, content_type: str = "text") -> str:
        """构建提取提示词"""
        if source_type == "html":
            prompt = f"""请分析以下网页内容，提取关键信息并以JSON格式返回。

要求：
1. 提取标题、主要内容、关键数据
2. 识别内容类型（新闻、产品、数据等）
3. 提取结构化数据（如果有）
4. 返回格式：
{{
    "content_type": "内容类型",
    "key_points": ["关键点1", "关键点2"],
    "structured_data": {{}},
    "summary": "内容摘要"
}}

网页内容：
{content[:3000]}

请以JSON格式返回结果。"""
        else:  # api
            prompt = f"""请分析以下API响应数据，提取关键信息并以JSON格式返回。

要求：
1. 识别数据结构
2. 提取关键字段和值
3. 分析数据含义
4. 返回格式：
{{
    "data_structure": "数据结构描述",
    "key_fields": ["字段1", "字段2"],
    "key_values": {{}},
    "summary": "数据摘要"
}}

API响应数据：
{content[:3000]}

请以JSON格式返回结果。"""
        
        if url:
            prompt += f"\n\n页面URL: {url}"
        
        return prompt


def parse_with_ai(content: str, content_type: str = "html", provider: str = "deepseek") -> Dict[str, Any]:
    """
    便捷函数：使用 AI 解析内容
    
    Args:
        content: 内容（HTML 或 JSON 字符串）
        content_type: 内容类型（html 或 api）
        provider: AI 提供商
        
    Returns:
        解析结果
    """
    parser = AIContentParser(provider=provider)
    
    if content_type == "html":
        return parser.extract_from_html(content)
    else:
        try:
            data = json.loads(content) if isinstance(content, str) else content
            return parser.extract_from_api(data)
        except:
            return parser.extract_from_api(content)


def structure_content(content: Dict[str, Any], schema: Optional[Dict] = None) -> Dict[str, Any]:
    """
    将提取的内容结构化
    
    Args:
        content: 提取的内容
        schema: 期望的结构（可选）
        
    Returns:
        结构化的内容
    """
    structured = {
        "title": content.get("title", ""),
        "description": content.get("description", ""),
        "content": content.get("content", ""),
        "metadata": content.get("metadata", {}),
        "links": content.get("links", []),
        "images": content.get("images", []),
    }
    
    # 如果有 AI 分析结果，合并
    if "ai_analysis" in content:
        structured["ai_analysis"] = content["ai_analysis"]
    
    if "key_points" in content:
        structured["key_points"] = content["key_points"]
    
    if "structured_data" in content:
        structured["structured_data"] = content["structured_data"]
    
    return structured

