#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
存储模块
提供多种存储后端支持
"""

from .file_store import FileStore

# 尝试导入 Supermemory 存储
try:
    from .supermemory_store import (
        SupermemoryStore,
        get_supermemory_store,
        init_supermemory_store
    )
    # 使用通用模块检查可用性
    try:
        from ._supermemory_common import is_supermemory_sdk_available
        SUPERMEMORY_AVAILABLE = is_supermemory_sdk_available()
    except ImportError:
        SUPERMEMORY_AVAILABLE = True  # 如果通用模块不可用，假设可用
except ImportError:
    SUPERMEMORY_AVAILABLE = False
    SupermemoryStore = None
    get_supermemory_store = None
    init_supermemory_store = None

# 导出通用模块的函数（如果可用）
try:
    from ._supermemory_common import (
        is_supermemory_sdk_available,
        is_supermemory_enabled,
        safe_get_store,
        require_supermemory_enabled,
        handle_supermemory_error
    )
    _COMMON_AVAILABLE = True
except ImportError:
    _COMMON_AVAILABLE = False

__all__ = [
    'FileStore',
]

if SUPERMEMORY_AVAILABLE:
    __all__.extend([
        'SupermemoryStore',
        'get_supermemory_store',
        'init_supermemory_store',
    ])

if _COMMON_AVAILABLE:
    __all__.extend([
        'is_supermemory_sdk_available',
        'is_supermemory_enabled',
        'safe_get_store',
        'require_supermemory_enabled',
        'handle_supermemory_error',
    ])
