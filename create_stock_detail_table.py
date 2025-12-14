#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建 cn_stock_detail 表
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from joestock.lib.database import get_connection

def create_cn_stock_detail_table():
    """创建 cn_stock_detail 表"""
    print("开始创建 cn_stock_detail 表...")
    
    # 检查数据库连接
    conn = get_connection()
    if conn is None:
        print("ERROR: 无法连接到数据库")
        return False
    
    try:
        with conn.cursor() as db:
            # 创建表的 SQL 语句
            create_table_sql = """
            CREATE TABLE IF NOT EXISTS `cn_stock_detail` (
              `code` VARCHAR(6) NOT NULL COMMENT '股票代码',
              `name` VARCHAR(20) DEFAULT NULL COMMENT '股票名称',
              `date` DATE NOT NULL COMMENT '数据日期',
              `basic_info` JSON DEFAULT NULL COMMENT '基本信息',
              `indicators_info` JSON DEFAULT NULL COMMENT '指标信息',
              `kline_info` JSON DEFAULT NULL COMMENT 'K线信息',
              `related_info` JSON DEFAULT NULL COMMENT '相关信息',
              `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
              `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
              PRIMARY KEY (`code`, `date`) USING BTREE,
              KEY `idx_date` (`date`) USING BTREE,
              KEY `idx_code` (`code`) USING BTREE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='股票详情数据'
            """
            
            # 执行创建表的 SQL
            db.execute(create_table_sql)
            conn.commit()
            print("SUCCESS: cn_stock_detail 表创建成功")
            
            # 检查是否创建成功
            db.execute("SHOW TABLES LIKE 'cn_stock_detail'")
            result = db.fetchall()
            if result:
                print("SUCCESS: 确认 cn_stock_detail 表已存在")
                db.execute("DESCRIBE cn_stock_detail")
                columns = db.fetchall()
                print(f"cn_stock_detail 表包含 {len(columns)} 个字段")
                for col in columns:
                    print(f"  {col[0]}: {col[1]}")
            else:
                print("ERROR: cn_stock_detail 表创建失败")
                
    except Exception as e:
        print(f"ERROR: 创建表时出错: {e}")
        return False
    finally:
        conn.close()
    
    return True

def check_available_stocks():
    """检查数据库中有哪些股票代码"""
    print("\n开始检查数据库中的股票代码...")
    
    # 检查数据库连接
    conn = get_connection()
    if conn is None:
        print("ERROR: 无法连接到数据库")
        return False
    
    try:
        with conn.cursor() as db:
            # 获取前10个股票代码
            db.execute("SELECT DISTINCT code FROM cn_stock_spot ORDER BY code LIMIT 10")
            codes = db.fetchall()
            if codes:
                print(f"数据库中有以下股票代码 (前10个):")
                for code in codes:
                    print(f"  - {code[0]}")
            else:
                print("ERROR: 数据库中没有股票数据")
                
    except Exception as e:
        print(f"ERROR: 查询股票代码时出错: {e}")
        return False
    finally:
        conn.close()
    
    return True

if __name__ == "__main__":
    create_cn_stock_detail_table()
    check_available_stocks()
