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
from decimal import Decimal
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

__author__ = 'joe '
__date__ = '2023/3/10 '


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(obj, Decimal):
            # 将 Decimal 转换为 float，保留精度
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


# 任务执行状态存储（简单实现，生产环境建议使用Redis等）
_task_status = {}
_task_lock = threading.Lock()

# 每日任务（execute_daily_job.py）监控的表，用于判断是否有新数据
_DAILY_JOB_TABLES = [
    "cn_stock_spot", "cn_etf_spot", "cn_stock_fund_flow",
    "cn_stock_indicators", "cn_stock_pattern"
]


class DataManagementHandler(webBase.BaseHandler, ABC):
    """数据管理页面Handler"""
    @gen.coroutine
    def get(self):
        left_menu = webBase.GetLeftMenu(self.request.uri)
        self.render("data_management.html",
                    leftMenu=left_menu)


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
            
            # 处理可能的 None 值
            db_size_mb = 0
            if db_size and len(db_size) > 0 and db_size[0].get("db_size_mb") is not None:
                db_size_mb = float(db_size[0]["db_size_mb"])
            
            # 确保表数据格式正确，处理字段名大小写问题
            # Row 对象继承自 dict，可以直接转换为字典
            formatted_tables = []
            if tables:
                for table in tables:
                    # 将 Row 对象转换为普通字典，并确保字段名为小写
                    table_dict = {}
                    # Row 继承自 dict，支持 items() 方法
                    for key, value in table.items():
                        # 确保键名是小写，统一字段名格式
                        table_dict[key.lower()] = value
                    formatted_tables.append(table_dict)
            
            result = {
                "status": "success",
                "tables": formatted_tables,
                "db_size_mb": db_size_mb,
                "table_count": len(formatted_tables)
            }
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, cls=MyEncoder, ensure_ascii=False))
        except Exception as e:
            logging.error(f"GetDatabaseInfoHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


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
            table_exists = False
            try:
                table_exists = mdb.checkTableIsExist(table_name)
            except Exception as e:
                logging.warning(f"检查表 {table_name} 是否存在时出错: {e}")
            
            # 如果检查函数说表不存在，尝试直接查询表来验证
            if not table_exists:
                try:
                    test_sql = f"SELECT 1 FROM `{table_name}` LIMIT 1"
                    self.db.query(test_sql)
                    table_exists = True
                    logging.info(f"表 {table_name} 存在，但 checkTableIsExist 返回 False")
                except Exception as e:
                    # 表确实不存在
                    self.set_header('Content-Type', 'application/json;charset=UTF-8')
                    self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在或无法访问: {str(e)}"}, ensure_ascii=False))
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
                "data": data or [],
                "total": total,
                "limit": limit,
                "offset": offset
            }
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, cls=MyEncoder, ensure_ascii=False))
        except Exception as e:
            logging.error(f"GetTableDataHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


class ExecuteTaskHandler(webBase.BaseHandler, ABC):
    """执行数据任务"""
    def post(self):
        try:
            # 支持 JSON 请求体和表单数据两种方式
            task_type = None
            date_param = None
            date_start = None
            date_end = None

            # 检查 Content-Type，如果是 JSON 则解析请求体
            content_type = self.request.headers.get("Content-Type", "")
            if "application/json" in content_type:
                try:
                    data = json.loads(self.request.body.decode('utf-8'))
                    task_type = data.get("task_type")
                    date_param = data.get("date")
                    date_start = data.get("date_start")
                    date_end = data.get("date_end")
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    logging.error(f"解析JSON请求体失败: {e}")
                    self.set_header('Content-Type', 'application/json;charset=UTF-8')
                    self.write(json.dumps({"status": "error", "message": "JSON格式错误"}, ensure_ascii=False))
                    return
            else:
                # 表单数据方式
                task_type = self.get_argument("task_type", default=None, strip=False)
                date_param = self.get_argument("date", default=None, strip=False)
                date_start = self.get_argument("date_start", default=None, strip=False)
                date_end = self.get_argument("date_end", default=None, strip=False)
            
            if not task_type:
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({"status": "error", "message": "任务类型不能为空"}, ensure_ascii=False))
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
            
            tables = []
            if task_type == "all":
                tables = ["cn_stock_spot", "cn_etf_spot", "cn_stock_fund_flow", "cn_stock_indicators", "cn_stock_pattern"]
            elif task_type == "basic":
                tables = ["cn_stock_spot", "cn_etf_spot"]
            elif task_type == "basic_other":
                tables = ["cn_stock_fund_flow"]
            elif task_type == "indicators":
                tables = ["cn_stock_indicators"]
            elif task_type == "kline":
                tables = ["cn_stock_pattern"]
            else:
                tables = []
            def _parse_date(v):
                if v is None:
                    return None
                if isinstance(v, datetime.datetime):
                    return v.date()
                if isinstance(v, datetime.date):
                    return v
                try:
                    return datetime.datetime.strptime(str(v), "%Y-%m-%d").date()
                except Exception:
                    return None
            pre_latest = {}
            for tbl in tables:
                try:
                    if mdb.checkTableIsExist(tbl):
                        res = self.db.query(f"SELECT MAX(`date`) as latest_date FROM `{tbl}`")
                        latest_val = res[0]["latest_date"] if res and res[0]["latest_date"] else None
                        pre_latest[tbl] = _parse_date(latest_val)
                    else:
                        pre_latest[tbl] = None
                except Exception:
                    pre_latest[tbl] = None
            has_new_data = None
            
            # 初始化任务状态
            with _task_lock:
                _task_status[task_id] = {
                    "status": "running",
                    "start_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "progress": 0,
                    "message": "任务已启动",
                    "has_new_data": None
                }
            
            # 在后台线程中执行任务
            def run_task():
                try:
                    cmd = [sys.executable, script_path]
                    # 日期范围优先：date_start + date_end 传给脚本（run_template 支持两参数区间）
                    if date_start and date_end:
                        cmd.extend([date_start, date_end])
                    elif date_param:
                        cmd.append(date_param)
                    # 不传日期则脚本按“当前交易日”执行

                    process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        cwd=os.path.join(cpath, "joestock", "job"),
                        text=True,
                        encoding='utf-8',
                        errors='replace'  # 遇到无法解码的字符时替换为占位符，避免崩溃
                    )
                    
                    stdout, stderr = process.communicate()
                    
                    post_latest = {}
                    for tbl in tables:
                        try:
                            if mdb.checkTableIsExist(tbl):
                                res2 = self.db.query(f"SELECT MAX(`date`) as latest_date FROM `{tbl}`")
                                latest_val2 = res2[0]["latest_date"] if res2 and res2[0]["latest_date"] else None
                                post_latest[tbl] = _parse_date(latest_val2)
                            else:
                                post_latest[tbl] = None
                        except Exception:
                            post_latest[tbl] = None
                    changed = False
                    for tbl in tables:
                        before = pre_latest.get(tbl)
                        after = post_latest.get(tbl)
                        if before is None and after is not None:
                            changed = True
                            break
                        if before is not None and after is not None and after > before:
                            changed = True
                            break
                    with _task_lock:
                        output_text = stdout if stdout else ""
                        error_text = stderr if stderr else ""
                        
                        # 判断是否为真正的错误（而非警告）
                        def is_real_error(text):
                            """判断文本中是否包含真正的错误，而非警告"""
                            if not text or not text.strip():
                                return False
                            
                            text_lower = text.lower()
                            
                            # 忽略常见的警告信息模式
                            warning_patterns = [
                                "userwarning",
                                "pkg_resources is deprecated",
                                "exception ignored in",
                                "__del__",
                                "attributerror: 'nonetype'",
                                "mr_free_context"
                            ]
                            
                            # 真正的错误关键词
                            error_keywords = [
                                "traceback (most recent call last)",
                                "raise ",
                                "error:",
                                "exception:",
                                "任务执行失败",
                                "处理异常"
                            ]
                            
                            # 检查文本是否只包含警告信息
                            has_warning_pattern = any(pattern in text_lower for pattern in warning_patterns)
                            
                            # 检查是否有真正的错误关键词（不在警告上下文中）
                            has_real_error_keyword = False
                            for keyword in error_keywords:
                                if keyword.lower() in text_lower:
                                    keyword_pos = text_lower.find(keyword.lower())
                                    # 检查前后200字符的上下文
                                    start = max(0, keyword_pos - 200)
                                    end = min(len(text), keyword_pos + len(keyword) + 200)
                                    context = text[start:end].lower()
                                    
                                    # 如果错误关键词不在警告上下文中，认为是真正的错误
                                    is_in_warning_context = any(
                                        pattern in context for pattern in warning_patterns
                                    )
                                    
                                    if not is_in_warning_context:
                                        has_real_error_keyword = True
                                        break
                            
                            # 如果只有警告模式，没有真正的错误关键词，不算错误
                            if has_warning_pattern and not has_real_error_keyword:
                                return False
                            
                            # 如果有真正的错误关键词，返回True
                            return has_real_error_keyword
                        
                        if process.returncode == 0:
                            # 返回码为0，检查是否有真正的错误（排除警告）
                            has_real_error = is_real_error(error_text) or is_real_error(output_text)
                            
                            if has_real_error:
                                # 有真正的错误，标记为失败
                                _task_status[task_id] = {
                                    "status": "failed",
                                    "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "progress": 100,
                                    "message": "任务执行失败（检测到错误）",
                                    "error": error_text or output_text,
                                    "output": output_text,
                                    "has_new_data": None
                                }
                            else:
                                # 返回码为0且没有真正的错误，认为成功（警告信息单独记录）
                                _task_status[task_id] = {
                                    "status": "completed",
                                    "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "progress": 100,
                                    "message": "任务执行成功",
                                    "output": output_text,
                                    "warnings": error_text if error_text else None,
                                    "has_new_data": changed
                                }
                        else:
                            # 返回码非0，肯定是失败
                            error_msg = error_text if error_text else (output_text if output_text else f"任务执行失败，返回码: {process.returncode}")
                            _task_status[task_id] = {
                                "status": "failed",
                                "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "progress": 100,
                                "message": "任务执行失败",
                                "error": error_msg,
                                "output": output_text,
                                "has_new_data": None
                            }
                except Exception as e:
                    with _task_lock:
                        _task_status[task_id] = {
                            "status": "failed",
                            "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "progress": 100,
                            "message": f"任务执行异常: {str(e)}",
                            "has_new_data": None
                        }
            
            thread = threading.Thread(target=run_task, daemon=True)
            thread.start()

            resp_msg = "任务已启动"
            result = {"status": "success", "task_id": task_id, "message": resp_msg}
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps(result, ensure_ascii=False))
        except Exception as e:
            logging.error(f"ExecuteTaskHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


def _parse_date_for_task(v):
    """解析任务用日期"""
    if v is None:
        return None
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    try:
        return datetime.datetime.strptime(str(v), "%Y-%m-%d").date()
    except Exception:
        return None


def _run_daily_job_subprocess(task_id, date_param, date_start, date_end):
    """
    在后台执行 execute_daily_job.py，并更新 _task_status。
    供 ExecuteDailyJobHandler 调用。子线程内使用 mdb.DB() 单独查库，避免跨线程共用连接。
    """
    script_path = os.path.join(cpath, "joestock", "job", "execute_daily_job.py")
    tables = list(_DAILY_JOB_TABLES)
    _db = mdb.DB()
    pre_latest = {}
    for tbl in tables:
        try:
            if mdb.checkTableIsExist(tbl):
                res = _db.query(f"SELECT MAX(`date`) as latest_date FROM `{tbl}`")
                latest_val = res[0]["latest_date"] if res and len(res) > 0 and res[0].get("latest_date") else None
                pre_latest[tbl] = _parse_date_for_task(latest_val)
            else:
                pre_latest[tbl] = None
        except Exception:
            pre_latest[tbl] = None

    try:
        cmd = [sys.executable, script_path]
        if date_start and date_end:
            cmd.extend([date_start, date_end])
        elif date_param:
            cmd.append(date_param)
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=os.path.join(cpath, "joestock", "job"),
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        stdout, stderr = process.communicate()
    except Exception as e:
        with _task_lock:
            _task_status[task_id] = {
                "status": "failed",
                "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "progress": 100,
                "message": f"任务执行异常: {str(e)}",
                "has_new_data": None,
            }
        return

    post_latest = {}
    for tbl in tables:
        try:
            if mdb.checkTableIsExist(tbl):
                res2 = _db.query(f"SELECT MAX(`date`) as latest_date FROM `{tbl}`")
                latest_val2 = res2[0]["latest_date"] if res2 and len(res2) > 0 and res2[0].get("latest_date") else None
                post_latest[tbl] = _parse_date_for_task(latest_val2)
            else:
                post_latest[tbl] = None
        except Exception:
            post_latest[tbl] = None
    changed = False
    for tbl in tables:
        before = pre_latest.get(tbl)
        after = post_latest.get(tbl)
        if before is None and after is not None:
            changed = True
            break
        if before is not None and after is not None and after > before:
            changed = True
            break

    output_text = stdout if stdout else ""
    error_text = stderr if stderr else ""

    def is_real_error(text):
        if not text or not text.strip():
            return False
        text_lower = text.lower()
        warning_patterns = [
            "userwarning", "pkg_resources is deprecated", "exception ignored in",
            "__del__", "attributerror: 'nonetype'", "mr_free_context"
        ]
        error_keywords = [
            "traceback (most recent call last)", "raise ", "error:",
            "exception:", "任务执行失败", "处理异常"
        ]
        for kw in error_keywords:
            if kw.lower() in text_lower:
                pos = text_lower.find(kw.lower())
                start = max(0, pos - 200)
                end = min(len(text), pos + len(kw) + 200)
                ctx = text[start:end].lower()
                if not any(p in ctx for p in warning_patterns):
                    return True
        return False

    with _task_lock:
        if process.returncode == 0:
            has_real_error = is_real_error(error_text) or is_real_error(output_text)
            if has_real_error:
                _task_status[task_id] = {
                    "status": "failed",
                    "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "progress": 100,
                    "message": "任务执行失败（检测到错误）",
                    "error": error_text or output_text,
                    "output": output_text,
                    "has_new_data": None,
                }
            else:
                _task_status[task_id] = {
                    "status": "completed",
                    "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "progress": 100,
                    "message": "任务执行成功",
                    "output": output_text,
                    "warnings": error_text if error_text else None,
                    "has_new_data": changed,
                }
        else:
            error_msg = error_text or output_text or f"任务执行失败，返回码: {process.returncode}"
            _task_status[task_id] = {
                "status": "failed",
                "end_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "progress": 100,
                "message": "任务执行失败",
                "error": error_msg,
                "output": output_text,
                "has_new_data": None,
            }


class ExecuteDailyJobHandler(webBase.BaseHandler, ABC):
    """
    执行每日数据任务（封装 execute_daily_job.py）。
    供右上角「获取数据」等入口调用，不传日期时脚本使用 get_trade_date_last()。
    """
    def post(self):
        try:
            date_param = None
            date_start = None
            date_end = None
            content_type = self.request.headers.get("Content-Type", "")
            if "application/json" in content_type:
                try:
                    data = json.loads(self.request.body.decode("utf-8"))
                    date_param = data.get("date")
                    date_start = data.get("date_start")
                    date_end = data.get("date_end")
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    logging.error(f"ExecuteDailyJobHandler 解析 JSON 失败: {e}")
                    self.set_header("Content-Type", "application/json;charset=UTF-8")
                    self.write(json.dumps({"status": "error", "message": "JSON格式错误"}, ensure_ascii=False))
                    return
            else:
                date_param = self.get_argument("date", default=None, strip=False)
                date_start = self.get_argument("date_start", default=None, strip=False)
                date_end = self.get_argument("date_end", default=None, strip=False)

            task_id = "daily_job_" + str(int(time.time()))
            with _task_lock:
                _task_status[task_id] = {
                    "status": "running",
                    "start_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "progress": 0,
                    "message": "每日数据任务已启动",
                    "has_new_data": None,
                }
            thread = threading.Thread(
                target=_run_daily_job_subprocess,
                args=(task_id, date_param, date_start, date_end),
                daemon=True,
            )
            thread.start()
            self.set_header("Content-Type", "application/json;charset=UTF-8")
            self.write(json.dumps({
                "status": "success",
                "task_id": task_id,
                "message": "任务已启动，可通过 task_id 轮询状态",
            }, ensure_ascii=False))
        except Exception as e:
            logging.error(f"ExecuteDailyJobHandler 处理异常：{e}", exc_info=True)
            self.set_header("Content-Type", "application/json;charset=UTF-8")
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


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
            self.write(json.dumps(task_status, cls=MyEncoder, ensure_ascii=False))
        except Exception as e:
            logging.error(f"GetTaskStatusHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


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
                
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({
                    "status": "success",
                    "table_name": table_name,
                    "latest_date": latest_date.strftime("%Y-%m-%d") if latest_date else None
                }, cls=MyEncoder, ensure_ascii=False))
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
                        except Exception as ex:
                            logging.warning(f"获取表 {table} 最新日期失败: {ex}")
                            result[table] = None
                    else:
                        result[table] = None
                
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({
                    "status": "success",
                    "data": result
                }, cls=MyEncoder, ensure_ascii=False))
        except Exception as e:
            logging.error(f"GetLatestDataDateHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


class ExportDataHandler(webBase.BaseHandler, ABC):
    """导出数据"""
    def get(self):
        try:
            # 优先使用 menu_id 参数（更安全，不暴露表名）
            menu_id = self.get_argument("menu_id", default=None, strip=False)
            table_name = None
            
            if menu_id:
                # 通过菜单ID获取表名
                try:
                    menu_item = self.db.get("SELECT table_name FROM system_menu WHERE id = %s", int(menu_id))
                    if menu_item and menu_item.get('table_name'):
                        table_name = menu_item.get('table_name')
                    else:
                        self.set_header('Content-Type', 'application/json;charset=UTF-8')
                        self.write(json.dumps({"status": "error", "message": f"未找到菜单ID {menu_id} 对应的数据表"}, ensure_ascii=False))
                        return
                except Exception as e:
                    logging.error(f"通过菜单ID获取表名失败: {e}")
                    self.set_header('Content-Type', 'application/json;charset=UTF-8')
                    self.write(json.dumps({"status": "error", "message": f"获取菜单信息失败: {str(e)}"}, ensure_ascii=False))
                    return
            
            # 向后兼容：如果没有 menu_id，尝试使用 table_name
            if not table_name:
                table_name = self.get_argument("table_name", default=None, strip=False)
            
            date = self.get_argument("date", default=None, strip=False)
            
            if not table_name:
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({"status": "error", "message": "menu_id 或 table_name 参数不能为空"}, ensure_ascii=False))
                return
            
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            if table_name == "all_strategies":
                # 导出所有策略
                try:
                    from joestock.job.export_results import export_strategies
                    days_back = int(self.get_argument("days_back", default="30", strip=False))
                    output_base = None
                    export_strategies(output_base=output_base, days_back=days_back)
                    self.write(json.dumps({
                        "status": "success",
                        "message": "策略数据导出成功，请查看 export 目录"
                    }, ensure_ascii=False))
                except ImportError as e:
                    logging.error(f"导出模块导入失败: {e}")
                    self.write(json.dumps({"status": "error", "message": "导出模块导入失败"}, ensure_ascii=False))
                except Exception as e:
                    logging.error(f"导出策略数据失败: {e}", exc_info=True)
                    self.write(json.dumps({"status": "error", "message": f"导出失败: {str(e)}"}, ensure_ascii=False))
            else:
                # 导出单个表
                # 先检查表是否存在，如果不存在则尝试直接查询（可能表存在但检查函数有问题）
                table_exists = False
                try:
                    table_exists = mdb.checkTableIsExist(table_name)
                except Exception as e:
                    logging.warning(f"检查表 {table_name} 是否存在时出错: {e}")
                
                # 如果检查函数说表不存在，尝试直接查询表来验证
                if not table_exists:
                    try:
                        test_sql = f"SELECT 1 FROM `{table_name}` LIMIT 1"
                        self.db.query(test_sql)
                        table_exists = True
                        logging.info(f"表 {table_name} 存在，但 checkTableIsExist 返回 False")
                    except Exception as e:
                        # 表确实不存在
                        self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在或无法访问"}, ensure_ascii=False))
                        return
                
                # 使用导出策略功能导出单个表
                try:
                    from joestock.job.export_results import fetch_table_to_df
                    import pandas as pd
                    from datetime import datetime
                    import os
                    
                    df = fetch_table_to_df(table_name, limit=None, date_only=False)
                    if df is None or df.empty:
                        self.write(json.dumps({"status": "error", "message": "表中没有数据或数据获取失败"}, ensure_ascii=False))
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
                    }, ensure_ascii=False))
                except ImportError as e:
                    logging.error(f"导出模块导入失败: {e}")
                    self.write(json.dumps({"status": "error", "message": "导出模块导入失败，请检查依赖"}, ensure_ascii=False))
                except Exception as e:
                    logging.error(f"导出表数据失败: {e}", exc_info=True)
                    self.write(json.dumps({"status": "error", "message": f"导出失败: {str(e)}"}, ensure_ascii=False))
        except Exception as e:
            logging.error(f"ExportDataHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


class GetStatisticsHandler(webBase.BaseHandler, ABC):
    """获取数据统计信息"""
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            
            if not table_name:
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({"status": "error", "message": "表名不能为空"}, ensure_ascii=False))
                return
            
            # 检查表是否存在
            table_exists = False
            try:
                table_exists = mdb.checkTableIsExist(table_name)
            except Exception as e:
                logging.warning(f"检查表 {table_name} 是否存在时出错: {e}")
            
            # 如果检查函数说表不存在，尝试直接查询表来验证
            if not table_exists:
                try:
                    test_sql = f"SELECT 1 FROM `{table_name}` LIMIT 1"
                    self.db.query(test_sql)
                    table_exists = True
                    logging.info(f"表 {table_name} 存在，但 checkTableIsExist 返回 False")
                except Exception as e:
                    # 表确实不存在
                    self.set_header('Content-Type', 'application/json;charset=UTF-8')
                    self.write(json.dumps({"status": "error", "message": f"表 {table_name} 不存在或无法访问: {str(e)}"}, ensure_ascii=False))
                    return
            
            # 获取表统计信息
            stats = {}
            
            # 总记录数
            try:
                count_sql = f"SELECT COUNT(*) as total FROM `{table_name}`"
                count_result = self.db.query(count_sql)
                if count_result and len(count_result) > 0:
                    # 处理 Row 对象，确保能正确获取值
                    total = count_result[0].get("total") if hasattr(count_result[0], 'get') else count_result[0]["total"]
                    stats["total_records"] = int(total) if total is not None else 0
                else:
                    stats["total_records"] = 0
            except Exception as e:
                logging.warning(f"获取表 {table_name} 总记录数失败: {e}")
                stats["total_records"] = 0
            
            # 检查表是否有 date 字段
            has_date_field = False
            try:
                # 检查表结构，看是否有 date 字段
                desc_sql = f"DESCRIBE `{table_name}`"
                desc_result = self.db.query(desc_sql)
                if desc_result:
                    for field in desc_result:
                        # 处理字段名大小写问题
                        field_dict = {}
                        if isinstance(field, dict):
                            for key, value in field.items():
                                field_dict[key.lower()] = value
                        else:
                            for key in field.keys():
                                field_dict[key.lower()] = field[key]
                        
                        field_name = field_dict.get("field", "")
                        if field_name and field_name.lower() == 'date':
                            has_date_field = True
                            break
            except Exception as e:
                logging.warning(f"检查表 {table_name} 字段失败: {e}")
            
            # 最新日期（仅当表有 date 字段时）
            if has_date_field:
                try:
                    latest_sql = f"SELECT MAX(`date`) as latest_date FROM `{table_name}`"
                    latest_result = self.db.query(latest_sql)
                    if latest_result and len(latest_result) > 0:
                        latest_date = latest_result[0].get("latest_date") if hasattr(latest_result[0], 'get') else latest_result[0]["latest_date"]
                        if latest_date:
                            if isinstance(latest_date, (datetime.date, datetime.datetime)):
                                stats["latest_date"] = latest_date.strftime("%Y-%m-%d")
                            else:
                                stats["latest_date"] = str(latest_date)
                        else:
                            stats["latest_date"] = None
                    else:
                        stats["latest_date"] = None
                except Exception as e:
                    logging.warning(f"获取表 {table_name} 最新日期失败: {e}")
                    stats["latest_date"] = None
            else:
                stats["latest_date"] = None
            
            # 最早日期（仅当表有 date 字段时）
            if has_date_field:
                try:
                    earliest_sql = f"SELECT MIN(`date`) as earliest_date FROM `{table_name}`"
                    earliest_result = self.db.query(earliest_sql)
                    if earliest_result and len(earliest_result) > 0:
                        earliest_date = earliest_result[0].get("earliest_date") if hasattr(earliest_result[0], 'get') else earliest_result[0]["earliest_date"]
                        if earliest_date:
                            if isinstance(earliest_date, (datetime.date, datetime.datetime)):
                                stats["earliest_date"] = earliest_date.strftime("%Y-%m-%d")
                            else:
                                stats["earliest_date"] = str(earliest_date)
                        else:
                            stats["earliest_date"] = None
                    else:
                        stats["earliest_date"] = None
                except Exception as e:
                    logging.warning(f"获取表 {table_name} 最早日期失败: {e}")
                    stats["earliest_date"] = None
            else:
                stats["earliest_date"] = None
            
            # 表大小
            try:
                size_sql = f"""
                    SELECT ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE() AND table_name = '{table_name}'
                """
                size_result = self.db.query(size_sql)
                if size_result and len(size_result) > 0:
                    size_mb = size_result[0].get("size_mb") if hasattr(size_result[0], 'get') else size_result[0]["size_mb"]
                    stats["size_mb"] = float(size_mb) if size_mb is not None else 0
                else:
                    stats["size_mb"] = 0
            except Exception as e:
                logging.warning(f"获取表 {table_name} 大小失败: {e}")
                stats["size_mb"] = 0
            
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "success",
                "statistics": stats
            }, cls=MyEncoder, ensure_ascii=False))
        except Exception as e:
            logging.error(f"GetStatisticsHandler处理异常：{e}", exc_info=True)
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))

