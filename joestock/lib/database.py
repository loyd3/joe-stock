#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import os
import datetime
import pymysql
from sqlalchemy import create_engine
from sqlalchemy.types import NVARCHAR
from sqlalchemy import inspect

# 尝试导入统一配置，如果不存在则使用旧的方式
try:
    from joestock.lib.config import config
    # 使用统一配置
    db_config = config.get_db_config()
    db_host = db_config['host']
    db_user = db_config['user']
    db_password = db_config['password']
    db_database = db_config['database']
    db_port = db_config['port']
    db_charset = db_config['charset']
    MYSQL_CONN_URL = config.get_mysql_conn_url()
except ImportError:
    # 兼容旧版本：使用环境变量获得数据库,docker -e 传递
    __author__ = 'joe '
    __date__ = '2023/3/10 '
    
    db_host = os.environ.get('db_host', os.environ.get('DB_HOST', '127.0.0.1'))
    db_user = os.environ.get('db_user', os.environ.get('DB_USER', 'root'))
    db_password = os.environ.get('db_password', os.environ.get('DB_PASSWORD', 'Lord2013'))
    db_database = os.environ.get('db_database', os.environ.get('DB_DATABASE', 'stock'))
    db_port = int(os.environ.get('db_port', os.environ.get('DB_PORT', '3306')))
    db_charset = os.environ.get('DB_CHARSET', 'utf8mb4')
    
    MYSQL_CONN_URL = "mysql+pymysql://%s:%s@%s:%s/%s?charset=%s" % (
        db_user, db_password, db_host, db_port, db_database, db_charset)

# 记录数据库连接信息（隐藏密码）
_safe_url = MYSQL_CONN_URL.split('@')[0].split('://')[0] + '://***@' + MYSQL_CONN_URL.split('@')[1] if '@' in MYSQL_CONN_URL else '***'
logging.info(f"数据库链接信息：{_safe_url}")

MYSQL_CONN_DBAPI = {'host': db_host, 'user': db_user, 'password': db_password, 'database': db_database,
                    'charset': db_charset, 'port': db_port, 'autocommit': True,
                    'connect_timeout': 10, 'read_timeout': 15, 'write_timeout': 15}

MYSQL_CONN_TORNDB = {'host': f'{db_host}:{str(db_port)}', 'user': db_user, 'password': db_password,
                     'database': db_database, 'charset': db_charset, 'max_idle_time': 3600, 'connect_timeout': 1000}


# 通过数据库链接 engine
def engine():
    return create_engine(MYSQL_CONN_URL)


def engine_to_db(to_db):
    _engine = create_engine(MYSQL_CONN_URL.replace(f'/{db_database}?', f'/{to_db}?'))
    return _engine


# DB Api -数据库连接对象connection
def get_connection(retry_count=3, retry_delay=1):
    """
    获取数据库连接，支持重试机制
    
    Args:
        retry_count: 重试次数
        retry_delay: 重试延迟（秒）
    
    Returns:
        pymysql.connection: 数据库连接对象，失败返回None
    
    Note:
        建议使用上下文管理器确保连接正确关闭：
        >>> with get_connection() as conn:
        ...     # 使用连接
        ...     pass
    """
    import time
    for attempt in range(retry_count):
        try:
            conn = pymysql.connect(**MYSQL_CONN_DBAPI)
            # 测试连接是否有效
            conn.ping(reconnect=True)
            return conn
        except Exception as e:
            if attempt < retry_count - 1:
                logging.warning(f"数据库连接失败（尝试 {attempt + 1}/{retry_count}）: {str(e)}，{retry_delay}秒后重试...")
                time.sleep(retry_delay)
            else:
                logging.error(f"数据库连接失败（已重试 {retry_count} 次）: {str(e)}", exc_info=True)
    return None


class DatabaseConnection:
    """
    数据库连接上下文管理器
    确保连接在使用后正确关闭
    
    Example:
        >>> with DatabaseConnection() as conn:
        ...     cursor = conn.cursor()
        ...     cursor.execute("SELECT 1")
        ...     result = cursor.fetchone()
    """
    
    def __init__(self, retry_count=3, retry_delay=1):
        self.retry_count = retry_count
        self.retry_delay = retry_delay
        self.conn = None
    
    def __enter__(self):
        self.conn = get_connection(self.retry_count, self.retry_delay)
        if self.conn is None:
            raise ConnectionError("无法获取数据库连接")
        return self.conn
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            try:
                self.conn.close()
            except Exception as e:
                logging.warning(f"关闭数据库连接时出错: {e}")
        return False  # 不抑制异常


# 定义通用方法函数，插入数据库表，并创建数据库主键，保证重跑数据的时候索引唯一。
def insert_db_from_df(data, table_name, cols_type, write_index, primary_keys, indexs=None):
    # 插入默认的数据库。
    insert_other_db_from_df(None, data, table_name, cols_type, write_index, primary_keys, indexs)


# 增加一个插入到其他数据库的方法。
def insert_other_db_from_df(to_db, data, table_name, cols_type, write_index, primary_keys, indexs=None):
    """
    插入数据到数据库表
    
    Args:
        to_db: 目标数据库名，None表示使用默认数据库
        data: pandas DataFrame，要插入的数据
        table_name: 表名
        cols_type: 列类型字典
        write_index: 是否写入索引
        primary_keys: 主键字段
        indexs: 索引字段
    
    Returns:
        bool: 是否成功插入
    """
    if data is None or data.empty:
        logging.warning(f"数据为空，跳过插入表 {table_name}")
        return False
    
    # 定义engine
    try:
        if to_db is None:
            engine_mysql = engine()
        else:
            engine_mysql = engine_to_db(to_db)
    except Exception as e:
        logging.error(f"创建数据库引擎失败：{table_name}表 - {str(e)}", exc_info=True)
        raise
    
    # 使用 http://docs.sqlalchemy.org/en/latest/core/reflection.html
    # 使用检查检查数据库表是否有主键。
    try:
        ipt = inspect(engine_mysql)
    except Exception as e:
        logging.error(f"检查数据库表结构失败：{table_name}表 - {str(e)}", exc_info=True)
        raise
    
    col_name_list = data.columns.tolist()
    # 如果有索引，把索引增加到varchar上面。
    if write_index:
        # 插入到第一个位置：
        col_name_list.insert(0, data.index.name)
    
    # 插入数据
    try:
        row_count = len(data)
        logging.info(f"开始插入数据到表 {table_name}，共 {row_count} 行")
        
        if cols_type is None:
            data.to_sql(name=table_name, con=engine_mysql, schema=to_db, if_exists='append',
                        index=write_index, chunksize=1000, method='multi')
        elif not cols_type:
            data.to_sql(name=table_name, con=engine_mysql, schema=to_db, if_exists='append',
                        dtype={col_name: NVARCHAR(255) for col_name in col_name_list}, 
                        index=write_index, chunksize=1000, method='multi')
        else:
            data.to_sql(name=table_name, con=engine_mysql, schema=to_db, if_exists='append',
                        dtype=cols_type, index=write_index, chunksize=1000, method='multi')
        
        logging.info(f"成功插入 {row_count} 行数据到表 {table_name}")
        return True
    except Exception as e:
        error_msg = f"插入数据到表 {table_name} 失败: {str(e)}"
        logging.error(error_msg, exc_info=True)
        # 不直接抛出异常，记录错误后继续
        return False

    # 判断是否存在主键
    try:
        pk_constraint = ipt.get_pk_constraint(table_name)
        if not pk_constraint.get('constrained_columns'):
            try:
                # 执行数据库插入数据。
                conn = get_connection()
                if conn is None:
                    logging.error(f"无法获取数据库连接，跳过创建主键：{table_name}表")
                else:
                    try:
                        with conn.cursor() as db:
                            db.execute(f'ALTER TABLE `{table_name}` ADD PRIMARY KEY ({primary_keys});')
                            logging.info(f"成功为表 {table_name} 添加主键: {primary_keys}")
                            if indexs is not None:
                                for k in indexs:
                                    db.execute(f'ALTER TABLE `{table_name}` ADD INDEX IN{k}({indexs[k]});')
                                    logging.info(f"成功为表 {table_name} 添加索引: {k}")
                        conn.commit()
                    finally:
                        conn.close()
            except Exception as e:
                # 主键可能已存在，这是正常的
                if "Duplicate key name" in str(e) or "Multiple primary key defined" in str(e):
                    logging.info(f"表 {table_name} 的主键已存在，跳过创建")
                else:
                    logging.warning(f"为表 {table_name} 创建主键/索引时出错: {str(e)}")
    except Exception as e:
        logging.warning(f"检查表 {table_name} 主键时出错: {str(e)}")


# 更新数据
def update_db_from_df(data, table_name, where):
    data = data.where(data.notnull(), None)
    update_string = f'UPDATE `{table_name}` set '
    where_string = ' where '
    cols = tuple(data.columns)
    
    # 辅助函数：将值转换为SQL字符串格式
    def format_value(value):
        """将值转换为SQL字符串格式，处理日期、字符串、None等类型"""
        if value is None:
            return None
        # 处理日期和日期时间对象
        if isinstance(value, (datetime.date, datetime.datetime)):
            return str(value)
        # 处理字符串
        if isinstance(value, str):
            return value
        # 处理其他类型（数字等）
        return value
    
    conn = get_connection()
    if conn is None:
        logging.error(f"无法获取数据库连接，更新表 {table_name} 失败")
        return
    
    try:
        with conn.cursor() as db:
            try:
                for row in data.values:
                    sql = update_string
                    sql_where = where_string
                    for index, col in enumerate(cols):
                        formatted_value = format_value(row[index])
                        if col in where:
                            if len(sql_where) == len(where_string):
                                if formatted_value is None:
                                    sql_where = f'''{sql_where}`{col}` IS NULL '''
                                elif isinstance(formatted_value, str):
                                    sql_where = f'''{sql_where}`{col}` = '{formatted_value}' '''
                                else:
                                    sql_where = f'''{sql_where}`{col}` = {formatted_value} '''
                            else:
                                if formatted_value is None:
                                    sql_where = f'''{sql_where} and `{col}` IS NULL '''
                                elif isinstance(formatted_value, str):
                                    sql_where = f'''{sql_where} and `{col}` = '{formatted_value}' '''
                                else:
                                    sql_where = f'''{sql_where} and `{col}` = {formatted_value} '''
                        else:
                            if formatted_value is None:
                                sql = f'''{sql}`{col}` = NULL, '''
                            elif isinstance(formatted_value, str):
                                sql = f'''{sql}`{col}` = '{formatted_value}', '''
                            else:
                                sql = f'''{sql}`{col}` = {formatted_value}, '''
                    sql = f'{sql[:-2]}{sql_where}'
                    db.execute(sql)
                conn.commit()
            except Exception as e:
                logging.error(f"database.update_db_from_df处理异常：{sql}{e}")
                conn.rollback()
    finally:
        conn.close()


# 检查表是否存在
def checkTableIsExist(tableName):
    """
    检查表是否存在
    
    Args:
        tableName: 表名
    
    Returns:
        bool: 表是否存在
    """
    conn = get_connection()
    if conn is None:
        logging.error(f"无法获取数据库连接，检查表 {tableName} 失败")
        return False
    
    try:
        with conn.cursor() as db:
            # 指定数据库名称，确保在当前数据库中查找
            db.execute("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = DATABASE()
                AND table_name = %s
            """, (tableName,))
            result = db.fetchone()
            if result and result[0] == 1:
                return True
    except Exception as e:
        logging.error(f"checkTableIsExist 检查表 {tableName} 时出错: {e}", exc_info=True)
    finally:
        conn.close()
    return False


# 增删改数据
def executeSql(sql, params=()):
    """
    执行SQL语句（增删改）
    
    Args:
        sql: SQL语句
        params: 参数元组
    
    Returns:
        bool: 是否执行成功
    """
    conn = get_connection()
    if conn is None:
        logging.error(f"无法获取数据库连接，执行SQL失败: {sql[:100]}...")
        return False
    
    try:
        with conn.cursor() as db:
            try:
                db.execute(sql, params)
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                logging.error(f"database.executeSql处理异常：{sql[:100]}... - {str(e)}", exc_info=True)
                return False
    finally:
        conn.close()


# 查询数据
def executeSqlFetch(sql, params=()):
    """
    执行查询SQL并返回结果
    
    Args:
        sql: SQL语句
        params: 参数元组
    
    Returns:
        list: 查询结果列表，失败返回None
    """
    conn = get_connection()
    if conn is None:
        logging.error(f"无法获取数据库连接，执行SQL失败: {sql[:100]}...")
        return None
    
    try:
        with conn.cursor() as db:
            try:
                db.execute(sql, params)
                return db.fetchall()
            except Exception as e:
                logging.error(f"database.executeSqlFetch处理异常：{sql[:100]}... - {str(e)}", exc_info=True)
                return None
    finally:
        conn.close()


# 计算数量
def executeSqlCount(sql, params=()):
    """
    执行查询SQL并返回数量
    
    Args:
        sql: SQL语句（通常包含COUNT）
        params: 参数元组
    
    Returns:
        int: 查询结果数量，失败返回0
    """
    conn = get_connection()
    if conn is None:
        logging.error(f"无法获取数据库连接，执行SQL失败: {sql[:100]}...")
        return 0
    
    try:
        with conn.cursor() as db:
            try:
                db.execute(sql, params)
                result = db.fetchall()
                if len(result) == 1:
                    return int(result[0][0])
                else:
                    return 0
            except Exception as e:
                logging.error(f"database.executeSqlCount计算数量处理异常：{sql[:100]}... - {str(e)}", exc_info=True)
                return 0
    finally:
        conn.close()


# 兼容旧的torndb.DB接口的类
class DB:
    """
    兼容旧的torndb.DB接口的数据库连接类
    用于替换旧代码中使用的torndb.DB()
    """
    
    def __init__(self):
        pass
    
    def query(self, sql, *params):
        """
        执行查询SQL并返回结果列表
        
        Args:
            sql: SQL语句
            params: 查询参数
            
        Returns:
            list: 查询结果列表，每个结果是字典类型
        """
        conn = get_connection()
        if conn is None:
            raise Exception("无法获取数据库连接")
        
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as db:
                db.execute(sql, params)
                return db.fetchall()
        except Exception as e:
            # 使用 repr() 或替换 % 字符，避免日志格式化问题
            sql_safe = sql[:100].replace('%', '%%') if '%' in sql[:100] else sql[:100]
            logging.error(f"DB.query执行SQL失败：{sql_safe}... - {str(e)}")
            raise
        finally:
            conn.close()
    
    def query_one(self, sql, *params):
        """
        执行查询SQL并返回单条结果
        
        Args:
            sql: SQL语句
            params: 查询参数
            
        Returns:
            dict: 查询结果字典，如果没有结果则返回None
        """
        result = self.query(sql, *params)
        if result and len(result) > 0:
            return result[0]
        return None
    
    def execute(self, sql, *params):
        """
        执行SQL语句（增删改）
        
        Args:
            sql: SQL语句
            params: 查询参数
            
        Returns:
            int: 受影响的行数
        """
        conn = get_connection()
        if conn is None:
            raise Exception("无法获取数据库连接")
        
        try:
            with conn.cursor() as db:
                result = db.execute(sql, params)
                conn.commit()
                # 保存最后插入的ID
                self.lastrowid = db.lastrowid
                return result
        except Exception as e:
            conn.rollback()
            # 使用 repr() 或替换 % 字符，避免日志格式化问题
            sql_safe = sql[:100].replace('%', '%%') if '%' in sql[:100] else sql[:100]
            logging.error(f"DB.execute执行SQL失败：{sql_safe}... - {str(e)}")
            raise
        finally:
            conn.close()
    
    def executemany(self, sql, params_list):
        """
        批量执行SQL语句（增删改）
        
        Args:
            sql: SQL语句
            params_list: 参数列表，每个元素是一个参数元组或列表
            
        Returns:
            int: 受影响的行数
        """
        conn = get_connection()
        if conn is None:
            raise Exception("无法获取数据库连接")
        
        if not params_list:
            return 0
        
        try:
            with conn.cursor() as db:
                result = db.executemany(sql, params_list)
                conn.commit()
                # 保存最后插入的ID
                self.lastrowid = db.lastrowid
                return result
        except Exception as e:
            conn.rollback()
            # 使用 repr() 或替换 % 字符，避免日志格式化问题
            sql_safe = sql[:100].replace('%', '%%') if '%' in sql[:100] else sql[:100]
            logging.error(f"DB.executemany执行SQL失败：{sql_safe}... - {str(e)}")
            raise
        finally:
            conn.close()
    
    @property
    def lastrowid(self):
        """获取最后插入的ID"""
        return getattr(self, '_lastrowid', None)
    
    @lastrowid.setter
    def lastrowid(self, value):
        """设置最后插入的ID"""
        self._lastrowid = value
