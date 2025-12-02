#!/usr/bin/env python3
"""
内容过滤工具
用于清理可能触发内容审核的敏感词汇，避免DashScope等API的内容审核失败
"""

import re
from typing import List, Dict, Any
from joestock.tradingagents.utils.logging_manager import get_logger

logger = get_logger('agents')


def sanitize_content(content: str, max_length: int = None) -> str:
    """
    清理内容，移除可能触发审核的敏感词汇
    
    Args:
        content: 原始内容
        max_length: 最大长度限制（如果内容过长，可能触发审核）
    
    Returns:
        清理后的内容
    """
    if not content:
        return content
    
    # 如果内容过长，截断（长内容可能触发审核）
    if max_length and len(content) > max_length:
        logger.warning(f"⚠️ 内容过长 ({len(content)} 字符)，截断到 {max_length} 字符")
        content = content[:max_length] + "...[内容已截断]"
    
    # 移除可能触发审核的特殊字符组合
    # 注意：这里只移除明显的问题字符，不过度过滤，避免影响正常内容
    
    # 移除过多的特殊符号（可能被误判为代码注入）
    content = re.sub(r'[{}]{10,}', '', content)  # 移除10个以上的连续大括号
    content = re.sub(r'[<>]{10,}', '', content)  # 移除10个以上的连续尖括号
    
    # 移除可能的URL注入模式（但保留正常的URL）
    # 只移除明显异常的URL模式
    content = re.sub(r'javascript:', '', content, flags=re.IGNORECASE)
    content = re.sub(r'data:text/html', '', content, flags=re.IGNORECASE)
    
    # 移除过多的换行符（可能被误判为格式攻击）
    content = re.sub(r'\n{20,}', '\n\n', content)  # 将20个以上连续换行替换为2个
    
    # 移除控制字符（可能触发审核）
    content = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', content)
    
    return content


def sanitize_messages(messages: List[Dict[str, Any]], max_content_length: int = 50000) -> List[Dict[str, Any]]:
    """
    清理消息列表中的内容
    
    Args:
        messages: 消息列表，每个消息是包含 'role' 和 'content' 的字典
        max_content_length: 单个消息的最大长度限制
    
    Returns:
        清理后的消息列表
    """
    sanitized_messages = []
    
    for msg in messages:
        if not isinstance(msg, dict):
            sanitized_messages.append(msg)
            continue
        
        role = msg.get('role', 'user')
        content = msg.get('content', '')
        
        # 清理内容
        if isinstance(content, str):
            sanitized_content = sanitize_content(content, max_length=max_content_length)
        elif isinstance(content, list):
            # 处理多模态内容
            sanitized_content = []
            for item in content:
                if isinstance(item, dict) and item.get('type') == 'text':
                    text = item.get('text', '')
                    sanitized_text = sanitize_content(text, max_length=max_content_length)
                    item['text'] = sanitized_text
                sanitized_content.append(item)
        else:
            sanitized_content = content
        
        sanitized_msg = {
            'role': role,
            'content': sanitized_content
        }
        
        # 保留其他字段
        for key, value in msg.items():
            if key not in ('role', 'content'):
                sanitized_msg[key] = value
        
        sanitized_messages.append(sanitized_msg)
    
    return sanitized_messages


def check_content_safety(content: str) -> tuple[bool, str]:
    """
    检查内容安全性
    
    Returns:
        (is_safe, reason): 是否安全，如果不安全则返回原因
    """
    if not content:
        return True, ""
    
    # 检查内容长度（过长可能触发审核）
    if len(content) > 100000:
        return False, "内容过长，可能触发审核"
    
    # 检查是否有过多的特殊字符
    special_char_count = len(re.findall(r'[{}<>\[\]()]', content))
    if special_char_count > len(content) * 0.3:  # 特殊字符超过30%
        return False, "特殊字符过多，可能触发审核"
    
    return True, ""

