#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
用户模块

提供用户账户管理、登录认证、权限管理等功能
"""

from typing import List
from ..base import BaseModule, ModuleRoute
from .handlers.account_handler import AccountHandler, LoginHandler, LogoutHandler, ChangePasswordHandler, AccountStatsHandler
from .handlers.permission_handler import PermissionHandler, CheckPermissionHandler


class UserModule(BaseModule):
    """
    用户模块
    
    提供以下功能：
    - 用户注册、登录、登出
    - 账户信息管理
    - 权限管理
    """
    
    def __init__(self):
        super().__init__(
            module_id='user',
            module_name='用户中心',
            module_path='/joestock/user'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """
        获取用户模块的所有路由
        
        Returns:
            路由列表，包含：
            - 账户管理API（注册、登录、登出、信息更新）
            - 权限管理API
        """
        return [
            # 账户管理
            ModuleRoute(r"/joestock/api/account", AccountHandler),
            ModuleRoute(r"/joestock/api/account/login", LoginHandler),
            ModuleRoute(r"/joestock/api/account/logout", LogoutHandler),
            ModuleRoute(r"/joestock/api/account/change-password", ChangePasswordHandler),
            ModuleRoute(r"/joestock/api/account/stats", AccountStatsHandler),
            # 权限管理
            ModuleRoute(r"/joestock/api/permission", PermissionHandler),
            ModuleRoute(r"/joestock/api/permission/check", CheckPermissionHandler),
        ]

