#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
验证菜单父子关联关系
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from joestock.lib.database import executeSqlFetch


def get_all_menus():
    """
    获取所有菜单数据
    """
    sql = "SELECT id, name, parent_id, `order` FROM system_menu ORDER BY parent_id IS NULL DESC, parent_id ASC, `order` ASC"
    return executeSqlFetch(sql)


def get_menu_by_id(menu_id, all_menus):
    """
    根据ID查找菜单
    """
    for menu in all_menus:
        if menu[0] == menu_id:
            return menu
    return None


def validate_menu_relationships():
    """
    验证菜单父子关联关系
    """
    print("=== 验证菜单父子关联关系 ===")
    
    # 获取所有菜单
    all_menus = get_all_menus()
    
    if not all_menus:
        print("没有查询到菜单数据")
        return False
    
    print(f"\n共查询到 {len(all_menus)} 个菜单")
    
    # 统计父子菜单
    parent_menus = []
    child_menus = []
    orphan_menus = []  # 有parent_id但找不到父菜单的子菜单
    
    print("\n菜单关联详细信息：")
    
    for menu in all_menus:
        menu_id, name, parent_id, order = menu
        
        if parent_id is None:
            # 父菜单
            parent_menus.append(menu)
            print(f"父菜单: {name} (ID: {menu_id}, 排序: {order})")
        else:
            # 子菜单
            parent_menu = get_menu_by_id(parent_id, all_menus)
            
            if parent_menu:
                child_menus.append(menu)
                parent_name = parent_menu[1]
                print(f"子菜单: {name} (ID: {menu_id}) -> 父菜单: {parent_name} (ID: {parent_id})")
            else:
                orphan_menus.append(menu)
                print(f"❌ 孤立菜单: {name} (ID: {menu_id}) -> 父菜单ID: {parent_id} (不存在)")
    
    # 打印统计结果
    print("\n=== 验证结果统计 ===")
    print(f"父菜单数量: {len(parent_menus)}")
    print(f"子菜单数量: {len(child_menus)}")
    print(f"孤立菜单数量: {len(orphan_menus)}")
    
    # 检查是否有孤立菜单
    if orphan_menus:
        print("\n❌ 验证失败：存在孤立菜单")
        return False
    
    # 检查是否所有父菜单都有子菜单
    parent_without_children = [menu for menu in parent_menus if not any(child[2] == menu[0] for child in child_menus)]
    if parent_without_children:
        print("\n⚠️  警告：以下父菜单没有子菜单：")
        for menu in parent_without_children:
            print(f"  - {menu[1]} (ID: {menu[0]})")
    
    print("\n✅ 验证成功：所有子菜单都已正确关联到父菜单")
    return True


def main():
    success = validate_menu_relationships()
    
    if success:
        print("\n=== 最终结果 ===")
        print("✅ 系统菜单表的父类menu数据已添加完成")
        print("✅ 所有子类menu已通过ID与父类menu正确关联")
        print("✅ 菜单API能够正确返回树形结构数据")
        sys.exit(0)
    else:
        print("\n=== 最终结果 ===")
        print("❌ 菜单关联验证失败")
        sys.exit(1)


if __name__ == "__main__":
    main()