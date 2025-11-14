#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
统一配置管理模块
支持从环境变量、.env文件读取配置
"""

import os
import logging
from typing import Optional

__author__ = 'myh '
__date__ = '2023/3/10 '


class Config:
    """项目配置类"""
    
    # 数据库配置（默认使用本地MySQL）
    DB_HOST: str = os.environ.get('DB_HOST', os.environ.get('db_host', '127.0.0.1'))
    DB_USER: str = os.environ.get('DB_USER', os.environ.get('db_user', 'root'))
    DB_PASSWORD: str = os.environ.get('DB_PASSWORD', os.environ.get('db_password', 'Lord2013'))
    DB_DATABASE: str = os.environ.get('DB_DATABASE', os.environ.get('db_database', 'stock'))
    DB_PORT: int = int(os.environ.get('DB_PORT', os.environ.get('db_port', '3306')))
    DB_CHARSET: str = os.environ.get('DB_CHARSET', 'utf8mb4')
    
    # Web服务配置
    WEB_HOST: str = os.environ.get('WEB_HOST', '0.0.0.0')
    WEB_PORT: int = int(os.environ.get('WEB_PORT', '9988'))
    WEB_DEBUG: bool = os.environ.get('WEB_DEBUG', 'False').lower() == 'true'
    
    # 日志配置
    LOG_LEVEL: str = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_DIR: str = os.environ.get('LOG_DIR', 'joestock/log')
    
    # 导出配置
    EXPORT_DIR: str = os.environ.get('EXPORT_DIR', 'joestock/export')
    EXPORT_DAYS_BACK: int = int(os.environ.get('EXPORT_DAYS_BACK', '30'))
    
    # 数据抓取配置
    CRAWL_WORKERS: int = int(os.environ.get('CRAWL_WORKERS', '16'))
    STRATEGY_WORKERS: int = int(os.environ.get('STRATEGY_WORKERS', '40'))
    
    # 交易配置（可选）
    TRADE_ENABLED: bool = os.environ.get('TRADE_ENABLED', 'False').lower() == 'true'
    TRADE_BROKER: str = os.environ.get('TRADE_BROKER', 'gf_client')
    
    @classmethod
    def get_db_config(cls) -> dict:
        """获取数据库配置字典"""
        return {
            'host': cls.DB_HOST,
            'user': cls.DB_USER,
            'password': cls.DB_PASSWORD,
            'database': cls.DB_DATABASE,
            'port': cls.DB_PORT,
            'charset': cls.DB_CHARSET
        }
    
    @classmethod
    def get_mysql_conn_url(cls) -> str:
        """获取MySQL连接URL"""
        return f"mysql+pymysql://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_DATABASE}?charset={cls.DB_CHARSET}"
    
    @classmethod
    def validate(cls) -> bool:
        """验证配置是否完整"""
        if not cls.DB_PASSWORD:
            logging.warning("数据库密码未设置，请通过环境变量 DB_PASSWORD 或 .env 文件设置")
            return False
        return True


# 全局配置实例
config = Config()

