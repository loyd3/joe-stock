#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库管理器适配层（Database Manager Adapter）

用途：
    本模块为 aianalysis 提供统一的「数据库/缓存入口」适配，隔离底层 DatabaseCacheManager，
    满足 adaptive_cache、stock_data_service 等组件的期望接口，同时避免循环依赖。

主要职责：
    1. 适配层：对 core/dataflow/db_cache_manager.DatabaseCacheManager 做一层封装，
       对外提供 get_config()、mongodb/redis 客户端、可用性查询等接口。
    2. 缓存配置：为自适应缓存（adaptive_cache）提供 backend 选择与 TTL 配置。
       按「MongoDB > Redis > 本地文件」的优先级选择主后端，并返回各数据类型（行情、新闻、基本面等）的 TTL（秒）。
    3. 单例入口：通过 get_database_manager() 获取全局唯一的 DatabaseManagerAdapter 实例，
       供配置层、数据服务等复用，避免多处重复创建连接。

使用场景：
    - adaptive_cache 初始化时调用 get_config() 决定 primary_backend 与 ttl_settings；
    - stock_data_service 等通过 get_database_manager().mongodb_config["database"] 获取库名；
    - 需要直接使用 MongoDB/Redis 客户端时，可通过 get_mongodb_client() / get_redis_client()。
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class DatabaseManagerAdapter:
    """
    数据库缓存管理器的适配器。

    将 DatabaseCacheManager 包装成 adaptive_cache 及其他 aianalysis 组件期望的接口形态，
    延迟导入以规避与 dataflow 的循环依赖。
    """

    def __init__(self):
        # 延迟导入，避免 config 与 core.dataflow 之间的循环依赖
        from joestock.aianalysis.core.dataflow.db_cache_manager import DatabaseCacheManager
        self._cache_manager = DatabaseCacheManager()

    def get_config(self) -> Dict[str, Any]:
        """
        返回自适应缓存所需的配置。

        根据当前 MongoDB/Redis 是否可用，选择主后端（mongodb > redis > file），
        并返回各数据类型对应的 TTL（秒）。供 adaptive_cache 初始化使用。

        Returns:
            期望结构示例:
            {
                "cache": {
                    "primary_backend": "file" | "redis" | "mongodb",
                    "fallback_enabled": True,
                    "ttl_settings": {
                        "china_stock_data": 3600,    # A股行情 1h
                        "us_stock_data": 7200,       # 美股行情 2h
                        "china_news": 14400,         # 国内新闻 4h
                        "us_news": 21600,            # 海外新闻 6h
                        "china_fundamentals": 43200, # 国内基本面 12h
                        "us_fundamentals": 86400     # 海外基本面 24h
                    }
                }
            }
        """
        # 按「MongoDB > Redis > 文件」优先级选择主后端
        primary = "file"
        if self.is_mongodb_available():
            primary = "mongodb"
        elif self.is_redis_available():
            primary = "redis"

        return {
            "cache": {
                "primary_backend": primary,
                "fallback_enabled": True,
                "ttl_settings": {
                    "china_stock_data": 3600,
                    "us_stock_data": 7200,
                    "china_news": 14400,
                    "us_news": 21600,
                    "china_fundamentals": 43200,
                    "us_fundamentals": 86400
                }
            }
        }

    def get_mongodb_client(self):
        """返回底层 MongoDB 客户端（若未连接则为 None）。"""
        return self._cache_manager.mongodb_client

    def get_redis_client(self):
        """返回底层 Redis 客户端（若未连接则为 None）。"""
        return self._cache_manager.redis_client

    def is_database_available(self) -> bool:
        """是否至少有一种数据库（MongoDB 或 Redis）可用。"""
        return self.is_mongodb_available() or self.is_redis_available()

    def is_mongodb_available(self) -> bool:
        """MongoDB 是否已连接可用。"""
        return self._cache_manager.mongodb_client is not None

    def is_redis_available(self) -> bool:
        """Redis 是否已连接可用。"""
        return self._cache_manager.redis_client is not None

    @property
    def mongodb_db(self):
        """MongoDB 数据库实例（用于直接访问集合）。"""
        return self._cache_manager.mongodb_db

    @property
    def mongodb_config(self) -> Dict[str, str]:
        """
        供外部读取的 MongoDB 配置片段。

        例如 stock_data_service 中通过 self.db_manager.mongodb_config["database"] 获取库名。
        """
        return {"database": self._cache_manager.mongodb_db_name}


# 模块级单例，供 get_database_manager() 返回
_db_manager: Optional[DatabaseManagerAdapter] = None


def get_database_manager() -> DatabaseManagerAdapter:
    """
    获取全局唯一的数据库管理器适配器实例。

    首次调用时创建并缓存，后续调用均返回同一实例，避免重复初始化连接。
    """
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManagerAdapter()
    return _db_manager