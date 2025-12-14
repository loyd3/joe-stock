#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库连接和表结构
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from joestock.lib.database import get_connection, executeSql
from joestock.core.tablestructure import TABLE_CN_STOCK_SPOT, TABLE_CN_STOCK_INDICATORS

def check_database():
    """检查数据库连接和表结构"""
    print("开始检查数据库...")
    
    # 检查数据库连接
    conn = get_connection()
    if conn is None:
        print("ERROR: 无法连接到数据库")
        return False
    print("SUCCESS: 数据库连接成功")
    
    try:
        with conn.cursor() as db:
            # 检查 cn_stock_spot 表是否存在
            db.execute("SHOW TABLES LIKE 'cn_stock_spot'")
            result = db.fetchall()
            if result:
                print("SUCCESS: cn_stock_spot 表存在")
                
                # 检查表结构
                db.execute("DESCRIBE cn_stock_spot")
                columns = db.fetchall()
                print(f"cn_stock_spot 表包含 {len(columns)} 个字段")
                
                # 检查是否有数据
                db.execute("SELECT COUNT(*) FROM cn_stock_spot")
                count = db.fetchone()[0]
                print(f"cn_stock_spot 表有 {count} 条数据")
                
                # 检查是否有 600000 的数据
                db.execute("SELECT * FROM cn_stock_spot WHERE code = %s LIMIT 5", ("600000",))
                data = db.fetchall()
                if data:
                    print(f"SUCCESS: 找到 600000 的数据，共 {len(data)} 条")
                    print("最新数据:", data[0])
                else:
                    print("ERROR: 没有找到 600000 的数据")
            else:
                print("ERROR: cn_stock_spot 表不存在")
                
            # 检查 cn_stock_indicators 表是否存在
            db.execute("SHOW TABLES LIKE 'cn_stock_indicators'")
            result = db.fetchall()
            if result:
                print("SUCCESS: cn_stock_indicators 表存在")
                
                # 检查是否有数据
                db.execute("SELECT COUNT(*) FROM cn_stock_indicators")
                count = db.fetchone()[0]
                print(f"cn_stock_indicators 表有 {count} 条数据")
            else:
                print("ERROR: cn_stock_indicators 表不存在")
            
            # 检查 cn_stock_detail 表是否存在
            db.execute("SHOW TABLES LIKE 'cn_stock_detail'")
            result = db.fetchall()
            if result:
                print("SUCCESS: cn_stock_detail 表存在")
            else:
                print("ERROR: cn_stock_detail 表不存在")
                print("需要创建 cn_stock_detail 表")
                
    except Exception as e:
        print(f"ERROR: 执行数据库操作时出错: {e}")
        return False
    finally:
        conn.close()
    
    return True

if __name__ == "__main__":
    check_database()
