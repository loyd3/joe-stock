#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
用户工具函数
用于处理用户会话和认证
"""

import logging
import pymysql
import joestock.lib.database as mdb


def get_user_id_from_session(handler):
    """
    从会话中获取用户ID
    
    Args:
        handler: Tornado RequestHandler实例
        
    Returns:
        int or None: 用户ID，如果未登录或会话无效则返回None
        
    Note:
        数据库连接会在函数返回时自动关闭（pymysql 连接对象被垃圾回收时）
    """
    session_token = handler.get_cookie('session_token')
    if not session_token:
        return None
    
    try:
        # 使用 pymysql 直接连接数据库
        db = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
        try:
            cursor = db.cursor(pymysql.cursors.DictCursor)
            cursor.execute(
                "SELECT user_id FROM user_session WHERE session_token = %s AND expires_at > NOW()",
                (session_token,)
            )
            result = cursor.fetchone()
            cursor.close()
            if result:
                return result['user_id']
        finally:
            # 确保数据库连接被关闭
            db.close()
    except Exception as e:
        logging.error(f"获取用户会话失败: {e}")
    return None


def require_login(handler):
    """
    检查用户是否已登录
    
    如果用户未登录，会自动设置 401 状态码并返回错误响应
    
    Args:
        handler: Tornado RequestHandler实例
        
    Returns:
        int or None: 用户ID，如果未登录则返回None（同时已设置错误响应）
        
    Note:
        此函数会修改 handler 的响应，如果返回 None，调用者不应继续处理请求
    """
    user_id = get_user_id_from_session(handler)
    if not user_id:
        handler.set_status(401)
        handler.set_header('Content-Type', 'application/json; charset=utf-8')
        handler.write({
            'status': 'error',
            'message': '未登录，请先登录'
        })
    return user_id

