#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫配置管理器
从数据库读取和管理爬虫配置，替代原来的 JSON 文件配置
"""

import logging
import json
from typing import Optional, Dict, Any, List
from datetime import datetime

import joestock.lib.database as mdb

logger = logging.getLogger(__name__)


class SpiderConfigManager:
    """爬虫配置管理器"""
    
    def __init__(self):
        """初始化配置管理器"""
        self.db = mdb.DB()
    
    def get_config(self, script_name: str, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        获取爬虫配置
        
        Args:
            script_name: 爬虫脚本名称
            user_id: 用户ID（可选，如果提供则优先获取用户配置）
            
        Returns:
            配置字典，如果不存在则返回 None
        """
        try:
            # 优先获取用户配置，如果没有则获取系统默认配置
            if user_id:
                sql = """
                    SELECT * FROM spider_config 
                    WHERE script_name = %s AND (user_id = %s OR user_id IS NULL)
                    ORDER BY user_id DESC
                    LIMIT 1
                """
                config = self.db.query_one(sql, script_name, user_id)
            else:
                sql = "SELECT * FROM spider_config WHERE script_name = %s AND user_id IS NULL LIMIT 1"
                config = self.db.query_one(sql, script_name)
            
            if not config:
                logger.warning(f"未找到爬虫配置: {script_name}")
                return None
            
            # 获取搜索关键词
            search_keys = self.get_search_keys(config['id'])
            
            # 构建配置字典
            config_dict = {
                'script_name': config['script_name'],
                'host': config.get('host', ''),
                'target_dir': config.get('target_dir', ''),
                'search_url': config.get('search_url', ''),
                'cookie': config.get('cookie', ''),
                'paging_url': config.get('paging_url', ''),
                'detail_url': config.get('detail_url', ''),
                'detail_paging_url': config.get('detail_paging_url', ''),
                'save_path': config.get('save_path', ''),
                'enable_multi_process': bool(config.get('enable_multi_process', 0)),
                'enable_new_only': bool(config.get('enable_new_only', 1)),
                'enable_save_local': bool(config.get('enable_save_local', 1)),
                'enable_save_database': bool(config.get('enable_save_database', 0)),
                'database_config_name': config.get('database_config_name', ''),
                'enable_random_proxy': bool(config.get('enable_random_proxy', 0)),
                'period': self._parse_json_field(config.get('period')),
                'stored_search_keys': search_keys,
                'profile_url': config.get('profile_url', ''),
                'search_by_username': config.get('search_by_username', ''),
                'search_by_userid': config.get('search_by_userid', ''),
                'query_hash': config.get('query_hash', ''),
                'user_id': config.get('user_id_param', ''),
                'www_claim': config.get('www_claim', ''),
                'headers': self._parse_json_field(config.get('headers'), {}),
                'proxy': config.get('proxy'),
                'tushare_token': config.get('tushare_token', ''),
            }
            
            # 构建 search_keys（仅包含选中的）
            config_dict['search_conditions'] = [
                {
                    'name': key['name'],
                    'value': key['value'],
                    'period': key.get('period', '1mo')
                }
                for key in search_keys if key.get('isSelected', True)
            ]
            
            # 添加其他配置
            if config.get('config_json'):
                extra_config = self._parse_json_field(config.get('config_json'), {})
                config_dict.update(extra_config)
            
            return config_dict
            
        except Exception as e:
            logger.error(f"获取爬虫配置失败: {script_name}, 错误: {e}", exc_info=True)
            return None
    
    def get_search_keys(self, config_id: int) -> List[Dict[str, Any]]:
        """
        获取搜索关键词列表
        
        Args:
            config_id: 配置ID
            
        Returns:
            搜索关键词列表
        """
        try:
            sql = """
                SELECT id, name, value, period, is_selected, store_index
                FROM spider_search_keys
                WHERE config_id = %s
                ORDER BY sort_order, store_index, id
            """
            keys = self.db.query(sql, config_id)
            
            return [
                {
                    'id': key['id'],
                    'name': key['name'],
                    'value': key['value'],
                    'period': key.get('period'),
                    'isSelected': bool(key.get('is_selected', 1)),
                    'storeIndex': key.get('store_index', 0)
                }
                for key in keys
            ]
        except Exception as e:
            logger.error(f"获取搜索关键词失败: config_id={config_id}, 错误: {e}", exc_info=True)
            return []
    
    def save_config(self, config: Dict[str, Any], user_id: Optional[int] = None) -> bool:
        """
        保存爬虫配置
        
        Args:
            config: 配置字典
            user_id: 用户ID（可选）
            
        Returns:
            是否保存成功
        """
        try:
            script_name = config.get('script_name')
            if not script_name:
                logger.error("配置缺少 script_name 字段")
                return False
            
            # 检查配置是否存在
            if user_id:
                sql = "SELECT id FROM spider_config WHERE script_name = %s AND user_id = %s"
                existing = self.db.query_one(sql, script_name, user_id)
            else:
                sql = "SELECT id FROM spider_config WHERE script_name = %s AND user_id IS NULL"
                existing = self.db.query_one(sql, script_name)
            
            # 准备数据
            data = {
                'script_name': script_name,
                'user_id': user_id,
                'host': config.get('host', ''),
                'target_dir': config.get('target_dir', ''),
                'save_path': config.get('save_path', ''),
                'search_url': config.get('search_url', ''),
                'paging_url': config.get('paging_url', ''),
                'detail_url': config.get('detail_url', ''),
                'detail_paging_url': config.get('detail_paging_url', ''),
                'profile_url': config.get('profile_url', ''),
                'cookie': config.get('cookie', ''),
                'headers': json.dumps(config.get('headers', {})) if config.get('headers') else None,
                'proxy': config.get('proxy'),
                'tushare_token': config.get('tushare_token', ''),
                'query_hash': config.get('query_hash', ''),
                'user_id_param': config.get('user_id', ''),
                'www_claim': config.get('www_claim', ''),
                'search_by_username': config.get('search_by_username', ''),
                'search_by_userid': config.get('search_by_userid', ''),
                'period': json.dumps(config.get('period', [])) if config.get('period') else None,
                'enable_multi_process': 1 if config.get('enable_multi_process', False) else 0,
                'enable_new_only': 1 if config.get('enable_new_only', True) else 0,
                'enable_save_local': 1 if config.get('enable_save_local', True) else 0,
                'enable_save_database': 1 if config.get('enable_save_database', False) else 0,
                'enable_random_proxy': 1 if config.get('enable_random_proxy', False) else 0,
                'database_config_name': config.get('database_config_name', ''),
                'database_config_param': json.dumps(config.get('database_config_param', {})) if config.get('database_config_param') else None,
                'description': config.get('description', ''),
                'is_active': 1,
            }
            
            if existing:
                # 更新现有配置
                config_id = existing['id']
                update_fields = ', '.join([f"`{k}` = %s" for k in data.keys()])
                values = list(data.values()) + [config_id]
                sql = f"UPDATE spider_config SET {update_fields} WHERE id = %s"
                self.db.execute(sql, *values)
            else:
                # 插入新配置
                fields = ', '.join([f"`{k}`" for k in data.keys()])
                placeholders = ', '.join(['%s'] * len(data))
                sql = f"INSERT INTO spider_config ({fields}) VALUES ({placeholders})"
                self.db.execute(sql, *data.values())
                config_id = self.db.lastrowid
            
            # 保存搜索关键词
            if 'search_conditions' in config or 'stored_search_keys' in config:
                search_keys = config.get('stored_search_keys', config.get('search_conditions', []))
                self._save_search_keys(config_id, search_keys)
            
            logger.info(f"保存爬虫配置成功: {script_name}, config_id={config_id}")
            return True
            
        except Exception as e:
            logger.error(f"保存爬虫配置失败: {e}", exc_info=True)
            return False
    
    def _save_search_keys(self, config_id: int, search_keys: List[Dict[str, Any]]):
        """
        保存搜索关键词
        
        Args:
            config_id: 配置ID
            search_keys: 搜索关键词列表
        """
        try:
            # 先删除旧的搜索关键词
            self.db.execute("DELETE FROM spider_search_keys WHERE config_id = %s", config_id)
            
            # 插入新的搜索关键词
            for idx, key in enumerate(search_keys):
                sql = """
                    INSERT INTO spider_search_keys 
                    (config_id, name, value, period, is_selected, store_index, sort_order)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                self.db.execute(
                    sql,
                    config_id,
                    key.get('name', ''),
                    key.get('value', ''),
                    key.get('period'),
                    1 if key.get('isSelected', True) else 0,
                    key.get('storeIndex', idx),
                    idx
                )
        except Exception as e:
            logger.error(f"保存搜索关键词失败: config_id={config_id}, 错误: {e}", exc_info=True)
    
    def _parse_json_field(self, value: Any, default=None):
        """
        解析 JSON 字段
        
        Args:
            value: 字段值
            default: 默认值
            
        Returns:
            解析后的值
        """
        if value is None:
            return default
        if isinstance(value, str):
            try:
                return json.loads(value)
            except:
                return default
        return value
    
    def list_configs(self, user_id: Optional[int] = None, is_active: bool = True) -> List[Dict[str, Any]]:
        """
        列出所有配置
        
        Args:
            user_id: 用户ID（可选）
            is_active: 是否只列出启用的配置
            
        Returns:
            配置列表
        """
        try:
            if user_id:
                sql = """
                    SELECT id, script_name, description, is_active, created_at, updated_at
                    FROM spider_config
                    WHERE user_id = %s AND is_active = %s
                    ORDER BY created_at DESC
                """
                configs = self.db.query(sql, user_id, 1 if is_active else 0)
            else:
                sql = """
                    SELECT id, script_name, description, is_active, created_at, updated_at
                    FROM spider_config
                    WHERE user_id IS NULL AND is_active = %s
                    ORDER BY created_at DESC
                """
                configs = self.db.query(sql, 1 if is_active else 0)
            
            return [
                {
                    'id': c['id'],
                    'script_name': c['script_name'],
                    'description': c.get('description', ''),
                    'is_active': bool(c.get('is_active', 1)),
                    'created_at': c.get('created_at'),
                    'updated_at': c.get('updated_at')
                }
                for c in configs
            ]
        except Exception as e:
            logger.error(f"列出配置失败: {e}", exc_info=True)
            return []
    
    def delete_config(self, script_name: str, user_id: Optional[int] = None) -> bool:
        """
        删除配置
        
        Args:
            script_name: 爬虫脚本名称
            user_id: 用户ID（可选）
            
        Returns:
            是否删除成功
        """
        try:
            if user_id:
                sql = "DELETE FROM spider_config WHERE script_name = %s AND user_id = %s"
                self.db.execute(sql, script_name, user_id)
            else:
                sql = "DELETE FROM spider_config WHERE script_name = %s AND user_id IS NULL"
                self.db.execute(sql, script_name)
            
            logger.info(f"删除配置成功: {script_name}")
            return True
        except Exception as e:
            logger.error(f"删除配置失败: {e}", exc_info=True)
            return False


# 全局配置管理器实例
_config_manager = None

def get_config_manager() -> SpiderConfigManager:
    """获取配置管理器单例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = SpiderConfigManager()
    return _config_manager

