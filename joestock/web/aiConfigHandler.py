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

__author__ = 'joe'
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
    
    def _init_default_configs_for_user(self, user_id: int):
        """为用户初始化默认的非大模型配置"""
        import datetime
        
        # 非大模型默认配置（不包括 LLM 提供商和 API 密钥）
        default_configs = [
            # 分析参数配置
            {
                'config_key': 'research_depth_default',
                'config_value': '3',
                'config_type': 'number',
                'description': '默认研究深度 (1-5)',
                'category': 'analysis',
                'is_active': True
            },
            {
                'config_key': 'analysts_default',
                'config_value': 'market,social,news,fundamentals',
                'config_type': 'string',
                'description': '默认分析师列表',
                'category': 'analysis',
                'is_active': True
            },
            {
                'config_key': 'analysis_timeout',
                'config_value': '300',
                'config_type': 'number',
                'description': '分析超时时间（秒）',
                'category': 'analysis',
                'is_active': True
            },
            {
                'config_key': 'max_retries',
                'config_value': '3',
                'config_type': 'number',
                'description': '最大重试次数',
                'category': 'analysis',
                'is_active': True
            },
            # 决策平衡配置
            {
                'config_key': 'balance_enabled',
                'config_value': 'true',
                'config_type': 'boolean',
                'description': '是否启用决策平衡',
                'category': 'balance',
                'is_active': True
            },
            {
                'config_key': 'balance_history_size',
                'config_value': '50',
                'config_type': 'number',
                'description': '决策历史记录大小',
                'category': 'balance',
                'is_active': True
            },
            {
                'config_key': 'balance_threshold_high',
                'config_value': '0.50',
                'config_type': 'number',
                'description': '高占比阈值（超过此值会调整）',
                'category': 'balance',
                'is_active': True
            },
            {
                'config_key': 'balance_threshold_low',
                'config_value': '0.20',
                'config_type': 'number',
                'description': '低占比阈值（低于此值会提升）',
                'category': 'balance',
                'is_active': True
            },
            {
                'config_key': 'balance_confidence_threshold',
                'config_value': '0.75',
                'config_type': 'number',
                'description': '高置信度阈值（超过此值不调整）',
                'category': 'balance',
                'is_active': True
            },
            # 数据源配置
            {
                'config_key': 'data_source_primary',
                'config_value': 'akshare',
                'config_type': 'string',
                'description': '主要数据源',
                'category': 'data_source',
                'is_active': True
            },
            {
                'config_key': 'data_source_backup',
                'config_value': 'tushare',
                'config_type': 'string',
                'description': '备用数据源',
                'category': 'data_source',
                'is_active': True
            },
            {
                'config_key': 'data_cache_enabled',
                'config_value': 'true',
                'config_type': 'boolean',
                'description': '是否启用数据缓存',
                'category': 'data_source',
                'is_active': True
            },
            {
                'config_key': 'data_cache_ttl',
                'config_value': '3600',
                'config_type': 'number',
                'description': '数据缓存过期时间（秒）',
                'category': 'data_source',
                'is_active': True
            },
            # 新闻源配置
            {
                'config_key': 'news_sources',
                'config_value': 'cailianpress,sina,10jqka,xueqiu,hexun',
                'config_type': 'string',
                'description': '新闻源列表（逗号分隔），可选值：cailianpress(财联社),sina(新浪财经),10jqka(同花顺),xueqiu(雪球),hexun(和讯网)',
                'category': 'news_source',
                'is_active': True
            },
            {
                'config_key': 'news_max_count',
                'config_value': '10',
                'config_type': 'number',
                'description': '每次获取的最大新闻数量',
                'category': 'news_source',
                'is_active': True
            },
            # 系统配置
            {
                'config_key': 'log_level',
                'config_value': 'INFO',
                'config_type': 'string',
                'description': '日志级别',
                'category': 'system',
                'is_active': True
            },
            {
                'config_key': 'enable_debug',
                'config_value': 'false',
                'config_type': 'boolean',
                'description': '是否启用调试模式',
                'category': 'system',
                'is_active': True
            }
        ]
        
        now = datetime.datetime.now()
        created_count = 0
        
        for config in default_configs:
            try:
                # 检查配置是否已存在
                check_sql = "SELECT id FROM ai_config WHERE config_key = %s AND user_id = %s"
                existing = self.db.query(check_sql, config['config_key'], user_id)
                
                if not existing:
                    # 创建默认配置
                    insert_sql = """INSERT INTO ai_config 
                                    (config_key, config_value, config_type, description, category, is_active, user_id, created_at, updated_at) 
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                    self.db.execute(
                        insert_sql,
                        config['config_key'],
                        config['config_value'],
                        config['config_type'],
                        config['description'],
                        config['category'],
                        1 if config['is_active'] else 0,
                        user_id,
                        now,
                        now
                    )
                    created_count += 1
            except Exception as e:
                logging.warning(f"初始化默认配置 {config['config_key']} 失败: {e}")
        
        if created_count > 0:
            logging.info(f"为用户 {user_id} 初始化了 {created_count} 个默认配置")
    
    def get(self):
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录",
                    "data": [],
                    "total": 0,
                    "page": 1,
                    "page_size": 100
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            # 检查并初始化默认配置
            self._init_default_configs_for_user(user_id)
            
            # 获取查询参数
            category = self.get_argument("category", default=None, strip=False)
            is_active = self.get_argument("is_active", default=None, strip=False)
            page = int(self.get_argument("page", default="1", strip=False))
            page_size = int(self.get_argument("page_size", default="100", strip=False))
            
            # 构建查询条件
            where_clauses = ["user_id = %s"]  # 只获取当前用户的配置
            where_params = [user_id]
            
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
            where_sql = " WHERE " + " AND ".join(where_clauses)
            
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
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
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
                sql = "SELECT * FROM ai_config WHERE id = %s AND user_id = %s"
                params = [config_id, user_id]
            else:
                sql = "SELECT * FROM ai_config WHERE config_key = %s AND user_id = %s"
                params = [config_key, user_id]
            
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
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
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
            # 不再使用加密，AI key 以明文存储
            
            if not config_key:
                error_response = {
                    "status": "error",
                    "message": "配置键不能为空"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            now = datetime.datetime.now()
            
            if config_id:
                # 更新配置 - 确保只能更新当前用户的配置
                # 确保所有值都不为 None
                config_value = config_value or ''
                config_type = config_type or 'string'
                description = description or ''
                category = category or 'general'
                
                # 首先检查配置是否存在以及是否属于当前用户
                check_sql = "SELECT id, user_id, config_key FROM ai_config WHERE id = %s"
                check_result = self.db.query(check_sql, config_id)
                
                if not check_result:
                    error_response = {
                        "status": "error",
                        "message": "配置不存在"
                    }
                    self.write(tornado.escape.json_encode(error_response))
                    return
                
                existing_config = check_result[0]
                existing_user_id = existing_config.get('user_id')
                existing_config_key = existing_config.get('config_key')
                
                # 如果配置的 user_id 为 NULL（旧数据），需要检查当前用户是否已有相同 config_key 的配置
                if existing_user_id is None:
                    # 检查当前用户是否已有相同 config_key 的配置
                    user_config_check = "SELECT id FROM ai_config WHERE config_key = %s AND user_id = %s"
                    user_existing = self.db.query(user_config_check, existing_config_key, user_id)
                    
                    if user_existing:
                        # 当前用户已有相同 config_key 的配置，删除旧配置，更新用户配置
                        delete_sql = "DELETE FROM ai_config WHERE id = %s AND user_id IS NULL"
                        self.db.execute(delete_sql, config_id)
                        
                        # 更新用户配置 - 使用 execute_rowcount 获取受影响的行数
                        update_sql = "UPDATE ai_config SET config_value = %s, config_type = %s, description = %s, category = %s, is_active = %s, updated_at = %s WHERE id = %s AND user_id = %s"
                        self.db.execute_rowcount(update_sql, config_value, config_type, description, category, 
                                       1 if is_active else 0, now, user_existing[0]['id'], user_id)
                        config_id = user_existing[0]['id']  # 使用用户配置的ID
                    else:
                        # 当前用户没有相同配置，将旧配置关联到当前用户
                        sql = "UPDATE ai_config SET config_value = %s, config_type = %s, description = %s, category = %s, is_active = %s, user_id = %s, updated_at = %s WHERE id = %s AND user_id IS NULL"
                        self.db.execute_rowcount(sql, config_value, config_type, description, category, 
                                       1 if is_active else 0, user_id, now, config_id)
                elif existing_user_id == user_id:
                    # 配置属于当前用户，正常更新 - 使用 execute_rowcount 获取受影响的行数
                    sql = "UPDATE ai_config SET config_value = %s, config_type = %s, description = %s, category = %s, is_active = %s, updated_at = %s WHERE id = %s AND user_id = %s"
                    self.db.execute_rowcount(sql, config_value, config_type, description, category, 
                                   1 if is_active else 0, now, config_id, user_id)
                else:
                    # 配置属于其他用户，无权限修改
                    error_response = {
                        "status": "error",
                        "message": "无权限修改此配置"
                    }
                    self.write(tornado.escape.json_encode(error_response))
                    return
                
                # 验证更新是否成功：重新查询配置
                verify_sql = "SELECT id, config_value FROM ai_config WHERE id = %s AND user_id = %s"
                verify_result = self.db.query(verify_sql, config_id, user_id)
                
                if not verify_result:
                    error_response = {
                        "status": "error",
                        "message": "配置更新失败，请刷新页面后重试"
                    }
                    self.write(tornado.escape.json_encode(error_response))
                    return
                
                message = "配置更新成功"
            else:
                # 检查是否已存在（同一用户的配置）
                check_sql = "SELECT id FROM ai_config WHERE config_key = %s AND user_id = %s"
                existing = self.db.query(check_sql, config_key, user_id)
                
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
                
                sql = "INSERT INTO ai_config (config_key, config_value, config_type, description, category, is_active, user_id, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
                # torndb execute 方法返回 lastrowid
                config_id = self.db.execute(sql, config_key, config_value, config_type, description, 
                               category, 1 if is_active else 0, user_id, now, now)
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
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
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
            
            # 删除配置 - 确保只能删除当前用户的配置
            sql = "DELETE FROM ai_config WHERE id = %s AND user_id = %s"
            affected_rows = self.db.execute(sql, config_id, user_id)
            
            if affected_rows == 0:
                error_response = {
                    "status": "error",
                    "message": "配置不存在或无权限删除"
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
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
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录",
                    "data": []
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            sql = "SELECT DISTINCT category FROM ai_config WHERE user_id = %s ORDER BY category"
            result = self.db.query(sql, user_id)
            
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
            
            # 获取用户ID
            from joestock.web.user_utils import get_user_id_from_session
            user_id = get_user_id_from_session(self)
            
            if not user_id:
                error_response = {
                    "status": "error",
                    "message": "未登录，请先登录",
                    "data": {}
                }
                self.write(tornado.escape.json_encode(error_response))
                return
            
            category = self.get_argument("category", default="llm", strip=False)
            only_active = self.get_argument("only_active", default="true", strip=False)
            
            where_clause = "category = %s AND user_id = %s"
            params = [category, user_id]
            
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

