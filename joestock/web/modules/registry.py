#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
模块注册表
管理所有已注册的模块
"""

from typing import List, Dict, Optional
from .base import BaseModule, ModuleRoute


class ModuleRegistry:
    """
    模块注册表（单例模式）
    
    管理系统中所有已注册的模块，提供模块的注册、查询和路由获取功能
    """
    
    _instance = None
    _modules: Dict[str, BaseModule] = {}
    
    def __new__(cls):
        """
        单例模式实现
        
        Returns:
            模块注册表实例
        """
        if cls._instance is None:
            cls._instance = super(ModuleRegistry, cls).__new__(cls)
        return cls._instance
    
    def register(self, module: BaseModule):
        """
        注册模块
        
        Args:
            module: 模块实例
        """
        if module.module_id in self._modules:
            import logging
            logging.warning(f"Module {module.module_id} already registered, replacing...")
        self._modules[module.module_id] = module
    
    def unregister(self, module_id: str) -> bool:
        """
        取消注册模块
        
        Args:
            module_id: 模块ID
            
        Returns:
            是否成功取消注册
        """
        if module_id in self._modules:
            del self._modules[module_id]
            return True
        return False
    
    def get_module(self, module_id: str) -> Optional[BaseModule]:
        """
        获取模块
        
        Args:
            module_id: 模块ID
            
        Returns:
            模块实例，如果不存在返回 None
        """
        return self._modules.get(module_id)
    
    def get_all_modules(self) -> List[BaseModule]:
        """
        获取所有已注册的模块
        
        Returns:
            模块列表
        """
        return list(self._modules.values())
    
    def get_all_routes(self) -> List[ModuleRoute]:
        """
        获取所有模块的路由
        
        Returns:
            路由列表
        """
        routes = []
        for module in self._modules.values():
            routes.extend(module.get_routes())
        return routes
    
    def clear(self):
        """
        清空所有注册的模块
        
        注意：此操作会移除所有已注册的模块，通常用于测试或重置场景
        """
        self._modules.clear()


# 全局注册表实例（单例）
registry = ModuleRegistry()

