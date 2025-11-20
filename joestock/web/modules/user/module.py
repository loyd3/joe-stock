#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
用户模块
"""

from typing import List
from ..base import BaseModule, ModuleRoute
from .handlers.account_handler import AccountHandler, LoginHandler, LogoutHandler, ChangePasswordHandler, AccountStatsHandler


class UserModule(BaseModule):
    """用户模块"""
    
    def __init__(self):
        super().__init__(
            module_id='user',
            module_name='用户中心',
            module_path='/joestock/user'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """获取用户模块的所有路由"""
        return [
            # 账户管理
            ModuleRoute(r"/joestock/api/account", AccountHandler),
            ModuleRoute(r"/joestock/api/account/login", LoginHandler),
            ModuleRoute(r"/joestock/api/account/logout", LogoutHandler),
            ModuleRoute(r"/joestock/api/account/change-password", ChangePasswordHandler),
            ModuleRoute(r"/joestock/api/account/stats", AccountStatsHandler),
        ]

