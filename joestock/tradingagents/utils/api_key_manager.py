#!/usr/bin/env python3
"""
API Key 管理器
统一从数据库获取各种 API key，替代环境变量方式
"""

import os
from typing import Optional, Dict
from joestock.tradingagents.utils.logging_manager import get_logger

logger = get_logger('api_key_manager')

# API key 配置键映射
API_KEY_CONFIG_MAP = {
    'dashscope': 'api_key_dashscope',
    'alibaba': 'api_key_dashscope',  # 阿里百炼使用 dashscope
    'openai': 'api_key_openai',
    'anthropic': 'api_key_anthropic',
    'google': 'api_key_google',
    'deepseek': 'api_key_deepseek',
    'qianfan': 'api_key_qianfan',
    'custom_openai': 'api_key_custom_openai',
    'openrouter': 'api_key_openrouter',
    'siliconflow': 'api_key_siliconflow',
    'finnhub': 'api_key_finnhub',
    'alpha_vantage': 'api_key_alpha_vantage',
    'newsapi': 'api_key_newsapi',
}


def get_api_key_from_db(
    provider: str,
    user_id: Optional[int] = None,
    fallback_to_env: bool = True
) -> Optional[str]:
    """
    从数据库获取 API key
    
    Args:
        provider: 提供商名称（如 'dashscope', 'openai', 'google' 等）
        user_id: 用户ID，如果为None则获取全局配置
        fallback_to_env: 如果数据库中没有，是否回退到环境变量
        
    Returns:
        API key字符串，如果未找到则返回None
    """
    # 获取配置键
    config_key = API_KEY_CONFIG_MAP.get(provider.lower())
    if not config_key:
        # 如果不在映射中，尝试构造配置键
        config_key = f"api_key_{provider.lower()}"
    
    try:
        import joestock.lib.database as mdb
        db = mdb.DB()
        
        if user_id:
            sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND user_id = %s AND is_active = 1 ORDER BY updated_at DESC LIMIT 1"
            result = db.query(sql, config_key, user_id)
        else:
            # 先尝试获取用户配置，再尝试全局配置
            # 按 user_id DESC 排序，NULL 排在最后，这样优先获取用户配置
            sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND is_active = 1 ORDER BY user_id DESC, updated_at DESC LIMIT 1"
            result = db.query(sql, config_key)
        
        if result and len(result) > 0 and result[0].get('config_value'):
            api_key = result[0]['config_value'].strip()
            if api_key:
                logger.debug(f"✅ 从数据库获取 {provider} API key 成功")
                return api_key
    except Exception as e:
        logger.debug(f"从数据库获取 {provider} API key 失败: {e}")
    
    # 如果数据库中没有且允许回退到环境变量
    if fallback_to_env:
        env_var_map = {
            'dashscope': 'DASHSCOPE_API_KEY',
            'alibaba': 'DASHSCOPE_API_KEY',
            'openai': 'OPENAI_API_KEY',
            'anthropic': 'ANTHROPIC_API_KEY',
            'google': 'GOOGLE_API_KEY',
            'deepseek': 'DEEPSEEK_API_KEY',
            'qianfan': 'QIANFAN_API_KEY',
            'custom_openai': 'CUSTOM_OPENAI_API_KEY',
            'openrouter': 'OPENROUTER_API_KEY',
            'siliconflow': 'SILICONFLOW_API_KEY',
            'finnhub': 'FINNHUB_API_KEY',
            'alpha_vantage': 'ALPHA_VANTAGE_API_KEY',
            'newsapi': 'NEWSAPI_KEY',
        }
        
        env_var = env_var_map.get(provider.lower())
        if env_var:
            api_key = os.getenv(env_var)
            if api_key:
                logger.debug(f"从环境变量获取 {provider} API key")
                return api_key
    
    return None


def get_api_key(
    provider: str,
    user_id: Optional[int] = None,
    fallback_to_env: bool = True,
    fallback_to_config: Optional[Dict] = None
) -> Optional[str]:
    """
    获取 API key（统一接口）
    
    优先级：1. 参数传入的config 2. 数据库 3. 环境变量
    
    Args:
        provider: 提供商名称
        user_id: 用户ID
        fallback_to_env: 是否回退到环境变量
        fallback_to_config: 可选的配置字典（用于从config中获取）
        
    Returns:
        API key字符串，如果未找到则返回None
    """
    # 1. 优先从传入的config中获取
    if fallback_to_config:
        config_key_map = {
            'dashscope': 'dashscope_api_key',
            'alibaba': 'dashscope_api_key',
            'openai': 'openai_api_key',
            'anthropic': 'anthropic_api_key',
            'google': 'google_api_key',
            'deepseek': 'deepseek_api_key',
        }
        config_key = config_key_map.get(provider.lower())
        if config_key and fallback_to_config.get(config_key):
            return fallback_to_config[config_key]
    
    # 2. 从数据库获取
    api_key = get_api_key_from_db(provider, user_id, fallback_to_env=False)
    if api_key:
        return api_key
    
    # 3. 如果允许，回退到环境变量
    if fallback_to_env:
        return get_api_key_from_db(provider, user_id, fallback_to_env=True)
    
    return None


