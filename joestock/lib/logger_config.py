#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一的日志配置模块
消除项目中重复的日志配置代码，提供统一的日志管理
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from logging.handlers import RotatingFileHandler

# 默认日志格式
DEFAULT_LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DEFAULT_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# 日志级别映射
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL,
}


def setup_logger(
    name: str,
    log_file: Optional[str] = None,
    level: str = 'INFO',
    format_string: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    console_output: bool = True
) -> logging.Logger:
    """
    设置并返回一个配置好的logger
    
    Args:
        name: logger名称，通常使用__name__
        log_file: 日志文件路径（可选），如果提供则写入文件
        level: 日志级别，默认为INFO
        format_string: 日志格式字符串（可选）
        max_bytes: 单个日志文件最大大小（字节），默认10MB
        backup_count: 保留的备份文件数量，默认5个
        console_output: 是否输出到控制台，默认True
    
    Returns:
        配置好的Logger实例
    
    Example:
        >>> logger = setup_logger(__name__, 'logs/app.log')
        >>> logger.info("这是一条日志")
    """
    logger = logging.getLogger(name)
    
    # 如果logger已经配置过，直接返回（避免重复配置）
    if logger.handlers:
        return logger
    
    # 设置日志级别
    log_level = LOG_LEVELS.get(level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # 设置日志格式
    formatter = logging.Formatter(
        format_string or DEFAULT_LOG_FORMAT,
        datefmt=DEFAULT_DATE_FORMAT
    )
    
    # 控制台输出
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件输出
    if log_file:
        # 确保日志目录存在
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 使用RotatingFileHandler实现日志轮转
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """
    获取或创建logger（简化接口）
    
    Args:
        name: logger名称，通常使用__name__
        log_file: 日志文件路径（可选）
    
    Returns:
        Logger实例
    
    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("这是一条日志")
    """
    logger = logging.getLogger(name)
    
    # 如果logger已经配置过，直接返回
    if logger.handlers:
        return logger
    
    # 否则使用默认配置
    return setup_logger(name, log_file)


def configure_root_logger(
    level: str = 'INFO',
    log_file: Optional[str] = None,
    format_string: Optional[str] = None
) -> None:
    """
    配置根logger（影响所有未单独配置的logger）
    
    Args:
        level: 日志级别
        log_file: 日志文件路径（可选）
        format_string: 日志格式字符串（可选）
    """
    log_level = LOG_LEVELS.get(level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format=format_string or DEFAULT_LOG_FORMAT,
        datefmt=DEFAULT_DATE_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout),
            *([RotatingFileHandler(log_file, encoding='utf-8')] if log_file else [])
        ]
    )


# 便捷函数：为项目特定模块创建logger
def get_project_logger(module_name: str, log_dir: str = 'joestock/log') -> logging.Logger:
    """
    为项目模块创建logger，自动生成日志文件路径
    
    Args:
        module_name: 模块名称（如 'web', 'crawling', 'strategy'）
        log_dir: 日志目录，默认为 'joestock/log'
    
    Returns:
        Logger实例
    
    Example:
        >>> logger = get_project_logger('web')
        >>> # 日志文件将保存到 joestock/log/web.log
    """
    log_file = f"{log_dir}/{module_name}.log"
    return setup_logger(f"joestock.{module_name}", log_file)
