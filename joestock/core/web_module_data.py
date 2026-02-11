#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
Web模块数据配置类

文件作用：
定义了一个数据类 web_module_data，用于封装Web模块的配置信息。
它是一个轻量级的数据容器，用于描述前端页面中各个数据模块的元数据。

主要属性说明：
- mode: 模式类型，"query"（查询模式）或 "editor"（编辑模式）
- type: 模块分类，如"股票基本数据"、"股票指标数据"等
- ico: 图标样式，使用Font Awesome图标类名
- name: 模块显示名称（中文）
- table_name: 对应的数据库表名
- columns: 表格列定义（字段名列表）
- column_names: 列的中文名称列表
- primary_key: 主键字段列表
- is_realtime: 是否为实时数据
- order_by: SQL排序规则
- url: 数据接口URL

在项目中的使用：
1. 默认配置定义：在 singleton_stock_web_module_data.py 中定义所有Web模块的默认配置
2. 动态加载机制：在 base.py 中实现数据库优先的配置加载机制
3. 数据查询处理：在 dataTableHandler.py 中使用 web_module_data 构建SQL查询
4. 左侧菜单渲染：在 left_menu.html 模板中使用 web_module_data 对象渲染菜单

工作流程：
1. 系统启动 → 加载左侧菜单配置
2. 用户点击菜单 → 根据菜单项的 table_name 获取对应的 web_module_data 对象
3. 前端渲染 → 使用 web_module_data 的属性（名称、图标、URL等）渲染页面
4. 数据查询 → 使用 columns 和 order_by 属性构建SQL查询
5. 数据展示 → 使用 column_names 显示列标题

设计优势：
- 配置与代码分离：通过数据库配置实现动态菜单管理
- 兜底机制：数据库配置失败时自动回退到硬编码配置
- 安全性：避免在前端暴露完整的SQL语句
- 可扩展性：易于添加新的数据模块
"""

__author__ = 'joe '
__date__ = '2023/5/11 '


class web_module_data:
    def __init__(self, mode, type, ico, name, table_name, columns, column_names, primary_key, is_realtime, order_by=None):
        self.mode = mode  # 模式，query，editor 查询和编辑模式
        self.type = type
        self.ico = ico
        self.name = name
        self.table_name = table_name
        self.columns = columns
        self.column_names = column_names
        self.primary_key = primary_key
        self.is_realtime = is_realtime
        self.order_by = order_by
        # 不再使用 order_columns，避免在前端暴露 SQL 语句
        self.url = f"/joestock/data?table_name={self.table_name}"
