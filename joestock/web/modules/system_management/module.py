#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
系统管理模块
"""

from typing import List
from ..base import BaseModule, ModuleRoute
import joestock.web.base as webBase
from tornado import gen
import tornado.escape
import logging


class SystemSettingsHandler(webBase.BaseHandler):
    """系统设置 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取系统设置"""
        try:
            action = self.get_argument('action', 'menu')
            
            if action == 'menu':
                # 获取菜单配置
                try:
                    menu_items = self.db.query("""
                        SELECT id, type, name, url, icon, table_name, 
                               spa_path, `order`, is_enabled, is_realtime,
                               order_columns, order_by, created_at, updated_at
                        FROM system_menu
                        ORDER BY `order` ASC, id ASC
                    """)
                    
                    if menu_items is None:
                        menu_items = []
                    
                    # 按类型分组
                    menu_by_type = {}
                    for item in menu_items:
                        menu_type = item.get('type', '其他')
                        if menu_type not in menu_by_type:
                            menu_by_type[menu_type] = []
                        menu_by_type[menu_type].append(item)
                    
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'data': {
                            'menu_items': menu_items,
                            'menu_by_type': menu_by_type
                        }
                    }))
                except Exception as e:
                    # 如果表不存在，返回空数据
                    logging.warning(f"system_menu表可能不存在: {e}")
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'data': {
                            'menu_items': [],
                            'menu_by_type': {}
                        }
                    }))
            else:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': {
                        'settings': {}
                    }
                }))
        except Exception as e:
            logging.error(f"SystemSettingsHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))
    
    @gen.coroutine
    def post(self):
        """
        保存系统设置
        
        请求体格式：
        {
            "action": "menu",
            "menu_items": [
                {
                    "type": "菜单类型",
                    "name": "菜单名称",
                    "url": "菜单URL",
                    "icon": "图标类名",
                    "spa_path": "SPA路径",
                    "order": 排序序号,
                    ...
                }
            ]
        }
        
        返回格式：
        {
            "status": "success",
            "message": "菜单配置保存成功"
        }
        """
        try:
            import json
            data = json.loads(self.request.body.decode('utf-8'))
            action = data.get('action', 'menu')
            
            if action == 'menu':
                # 保存菜单配置
                menu_items = data.get('menu_items', [])
                
                # 开始事务
                self.db.execute("START TRANSACTION")
                
                try:
                    # 先删除所有菜单项
                    self.db.execute("DELETE FROM system_menu")
                    
                    # 插入新的菜单项
                    for idx, item in enumerate(menu_items):
                        self.db.execute("""
                            INSERT INTO system_menu 
                            (type, name, url, icon, table_name, spa_path, `order`, 
                             is_enabled, is_realtime, order_columns, order_by)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            item.get('type', '其他'),
                            item.get('name', ''),
                            item.get('url', ''),
                            item.get('icon', ''),
                            item.get('table_name'),
                            item.get('spa_path'),
                            item.get('order', idx),
                            item.get('is_enabled', 1),
                            item.get('is_realtime', 0),
                            item.get('order_columns'),
                            item.get('order_by')
                        ))
                    
                    # 提交事务
                    self.db.execute("COMMIT")
                    
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'message': '菜单配置保存成功'
                    }))
                except Exception as e:
                    # 回滚事务
                    self.db.execute("ROLLBACK")
                    raise e
            else:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'message': '设置保存成功'
                }))
        except Exception as e:
            logging.error(f"SystemSettingsHandler保存设置异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class SystemLogsHandler(webBase.BaseHandler):
    """
    系统日志 Handler
    
    提供系统日志的查询和查看功能
    GET /joestock/api/system/logs
    """
    
    @gen.coroutine
    def get(self):
        """
        获取系统日志
        
        查询参数：
        - file: 日志文件名，默认为 'main.log'
        - page: 页码，默认为 1
        - page_size: 每页条数，默认为 100
        - level: 日志级别筛选（可选）
        - keyword: 关键词搜索（可选）
        - start_date: 开始日期（可选）
        - end_date: 结束日期（可选）
        
        返回格式：
        {
            "status": "success",
            "data": {
                "logs": [...],
                "pagination": {...},
                "available_logs": [...],
                "current_file": "当前日志文件"
            }
        }
        """
        try:
            import os
            from pathlib import Path
            from datetime import datetime
            
            # 获取日志目录
            project_root = Path(__file__).parent.parent.parent.parent.parent
            log_dir = project_root / "joestock" / "log"
            
            # 获取查询参数
            log_file = self.get_argument('file', 'main.log')  # 默认读取 main.log
            page = int(self.get_argument('page', '1'))
            page_size = int(self.get_argument('page_size', '100'))
            level = self.get_argument('level', None)  # 日志级别筛选
            keyword = self.get_argument('keyword', None)  # 关键词搜索
            start_date = self.get_argument('start_date', None)
            end_date = self.get_argument('end_date', None)
            
            # 可用的日志文件列表
            available_logs = []
            if log_dir.exists():
                for log_file_path in log_dir.glob('*.log'):
                    available_logs.append({
                        'name': log_file_path.name,
                        'size': log_file_path.stat().st_size,
                        'modified': datetime.fromtimestamp(log_file_path.stat().st_mtime).isoformat()
                    })
            
            # 读取日志文件
            log_file_path = log_dir / log_file
            logs = []
            total_lines = 0
            
            if log_file_path.exists():
                # 读取日志文件（从后往前读，获取最新的日志）
                with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    total_lines = len(lines)
                    
                    # 从后往前处理，获取最新的日志
                    for line in reversed(lines):
                        line = line.strip()
                        if not line:
                            continue
                        
                        # 解析日志行
                        log_entry = self._parse_log_line(line, log_file)
                        
                        # 筛选
                        if level and log_entry.get('level') != level:
                            continue
                        if keyword and keyword.lower() not in line.lower():
                            continue
                        if start_date and log_entry.get('timestamp') and log_entry['timestamp'] < start_date:
                            continue
                        if end_date and log_entry.get('timestamp') and log_entry['timestamp'] > end_date:
                            continue
                        
                        logs.append(log_entry)
                        
                        # 如果已经获取足够的日志，停止
                        if len(logs) >= page * page_size:
                            break
                
                # 分页处理
                start_idx = (page - 1) * page_size
                end_idx = start_idx + page_size
                paginated_logs = logs[start_idx:end_idx]
            else:
                paginated_logs = []
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': {
                    'logs': paginated_logs,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': len(logs),
                        'total_lines': total_lines
                    },
                    'available_logs': available_logs,
                    'current_file': log_file
                }
            }))
        except Exception as e:
            logging.error(f"SystemLogsHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))
    
    def _parse_log_line(self, line: str, log_file: str) -> dict:
        """
        解析日志行
        
        支持多种日志格式：
        1. 标准格式：时间戳 - logger名称 - 级别 - 消息
        2. 简化格式：时间戳 消息
        3. 基础格式：时间戳 消息（logging.basicConfig默认格式）
        
        Args:
            line: 日志行内容
            log_file: 日志文件名
            
        Returns:
            解析后的日志字典，包含 timestamp, logger, level, message, file, raw
        """
        import re
        from datetime import datetime
        
        # 尝试解析不同的日志格式
        # 格式1: 2024-01-01 12:00:00 - logger_name - INFO - message
        pattern1 = r'^(\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?)\s*-\s*([^-]+)\s*-\s*(\w+)\s*-\s*(.+)$'
        # 格式2: 2024-01-01 12:00:00,123 message (带毫秒)
        pattern2 = r'^(\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?)\s+(.+)$'
        # 格式3: 2024-01-01 12:00:00 message (标准格式，如 logging.basicConfig 的默认格式)
        pattern3 = r'^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}(?:,\d+)?)\s+(.+)$'
        
        match1 = re.match(pattern1, line)
        if match1:
            timestamp_str, logger_name, level, message = match1.groups()
            timestamp = self._parse_timestamp(timestamp_str)
            return {
                'timestamp': timestamp,
                'logger': logger_name.strip(),
                'level': level.upper(),
                'message': message,
                'file': log_file,
                'raw': line
            }
        
        match2 = re.match(pattern2, line)
        if match2:
            timestamp_str, message = match2.groups()
            timestamp = self._parse_timestamp(timestamp_str)
            return {
                'timestamp': timestamp,
                'logger': 'unknown',
                'level': self._detect_level(message),
                'message': message,
                'file': log_file,
                'raw': line
            }
        
        match3 = re.match(pattern3, line)
        if match3:
            timestamp_str, message = match3.groups()
            timestamp = self._parse_timestamp(timestamp_str)
            return {
                'timestamp': timestamp,
                'logger': 'unknown',
                'level': self._detect_level(message),
                'message': message,
                'file': log_file,
                'raw': line
            }
        
        # 如果无法解析，返回原始行
        return {
            'timestamp': None,
            'logger': 'unknown',
            'level': self._detect_level(line),
            'message': line,
            'file': log_file,
            'raw': line
        }
    
    def _parse_timestamp(self, timestamp_str: str) -> str:
        """
        解析时间戳字符串
        
        支持多种时间格式：
        - %Y-%m-%d %H:%M:%S.%f (带微秒)
        - %Y-%m-%d %H:%M:%S (标准格式)
        - %Y-%m-%dT%H:%M:%S.%f (ISO格式带微秒)
        - %Y-%m-%dT%H:%M:%S (ISO格式)
        - %Y/%m/%d %H:%M:%S (斜杠分隔)
        
        Args:
            timestamp_str: 时间戳字符串
            
        Returns:
            ISO格式的时间字符串，如果解析失败返回 None
        """
        from datetime import datetime
        import re
        
        if not timestamp_str:
            return None
        
        # 清理时间戳字符串
        timestamp_str = timestamp_str.strip()
        
        # 处理毫秒部分（可能是逗号或点号分隔）
        if ',' in timestamp_str:
            timestamp_str = timestamp_str.replace(',', '.')
        
        # 尝试多种时间格式
        formats = [
            '%Y-%m-%d %H:%M:%S.%f',  # 带微秒
            '%Y-%m-%d %H:%M:%S',     # 标准格式
            '%Y-%m-%dT%H:%M:%S.%f',  # ISO格式带微秒
            '%Y-%m-%dT%H:%M:%S',     # ISO格式
            '%Y/%m/%d %H:%M:%S',     # 斜杠分隔日期
            '%Y-%m-%d %H:%M:%S.%f',  # 再次尝试（防止顺序问题）
        ]
        
        for fmt in formats:
            try:
                # 如果格式包含微秒但字符串没有，跳过
                if '.%f' in fmt and '.' not in timestamp_str:
                    # 尝试不带微秒的格式
                    fmt_without_f = fmt.replace('.%f', '')
                    try:
                        dt = datetime.strptime(timestamp_str, fmt_without_f)
                        return dt.isoformat()
                    except:
                        continue
                
                dt = datetime.strptime(timestamp_str, fmt)
                return dt.isoformat()
            except ValueError:
                continue
            except Exception:
                continue
        
        # 如果所有格式都失败，返回 None
        logging.warning(f"无法解析时间戳: {timestamp_str}")
        return None
    
    def _detect_level(self, message: str) -> str:
        """
        检测日志级别
        
        通过消息内容中的关键词判断日志级别
        
        Args:
            message: 日志消息内容
            
        Returns:
            日志级别（ERROR, WARNING, INFO, DEBUG），默认为 INFO
        """
        message_upper = message.upper()
        if 'ERROR' in message_upper or 'CRITICAL' in message_upper:
            return 'ERROR'
        elif 'WARNING' in message_upper or 'WARN' in message_upper:
            return 'WARNING'
        elif 'INFO' in message_upper:
            return 'INFO'
        elif 'DEBUG' in message_upper:
            return 'DEBUG'
        else:
            return 'INFO'


class SystemManagementModule(BaseModule):
    """系统管理模块"""
    
    def __init__(self):
        super().__init__(
            module_id='system-management',
            module_name='系统管理',
            module_path='/joestock/system'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        """获取系统管理模块的所有路由"""
        return [
            ModuleRoute(r"/joestock/api/system/settings", SystemSettingsHandler),
            ModuleRoute(r"/joestock/api/system/logs", SystemLogsHandler),
        ]

