#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
AI 分析配置管理 Handler
提供配置的增删改查 API 接口
"""

import json
import logging
from abc import ABC
from tornado import gen
import tornado.escape
import datetime
from decimal import Decimal

import joestock.web.base as webBase
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

__author__ = 'myh'
__date__ = '2025/11/16'


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


class AIConfigHandler(webBase.BaseHandler, ABC):
    """AI 配置管理页面 Handler"""
    @gen.coroutine
    def get(self):
        left_menu = webBase.GetLeftMenu(self.request.uri)
        self.render("ai_config.html",
                    leftMenu=left_menu)


class GetAIConfigListHandler(webBase.BaseHandler, ABC):
    """获取 AI 配置列表"""
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            category = self.get_argument("category", default=None, strip=False)
            is_active = self.get_argument("is_active", default=None, strip=False)
            page = int(self.get_argument("page", default="1", strip=False))
            page_size = int(self.get_argument("page_size", default="100", strip=False))
            
            # 构建查询条件
            where_clauses = []
            where_params = []
            
            if category:
                where_clauses.append("category = %s")
                where_params.append(category)
            
            if is_active is not None and is_active != '':
                where_clauses.append("is_active = %s")
                # 安全处理 is_active 参数
                if isinstance(is_active, str):
                    where_params.append(1 if is_active.lower() in ('true', '1', 'yes') else 0)
                else:
                    where_params.append(1 if is_active else 0)
            
            # 构建 WHERE 子句
            if where_clauses:
                where_sql = " WHERE " + " AND ".join(where_clauses)
            else:
                where_sql = ""
            
            # 计算总数
            count_sql = "SELECT COUNT(*) as total FROM ai_config" + where_sql
            if where_params:
                count_result = self.db.query(count_sql, where_params)
            else:
                count_result = self.db.query(count_sql)
            total = count_result[0]['total'] if count_result else 0
            
            # 查询数据
            offset = (page - 1) * page_size
            sql = f"""
                SELECT id, config_key, config_value, config_type, description, 
                       category, is_active, created_at, updated_at
                FROM ai_config{where_sql}
                ORDER BY category, config_key
                LIMIT {page_size} OFFSET {offset}
            """
            # 如果有 WHERE 参数，使用参数化查询；否则直接查询
            if where_params:
                configs = self.db.query(sql, where_params)
            else:
                configs = self.db.query(sql)
            
            # 格式化数据
            formatted_configs = []
            for config in configs:
                config_dict = {}
                for key, value in config.items():
                    if isinstance(value, datetime.datetime):
                        config_dict[key] = value.strftime("%Y-%m-%d %H:%M:%S")
                    elif isinstance(value, Decimal):
                        config_dict[key] = float(value)
                    elif key == 'is_active':
                        # BIT 类型字段处理：转换为布尔值
                        if value is None:
                            config_dict[key] = False
                        elif isinstance(value, (int, bool)):
                            config_dict[key] = bool(value)
                        elif isinstance(value, bytes):
                            # MySQL BIT 类型可能返回 bytes
                            config_dict[key] = bool(int.from_bytes(value, byteorder='big'))
                        else:
                            config_dict[key] = bool(value)
                    else:
                        config_dict[key] = value
                formatted_configs.append(config_dict)
            
            response = {
                "status": "success",
                "data": formatted_configs,
                "total": total,
                "page": page,
                "page_size": page_size
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"获取配置列表失败: {e}", exc_info=True)
            error_msg = str(e)
            # 检查是否是表不存在
            if "doesn't exist" in error_msg.lower() or "does not exist" in error_msg.lower() or "Table" in error_msg:
                error_msg = "配置表不存在，请先执行数据库初始化脚本 (init_ai_config.sql)"
            error_response = {
                "status": "error",
                "message": f"获取配置列表失败: {error_msg}",
                "data": [],
                "total": 0,
                "page": 1,
                "page_size": 100
            }
            self.write(tornado.escape.json_encode(error_response))


class GetAIConfigHandler(webBase.BaseHandler, ABC):
    """获取单个配置项"""
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            config_id = self.get_argument("id", default=None, strip=False)
            config_key = self.get_argument("config_key", default=None, strip=False)
            
            if not config_id and not config_key:
                error_response = {
                    "status": "error",
                    "message": "请提供配置ID或配置键"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            if config_id:
                sql = "SELECT * FROM ai_config WHERE id = %s"
                params = [config_id]
            else:
                sql = "SELECT * FROM ai_config WHERE config_key = %s"
                params = [config_key]
            
            result = self.db.query(sql, params)
            
            if not result:
                error_response = {
                    "status": "error",
                    "message": "配置不存在"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            config = result[0]
            config_dict = {}
            for key, value in config.items():
                if isinstance(value, datetime.datetime):
                    config_dict[key] = value.strftime("%Y-%m-%d %H:%M:%S")
                elif isinstance(value, Decimal):
                    config_dict[key] = float(value)
                else:
                    config_dict[key] = value
            
            response = {
                "status": "success",
                "data": config_dict
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"获取配置失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取配置失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))


class SaveAIConfigHandler(webBase.BaseHandler, ABC):
    """保存配置（新增或更新）"""
    def post(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 解析请求体
            try:
                data = json.loads(self.request.body.decode('utf-8'))
            except:
                data = {}
            
            config_id = data.get("id")
            config_key = data.get("config_key", "").strip()
            config_value = data.get("config_value", "").strip()
            config_type = data.get("config_type", "string").strip()
            description = data.get("description", "").strip()
            category = data.get("category", "general").strip()
            is_active = data.get("is_active", True)
            
            if not config_key:
                error_response = {
                    "status": "error",
                    "message": "配置键不能为空"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            now = datetime.datetime.now()
            
            if config_id:
                # 更新配置
                # 确保所有值都不为 None
                config_value = config_value or ''
                config_type = config_type or 'string'
                description = description or ''
                category = category or 'general'
                
                sql = "UPDATE ai_config SET config_value = %s, config_type = %s, description = %s, category = %s, is_active = %s, updated_at = %s WHERE id = %s"
                # torndb execute 方法需要将参数作为位置参数传递
                self.db.execute(sql, config_value, config_type, description, category, 
                               1 if is_active else 0, now, config_id)
                message = "配置更新成功"
            else:
                # 检查是否已存在
                check_sql = "SELECT id FROM ai_config WHERE config_key = %s"
                existing = self.db.query(check_sql, [config_key])
                
                if existing:
                    error_response = {
                        "status": "error",
                        "message": f"配置键 '{config_key}' 已存在"
                    }
                    self.write(tornado.escape.json_encode(error_response))
                    return
                
                # 新增配置
                # 确保所有值都不为 None
                config_key = config_key or ''
                config_value = config_value or ''
                config_type = config_type or 'string'
                description = description or ''
                category = category or 'general'
                
                sql = "INSERT INTO ai_config (config_key, config_value, config_type, description, category, is_active, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
                # torndb execute 方法需要将参数作为位置参数传递
                self.db.execute(sql, config_key, config_value, config_type, description, 
                               category, 1 if is_active else 0, now, now)
                config_id = self.db.lastrowid()
                message = "配置添加成功"
            
            response = {
                "status": "success",
                "message": message,
                "data": {"id": config_id}
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"保存配置失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"保存配置失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))


class DeleteAIConfigHandler(webBase.BaseHandler, ABC):
    """删除配置"""
    def post(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 解析请求体
            try:
                data = json.loads(self.request.body.decode('utf-8'))
            except:
                data = {}
            
            config_id = data.get("id")
            
            if not config_id:
                error_response = {
                    "status": "error",
                    "message": "请提供配置ID"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            # 删除配置
            sql = "DELETE FROM ai_config WHERE id = %s"
            self.db.execute(sql, [config_id])
            
            response = {
                "status": "success",
                "message": "配置删除成功"
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"删除配置失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"删除配置失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))


class GetAIConfigCategoriesHandler(webBase.BaseHandler, ABC):
    """获取配置分类列表"""
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            sql = "SELECT DISTINCT category FROM ai_config ORDER BY category"
            result = self.db.query(sql)
            
            categories = [row['category'] for row in result if row.get('category')]
            
            response = {
                "status": "success",
                "data": categories
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"获取分类列表失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取分类列表失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))


class GetAIConfigByCategoryHandler(webBase.BaseHandler, ABC):
    """按分类获取配置（用于前端默认值）"""
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            category = self.get_argument("category", default="llm", strip=False)
            only_active = self.get_argument("only_active", default="true", strip=False)
            
            where_clause = "category = %s"
            params = [category]
            
            if only_active.lower() in ('true', '1', 'yes'):
                where_clause += " AND is_active = 1"
            
            sql = f"""
                SELECT config_key, config_value, config_type, description
                FROM ai_config
                WHERE {where_clause}
                ORDER BY config_key
            """
            result = self.db.query(sql, params)
            
            config_dict = {}
            for row in result:
                config_dict[row['config_key']] = {
                    'value': row['config_value'],
                    'type': row['config_type'],
                    'description': row.get('description', '')
                }
            
            response = {
                "status": "success",
                "data": config_dict
            }
            self.write(tornado.escape.json_encode(response))
            
        except Exception as e:
            logging.error(f"获取分类配置失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取分类配置失败: {str(e)}"
            }
            self.write(tornado.escape.json_encode(error_response))

