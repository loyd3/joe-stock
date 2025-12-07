#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
检查system_menu表的菜单数据，查看父菜单和子菜单的关联情况
"""

import sys
sys.path.append('/Users/loyd/Desktop/projects/joe-stock')

from joestock.lib import database


def main():
    print("=== 检查系统菜单数据 ===")
    
    # 1. 检查所有菜单数据
    print("\n1. 所有菜单数据：")
    sql = "SELECT id, name, url, parent_id, `order` FROM system_menu ORDER BY parent_id IS NULL DESC, parent_id ASC, `order` ASC"
    results = database.executeSqlFetch(sql)
    
    if not results:
        print("没有查询到菜单数据")
        return
    
    for row in results:
        menu_id, name, url, parent_id, order_num = row
        parent_text = f"父ID: {parent_id}" if parent_id is not None else "无父菜单"
        url_text = f"URL: {url}" if url is not None else "无URL（父菜单）"
        print(f"ID: {menu_id}, 名称: {name}, {parent_text}, 排序: {order_num}, {url_text}")
    
    # 2. 检查父菜单
    print("\n2. 父菜单列表：")
    parent_sql = "SELECT id, name, `order` FROM system_menu WHERE url IS NULL ORDER BY `order` ASC"
    parent_results = database.executeSqlFetch(parent_sql)
    
    if not parent_results:
        print("没有查询到父菜单")
        return
    
    for row in parent_results:
        parent_id, name, order_num = row
        # 查询子菜单数量
        child_count_sql = "SELECT COUNT(*) FROM system_menu WHERE parent_id = %s"
        child_count = database.executeSqlFetch(child_count_sql, (parent_id,))[0][0]
        print(f"ID: {parent_id}, 名称: {name}, 排序: {order_num}, 子菜单数量: {child_count}")
    
    # 3. 检查每个父菜单下的子菜单
    print("\n3. 父菜单及其子菜单：")
    for row in parent_results:
        parent_id, parent_name, order_num = row
        print(f"\n父菜单: {parent_name} (ID: {parent_id}, 排序: {order_num})")
        
        child_sql = "SELECT id, name, url, `order` FROM system_menu WHERE parent_id = %s ORDER BY `order` ASC"
        child_results = database.executeSqlFetch(child_sql, (parent_id,))
        
        if not child_results:
            print("  └── 无子类菜单")
            continue
        
        for child_row in child_results:
            child_id, child_name, child_url, child_order = child_row
            print(f"  ├── 子菜单: {child_name} (ID: {child_id}, 排序: {child_order}, URL: {child_url})")
    
    print("\n=== 检查完成 ===")


if __name__ == "__main__":
    main()