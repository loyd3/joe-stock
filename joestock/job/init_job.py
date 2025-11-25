#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
数据库初始化脚本
创建数据库和所有表结构
"""

import logging
import pymysql
import os.path
import sys

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
import joestock.lib.database as mdb

__author__ = 'joe '
__date__ = '2023/3/10 '


# 创建新数据库。
def create_new_database():
    """创建数据库"""
    _MYSQL_CONN_DBAPI = mdb.MYSQL_CONN_DBAPI.copy()
    _MYSQL_CONN_DBAPI['database'] = "mysql"
    try:
        with pymysql.connect(**_MYSQL_CONN_DBAPI) as conn:
            with conn.cursor() as db:
                create_sql = f"CREATE DATABASE IF NOT EXISTS `{mdb.db_database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
                db.execute(create_sql)
                logging.info(f"数据库 {mdb.db_database} 创建成功")
    except Exception as e:
        logging.error(f"init_job.create_new_database处理异常：{e}")


# 从SQL文件创建所有表
def create_all_tables_from_sql():
    """从SQL文件创建所有表"""
    sql_file = os.path.join(cpath, 'database', 'init_database.sql')
    
    if not os.path.exists(sql_file):
        logging.warning(f"SQL文件不存在: {sql_file}，将使用Python代码创建基础表")
        create_new_base_table()
        return
    
    try:
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 分割SQL语句（以分号和换行分隔）
        statements = []
        current_statement = ""
        
        for line in sql_content.split('\n'):
            line = line.strip()
            # 跳过注释和空行
            if not line or line.startswith('--') or line.startswith('USE'):
                continue
            
            current_statement += line + " "
            
            if line.endswith(';'):
                statements.append(current_statement.strip())
                current_statement = ""
        
        # 执行所有SQL语句
        with pymysql.connect(**mdb.MYSQL_CONN_DBAPI) as conn:
            with conn.cursor() as db:
                for statement in statements:
                    if statement:
                        try:
                            db.execute(statement)
                            logging.debug(f"执行SQL成功: {statement[:50]}...")
                        except Exception as e:
                            # 如果表已存在，忽略错误
                            if "already exists" in str(e).lower() or "Duplicate" in str(e):
                                logging.debug(f"表已存在，跳过: {statement[:50]}...")
                            else:
                                logging.warning(f"执行SQL失败: {statement[:50]}... 错误: {e}")
                
                conn.commit()
                logging.info("所有表创建完成")
    
    except Exception as e:
        logging.error(f"从SQL文件创建表失败: {e}，将使用Python代码创建基础表")
        create_new_base_table()


# 创建基础表（兼容旧版本）
def create_new_base_table():
    """创建基础表（兼容旧版本）"""
    try:
        with pymysql.connect(**mdb.MYSQL_CONN_DBAPI) as conn:
            with conn.cursor() as db:
                create_table_sql = """CREATE TABLE IF NOT EXISTS `cn_stock_attention` (
                                      `datetime` datetime(0) NULL DEFAULT NULL, 
                                      `code` varchar(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
                                      PRIMARY KEY (`code`) USING BTREE,
                                      INDEX `INIX_DATETIME`(`datetime`) USING BTREE
                                      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;"""
                db.execute(create_table_sql)
                logging.info("基础表 cn_stock_attention 创建成功")
    except Exception as e:
        logging.error(f"创建基础表失败: {e}")


def check_database():
    """检查数据库连接"""
    try:
        with pymysql.connect(**mdb.MYSQL_CONN_DBAPI) as conn:
            with conn.cursor() as db:
                db.execute("SELECT 1")
                logging.info("数据库连接正常")
                return True
    except Exception as e:
        logging.error(f"数据库连接失败: {e}")
        return False


def main():
    """主函数：初始化数据库和表"""
    logging.info("开始初始化数据库...")
    
    # 检查数据库连接
    if not check_database():
        logging.info("数据库不存在，开始创建数据库...")
        create_new_database()
    
    # 创建所有表
    logging.info("开始创建所有表...")
    create_all_tables_from_sql()
    
    logging.info("数据库初始化完成！")


# main函数入口
if __name__ == '__main__':
    main()
