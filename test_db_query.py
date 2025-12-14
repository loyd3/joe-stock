#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import pandas as pd

# 添加项目根目录到Python路径
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# 导入数据库模块
import joestock.lib.database as mdb

# 测试代码
def test_db_query():
    code = '605123'  # 派克新材
    date = '2025-12-12'
    days = 365
    
    print(f"测试查询代码 {code} 从 {date} 往前 {days} 天的数据...")
    
    try:
        # 执行SQL查询
        sql = f"""
            SELECT s.date as date,
                   s.code as code,
                   s.name as name,
                   s.open_price as open,
                   s.high_price as high,
                   s.low_price as low,
                   s.new_price as close,
                   s.volume as volume,
                   s.deal_amount as amount,
                   s.change_rate as p_change,
                   -- 指标数据（排除重复的 date, code, name）
                   i.close as i_close,
                   i.macd, i.macds, i.macdh,
                   i.kdjk, i.kdjd, i.kdjj,
                   i.boll_ub, i.boll, i.boll_lb
            FROM `cn_stock_spot` s
            LEFT JOIN `cn_stock_indicators` i ON s.code = i.code AND s.date = i.date
            WHERE s.code = %s AND s.date <= %s
            ORDER BY s.date DESC
            LIMIT %s
        """
        
        df = pd.read_sql(sql=sql, con=mdb.engine(), params=(code, date, days))
        
        print(f"查询结果：{len(df)} 行数据")
        print(f"日期范围：从 {df['date'].min()} 到 {df['date'].max()}")
        print(f"\n数据示例：")
        print(df.head())
        
        # 检查指标数据是否存在
        print(f"\n指标数据检查：")
        print(f"MACD 列存在：{'macd' in df.columns}")
        print(f"KDJ 列存在：{'kdjk' in df.columns and 'kdjd' in df.columns and 'kdjj' in df.columns}")
        print(f"BOLL 列存在：{'boll_ub' in df.columns and 'boll' in df.columns and 'boll_lb' in df.columns}")
        
        # 检查是否有指标数据
        if 'macd' in df.columns:
            print(f"MACD 非空值数量：{df['macd'].notnull().sum()}")
        
    except Exception as e:
        print(f"查询失败：{e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_db_query()
