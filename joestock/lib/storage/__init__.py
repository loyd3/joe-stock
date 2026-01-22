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
    SUPERMEMORY_AVAILABLE = True
except ImportError:
    SUPERMEMORY_AVAILABLE = False
    SupermemoryStore = None
    get_supermemory_store = None
    init_supermemory_store = None

__all__ = [
    'FileStore',
]

if SUPERMEMORY_AVAILABLE:
    __all__.extend([
        'SupermemoryStore',
        'get_supermemory_store',
        'init_supermemory_store',
    ])
