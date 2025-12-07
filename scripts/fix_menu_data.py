#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
修复系统菜单数据中的问题：
1. 删除重复的父菜单
2. 确保所有子菜单都正确关联到对应的父菜单
"""

import sys
sys.path.append('/Users/loyd/Desktop/projects/joe-stock')

from joestock.lib import database


def main():
    print("=== 修复系统菜单数据 ===")
    
    # 1. 首先查看当前的父菜单情况
    print("\n1. 当前父菜单情况：")
    parent_sql = "SELECT id, name, `order` FROM system_menu WHERE url IS NULL ORDER BY `order` ASC"
    parent_results = database.executeSqlFetch(parent_sql)
    
    if not parent_results:
        print("没有查询到父菜单")
        return
    
    # 按名称分组父菜单
    parent_by_name = {}
    for row in parent_results:
        parent_id, name, order_num = row
        if name not in parent_by_name:
            parent_by_name[name] = []
        parent_by_name[name].append((parent_id, order_num))
    
    # 2. 删除重复的父菜单（保留最小的ID）
    print("\n2. 清理重复的父菜单：")
    for name, parents in parent_by_name.items():
        if len(parents) > 1:
            print(f"\n发现重复父菜单: {name} - {len(parents)}个实例")
            
            # 按ID排序，保留最小的ID
            parents.sort()
            keep_id = parents[0][0]
            delete_ids = [pid for pid, _ in parents[1:]]
            
            print(f"  保留ID: {keep_id}")
            print(f"  删除ID: {delete_ids}")
            
            # 删除重复的父菜单
            for delete_id in delete_ids:
                delete_sql = "DELETE FROM system_menu WHERE id = %s"
                if database.executeSql(delete_sql, (delete_id,)):
                    print(f"    成功删除ID: {delete_id}")
                else:
                    print(f"    删除ID: {delete_id}失败")
    
    # 3. 获取最新的父菜单列表
    parent_results = database.executeSqlFetch(parent_sql)
    parent_by_name = {}
    for row in parent_results:
        parent_id, name, order_num = row
        parent_by_name[name] = parent_id
    
    print(f"\n3. 清理后的父菜单列表：")
    for name, parent_id in parent_by_name.items():
        print(f"  名称: {name}, ID: {parent_id}")
    
    # 4. 为子菜单设置正确的父ID
    print("\n4. 关联子菜单到父菜单：")
    
    # 定义子菜单到父菜单的映射关系
    menu_mapping = {
        "股票基本数据": [
            "股票基本数据",
            "股票行情数据"
        ],
        "股票指标数据": [
            "股票指标数据"
        ],
        "股票K线形态": [
            "股票K线形态",
            "看跌吞没",
            "看涨吞没",
            "多方炮",
            "三只乌鸦",
            "上升三法",
            "下降三法",
            "红三兵"
        ],
        "股票策略数据": [
            "股票策略数据",
            "放量上涨",
            "均线多头",
            "停机坪",
            "回踩年线",
            "突破平台",
            "无大幅回撤",
            "海龟交易法则",
            "高而窄的旗形",
            "放量跌停",
            "低ATR成长",
            "N型低吸模式"
        ],
        "系统管理": [
            "数据管理"
        ],
        "AI智能分析": [
            "AI 智能分析"
        ]
    }
    
    # 处理每个父菜单
    for parent_name, child_names in menu_mapping.items():
        if parent_name not in parent_by_name:
            print(f"  警告: 父菜单 '{parent_name}' 不存在")
            continue
            
        parent_id = parent_by_name[parent_name]
        print(f"\n  父菜单: {parent_name} (ID: {parent_id})")
        
        for child_name in child_names:
            # 更新子菜单的parent_id
            update_sql = "UPDATE system_menu SET parent_id = %s WHERE name = %s AND url IS NOT NULL"
            if database.executeSql(update_sql, (parent_id, child_name)):
                # 查询受影响的行数
                check_sql = "SELECT id FROM system_menu WHERE name = %s AND parent_id = %s"
                result = database.executeSqlFetch(check_sql, (child_name, parent_id))
                if result:
                    child_id = result[0][0]
                    print(f"    成功关联子菜单: {child_name} (ID: {child_id}) -> 父ID: {parent_id}")
                else:
                    print(f"    子菜单: {child_name} 未找到")
            else:
                print(f"    关联子菜单: {child_name} 失败")
    
    print("\n=== 修复完成 ===")


if __name__ == "__main__":
    main()