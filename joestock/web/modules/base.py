#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
模块基类和接口定义
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Any, Optional


class ModuleRoute:
    """模块路由定义"""
    
    def __init__(self, pattern: str, handler_class: Any, kwargs: Optional[dict] = None):
        """
        初始化路由
        
        Args:
            pattern: 路由模式（正则表达式）
            handler_class: Handler 类
            kwargs: 传递给 handler 的额外参数
        """
        self.pattern = pattern
        self.handler_class = handler_class
        self.kwargs = kwargs or {}


class BaseModule(ABC):
    """模块基类"""
    
    def __init__(self, module_id: str, module_name: str, module_path: str):
        """
        初始化模块
        
        Args:
            module_id: 模块唯一标识
            module_name: 模块显示名称
            module_path: 模块路径前缀
        """
        self.module_id = module_id
        self.module_name = module_name
        self.module_path = module_path
    
    @abstractmethod
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取模块的所有路由
        
        Returns:
            路由列表
        """
        pass
    
    def get_module_info(self) -> dict:
        """
        获取模块信息
        
        Returns:
            模块信息字典
        """
        return {
            'id': self.module_id,
            'name': self.module_name,
            'path': self.module_path
        }

