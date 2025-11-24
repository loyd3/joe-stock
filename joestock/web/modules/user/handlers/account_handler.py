#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
账户管理 Handler
提供用户注册、登录、登出、信息更新等功能

注意：
- 数据库连接管理：使用 pymysql 直接连接，需要在操作完成后关闭连接
- 密码哈希：当前使用 MD5，生产环境建议使用 bcrypt
- 会话管理：会话令牌存储在 Cookie 中，有效期 7 天
"""

import logging
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional
import joestock.web.base as webBase
from tornado import gen
import tornado.escape
import pymysql
import joestock.lib.database as mdb


class AccountHandler(webBase.BaseHandler):
    """
    账户管理 Handler
    
    提供以下功能：
    - POST /api/account: 用户注册
    - GET /api/account: 获取当前登录用户信息
    - PUT /api/account: 更新用户信息
    """
    
    def _get_user_id_from_session(self) -> Optional[int]:
        """
        从会话中获取用户ID
        
        Returns:
            用户ID，如果未登录或会话无效则返回 None
        """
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
    
    def _create_session(self, user_id: int) -> str:
        """
        创建用户会话
        
        Args:
            user_id: 用户ID
            
        Returns:
            会话令牌（session_token）
            
        Raises:
            Exception: 如果数据库操作失败
        """
        session_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(days=7)  # 会话有效期：7天
        ip_address = self.request.remote_ip
        user_agent = self.request.headers.get('User-Agent', '')
        
        try:
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor()
            cursor.execute(
                """INSERT INTO user_session (user_id, session_token, ip_address, user_agent, expires_at)
                   VALUES (%s, %s, %s, %s, %s)""",
                (user_id, session_token, ip_address, user_agent, expires_at)
            )
            db.commit()
            cursor.close()
            return session_token
        except Exception as e:
            logging.error(f"创建会话失败: {e}")
            raise
    
    def _hash_password(self, password: str) -> str:
        """
        密码哈希
        
        Args:
            password: 明文密码
            
        Returns:
            MD5哈希后的密码字符串
            
        Note:
            当前使用MD5哈希，生产环境建议使用bcrypt等更安全的哈希算法
        """
        return hashlib.md5(password.encode('utf-8')).hexdigest()
    
    @gen.coroutine
    def post(self):
        """
        注册新账户
        
        请求体格式：
        {
            "username": "用户名（3-50个字符）",
            "password": "密码（至少6个字符）",
            "email": "邮箱（可选）",
            "nickname": "昵称（可选）"
        }
        
        返回格式：
        {
            "status": "success",
            "message": "注册成功",
            "data": {
                "user_id": 用户ID,
                "username": "用户名"
            }
        }
        """
        try:
            data = tornado.escape.json_decode(self.request.body)
            username = data.get('username', '').strip()
            password = data.get('password', '').strip()
            email = data.get('email', '').strip()
            nickname = data.get('nickname', '').strip()
            
            if not username or not password:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户名和密码不能为空'
                }))
                return
            
            if len(username) < 3 or len(username) > 50:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户名长度必须在3-50个字符之间'
                }))
                return
            
            if len(password) < 6:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '密码长度至少6个字符'
                }))
                return
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            
            # 检查用户名是否已存在
            cursor.execute("SELECT id FROM user_account WHERE username = %s", (username,))
            if cursor.fetchone():
                cursor.close()
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户名已存在'
                }))
                return
            
            # 检查邮箱是否已存在
            if email:
                cursor.execute("SELECT id FROM user_account WHERE email = %s", (email,))
                if cursor.fetchone():
                    cursor.close()
                    self.set_status(400)
                    self.write(tornado.escape.json_encode({
                        'status': 'error',
                        'message': '邮箱已被使用'
                    }))
                    return
            
            # 创建账户
            password_hash = self._hash_password(password)
            cursor.execute(
                """INSERT INTO user_account (username, email, password_hash, nickname, status)
                   VALUES (%s, %s, %s, %s, 1)""",
                (username, email if email else None, password_hash, nickname if nickname else username)
            )
            user_id = cursor.lastrowid
            db.commit()
            cursor.close()
            
            # 创建会话
            session_token = self._create_session(user_id)
            self.set_cookie('session_token', session_token, expires_days=7)
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': '注册成功',
                'data': {
                    'user_id': user_id,
                    'username': username
                }
            }))
        except Exception as e:
            logging.error(f"注册账户失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'注册失败: {str(e)}'
            }))
    
    @gen.coroutine
    def get(self):
        """
        获取当前登录用户信息
        
        需要有效的会话令牌（通过 Cookie 传递）
        
        返回格式：
        {
            "status": "success",
            "data": {
                "id": 用户ID,
                "username": "用户名",
                "email": "邮箱",
                "nickname": "昵称",
                "avatar": "头像URL",
                "is_admin": 是否管理员,
                "last_login_at": "最后登录时间",
                "created_at": "创建时间"
            }
        }
        """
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
            cursor.execute(
                """SELECT id, username, email, nickname, avatar, status, is_admin, 
                          last_login_at, created_at
                   FROM user_account WHERE id = %s""",
                (user_id,)
            )
            user = cursor.fetchone()
            cursor.close()
            
            if not user:
                self.set_status(404)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户不存在'
                }))
                return
            
            # 转换日期格式
            if user.get('last_login_at'):
                user['last_login_at'] = user['last_login_at'].isoformat() if hasattr(user['last_login_at'], 'isoformat') else str(user['last_login_at'])
            if user.get('created_at'):
                user['created_at'] = user['created_at'].isoformat() if hasattr(user['created_at'], 'isoformat') else str(user['created_at'])
            user['is_admin'] = bool(user.get('is_admin', 0))
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': user
            }))
        except Exception as e:
            logging.error(f"获取用户信息失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'获取用户信息失败: {str(e)}'
            }))
    
    @gen.coroutine
    def put(self):
        """
        更新用户信息
        
        请求体格式：
        {
            "email": "新邮箱（可选）",
            "nickname": "新昵称（可选）",
            "avatar": "新头像URL（可选）"
        }
        
        返回格式：
        {
            "status": "success",
            "message": "更新成功"
        }
        """
        try:
            user_id = self._get_user_id_from_session()
            if not user_id:
                self.set_status(401)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '未登录'
                }))
                return
            
            data = tornado.escape.json_decode(self.request.body)
            email = data.get('email', '').strip()
            nickname = data.get('nickname', '').strip()
            avatar = data.get('avatar', '').strip()
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor()
            
            # 检查邮箱是否被其他用户使用
            if email:
                cursor.execute("SELECT id FROM user_account WHERE email = %s AND id != %s", (email, user_id))
                if cursor.fetchone():
                    cursor.close()
                    self.set_status(400)
                    self.write(tornado.escape.json_encode({
                        'status': 'error',
                        'message': '邮箱已被使用'
                    }))
                    return
            
            # 更新用户信息
            update_fields = []
            params = []
            if email:
                update_fields.append("email = %s")
                params.append(email)
            if nickname:
                update_fields.append("nickname = %s")
                params.append(nickname)
            if avatar is not None:
                update_fields.append("avatar = %s")
                params.append(avatar)
            
            if update_fields:
                params.append(user_id)
                cursor.execute(
                    f"UPDATE user_account SET {', '.join(update_fields)} WHERE id = %s",
                    params
                )
                db.commit()
            
            cursor.close()
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': '更新成功'
            }))
        except Exception as e:
            logging.error(f"更新用户信息失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'更新失败: {str(e)}'
            }))


class LoginHandler(webBase.BaseHandler):
    """
    登录 Handler
    
    提供用户登录功能
    POST /api/account/login
    """
    
    def _hash_password(self, password: str) -> str:
        """
        密码哈希
        
        Args:
            password: 明文密码
            
        Returns:
            MD5哈希后的密码字符串
        """
        return hashlib.md5(password.encode('utf-8')).hexdigest()
    
    def _create_session(self, user_id: int) -> str:
        """
        创建用户会话
        
        Args:
            user_id: 用户ID
            
        Returns:
            会话令牌（session_token）
            
        Raises:
            Exception: 如果数据库操作失败
        """
        session_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(days=7)
        ip_address = self.request.remote_ip
        user_agent = self.request.headers.get('User-Agent', '')
        
        try:
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor()
            cursor.execute(
                """INSERT INTO user_session (user_id, session_token, ip_address, user_agent, expires_at)
                   VALUES (%s, %s, %s, %s, %s)""",
                (user_id, session_token, ip_address, user_agent, expires_at)
            )
            db.commit()
            cursor.close()
            return session_token
        except Exception as e:
            logging.error(f"创建会话失败: {e}")
            raise
    
    @gen.coroutine
    def post(self):
        """
        用户登录
        
        请求体格式：
        {
            "username": "用户名",
            "password": "密码"
        }
        
        返回格式：
        {
            "status": "success",
            "message": "登录成功",
            "data": {
                "id": 用户ID,
                "username": "用户名",
                "email": "邮箱",
                "nickname": "昵称",
                "avatar": "头像URL",
                "is_admin": 是否管理员
            }
        }
        
        成功后会设置 Cookie: session_token
        """
        try:
            data = tornado.escape.json_decode(self.request.body)
            username = data.get('username', '').strip()
            password = data.get('password', '').strip()
            
            if not username or not password:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户名和密码不能为空'
                }))
                return
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            
            # 验证用户名和密码
            password_hash = self._hash_password(password)
            cursor.execute(
                """SELECT id, username, email, nickname, avatar, status, is_admin
                   FROM user_account 
                   WHERE username = %s AND password_hash = %s""",
                (username, password_hash)
            )
            user = cursor.fetchone()
            
            if not user:
                cursor.close()
                self.set_status(401)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '用户名或密码错误'
                }))
                return
            
            if user['status'] != 1:
                cursor.close()
                self.set_status(403)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '账户已被禁用'
                }))
                return
            
            # 更新最后登录信息
            cursor.execute(
                """UPDATE user_account 
                   SET last_login_at = NOW(), last_login_ip = %s 
                   WHERE id = %s""",
                (self.request.remote_ip, user['id'])
            )
            db.commit()
            cursor.close()
            
            # 创建会话
            session_token = self._create_session(user['id'])
            self.set_cookie('session_token', session_token, expires_days=7)
            
            user['is_admin'] = bool(user.get('is_admin', 0))
            user.pop('status', None)  # 不返回状态字段
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': '登录成功',
                'data': user
            }))
        except Exception as e:
            logging.error(f"登录失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'登录失败: {str(e)}'
            }))


class LogoutHandler(webBase.BaseHandler):
    """
    登出 Handler
    
    提供用户登出功能
    POST /api/account/logout
    """
    
    @gen.coroutine
    def post(self):
        """
        用户登出
        
        清除用户会话并删除会话记录
        
        返回格式：
        {
            "status": "success",
            "message": "登出成功"
        }
        """
        try:
            session_token = self.get_cookie('session_token')
            if session_token:
                # 使用 pymysql 直接连接数据库
                db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
                cursor = db.cursor()
                cursor.execute(
                    "DELETE FROM user_session WHERE session_token = %s",
                    (session_token,)
                )
                db.commit()
                cursor.close()
                db.close()
            
            self.clear_cookie('session_token')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': '登出成功'
            }))
        except Exception as e:
            logging.error(f"登出失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'登出失败: {str(e)}'
            }))


class ChangePasswordHandler(webBase.BaseHandler):
    """
    修改密码 Handler
    
    提供用户密码修改功能
    POST /api/account/change-password
    """
    
    def _get_user_id_from_session(self) -> Optional[int]:
        """
        从会话中获取用户ID
        
        Returns:
            用户ID，如果未登录或会话无效则返回 None
        """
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
    
    def _hash_password(self, password: str) -> str:
        """
        密码哈希
        
        Args:
            password: 明文密码
            
        Returns:
            MD5哈希后的密码字符串
        """
        return hashlib.md5(password.encode('utf-8')).hexdigest()
    
    @gen.coroutine
    def post(self):
        """
        修改密码
        
        请求体格式：
        {
            "old_password": "旧密码",
            "new_password": "新密码（至少6个字符）"
        }
        
        返回格式：
        {
            "status": "success",
            "message": "密码修改成功"
        }
        """
        try:
            user_id = self._get_user_id_from_session()
            if not user_id:
                self.set_status(401)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '未登录'
                }))
                return
            
            data = tornado.escape.json_decode(self.request.body)
            old_password = data.get('old_password', '').strip()
            new_password = data.get('new_password', '').strip()
            
            if not old_password or not new_password:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '旧密码和新密码不能为空'
                }))
                return
            
            if len(new_password) < 6:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '新密码长度至少6个字符'
                }))
                return
            
            # 使用 pymysql 直接连接数据库
            db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
            cursor = db.cursor(pymysql.cursors.DictCursor)
            
            # 验证旧密码
            old_password_hash = self._hash_password(old_password)
            cursor.execute(
                "SELECT id FROM user_account WHERE id = %s AND password_hash = %s",
                (user_id, old_password_hash)
            )
            if not cursor.fetchone():
                cursor.close()
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '旧密码错误'
                }))
                return
            
            # 更新密码
            new_password_hash = self._hash_password(new_password)
            cursor.execute(
                "UPDATE user_account SET password_hash = %s WHERE id = %s",
                (new_password_hash, user_id)
            )
            db.commit()
            cursor.close()
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'message': '密码修改成功'
            }))
        except Exception as e:
            logging.error(f"修改密码失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'修改密码失败: {str(e)}'
            }))


class AccountStatsHandler(webBase.BaseHandler):
    """
    账户统计 Handler
    
    提供用户账户统计信息查询功能
    GET /api/account/stats
    """
    
    def _get_user_id_from_session(self) -> Optional[int]:
        """
        从会话中获取用户ID
        
        Returns:
            用户ID，如果未登录或会话无效则返回 None
        """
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
        """
        获取账户统计信息
        
        返回格式：
        {
            "status": "success",
            "data": {
                "favorites_count": 收藏数量,
                "ai_analysis_count": AI分析次数,
                "last_login_at": "最后登录时间",
                "created_at": "账户创建时间"
            }
        }
        """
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
            
            stats = {}
            
            # 收藏数量
            try:
                cursor.execute(
                    "SELECT COUNT(*) as count FROM cn_stock_attention WHERE user_id = %s",
                    (user_id,)
                )
                result = cursor.fetchone()
                stats['favorites_count'] = result['count'] if result else 0
            except Exception as e:
                logging.warning(f"获取收藏数量失败: {e}")
                stats['favorites_count'] = 0
            
            # AI分析次数
            try:
                cursor.execute(
                    "SELECT COUNT(*) as count FROM cn_stock_ai_analysis WHERE code IN (SELECT code FROM cn_stock_attention WHERE user_id = %s)",
                    (user_id,)
                )
                result = cursor.fetchone()
                stats['ai_analysis_count'] = result['count'] if result else 0
            except Exception as e:
                logging.warning(f"获取AI分析次数失败: {e}")
                stats['ai_analysis_count'] = 0
            
            # 最近登录时间
            try:
                cursor.execute(
                    "SELECT last_login_at FROM user_account WHERE id = %s",
                    (user_id,)
                )
                result = cursor.fetchone()
                if result and result.get('last_login_at'):
                    stats['last_login_at'] = result['last_login_at'].isoformat() if hasattr(result['last_login_at'], 'isoformat') else str(result['last_login_at'])
                else:
                    stats['last_login_at'] = None
            except Exception as e:
                logging.warning(f"获取最近登录时间失败: {e}")
                stats['last_login_at'] = None
            
            # 账户创建时间
            try:
                cursor.execute(
                    "SELECT created_at FROM user_account WHERE id = %s",
                    (user_id,)
                )
                result = cursor.fetchone()
                if result and result.get('created_at'):
                    stats['created_at'] = result['created_at'].isoformat() if hasattr(result['created_at'], 'isoformat') else str(result['created_at'])
                else:
                    stats['created_at'] = None
            except Exception as e:
                logging.warning(f"获取创建时间失败: {e}")
                stats['created_at'] = None
            
            cursor.close()
            
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': stats
            }))
        except Exception as e:
            logging.error(f"获取账户统计失败: {e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': f'获取账户统计失败: {str(e)}'
            }))

