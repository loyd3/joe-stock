#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 通用模块
提供统一的可用性检查、配置读取和错误处理
"""

import os
import logging
from typing import Optional, Tuple, Callable, Any
from functools import wraps

logger = logging.getLogger(__name__)

# ==================== Supermemory SDK 可用性检查 ====================

_SUPERMEMORY_SDK_AVAILABLE: Optional[bool] = None
_SUPERMEMORY_SDK_ERROR: Optional[str] = None


def check_supermemory_sdk() -> Tuple[bool, Optional[str]]:
    """
    检查 Supermemory SDK 是否可用
    
    Returns:
        (是否可用, 错误信息)
    """
    global _SUPERMEMORY_SDK_AVAILABLE, _SUPERMEMORY_SDK_ERROR
    
    if _SUPERMEMORY_SDK_AVAILABLE is None:
        try:
            from supermemory import Supermemory
            _SUPERMEMORY_SDK_AVAILABLE = True
            _SUPERMEMORY_SDK_ERROR = None
        except ImportError as e:
            _SUPERMEMORY_SDK_AVAILABLE = False
            _SUPERMEMORY_SDK_ERROR = str(e)
            logger.debug(f"Supermemory SDK 未安装: {e}")
    
    return _SUPERMEMORY_SDK_AVAILABLE, _SUPERMEMORY_SDK_ERROR


def is_supermemory_sdk_available() -> bool:
    """检查 Supermemory SDK 是否可用"""
    available, _ = check_supermemory_sdk()
    return available


# ==================== 配置读取 ====================

def get_supermemory_config() -> Optional[Any]:
    """
    获取 Supermemory 配置对象
    
    Returns:
        SupermemoryConfig 实例，如果不可用则返回 None
    """
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        return SupermemoryConfig
    except ImportError:
        return None


def is_supermemory_enabled() -> bool:
    """
    检查 Supermemory 是否启用
    
    Returns:
        是否启用
    """
    config = get_supermemory_config()
    if config:
        return config.is_enabled()
    # 如果配置模块不可用，从环境变量读取
    return os.getenv("SUPERMEMORY_ENABLED", "false").lower() == "true"


def get_local_service_config() -> Tuple[bool, str]:
    """
    获取本地服务配置
    
    Returns:
        (是否使用本地服务, 本地服务地址)
    """
    config = get_supermemory_config()
    if config:
        use_local = config.use_local_service()
        local_url = config.get_local_base_url() if use_local else ""
        return use_local, local_url
    
    # 如果配置模块不可用，从环境变量读取
    use_local = os.getenv("SUPERMEMORY_USE_LOCAL", "false").lower() == "true"
    local_url = (
        os.getenv("SUPERMEMORY_LOCAL_URL") or 
        os.getenv("SUPERMEMORY_BASE_URL") or 
        "http://localhost:8787"
    ) if use_local else ""
    return use_local, local_url


# ==================== 错误处理装饰器 ====================

def handle_supermemory_error(default_return: Any = None, log_level: int = logging.ERROR):
    """
    处理 Supermemory 相关错误的装饰器
    
    Args:
        default_return: 发生错误时的默认返回值
        log_level: 日志级别
    
    Usage:
        @handle_supermemory_error(default_return=False)
        def save_data(...):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except ImportError as e:
                logger.log(
                    log_level,
                    f"Supermemory 功能不可用 ({func.__name__}): {e}"
                )
                return default_return
            except Exception as e:
                logger.log(
                    log_level,
                    f"Supermemory 操作失败 ({func.__name__}): {e}",
                    exc_info=True
                )
                return default_return
        return wrapper
    return decorator


def require_supermemory_enabled(func: Callable) -> Callable:
    """
    要求 Supermemory 启用的装饰器
    
    如果未启用，直接返回默认值（None 或 False）
    
    Usage:
        @require_supermemory_enabled
        def save_data(...):
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not is_supermemory_enabled():
            logger.debug(f"Supermemory 未启用，跳过 {func.__name__}")
            # 根据函数返回类型返回合适的默认值
            import inspect
            sig = inspect.signature(func)
            return_type = sig.return_annotation
            if return_type == bool or return_type == 'bool':
                return False
            elif return_type == str or return_type == 'str':
                return ""
            elif return_type == int or return_type == 'int':
                return 0
            elif return_type == list or return_type == 'list':
                return []
            elif return_type == dict or return_type == 'dict':
                return {}
            else:
                return None
        return func(*args, **kwargs)
    return wrapper


# ==================== 辅助函数 ====================

def safe_get_store():
    """
    安全获取 Supermemory 存储实例
    
    Returns:
        SupermemoryStore 实例，如果不可用则返回 None
    """
    if not is_supermemory_enabled():
        return None
    
    if not is_supermemory_sdk_available():
        return None
    
    try:
        from joestock.lib.storage.supermemory_store import get_supermemory_store
        return get_supermemory_store()
    except Exception as e:
        logger.error(f"获取 Supermemory 存储实例失败: {e}")
        return None
