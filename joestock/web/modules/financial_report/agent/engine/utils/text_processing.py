# -*- coding: utf-8 -*-
"""文本处理工具"""

import re
import json
from typing import Dict, Any, List
from json.decoder import JSONDecodeError


def clean_json_tags(text: str) -> str:
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = re.sub(r'```', '', text)
    return text.strip()


def clean_markdown_tags(text: str) -> str:
    text = re.sub(r'```markdown\s*', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = re.sub(r'```', '', text)
    return text.strip()


def remove_reasoning_from_output(text: str) -> str:
    for i, c in enumerate(text):
        if c in '{[':
            return text[i:].strip()
    for pattern in [r'^.*?(?=\{|\[)', r'(?:reasoning|推理)[:：]\s*.*?(?=\{|\[)']:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
    return text.strip()


def extract_clean_response(text: str) -> Dict[str, Any]:
    cleaned = clean_json_tags(remove_reasoning_from_output(text))
    try:
        return json.loads(cleaned)
    except JSONDecodeError:
        pass
    fixed = fix_incomplete_json(cleaned)
    if fixed:
        try:
            return json.loads(fixed)
        except JSONDecodeError:
            pass
    m = re.search(r'\{.*\}', cleaned, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except JSONDecodeError:
            pass
    return {"error": "JSON解析失败", "raw_text": cleaned}


def fix_incomplete_json(text: str) -> str:
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)
    try:
        json.loads(text)
        return text
    except JSONDecodeError:
        pass
    open_b, close_b = text.count('{'), text.count('}')
    open_a, close_a = text.count('['), text.count(']')
    if open_b > close_b:
        text += '}' * (open_b - close_b)
    if open_a > close_a:
        text += ']' * (open_a - close_a)
    try:
        json.loads(text)
        return text
    except JSONDecodeError:
        return ""


def truncate_content(content: str, max_length: int = 20000) -> str:
    if len(content) <= max_length:
        return content
    truncated = content[:max_length]
    last_space = truncated.rfind(' ')
    if last_space > max_length * 0.8:
        return truncated[:last_space] + "..."
    return truncated + "..."


def format_search_results_for_prompt(search_results: List[Dict[str, Any]], max_length: int = 20000) -> List[str]:
    return [truncate_content(r.get('content', ''), max_length) for r in search_results if r.get('content')]
