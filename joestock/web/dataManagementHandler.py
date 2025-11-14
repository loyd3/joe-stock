#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
数据管理Handler
提供数据获取、更新、保存、任务执行等API接口
"""

import json
import logging
import subprocess
import os.path
import sys
from abc import ABC
from tornado import gen
import tornado.escape
import datetime
import threading
import time

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)

import joestock.web.base as webBase
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs
import joestock.lib.trade_time as trd

__author__ = 'myh '
__date__ = '2023/3/10 '


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        else:
            return json.JSONEncoder.default(self, obj)


# 任务执行状态存储（简单实现，生产环境建议使用Redis等）
_task_status = {}
_task_lock = threading.Lock()


class DataManagementHandler(webBase.BaseHandler, ABC):
    """数据管理页面Handler"""
    @gen.coroutine
    def get(self):
        left_menu = webBase.GetLeftMenu(self.request.uri)
        left_menu_json = webBase.SerializeLeftMenu(left_menu)
        left_menu_json_str = tornado.escape.json_encode(left_menu_json).replace("'", "\\'")
        self.render("data_management.html",
                    leftMenu=left_menu,
                    leftMenuJson=left_menu_json_str)


class GetDatabaseInfoHandler(webBase.BaseHandler, ABC):
    """获取数据库信息"""
    def get(self):
        try:
            # 获取数据库表列表
            sql = """
                SELECT table_name, table_rows, 
                       ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb,
                       create_time, update_time
                FROM information_schema.tables 
                WHERE table_schema = DATABASE()
                ORDER BY table_name
            """
            tables = self.db.query(sql)
            
            # 获取数据库大小
            db_size_sql = """
                SELECT ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS db_size_mb
                FROM information_schema.tables 
                WHERE table_schema = DATABASE()
            """
            db_size = self.db.query(db_size_sql)
            
            result = {
                "status": "success",
                "tables": tables,
                "db_size_mb": db_size[0]["db_size_mb"] if db_size else 0,
                "table_count": len(tables)
            }
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, cls=MyEncoder))
        except Exception as e:
            logging.error(f"GetDatabaseInfoHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class GetTableDataHandler(webBase.BaseHandler, ABC):
    """获取表数据"""
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            limit = int(self.get_argument("limit", default="100", strip=False))
            offset = int(self.get_argument("offset", default="0", strip=False))
            date_filter = self.get_argument("date", default=None, strip=False)
            
            if not table_name:
                self.write(json.dumps({"status": "error", "message": "表名不能为空"}))
                return
            
            # 检查表是否存在
            if not mdb.checkTableIsExist(table_name):
                self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在"}))
                return
            
            # 构建查询SQL
            where_clause = ""
            if date_filter:
                where_clause = f" WHERE `date` = '{date_filter}'"
            
            sql = f"SELECT * FROM `{table_name}`{where_clause} LIMIT {limit} OFFSET {offset}"
            count_sql = f"SELECT COUNT(*) as total FROM `{table_name}`{where_clause}"
            
            data = self.db.query(sql)
            count_result = self.db.query(count_sql)
            total = count_result[0]["total"] if count_result else 0
            
            result = {
                "status": "success",
                "data": data,
                "total": total,
                "limit": limit,
                "offset": offset
            }
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, cls=MyEncoder))
        except Exception as e:
            logging.error(f"GetTableDataHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class ExecuteTaskHandler(webBase.BaseHandler, ABC):
    """执行数据任务"""
    def post(self):
        try:
            task_type = self.get_argument("task_type", default=None, strip=False)
            date_param = self.get_argument("date", default=None, strip=False)
            
            if not task_type:
                self.write(json.dumps({"status": "error", "message": "任务类型不能为空"}))
                return
            
            # 生成任务ID
            task_id = f"{task_type}_{int(time.time())}"
            
            # 任务映射
            task_map = {
                "init": "init_job.py",
                "basic": "basic_data_daily_job.py",
                "basic_other": "basic_data_other_daily_job.py",
                "indicators": "indicators_data_daily_job.py",
                "kline": "klinepattern_data_daily_job.py",
                "strategy": "strategy_data_daily_job.py",
                "backtest": "backtest_data_daily_job.py",
                "all": "execute_daily_job.py"
            }
            
            if task_type not in task_map:
                self.write(json.dumps({"status": "error", "message": f"未知的任务类型: {task_type}"}))
                return
            
            script_name = task_map[task_type]
            script_path = os.path.join(cpath, "joestock", "job", script_name)
            
            # 初始化任务状态
            with _task_lock:
                _task_status[task_id] = {
                    "status": "running",
                    "start_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "progress": 0,
                    "message": "任务已启动"
                }
            
            # 在后台线程中执行任务
            def run_task():
                try:
                    cmd = [sys.executable, script_path]
                    if date_param:
                        cmd.append(date_param)
                    
                    process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        cwd=os.path.join(cpath, "joestock", "job"),
                        text=True
                    )
                    
                    stdout, stderr = process.communicate()
                    
                    with _task_lock:
                        if process.returncode == 0:
                            _task_status[task_id] = {
                                "status": "completed",
                                "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "progress": 100,
                                "message": "任务执行成功",
                                "output": stdout
                            }
                        else:
                            _task_status[task_id] = {
                                "status": "failed",
                                "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "progress": 100,
                                "message": "任务执行失败",
                                "error": stderr
                            }
                except Exception as e:
                    with _task_lock:
                        _task_status[task_id] = {
                            "status": "failed",
                            "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "progress": 100,
                            "message": f"任务执行异常: {str(e)}"
                        }
            
            thread = threading.Thread(target=run_task, daemon=True)
            thread.start()
            
            result = {
                "status": "success",
                "task_id": task_id,
                "message": "任务已启动"
            }
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result))
        except Exception as e:
            logging.error(f"ExecuteTaskHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class GetTaskStatusHandler(webBase.BaseHandler, ABC):
    """获取任务状态"""
    def get(self):
        try:
            task_id = self.get_argument("task_id", default=None, strip=False)
            
            if not task_id:
                self.write(json.dumps({"status": "error", "message": "任务ID不能为空"}))
                return
            
            with _task_lock:
                task_status = _task_status.get(task_id, {
                    "status": "not_found",
                    "message": "任务不存在"
                })
            
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(task_status, cls=MyEncoder))
        except Exception as e:
            logging.error(f"GetTaskStatusHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class GetLatestDataDateHandler(webBase.BaseHandler, ABC):
    """获取各表最新数据日期"""
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            
            if table_name:
                # 获取指定表的最新日期
                if not mdb.checkTableIsExist(table_name):
                    self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在"}))
                    return
                
                sql = f"SELECT MAX(`date`) as latest_date FROM `{table_name}`"
                result = self.db.query(sql)
                latest_date = result[0]["latest_date"] if result and result[0]["latest_date"] else None
                
                self.write(json.dumps({
                    "status": "success",
                    "table_name": table_name,
                    "latest_date": latest_date.strftime("%Y-%m-%d") if latest_date else None
                }, cls=MyEncoder))
            else:
                # 获取所有表的最新日期
                tables = [
                    "cn_stock_spot",
                    "cn_etf_spot",
                    "cn_stock_fund_flow",
                    "cn_stock_indicators",
                    "cn_stock_pattern"
                ]
                
                result = {}
                for table in tables:
                    if mdb.checkTableIsExist(table):
                        try:
                            sql = f"SELECT MAX(`date`) as latest_date FROM `{table}`"
                            query_result = self.db.query(sql)
                            latest_date = query_result[0]["latest_date"] if query_result and query_result[0]["latest_date"] else None
                            result[table] = latest_date.strftime("%Y-%m-%d") if latest_date else None
                        except:
                            result[table] = None
                    else:
                        result[table] = None
                
                self.write(json.dumps({
                    "status": "success",
                    "data": result
                }, cls=MyEncoder))
        except Exception as e:
            logging.error(f"GetLatestDataDateHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class ExportDataHandler(webBase.BaseHandler, ABC):
    """导出数据"""
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            date = self.get_argument("date", default=None, strip=False)
            
            if not table_name:
                self.write(json.dumps({"status": "error", "message": "表名不能为空"}))
                return
            
            # 调用导出功能
            try:
                from joestock.job.export_results import export_strategies
            except ImportError:
                self.write(json.dumps({"status": "error", "message": "导出模块导入失败"}))
                return
            
            if table_name == "all_strategies":
                # 导出所有策略
                days_back = int(self.get_argument("days_back", default="30", strip=False))
                output_base = None
                export_strategies(output_base=output_base, days_back=days_back)
                self.write(json.dumps({
                    "status": "success",
                    "message": "策略数据导出成功，请查看 export 目录"
                }))
            else:
                # 导出单个表 - 简化实现
                if not mdb.checkTableIsExist(table_name):
                    self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在"}))
                    return
                
                # 使用导出策略功能导出单个表
                try:
                    from joestock.job.export_results import fetch_table_to_df
                    import pandas as pd
                    from datetime import datetime
                    import os
                    
                    df = fetch_table_to_df(table_name, limit=None, date_only=False)
                    if df.empty:
                        self.write(json.dumps({"status": "error", "message": "表中没有数据"}))
                        return
                    
                    # 创建导出目录
                    export_dir = os.path.join(cpath, "joestock", "export", datetime.now().strftime("%Y%m%d_%H%M%S"))
                    os.makedirs(export_dir, exist_ok=True)
                    
                    # 导出到Excel
                    output_file = os.path.join(export_dir, f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
                    df.to_excel(output_file, index=False, engine='openpyxl')
                    
                    self.write(json.dumps({
                        "status": "success",
                        "message": f"表 {table_name} 数据导出成功",
                        "file": output_file
                    }))
                except Exception as e:
                    logging.error(f"导出表数据失败: {e}")
                    self.write(json.dumps({"status": "error", "message": f"导出失败: {str(e)}"}))
        except Exception as e:
            logging.error(f"ExportDataHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))


class GetStatisticsHandler(webBase.BaseHandler, ABC):
    """获取数据统计信息"""
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            
            if not table_name or not mdb.checkTableIsExist(table_name):
                self.write(json.dumps({"status": "error", "message": "表不存在"}))
                return
            
            # 获取表统计信息
            stats = {}
            
            # 总记录数
            count_sql = f"SELECT COUNT(*) as total FROM `{table_name}`"
            count_result = self.db.query(count_sql)
            stats["total_records"] = count_result[0]["total"] if count_result else 0
            
            # 最新日期
            try:
                latest_sql = f"SELECT MAX(`date`) as latest_date FROM `{table_name}`"
                latest_result = self.db.query(latest_sql)
                stats["latest_date"] = latest_result[0]["latest_date"].strftime("%Y-%m-%d") if latest_result and latest_result[0]["latest_date"] else None
            except:
                stats["latest_date"] = None
            
            # 最早日期
            try:
                earliest_sql = f"SELECT MIN(`date`) as earliest_date FROM `{table_name}`"
                earliest_result = self.db.query(earliest_sql)
                stats["earliest_date"] = earliest_result[0]["earliest_date"].strftime("%Y-%m-%d") if earliest_result and earliest_result[0]["earliest_date"] else None
            except:
                stats["earliest_date"] = None
            
            # 表大小
            size_sql = f"""
                SELECT ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb
                FROM information_schema.tables 
                WHERE table_schema = DATABASE() AND table_name = '{table_name}'
            """
            size_result = self.db.query(size_sql)
            stats["size_mb"] = size_result[0]["size_mb"] if size_result else 0
            
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "success",
                "statistics": stats
            }, cls=MyEncoder))
        except Exception as e:
            logging.error(f"GetStatisticsHandler处理异常：{e}")
            self.write(json.dumps({"status": "error", "message": str(e)}))

