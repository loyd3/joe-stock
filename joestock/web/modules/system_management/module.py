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
from tornado import gen


class MenuHandler(webBase.BaseHandler):
    """菜单管理 API

    GET  /joestock/api/menu                    -> 返回菜单项数组
    GET  /joestock/api/menu/type-([^/]+)       -> 返回特定类型的菜单项
    POST /joestock/api/menu                    -> 保存整个菜单列表（数组）
    """

    @gen.coroutine
    def get(self, menu_type=None):
        try:
            try:
                if menu_type:
                    # 移除前缀"type-"并解码URL编码的类型名
                    menu_type = menu_type.replace('type-', '')
                    menu_items = self.db.query("""
                        SELECT id, type, name, url, icon, table_name, spa_path, `order`, is_enabled
                        FROM system_menu
                        WHERE type = %s
                        ORDER BY `order` ASC, id ASC
                    """, menu_type)
                else:
                    # 获取所有菜单
                    menu_items = self.db.query("""
                        SELECT id, type, name, url, icon, table_name, spa_path, `order`, is_enabled
                        FROM system_menu
                        ORDER BY `order` ASC, id ASC
                    """)
                    
                if menu_items is None:
                    menu_items = []
            except Exception as e:
                logging.warning(f"system_menu表可能不存在或查询失败: {e}")
                menu_items = []

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': menu_items
            }))
        except Exception as e:
            logging.error(f"MenuHandler.get异常: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))

    @gen.coroutine
    def post(self):
        try:
            import json
            payload = json.loads(self.request.body.decode('utf-8') or '{}')
            items = payload.get('menu_items') or payload.get('data') or []

            # 保存：删除全部并插入
            try:
                self.db.execute('START TRANSACTION')
                self.db.execute('DELETE FROM system_menu')
                for idx, it in enumerate(items):
                    self.db.execute("""
                        INSERT INTO system_menu (type, name, url, icon, table_name, spa_path, `order`, is_enabled)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        it.get('type', '其他'), it.get('name', ''), it.get('url', ''), it.get('icon', ''),
                        it.get('table_name'), it.get('spa_path'), it.get('order', idx), int(bool(it.get('is_enabled', True)))
                    ))
                self.db.execute('COMMIT')
            except Exception as e:
                self.db.execute('ROLLBACK')
                raise

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({'status': 'success', 'message': '保存成功'}))
        except Exception as e:
            logging.error(f"MenuHandler.post异常: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))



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
    
    @gen.coroutine
    def delete(self):
        """
        清空系统日志
        
        删除指定的日志文件（如果提供了file参数），或删除所有日志文件
        同时清除数据库中保存的日志数据（auto_trade_logs表）
        
        查询参数：
        - file: 日志文件名（可选），如果不提供则删除所有日志文件
        
        返回格式：
        {
            "status": "success",
            "message": "清空日志成功",
            "data": {
                "deleted_files": [...],
                "deleted_db_records": 0
            }
        }
        """
        try:
            import os
            from pathlib import Path
            
            # 获取日志目录
            project_root = Path(__file__).parent.parent.parent.parent.parent
            log_dir = project_root / "joestock" / "log"
            
            # 获取参数
            log_file = self.get_argument('file', None)  # 如果提供，只删除指定文件
            
            deleted_files = []
            deleted_db_records = 0
            
            # 删除日志文件
            if log_dir.exists():
                if log_file:
                    # 删除指定文件
                    log_file_path = log_dir / log_file
                    if log_file_path.exists() and log_file_path.suffix == '.log':
                        log_file_path.unlink()
                        deleted_files.append(log_file)
                else:
                    # 删除所有 .log 文件
                    for log_file_path in log_dir.glob('*.log'):
                        log_file_path.unlink()
                        deleted_files.append(log_file_path.name)
            
            # 清除数据库中的日志数据
            try:
                import joestock.lib.database as mdb
                from sqlalchemy import text
                
                # 清除 auto_trade_logs 表中的所有数据
                with mdb.engine().connect() as conn:
                    result = conn.execute(text("DELETE FROM auto_trade_logs"))
                    deleted_db_records = result.rowcount
                    conn.commit()
            except Exception as db_error:
                # 如果数据库操作失败，记录错误但不影响文件删除
                logging.warning(f"清除数据库日志数据失败: {db_error}")
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': f'清空日志成功，已删除 {len(deleted_files)} 个日志文件，清除 {deleted_db_records} 条数据库记录',
                'data': {
                    'deleted_files': deleted_files,
                    'deleted_db_records': deleted_db_records
                }
            }))
        except Exception as e:
            logging.error(f"SystemLogsHandler.delete 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class MenuHandler(webBase.BaseHandler):
    """
    菜单管理接口
    GET  /joestock/api/menu         -> 返回菜单数组
    POST /joestock/api/menu         -> 接受 { menu_items: [...] } 并替换系统菜单表
    """
    @gen.coroutine
    def get(self, menu_type=None):
        try:
            try:
                if menu_type:
                    # 移除前缀"type-"并解码URL编码的类型名
                    menu_type = menu_type.replace('type-', '')
                    raw_items = self.db.query("""
                        SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by
                        FROM system_menu
                        WHERE type = %s
                        ORDER BY COALESCE(parent_id, 0), `order` ASC, id ASC
                    """, menu_type)
                else:
                    # 获取所有菜单，按同级排序（parent_id相同或都为null的菜单项按order排序）
                    raw_items = self.db.query("""
                        SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by
                        FROM system_menu
                        ORDER BY COALESCE(parent_id, 0), `order` ASC, id ASC
                    """)
                
                if raw_items is None:
                    raw_items = []
                
                # 构建树形结构
                menu_dict = {}
                root_menus = []
                
                # 第一遍：创建所有菜单项的映射
                for it in raw_items:
                    mapped = dict(it)
                    # 安全措施：不向前端返回 table_name，避免暴露数据库表名
                    # 移除 table_name 字段，只保留 id 用于后端查询
                    if 'table_name' in mapped:
                        del mapped['table_name']
                    # camelCase aliases
                    # 不再设置 tableName，前端应使用 menu_id 来获取数据
                    mapped['spaPath'] = it.get('spa_path')
                    mapped['parentId'] = it.get('parent_id')
                    mapped['isRealtime'] = bool(it.get('is_realtime')) if it.get('is_realtime') is not None else None
                    mapped['orderBy'] = it.get('order_by')
                    mapped['orderColumns'] = it.get('order_columns')
                    mapped['isEnabled'] = bool(it.get('is_enabled')) if it.get('is_enabled') is not None else None
                    mapped['children'] = []
                    mapped['columns'] = []
                    mapped['columnNames'] = []
                    
                    menu_id = it.get('id')
                    if menu_id:
                        menu_dict[menu_id] = mapped
                    
                    # 如果没有父菜单，作为根菜单
                    if not it.get('parent_id'):
                        root_menus.append(mapped)
                
                # 第二遍：建立父子关系
                for it in raw_items:
                    parent_id = it.get('parent_id')
                    menu_id = it.get('id')
                    if parent_id and parent_id in menu_dict and menu_id in menu_dict:
                        parent = menu_dict[parent_id]
                        child = menu_dict[menu_id]
                        parent['children'].append(child)
                
                # 第三遍：递归排序
                def sort_children(menu_item):
                    if menu_item.get('children'):
                        menu_item['children'].sort(key=lambda x: (x.get('order', 0), x.get('id', 0)))
                        for child in menu_item['children']:
                            sort_children(child)
                
                # 排序根菜单及其所有子菜单
                root_menus.sort(key=lambda x: (x.get('order', 0), x.get('id', 0)))
                for item in root_menus:
                    sort_children(item)
                
                menu_items = root_menus
            except Exception as e:
                logging.warning(f"system_menu 表可能不存在: {e}")
                menu_items = []

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': menu_items
            }))
        except Exception as e:
            logging.error(f"MenuHandler.get 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({ 'status': 'error', 'message': str(e) }))

    @gen.coroutine
    def post(self):
        try:
            import json
            body = json.loads(self.request.body.decode('utf-8') or '{}')
            menu_items = body.get('menu_items', [])

            # 简单替换：清空并插入新记录（事务）
            self.db.execute('START TRANSACTION')
            try:
                self.db.execute('DELETE FROM system_menu')
                for idx, item in enumerate(menu_items):
                    self.db.execute("""
                        INSERT INTO system_menu
                        (type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        item.get('type', '其他'),
                        item.get('name', ''),
                        item.get('url', ''),
                        item.get('icon', ''),
                        item.get('table_name'),
                        item.get('spa_path'),
                        item.get('order', idx),
                        item.get('parent_id'),
                        item.get('is_enabled', 1),
                        item.get('is_realtime', 0),
                        item.get('order_columns'),
                        item.get('order_by')
                    ))
                self.db.execute('COMMIT')
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({'status': 'success', 'message': '保存成功'}))
            except Exception as e:
                self.db.execute('ROLLBACK')
                raise
        except Exception as e:
            logging.error(f"MenuHandler.post 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({ 'status': 'error', 'message': str(e) }))


class MenuCreateHandler(webBase.BaseHandler):
    """Create a single menu item
    POST /joestock/api/menu/create
    Body: JSON object for a single menu item
    """
    @gen.coroutine
    def post(self):
        try:
            import json
            data = json.loads(self.request.body.decode('utf-8') or '{}')
            # validate
            name = data.get('name')
            if not name:
                self.set_status(400)
                return self.write(tornado.escape.json_encode({'status': 'error', 'message': 'name 不能为空'}))

            params = (
                data.get('type', '其他'),
                name,
                data.get('url') or '',
                data.get('icon') or '',
                data.get('table_name'),
                data.get('spa_path'),
                data.get('order', 0),
                data.get('parent_id'),
                data.get('is_enabled', 1),
                data.get('is_realtime', 0),
                data.get('order_columns'),
                data.get('order_by')
            )
            self.db.execute("""
                INSERT INTO system_menu
                (type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, params)

            # return the last inserted row
            item = self.db.query("SELECT * FROM system_menu ORDER BY id DESC LIMIT 1")
            item = item[0] if item else None
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({'status': 'success', 'data': item}))
        except Exception as e:
            logging.error(f"MenuCreateHandler.post 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))


class MenuItemHandler(webBase.BaseHandler):
    """Handle single menu item by id: GET, PUT, DELETE
    /joestock/api/menu/{id}
    """
    @gen.coroutine
    def get(self, item_id):
        try:
            row = self.db.get('SELECT * FROM system_menu WHERE id = %s', item_id)
            if not row:
                self.set_status(404)
                return self.write(tornado.escape.json_encode({'status': 'error', 'message': 'not found'}))
            # Convert datetime objects to strings
            for key, value in row.items():
                if hasattr(value, 'strftime'):
                    row[key] = value.strftime('%Y-%m-%d %H:%M:%S')
            self.write(tornado.escape.json_encode({'status': 'success', 'data': row}))
        except Exception as e:
            logging.error(f"MenuItemHandler.get 异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))

    @gen.coroutine
    def put(self, item_id):
        try:
            import json
            data = json.loads(self.request.body.decode('utf-8') or '{}')
            # validate existence
            if not self.db.get('SELECT 1 FROM system_menu WHERE id = %s', item_id):
                self.set_status(404)
                return self.write(tornado.escape.json_encode({'status': 'error', 'message': 'not found'}))

            # prepare update set
            fields = []
            params = []
            # 支持两种字段名格式：snake_case 和 camelCase
            field_mapping = {
                'type': 'type',
                'name': 'name',
                'url': 'url',
                'icon': 'icon',
                'table_name': 'table_name',
                'tableName': 'table_name',
                'spa_path': 'spa_path',
                'spaPath': 'spa_path',
                'order': 'order',
                'parent_id': 'parent_id',
                'parentId': 'parent_id',
                'is_enabled': 'is_enabled',
                'isEnabled': 'is_enabled',
                'is_realtime': 'is_realtime',
                'isRealtime': 'is_realtime',
                'order_columns': 'order_columns',
                'orderColumns': 'order_columns',
                'order_by': 'order_by',
                'orderBy': 'order_by'
            }
            for k, db_field in field_mapping.items():
                if k in data:
                    if db_field not in [f.replace('`', '') for f in fields]:
                        fields.append(f"`{db_field}` = %s")
                        params.append(data[k])
            if not fields:
                return self.write(tornado.escape.json_encode({'status': 'success', 'message': 'no changes'}))
            params.append(item_id)
            sql = f"UPDATE system_menu SET {', '.join(fields)} WHERE id = %s"
            self.db.execute(sql, *params)
            row = self.db.get('SELECT * FROM system_menu WHERE id = %s', item_id)
            # Convert datetime objects to strings
            if row:
                for key, value in row.items():
                    if hasattr(value, 'strftime'):
                        row[key] = value.strftime('%Y-%m-%d %H:%M:%S')
            self.write(tornado.escape.json_encode({'status': 'success', 'data': row}))
        except Exception as e:
            logging.error(f"MenuItemHandler.put 异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))

    @gen.coroutine
    def delete(self, item_id):
        try:
            self.db.execute('DELETE FROM system_menu WHERE id = %s', item_id)
            self.write(tornado.escape.json_encode({'status': 'success', 'message': 'deleted'}))
        except Exception as e:
            logging.error(f"MenuItemHandler.delete 异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({'status': 'error', 'message': str(e)}))


class MenuIdByTableNameHandler(webBase.BaseHandler):
    """
    通过表名查找菜单ID（内部使用，用于向后兼容）
    注意：此接口仅用于向后兼容，不推荐使用
    GET /joestock/api/menu/id-by-table-name?table_name=xxx
    """
    @gen.coroutine
    def get(self):
        try:
            table_name = self.get_argument("table_name", default=None, strip=False)
            if not table_name:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': 'table_name 参数不能为空'
                }))
                return
            
            # 查询菜单ID
            menu_item = self.db.get("""
                SELECT id FROM system_menu 
                WHERE table_name = %s AND is_enabled = 1 
                LIMIT 1
            """, table_name)
            
            if menu_item and menu_item.get('id'):
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': {
                        'menu_id': menu_item.get('id'),
                        'table_name': table_name
                    }
                }))
            else:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': f'未找到表名 {table_name} 对应的菜单项'
                }))
        except Exception as e:
            logging.error(f"MenuIdByTableNameHandler 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class MenuTabsByParentIdHandler(webBase.BaseHandler):
    """
    通过父菜单ID获取子菜单（tabs）
    GET /joestock/api/menu/tabs-by-parent-id?parent_id=xxx
    """
    @gen.coroutine
    def get(self):
        try:
            parent_id = self.get_argument("parent_id", default=None, strip=False)
            if not parent_id:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': 'parent_id 参数不能为空'
                }))
                return
            
            try:
                parent_id_int = int(parent_id)
            except ValueError:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': 'parent_id 必须是有效的数字'
                }))
                return
            
            # 查询子菜单（tabs）
            raw_items = self.db.query("""
                SELECT id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by
                FROM system_menu
                WHERE parent_id = %s AND is_enabled = 1
                ORDER BY `order` ASC, id ASC
            """, parent_id_int)
            
            if raw_items is None:
                raw_items = []
            
            # 构建返回数据（不返回 table_name 给前端）
            tabs = []
            for it in raw_items:
                mapped = dict(it)
                # 安全措施：不向前端返回 table_name
                if 'table_name' in mapped:
                    del mapped['table_name']
                # camelCase aliases
                mapped['spaPath'] = it.get('spa_path')
                mapped['parentId'] = it.get('parent_id')
                mapped['isRealtime'] = bool(it.get('is_realtime')) if it.get('is_realtime') is not None else None
                mapped['orderBy'] = it.get('order_by')
                mapped['orderColumns'] = it.get('order_columns')
                mapped['isEnabled'] = bool(it.get('is_enabled')) if it.get('is_enabled') is not None else None
                mapped['children'] = []
                mapped['columns'] = []
                mapped['columnNames'] = []
                tabs.append(mapped)
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': tabs
            }))
        except Exception as e:
            logging.error(f"MenuTabsByParentIdHandler 处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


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
            ModuleRoute(r"/joestock/api/menu", MenuHandler),
            ModuleRoute(r"/joestock/api/menu/type-([^/]+)", MenuHandler),
            ModuleRoute(r"/joestock/api/menu/create", MenuCreateHandler),
            ModuleRoute(r"/joestock/api/menu/([0-9]+)", MenuItemHandler),
            ModuleRoute(r"/joestock/api/menu/id-by-table-name", MenuIdByTableNameHandler),
            ModuleRoute(r"/joestock/api/menu/tabs-by-parent-id", MenuTabsByParentIdHandler),
        ]

