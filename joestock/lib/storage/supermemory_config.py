#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 配置管理模块
提供统一的配置管理，控制 Supermemory 功能的启用/禁用
"""

import os
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class SupermemoryConfig:
    """Supermemory 配置管理类"""
    
    # 默认配置
    DEFAULT_CONFIG = {
        "enabled": False,  # 是否启用 Supermemory（默认关闭，需要手动启用）
        "use_local_service": False,  # 是否使用本地服务（本地服务不需要 API key）
        "local_base_url": "http://localhost:8787",  # 本地服务地址
        "auto_save_analysis": True,  # 自动保存分析结果
        "auto_save_news": True,  # 自动保存新闻
        "auto_save_stock_data": False,  # 自动保存股票数据（默认关闭，避免数据量过大）
        "auto_save_strategy": True,  # 自动保存策略结果
        "enable_context_retrieval": True,  # 启用上下文检索（用于AI分析）
        "context_limit": 5,  # 上下文检索结果数量限制
        "default_container_tag": "joe-stock",  # 默认容器标签
    }
    
    _config: Dict[str, Any] = None
    
    @classmethod
    def get_config(cls) -> Dict[str, Any]:
        """获取配置"""
        if cls._config is None:
            cls._config = cls.DEFAULT_CONFIG.copy()
            
            # 从环境变量读取配置
            cls._config["enabled"] = os.getenv("SUPERMEMORY_ENABLED", "false").lower() == "true"
            cls._config["use_local_service"] = os.getenv("SUPERMEMORY_USE_LOCAL", "false").lower() == "true"
            cls._config["local_base_url"] = os.getenv("SUPERMEMORY_LOCAL_URL") or os.getenv("SUPERMEMORY_BASE_URL") or "http://localhost:8787"
            cls._config["auto_save_analysis"] = os.getenv("SUPERMEMORY_AUTO_SAVE_ANALYSIS", "true").lower() == "true"
            cls._config["auto_save_news"] = os.getenv("SUPERMEMORY_AUTO_SAVE_NEWS", "true").lower() == "true"
            cls._config["auto_save_stock_data"] = os.getenv("SUPERMEMORY_AUTO_SAVE_STOCK_DATA", "false").lower() == "true"
            cls._config["auto_save_strategy"] = os.getenv("SUPERMEMORY_AUTO_SAVE_STRATEGY", "true").lower() == "true"
            cls._config["enable_context_retrieval"] = os.getenv("SUPERMEMORY_ENABLE_CONTEXT", "true").lower() == "true"
            cls._config["context_limit"] = int(os.getenv("SUPERMEMORY_CONTEXT_LIMIT", "5"))
            cls._config["default_container_tag"] = os.getenv("SUPERMEMORY_CONTAINER_TAG", "joe-stock")
        
        return cls._config
    
    @classmethod
    def is_enabled(cls) -> bool:
        """检查 Supermemory 是否启用"""
        return cls.get_config()["enabled"]
    
    @classmethod
    def should_save_analysis(cls) -> bool:
        """是否应该保存分析结果"""
        return cls.is_enabled() and cls.get_config()["auto_save_analysis"]
    
    @classmethod
    def should_save_news(cls) -> bool:
        """是否应该保存新闻"""
        return cls.is_enabled() and cls.get_config()["auto_save_news"]
    
    @classmethod
    def should_save_stock_data(cls) -> bool:
        """是否应该保存股票数据"""
        return cls.is_enabled() and cls.get_config()["auto_save_stock_data"]
    
    @classmethod
    def should_save_strategy(cls) -> bool:
        """是否应该保存策略结果"""
        return cls.is_enabled() and cls.get_config()["auto_save_strategy"]
    
    @classmethod
    def should_retrieve_context(cls) -> bool:
        """是否应该检索上下文"""
        return cls.is_enabled() and cls.get_config()["enable_context_retrieval"]
    
    @classmethod
    def get_context_limit(cls) -> int:
        """获取上下文检索结果数量限制"""
        return cls.get_config()["context_limit"]
    
    @classmethod
    def get_container_tag(cls) -> str:
        """获取默认容器标签"""
        return cls.get_config()["default_container_tag"]
    
    @classmethod
    def use_local_service(cls) -> bool:
        """是否使用本地服务"""
        return cls.get_config()["use_local_service"]
    
    @classmethod
    def get_local_base_url(cls) -> str:
        """获取本地服务地址"""
        return cls.get_config()["local_base_url"]
    
    @classmethod
    def update_config(cls, **kwargs):
        """更新配置"""
        if cls._config is None:
            cls.get_config()
        
        for key, value in kwargs.items():
            if key in cls._config:
                cls._config[key] = value
                logger.info(f"Supermemory 配置已更新: {key} = {value}")
            else:
                logger.warning(f"未知的配置项: {key}")
