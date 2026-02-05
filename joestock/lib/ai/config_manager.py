#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 配置管理器
从数据库 ai_config 表读取配置
"""

import os
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class AIConfigManager:
    """
    AI 配置管理器
    从数据库 ai_config 表读取配置，支持用户级和全局配置
    """
    
    # 配置键映射
    CONFIG_KEY_MAP = {
        'deepseek': {
            'api_key': 'api_key_deepseek',
            'base_url': 'deepseek_base_url',
            'default_model': 'llm_model_deepseek',
        },
        'qwen': {
            'api_key': 'api_key_dashscope',  # Qwen 使用 DashScope API
            'base_url': 'dashscope_base_url',
            'default_model': 'llm_model_dashscope',
        },
        'dashscope': {
            'api_key': 'api_key_dashscope',
            'base_url': 'dashscope_base_url',
            'default_model': 'llm_model_dashscope',
        },
        'ollama': {
            'base_url': 'ollama_base_url',
            'default_model': 'llm_model_ollama',
            'auto_start': 'ollama_auto_start',
        },
        'openai': {
            'api_key': 'api_key_openai',
            'base_url': 'openai_base_url',
            'default_model': 'llm_model_openai',
        },
        'anthropic': {
            'api_key': 'api_key_anthropic',
            'base_url': 'anthropic_base_url',
            'default_model': 'llm_model_anthropic',
        },
        'google': {
            'api_key': 'api_key_google',
            'base_url': 'google_base_url',
            'default_model': 'llm_model_google',
        },
        'tavily': {
            'api_key': 'api_key_tavily',
        },
    }
    
    # 环境变量映射（作为回退）
    ENV_VAR_MAP = {
        'deepseek': 'DEEPSEEK_API_KEY',
        'qwen': 'QWEN_API_KEY',
        'dashscope': 'DASHSCOPE_API_KEY',
        'openai': 'OPENAI_API_KEY',
        'anthropic': 'ANTHROPIC_API_KEY',
        'google': 'GOOGLE_API_KEY',
        'tavily': 'TAVILY_API_KEY',
    }
    
    # 默认配置
    DEFAULT_CONFIG = {
        'deepseek': {
            'base_url': 'https://api.deepseek.com',
            'default_model': 'deepseek-chat',
        },
        'qwen': {
            'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
            'default_model': 'qwen-turbo',
        },
        'dashscope': {
            'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
            'default_model': 'qwen-turbo',
        },
        'ollama': {
            'base_url': 'http://localhost:11435',
            'default_model': 'qwen3:30b',
            'auto_start': 'true',
        },
        'openai': {
            'base_url': 'https://api.openai.com/v1',
            'default_model': 'gpt-3.5-turbo',
        },
        'anthropic': {
            'base_url': 'https://api.anthropic.com',
            'default_model': 'claude-3-opus-20240229',
        },
        'google': {
            'base_url': 'https://generativelanguage.googleapis.com',
            'default_model': 'gemini-pro',
        },
    }
    
    @staticmethod
    def get_config(
        provider: str,
        config_key: str,
        user_id: Optional[int] = None,
        fallback_to_env: bool = True,
        fallback_to_default: bool = True
    ) -> Optional[str]:
        """
        从数据库获取配置值
        
        Args:
            provider: 提供商名称
            config_key: 配置键（如 'api_key', 'base_url', 'default_model'）
            user_id: 用户ID，如果为 None 则获取全局配置
            fallback_to_env: 如果数据库中没有，是否回退到环境变量
            fallback_to_default: 如果都没有，是否使用默认值
            
        Returns:
            配置值，如果未找到则返回 None
        """
        # 获取配置键映射
        provider_map = AIConfigManager.CONFIG_KEY_MAP.get(provider.lower())
        if not provider_map:
            logger.warning(f"未找到提供商 {provider} 的配置映射")
            return None
        
        db_config_key = provider_map.get(config_key)
        if not db_config_key:
            logger.warning(f"未找到配置键 {config_key} 的映射")
            return None
        
        # 从数据库读取
        try:
            import joestock.lib.database as mdb
            db = mdb.DB()
            
            if user_id:
                sql = """
                    SELECT config_value FROM ai_config 
                    WHERE config_key = %s AND user_id = %s AND is_active = 1 
                    ORDER BY updated_at DESC LIMIT 1
                """
                result = db.query(sql, db_config_key, user_id)
            else:
                # 优先获取用户配置，再获取全局配置
                sql = """
                    SELECT config_value FROM ai_config 
                    WHERE config_key = %s AND is_active = 1 
                    ORDER BY user_id DESC, updated_at DESC LIMIT 1
                """
                result = db.query(sql, db_config_key)
            
            if result and len(result) > 0 and result[0].get('config_value'):
                config_value = result[0]['config_value'].strip()
                if config_value:
                    logger.debug(f"✅ 从数据库获取 {provider}.{config_key} 配置成功")
                    return config_value
        except Exception as e:
            logger.debug(f"从数据库获取 {provider}.{config_key} 配置失败: {e}")
        
        # 回退到环境变量
        if fallback_to_env:
            if config_key == 'api_key':
                env_var = AIConfigManager.ENV_VAR_MAP.get(provider.lower())
                if env_var:
                    env_value = os.getenv(env_var)
                    if env_value:
                        logger.debug(f"从环境变量获取 {provider}.{config_key}")
                        return env_value
        
        # 回退到默认值
        if fallback_to_default:
            default_config = AIConfigManager.DEFAULT_CONFIG.get(provider.lower(), {})
            default_value = default_config.get(config_key)
            if default_value:
                logger.debug(f"使用默认值 {provider}.{config_key} = {default_value}")
                return default_value
        
        return None
    
    # 全局配置键（与提供商无关，如默认 LLM 提供商）
    GLOBAL_CONFIG_KEYS = ('llm_provider_default', 'llm_provider')
    
    @staticmethod
    def get_default_llm_provider(user_id: Optional[int] = None) -> Optional[str]:
        """
        从数据库获取默认 LLM 提供商（AI 配置页「默认 LLM 提供商」）
        对应配置模板中的 llm_provider_default / llm_provider
        
        Args:
            user_id: 用户ID，None 时取全局配置
            
        Returns:
            提供商名称（如 'ollama', 'deepseek', 'dashscope'），未配置时返回 None
        """
        try:
            import joestock.lib.database as mdb
            db = mdb.DB()
            for key in AIConfigManager.GLOBAL_CONFIG_KEYS:
                if user_id:
                    sql = """
                        SELECT config_value FROM ai_config
                        WHERE config_key = %s AND user_id = %s AND is_active = 1
                        ORDER BY updated_at DESC LIMIT 1
                    """
                    result = db.query(sql, key, user_id)
                else:
                    sql = """
                        SELECT config_value FROM ai_config
                        WHERE config_key = %s AND is_active = 1
                        ORDER BY user_id DESC, updated_at DESC LIMIT 1
                    """
                    result = db.query(sql, key)
                if result and result[0].get('config_value'):
                    val = result[0]['config_value'].strip()
                    if val:
                        return val.lower()
        except Exception as e:
            logger.debug(f"获取默认 LLM 提供商失败: {e}")
        return None
    
    @staticmethod
    def get_provider_config(
        provider: str,
        user_id: Optional[int] = None,
        **override_params
    ) -> Dict[str, Any]:
        """
        获取提供商的完整配置
        
        Args:
            provider: 提供商名称
            user_id: 用户ID
            **override_params: 覆盖参数（优先级最高）
            
        Returns:
            配置字典
        """
        config = {}
        
        # 获取 API Key
        if provider.lower() != 'ollama':
            api_key = override_params.get('api_key') or AIConfigManager.get_config(
                provider, 'api_key', user_id
            )
            if api_key:
                config['api_key'] = api_key
        
        # 获取 Base URL
        base_url = override_params.get('base_url') or AIConfigManager.get_config(
            provider, 'base_url', user_id
        )
        if base_url:
            config['base_url'] = base_url
        
        # 获取默认模型
        model = override_params.get('model') or AIConfigManager.get_config(
            provider, 'default_model', user_id
        )
        if model:
            config['model'] = model
        
        # 其他参数
        for key in ['temperature', 'max_tokens']:
            if key in override_params:
                config[key] = override_params[key]
        
        return config
    
    @staticmethod
    def save_config(
        provider: str,
        config_key: str,
        config_value: str,
        user_id: Optional[int] = None,
        description: Optional[str] = None
    ) -> bool:
        """
        保存配置到数据库
        
        Args:
            provider: 提供商名称
            config_key: 配置键
            config_value: 配置值
            user_id: 用户ID，如果为 None 则保存为全局配置
            description: 描述
            
        Returns:
            是否保存成功
        """
        try:
            import joestock.lib.database as mdb
            db = mdb.DB()
            
            # 获取数据库配置键
            provider_map = AIConfigManager.CONFIG_KEY_MAP.get(provider.lower())
            if not provider_map:
                logger.error(f"未找到提供商 {provider} 的配置映射")
                return False
            
            db_config_key = provider_map.get(config_key)
            if not db_config_key:
                logger.error(f"未找到配置键 {config_key} 的映射")
                return False
            
            # 检查是否已存在
            if user_id:
                check_sql = """
                    SELECT id FROM ai_config 
                    WHERE config_key = %s AND user_id = %s
                """
                existing = db.query(check_sql, db_config_key, user_id)
            else:
                check_sql = """
                    SELECT id FROM ai_config 
                    WHERE config_key = %s AND user_id IS NULL
                """
                existing = db.query(check_sql, db_config_key)
            
            if existing and len(existing) > 0:
                # 更新
                update_sql = """
                    UPDATE ai_config 
                    SET config_value = %s, updated_at = NOW()
                    WHERE id = %s
                """
                db.execute(update_sql, config_value, existing[0]['id'])
            else:
                # 插入
                insert_sql = """
                    INSERT INTO ai_config 
                    (config_key, config_value, config_type, description, category, is_active, user_id)
                    VALUES (%s, %s, 'string', %s, 'llm', 1, %s)
                """
                db.execute(insert_sql, db_config_key, config_value, description or '', user_id)
            
            logger.info(f"✅ 保存配置成功: {provider}.{config_key}")
            return True
        except Exception as e:
            logger.error(f"❌ 保存配置失败: {e}", exc_info=True)
            return False

