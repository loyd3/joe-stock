#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自定义异常类
提供项目专用的异常类型，便于错误处理和调试
"""


class JoestockBaseException(Exception):
    """项目基础异常类"""
    
    def __init__(self, message: str, error_code: str = None, details: dict = None):
        """
        初始化异常
        
        Args:
            message: 错误消息
            error_code: 错误代码（可选）
            details: 详细信息字典（可选）
        """
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)
    
    def __str__(self) -> str:
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message
    
    def to_dict(self) -> dict:
        """将异常转换为字典格式"""
        return {
            'error': self.__class__.__name__,
            'message': self.message,
            'error_code': self.error_code,
            'details': self.details
        }


class DatabaseError(JoestockBaseException):
    """数据库操作异常"""
    pass


class DatabaseConnectionError(DatabaseError):
    """数据库连接异常"""
    pass


class DatabaseQueryError(DatabaseError):
    """数据库查询异常"""
    pass


class DataValidationError(JoestockBaseException):
    """数据验证异常"""
    pass


class StrategyError(JoestockBaseException):
    """策略执行异常"""
    pass


class CrawlingError(JoestockBaseException):
    """数据抓取异常"""
    pass


class ConfigurationError(JoestockBaseException):
    """配置错误异常"""
    pass


class HTTPRequestError(JoestockBaseException):
    """HTTP请求异常"""
    pass


class DataProcessingError(JoestockBaseException):
    """数据处理异常"""
    pass
