#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
检查菜单API返回的树形结构
"""

import requests
import json


def print_menu_tree(menu_list, indent=0):
    """
    递归打印菜单树形结构
    """
    for menu in menu_list:
        # 只打印父菜单和其子菜单
        if menu.get('parentId') is None:
            print(' ' * indent + f"└─ {menu['name']} (ID: {menu['id']}, 排序: {menu['order']})")
            
            # 如果有子菜单，递归打印
            if menu.get('children'):
                print_menu_children(menu['children'], indent + 2)


def print_menu_children(children, indent=0):
    """
    打印子菜单
    """
    for child in children:
        print(' ' * indent + f"├─ {child['name']} (ID: {child['id']}, 排序: {child['order']}, URL: {child.get('url', 'N/A')})")
        
        # 如果有孙子菜单，递归打印
        if child.get('children'):
            print_menu_children(child['children'], indent + 2)


def main():
    print("=== 检查菜单API树形结构 ===")
    
    # 调用菜单API
    url = "http://localhost:9988/joestock/api/menu"
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        # 解析JSON数据
        menu_data = response.json()
        
        if not menu_data or 'status' not in menu_data or menu_data['status'] != 'success':
            print("API返回失败：")
            print(json.dumps(menu_data, indent=2, ensure_ascii=False))
            return
        
        # 获取菜单列表
        menu_list = menu_data.get('data', [])
        
        if not menu_list:
            print("没有查询到菜单数据")
            return
        
        # 打印树形结构
        print("\n菜单树形结构：")
        print_menu_tree(menu_list)
        
        # 统计菜单数量
        print("\n菜单统计：")
        parent_count = sum(1 for menu in menu_list if menu.get('parentId') is None)
        child_count = sum(1 for menu in menu_list if menu.get('parentId') is not None)
        print(f"父菜单数量：{parent_count}")
        print(f"子菜单数量：{child_count}")
        print(f"总菜单数量：{len(menu_list)}")
        
    except requests.exceptions.RequestException as e:
        print(f"API调用失败：{str(e)}")
    except json.JSONDecodeError as e:
        print(f"JSON解析失败：{str(e)}")
    except Exception as e:
        print(f"发生错误：{str(e)}")


if __name__ == "__main__":
    main()