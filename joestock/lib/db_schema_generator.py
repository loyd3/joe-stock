#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据库表结构生成工具
根据表结构定义生成SQL建表语句
"""

import logging
from sqlalchemy import DATE, NVARCHAR, FLOAT, BIGINT, SmallInteger, DATETIME
from sqlalchemy.dialects.mysql import BIT
import joestock.core.tablestructure as tbs

__author__ = 'joe '
__date__ = '2023/3/10 '


def get_sql_type(col_type):
    """将SQLAlchemy类型转换为MySQL类型"""
    if col_type == DATE:
        return "DATE"
    elif col_type == DATETIME:
        return "DATETIME"
    elif col_type == FLOAT:
        return "DOUBLE"
    elif col_type == BIGINT:
        return "BIGINT"
    elif col_type == SmallInteger:
        return "SMALLINT"
    elif col_type == BIT:
        return "BIT"
    elif isinstance(col_type, type) and issubclass(col_type, NVARCHAR):
        # 处理 NVARCHAR(length)
        length = getattr(col_type, 'length', 255)
        return f"VARCHAR({length})"
    else:
        return "VARCHAR(255)"


def generate_create_table_sql(table_def, primary_keys=None, indexes=None):
    """
    生成CREATE TABLE SQL语句
    
    Args:
        table_def: 表定义字典，包含 'name' 和 'columns'
        primary_keys: 主键字段列表，如 ["`date`", "`code`"]
        indexes: 索引字典，如 {"idx_code": "`code`", "idx_date": "`date`"}
    
    Returns:
        CREATE TABLE SQL语句
    """
    table_name = table_def['name']
    columns = table_def['columns']
    
    sql_parts = [f"CREATE TABLE IF NOT EXISTS `{table_name}` ("]
    
    # 生成列定义
    col_defs = []
    for col_name, col_info in columns.items():
        col_type = col_info.get('type')
        sql_type = get_sql_type(col_type)
        
        # 构建列定义
        col_def = f"  `{col_name}` {sql_type}"
        
        # 添加字符集（对于VARCHAR类型）
        if 'VARCHAR' in sql_type:
            col_def += " CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
        
        col_defs.append(col_def)
    
    sql_parts.append(",\n".join(col_defs))
    
    # 添加主键
    if primary_keys:
        if isinstance(primary_keys, str):
            # 如果是字符串，直接使用
            sql_parts.append(f",\n  PRIMARY KEY ({primary_keys}) USING BTREE")
        elif isinstance(primary_keys, list):
            # 如果是列表，组合成字符串
            pk_str = ", ".join([f"`{pk}`" if not pk.startswith("`") else pk for pk in primary_keys])
            sql_parts.append(f",\n  PRIMARY KEY ({pk_str}) USING BTREE")
    
    sql_parts.append("\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;")
    
    # 生成索引SQL
    index_sqls = []
    if indexes:
        for idx_name, idx_cols in indexes.items():
            if isinstance(idx_cols, str):
                idx_cols_str = idx_cols
            elif isinstance(idx_cols, list):
                idx_cols_str = ", ".join([f"`{col}`" if not col.startswith("`") else col for col in idx_cols])
            else:
                continue
            index_sqls.append(f"CREATE INDEX `{idx_name}` ON `{table_name}` ({idx_cols_str}) USING BTREE;")
    
    create_sql = "\n".join(sql_parts)
    
    if index_sqls:
        return create_sql + "\n" + "\n".join(index_sqls)
    return create_sql


def generate_all_tables_sql():
    """生成所有表的建表SQL语句"""
    sql_statements = []
    
    # 1. 我的关注表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_ATTENTION,
        primary_keys="`code`",
        indexes={"INIX_DATETIME": "`datetime`"}
    ))
    
    # 2. 每日股票数据表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_SPOT,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 3. 基本面选股表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_SPOT_BUY,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 4. 每日ETF数据表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_ETF_SPOT,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 5. 股票资金流向表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_FUND_FLOW,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 6. 行业资金流向表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY,
        primary_keys="`date`, `name`",
        indexes={"idx_date": "`date`", "idx_name": "`name`"}
    ))
    
    # 7. 概念资金流向表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT,
        primary_keys="`date`, `name`",
        indexes={"idx_date": "`date`", "idx_name": "`name`"}
    ))
    
    # 8. 股票分红配送表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_BONUS,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 9. 股票龙虎榜表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_TOP,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 10. 股票大宗交易表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_BLOCKTRADE,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 11. 股票外键表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_FOREIGN_KEY,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 12. 股票指标数据表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_INDICATORS,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 13. 股票指标买入表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_INDICATORS_BUY,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 14. 股票指标卖出表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_INDICATORS_SELL,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 15. 股票K线形态表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_KLINE_PATTERN,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 16. 股票回测数据表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CN_STOCK_BACKTEST_DATA,
        primary_keys="`date`, `code`",
        indexes={"idx_date": "`date`", "idx_code": "`code`"}
    ))
    
    # 17. 策略选股表（11个策略）
    for strategy in tbs.TABLE_CN_STOCK_STRATEGIES:
        sql_statements.append(generate_create_table_sql(
            {'name': strategy['name'], 'columns': strategy['columns']},
            primary_keys="`date`, `code`",
            indexes={"idx_date": "`date`", "idx_code": "`code`"}
        ))
    
    # 18. 聊天对话表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CHAT_CONVERSATION,
        primary_keys="`id`",
        indexes={"idx_user_id": "`user_id`", "idx_updated_at": "`updated_at`"}
    ))
    
    # 19. 聊天消息表
    sql_statements.append(generate_create_table_sql(
        tbs.TABLE_CHAT_MESSAGE,
        primary_keys="`id`",
        indexes={"idx_conversation_id": "`conversation_id`", "idx_timestamp": "`timestamp`"}
    ))
    
    return "\n\n".join(sql_statements)


if __name__ == '__main__':
    # 测试：生成所有表的SQL
    all_sql = generate_all_tables_sql()
    print(all_sql)

