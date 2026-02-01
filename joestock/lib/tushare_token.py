#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tushare Token 获取
优先从环境变量 TUSHARE_TOKEN 读取；若未设置则从数据库 ai_config 表读取并写入环境变量。
"""

import os
import logging

logger = logging.getLogger(__name__)

_TUSHARE_TOKEN_CACHE = None


def get_tushare_token() -> str:
    """
    获取 Tushare API Token。
    顺序：1. 环境变量 TUSHARE_TOKEN  2. 数据库 ai_config (config_key='tushare_token')
    若从数据库读取到则写入环境变量，后续调用直接走环境变量。
    """
    global _TUSHARE_TOKEN_CACHE
    token = os.environ.get('TUSHARE_TOKEN', '').strip()
    if token:
        return token
    if _TUSHARE_TOKEN_CACHE is not None:
        return _TUSHARE_TOKEN_CACHE
    try:
        from joestock.lib.database import DB
        db = DB()
        rows = db.query(
            "SELECT config_value FROM ai_config WHERE config_key = 'tushare_token' AND is_active = 1 LIMIT 1"
        )
        if rows and len(rows) > 0 and rows[0].get('config_value'):
            token = (rows[0]['config_value'] or '').strip()
            if token:
                os.environ['TUSHARE_TOKEN'] = token
                _TUSHARE_TOKEN_CACHE = token
                logger.info("已从 ai_config 读取 TUSHARE_TOKEN 并设置到环境变量")
                return token
    except Exception as e:
        logger.debug("从 ai_config 读取 tushare_token 失败: %s", e)
    # 不缓存空结果，以便用户在 AI 配置页保存 token 后下次能重新从 DB 读取
    return ''
