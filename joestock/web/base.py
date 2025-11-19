#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
import tornado.web
import joestock.core.singleton_stock_web_module_data as sswmd

__author__ = 'myh '
__date__ = '2023/3/10 '


# 基础handler，主要负责检查mysql的数据库链接。
class BaseHandler(tornado.web.RequestHandler, ABC):
    @property
    def db(self):
        try:
            # check every time。
            self.application.db.query("SELECT 1 ")
        except Exception as e:
            print(e)
            self.application.db.reconnect()
        return self.application.db


class LeftMenu:
    def __init__(self, url):
        self.leftMenuList = sswmd.stock_web_module_data().get_data_list()
        self.current_url = url


# 获得左菜单。
def GetLeftMenu(url):
    return LeftMenu(url)


def SerializeLeftMenu(left_menu):
    serialized = []
    for module in left_menu.leftMenuList:
        columns = list(module.columns) if module.columns else []
        column_names = list(module.column_names) if module.column_names else []
        spa_path = None
        if module.table_name:
            if module.table_name == "data_management":
                spa_path = "/management"
            elif columns:
                spa_path = f"/data/{module.table_name}"
        serialized.append({
            "type": module.type,
            "icon": module.ico,
            "name": module.name,
            "url": getattr(module, "url", f"/joestock/data?table_name={module.table_name}"),
            "tableName": module.table_name,
            "spaPath": spa_path,
            "columns": columns,
            "columnNames": column_names,
            "isRealtime": module.is_realtime,
            "orderColumns": module.order_columns,
            "orderBy": module.order_by
        })
    
    # 添加 AI 分析菜单项
    serialized.append({
        "type": "AI分析",
        "icon": "fa fa-magic",
        "name": "AI 智能分析",
        "url": "/joestock/ai-analysis",
        "tableName": None,
        "spaPath": "/ai-analysis",
        "columns": [],
        "columnNames": [],
        "isRealtime": False,
        "orderColumns": None,
        "orderBy": None
    })
    
    # 注意：AI 配置管理入口已移至右上角设置按钮，不再在侧边栏菜单中显示
    
    return serialized