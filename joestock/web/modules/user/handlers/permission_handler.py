#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
权限管理 Handler
"""

import logging
from typing import Optional
import joestock.web.base as webBase
from tornado import gen
import tornado.escape
import pymysql
import joestock.lib.database as mdb


class PermissionHandler(webBase.BaseHandler):
    """权限管理 Handler"""
    
    def _get_user_id_from_session(self) -> Optional[int]:
        """从会话中获取用户ID"""
        session_token = self.get_cookie('session_token')
        if not session_token:
            return None
        
        try:
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            cursor.execute(
                "SELECT user_id FROM user_session WHERE session_token = %s AND expires_at > NOW()",
                (session_token,)
            )
            result = cursor.fetchone()
            cursor.close()
            if result:
                return result['user_id']
        except Exception as e:
            logging.error(f"获取用户会话失败: {e}")
        return None
    
    @gen.coroutine
    def get(self):
        """获取用户权限"""
        try:
            user_id = self._get_user_id_from_session()
            if not user_id:
                self.set_status(401)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '未登录'
                }))
                return
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            
            # 获取用户信息
            cursor.execute(
                "SELECT is_admin FROM user_account WHERE id = %s",
                (user_id,)
            )
            user = cursor.fetchone()
            
            if not user:
                cursor.close()
                self.set_status(404)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户不存在'
                }))
                return
            
            # 构建权限列表
            permissions = []
            if user['is_admin']:
                permissions = [
                    'config:view',
                    'config:edit',
                    'trade:execute',
                    'trade:view',
                    'data:view',
                    'data:edit',
                    'user:manage'
                ]
            else:
                # 普通用户默认权限
                permissions = [
                    'config:view',
                    'trade:view',
                    'data:view'
                ]
            
            cursor.close()
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': {
                    'permissions': permissions,
                    'is_admin': bool(user['is_admin'])
                }
            }))
        except Exception as e:
            logging.error(f"获取权限失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'获取权限失败: {str(e)}'
            }))


class CheckPermissionHandler(webBase.BaseHandler):
    """检查权限 Handler"""
    
    def _get_user_id_from_session(self) -> Optional[int]:
        """从会话中获取用户ID"""
        session_token = self.get_cookie('session_token')
        if not session_token:
            return None
        
        try:
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            cursor.execute(
                "SELECT user_id FROM user_session WHERE session_token = %s AND expires_at > NOW()",
                (session_token,)
            )
            result = cursor.fetchone()
            cursor.close()
            if result:
                return result['user_id']
        except Exception as e:
            logging.error(f"获取用户会话失败: {e}")
        return None
    
    @gen.coroutine
    def post(self):
        """检查用户是否有指定权限"""
        try:
            user_id = self._get_user_id_from_session()
            if not user_id:
                self.set_status(401)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '未登录',
                    'has_permission': False
                }))
                return
            
            data = tornado.escape.json_decode(self.request.body)
            permission = data.get('permission', '').strip()
            require_admin = data.get('require_admin', False)
            
            if not permission and not require_admin:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '请指定权限或管理员要求'
                }))
                return
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            
            # 获取用户信息
            cursor.execute(
                "SELECT is_admin FROM user_account WHERE id = %s",
                (user_id,)
            )
            user = cursor.fetchone()
            cursor.close()
            
            if not user:
                self.set_status(404)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户不存在',
                    'has_permission': False
                }))
                return
            
            has_permission = False
            
            # 检查管理员权限
            if require_admin:
                has_permission = bool(user['is_admin'])
            else:
                # 管理员拥有所有权限
                if user['is_admin']:
                    has_permission = True
                else:
                    # 检查具体权限（这里可以根据实际需求扩展权限表）
                    # 目前使用简单的权限映射
                    default_permissions = ['config:view', 'trade:view', 'data:view']
                    has_permission = permission in default_permissions
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'has_permission': has_permission
            }))
        except Exception as e:
            logging.error(f"检查权限失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'检查权限失败: {str(e)}',
                'has_permission': False
            }))

