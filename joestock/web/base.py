#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
import tornado.web
import joestock.core.singleton_stock_web_module_data as sswmd
import joestock.core.web_module_data as wmd
from joestock.lib import database as _database

__author__ = 'joe '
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
        self.current_url = url
        # Try to load menu entries from DB and build lightweight web_module_data objects.
        self.leftMenuList = []
        try:
            if _database.checkTableIsExist('system_menu'):
                rows = _database.executeSqlFetch(
                    "SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by FROM system_menu WHERE is_enabled=1 ORDER BY `order` ASC, id ASC"
                )
                if rows:
                    for r in rows:
                        table_name = r[5]
                        name = r[2]
                        mode = "query"
                        type_ = r[1]
                        ico = r[4]
                        columns = tuple()
                        column_names = tuple()
                        primary_key = []
                        is_realtime = bool(r[9]) if r[9] is not None else False
                        order_by = r[11]
                        wm = wmd.web_module_data(mode=mode, type=type_, ico=ico, name=name,
                                                 table_name=table_name, columns=columns,
                                                 column_names=column_names, primary_key=primary_key,
                                                 is_realtime=is_realtime, order_by=order_by)
                        if r[3]:
                            wm.url = r[3]
                        self.leftMenuList.append(wm)
                    return
        except Exception:
            pass

        # Fallback to in-code generation
        self.leftMenuList = sswmd.stock_web_module_data().get_data_list()


# 获得左菜单。
def GetLeftMenu(url):
    return LeftMenu(url)


def SerializeLeftMenu(left_menu):
    # Try to load menu from `system_menu` DB table. If table missing or error,
    # fallback to the previous in-code generation.
    serialized = []
    try:
        if _database.checkTableIsExist('system_menu'):
            # Updated query to include parent_id
            rows = _database.executeSqlFetch(
                "SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by FROM system_menu ORDER BY `order` ASC, id ASC"
            )
            if rows:
                # Create a dictionary to map menu items by ID for easy parent-child linking
                menu_dict = {}
                root_menu = []
                
                # First pass: create all menu items and store in dictionary
                for r in rows:
                    # rows are tuples from executeSqlFetch; map by index
                    # fetch column order from the SELECT above
                    mapped = {
                        'id': r[0],
                        'type': r[1],
                        'icon': r[4],
                        'name': r[2],
                        'url': r[3],
                        'tableName': r[5],
                        'spaPath': r[6],
                        'order': r[7],
                        'parentId': r[8],  # Add parent_id field
                        'children': [],     # Initialize children array
                        'columns': [],
                        'columnNames': [],
                        'isRealtime': bool(r[10]) if r[10] is not None else False,
                        'orderBy': r[12],
                        'isEnabled': bool(r[9]) if r[9] is not None else False
                    }
                    menu_dict[r[0]] = mapped
                    
                    # If no parent_id, it's a root menu item
                    if r[8] is None:
                        root_menu.append(mapped)
                
                # Second pass: link child menu items to their parents
                for r in rows:
                    if r[8] is not None and r[8] in menu_dict:
                        menu_dict[r[8]]['children'].append(menu_dict[r[0]])
                
                return root_menu
    except Exception:
        # fallback to in-code generation
        pass

    # Fallback: previous behavior (generate from singleton)
    for idx, module in enumerate(left_menu.leftMenuList):
        columns = list(module.columns) if module.columns else []
        column_names = list(module.column_names) if module.column_names else []
        spa_path = None
        if module.table_name:
            if module.table_name == "data_management":
                spa_path = "/management"
            elif columns:
                spa_path = f"/data/{module.table_name}"
        serialized.append({
            "id": -idx - 1,  # Negative ID for fallback menu items
            "isEnabled": True,
            "type": module.type,
            "icon": module.ico,
            "name": module.name,
            "url": getattr(module, "url", f"/joestock/data?table_name={module.table_name}"),
            "tableName": module.table_name,
            "spaPath": spa_path,
            "columns": columns,
            "columnNames": column_names,
            "isRealtime": module.is_realtime,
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
        "orderBy": None
    })
    
    # 注意：AI 配置管理入口已移至右上角设置按钮，不再在侧边栏菜单中显示
    
    return serialized


def GetWebModuleData(name):
    """Return a web_module_data-like object for `name`.

    Tries to read from `system_menu.table_name` first; falls back to the in-code singleton.
    Raises KeyError if the entry is not found.
    """
    # Try DB first
    try:
        if _database.checkTableIsExist('system_menu'):
            rows = _database.executeSqlFetch(
                "SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by FROM system_menu WHERE table_name=%s LIMIT 1",
                (name,)
            )
            if rows and len(rows) > 0:
                r = rows[0]
                mode = "query"
                type_ = r[1]
                ico = r[4]
                display_name = r[2]
                table_name = r[5]
                columns = tuple()
                column_names = tuple()
                primary_key = []
                is_realtime = bool(r[9]) if r[9] is not None else False
                order_by = r[11]
                wm = wmd.web_module_data(mode=mode, type=type_, ico=ico, name=display_name,
                                         table_name=table_name, columns=columns,
                                         column_names=column_names, primary_key=primary_key,
                                         is_realtime=is_realtime, order_by=order_by)
                if r[3]:
                    wm.url = r[3]
                return wm
    except Exception:
        pass

    # Fallback to singleton
    try:
        return sswmd.stock_web_module_data().get_data(name)
    except Exception:
        raise KeyError(name)