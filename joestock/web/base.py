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
            # Updated query to include parent_id and ensure proper sorting by level
            # Sort by parent_id (NULL first), then by order, then by id
            rows = _database.executeSqlFetch(
                "SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by FROM system_menu WHERE is_enabled = 1 ORDER BY COALESCE(parent_id, 0), `order` ASC, id ASC"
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
                # Sort children by order after linking
                for r in rows:
                    if r[8] is not None and r[8] in menu_dict:
                        menu_dict[r[8]]['children'].append(menu_dict[r[0]])
                
                # Third pass: sort all children arrays by order
                def sort_children(menu_item):
                    if menu_item.get('children'):
                        menu_item['children'].sort(key=lambda x: (x.get('order', 0), x.get('id', 0)))
                        # Recursively sort grandchildren
                        for child in menu_item['children']:
                            sort_children(child)
                
                # Sort root menu and all children
                root_menu.sort(key=lambda x: (x.get('order', 0), x.get('id', 0)))
                for item in root_menu:
                    sort_children(item)
                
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
                
                # 尝试从 tablestructure 获取列信息
                columns = tuple()
                column_names = tuple()
                try:
                    import joestock.core.tablestructure as tbs
                    # 查找对应的表定义
                    table_def = None
                    
                    # 首先检查策略表列表（TABLE_CN_STOCK_STRATEGIES）
                    if hasattr(tbs, 'TABLE_CN_STOCK_STRATEGIES'):
                        for strategy in tbs.TABLE_CN_STOCK_STRATEGIES:
                            if isinstance(strategy, dict) and strategy.get('name') == table_name:
                                table_def = strategy
                                break
                    
                    # 如果没找到，继续查找其他表定义
                    if not table_def:
                        for key in dir(tbs):
                            if key.startswith('TABLE_') and not key.startswith('TABLE_CN_STOCK_ATTENTION'):
                                table_attr = getattr(tbs, key)
                                if isinstance(table_attr, dict) and table_attr.get('name') == table_name:
                                    table_def = table_attr
                                    break
                    
                    if table_def and 'columns' in table_def:
                        columns = tuple(table_def['columns'].keys())
                        column_names = tbs.get_field_cns(table_def['columns'])
                except Exception:
                    # 如果从 tablestructure 获取失败，尝试从数据库表获取
                    try:
                        if _database.checkTableIsExist(table_name):
                            # 从数据库表获取列名
                            col_rows = _database.executeSqlFetch(f"SHOW COLUMNS FROM `{table_name}`")
                            if col_rows:
                                columns = tuple([row[0] for row in col_rows])
                                # 如果没有中文名，使用列名本身
                                column_names = tuple([row[0] for row in col_rows])
                    except Exception:
                        pass
                
                primary_key = []
                is_realtime = bool(r[10]) if len(r) > 10 and r[10] is not None else False
                # 不再使用 order_columns，避免在前端暴露 SQL 语句
                order_by = r[12] if len(r) > 12 and r[12] is not None else None  # order_by 是第 13 列（索引 12）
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