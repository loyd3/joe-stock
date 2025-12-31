#!/usr/bin/env python3
"""
API Key 管理器
统一从数据库获取各种 API key，替代环境变量方式
支持缓存机制和错误重试
"""

import os
import threading
from typing import Optional, Dict, Tuple
from joestock.tradingagents.utils.logging_manager import get_logger

logger = get_logger('api_key_manager')

# 线程安全的 API key 缓存
# 格式: {(provider, user_id): api_key}
_api_key_cache: Dict[Tuple[str, Optional[int]], str] = {}
_api_key_cache_lock = threading.Lock()

# 记录认证失败的 key，避免重复使用无效 key
# 格式: {(provider, user_id): api_key} - 存储已失败的 key
_failed_api_keys: Dict[Tuple[str, Optional[int]], str] = {}
_failed_api_keys_lock = threading.Lock()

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


def _get_api_key_from_db_internal(
    provider: str,
    user_id: Optional[int] = None,
    fallback_to_env: bool = True
) -> Optional[str]:
    """
    从数据库获取 API key（内部函数，不涉及缓存）
    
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


def get_api_key_from_db(
    provider: str,
    user_id: Optional[int] = None,
    fallback_to_env: bool = True,
    use_cache: bool = True,
    force_refresh: bool = False
) -> Optional[str]:
    """
    从数据库获取 API key（带缓存支持）
    
    Args:
        provider: 提供商名称（如 'dashscope', 'openai', 'google' 等）
        user_id: 用户ID，如果为None则获取全局配置
        fallback_to_env: 如果数据库中没有，是否回退到环境变量
        use_cache: 是否使用缓存（默认True）
        force_refresh: 是否强制从数据库刷新（默认False）
        
    Returns:
        API key字符串，如果未找到则返回None
    """
    cache_key = (provider.lower(), user_id)
    
    # 如果使用缓存且不强制刷新，先检查缓存
    if use_cache and not force_refresh:
        with _api_key_cache_lock:
            cached_key = _api_key_cache.get(cache_key)
            if cached_key:
                # 检查这个 key 是否之前认证失败过
                with _failed_api_keys_lock:
                    failed_key = _failed_api_keys.get(cache_key)
                    if failed_key == cached_key:
                        # 这个 key 之前认证失败过，需要从数据库重新获取
                        logger.debug(f"🔄 {provider} API key 之前认证失败，从数据库重新获取")
                    else:
                        logger.debug(f"💾 从缓存获取 {provider} API key")
                        return cached_key
    
    # 从数据库获取
    api_key = _get_api_key_from_db_internal(provider, user_id, fallback_to_env)
    
    if api_key:
        # 保存到缓存
        if use_cache:
            with _api_key_cache_lock:
                _api_key_cache[cache_key] = api_key
                logger.debug(f"💾 将 {provider} API key 保存到缓存")
    
    return api_key


def invalidate_api_key_cache(
    provider: str,
    user_id: Optional[int] = None,
    api_key: Optional[str] = None
) -> None:
    """
    使 API key 缓存失效（当认证失败时调用）
    
    Args:
        provider: 提供商名称
        user_id: 用户ID
        api_key: 失败的 API key（如果提供，会记录到失败列表）
    """
    cache_key = (provider.lower(), user_id)
    
    with _api_key_cache_lock:
        if cache_key in _api_key_cache:
            failed_key = _api_key_cache.pop(cache_key)
            logger.warning(f"🗑️ 清除 {provider} API key 缓存（认证失败）")
            
            # 记录失败的 key
            if api_key is None:
                api_key = failed_key
            
            with _failed_api_keys_lock:
                _failed_api_keys[cache_key] = api_key
                logger.debug(f"📝 记录失败的 {provider} API key")


def handle_auth_error(
    error: Exception,
    provider: str,
    user_id: Optional[int] = None,
    api_key: Optional[str] = None
) -> Optional[str]:
    """
    处理认证错误，清除缓存并从数据库重新获取 API key
    
    Args:
        error: 认证错误异常
        provider: 提供商名称
        user_id: 用户ID
        api_key: 失败的 API key
        
    Returns:
        新的 API key（如果从数据库重新获取成功），否则返回 None
    """
    # 检查是否是认证错误
    is_auth_error = False
    error_str = str(error).lower()
    
    # 检查常见的认证错误标识
    auth_error_indicators = [
        'authentication',
        '401',
        'invalid api key',
        'unauthorized',
        'api key',
        'authentication fails'
    ]
    
    for indicator in auth_error_indicators:
        if indicator in error_str:
            is_auth_error = True
            break
    
    # 检查异常类型
    error_type = type(error).__name__
    if 'Authentication' in error_type or '401' in error_type:
        is_auth_error = True
    
    if is_auth_error:
        logger.warning(f"🔐 检测到 {provider} API key 认证失败: {error}")
        
        # 清除缓存
        invalidate_api_key_cache(provider, user_id, api_key)
        
        # 从数据库重新获取（强制刷新）
        logger.info(f"🔄 从数据库重新获取 {provider} API key...")
        new_api_key = get_api_key_from_db(
            provider, 
            user_id, 
            fallback_to_env=True, 
            use_cache=True, 
            force_refresh=True
        )
        
        if new_api_key:
            logger.info(f"✅ 成功从数据库获取新的 {provider} API key")
            return new_api_key
        else:
            logger.error(f"❌ 无法从数据库获取新的 {provider} API key")
            return None
    
    # 不是认证错误，返回 None（不处理）
    return None


def clear_api_key_cache(provider: Optional[str] = None, user_id: Optional[int] = None) -> None:
    """
    清除 API key 缓存
    
    Args:
        provider: 提供商名称，如果为 None 则清除所有提供商的缓存
        user_id: 用户ID，如果为 None 则清除所有用户的缓存
    """
    global _api_key_cache, _failed_api_keys
    
    with _api_key_cache_lock:
        if provider is None and user_id is None:
            # 清除所有缓存
            _api_key_cache.clear()
            logger.info("🗑️ 已清除所有 API key 缓存")
        else:
            # 清除特定提供商的缓存
            keys_to_remove = []
            for cache_key in _api_key_cache.keys():
                cache_provider, cache_user_id = cache_key
                if (provider is None or cache_provider == provider.lower()) and \
                   (user_id is None or cache_user_id == user_id):
                    keys_to_remove.append(cache_key)
            
            for key in keys_to_remove:
                _api_key_cache.pop(key, None)
            
            if keys_to_remove:
                logger.info(f"🗑️ 已清除 {len(keys_to_remove)} 个 {provider or '所有'} API key 缓存")
    
    with _failed_api_keys_lock:
        if provider is None and user_id is None:
            _failed_api_keys.clear()
        else:
            keys_to_remove = []
            for cache_key in _failed_api_keys.keys():
                cache_provider, cache_user_id = cache_key
                if (provider is None or cache_provider == provider.lower()) and \
                   (user_id is None or cache_user_id == user_id):
                    keys_to_remove.append(cache_key)
            
            for key in keys_to_remove:
                _failed_api_keys.pop(key, None)


def get_api_key(
    provider: str,
    user_id: Optional[int] = None,
    fallback_to_env: bool = True,
    fallback_to_config: Optional[Dict] = None
) -> Optional[str]:
    """
    获取 API key（统一接口，带缓存）
    
    优先级：1. 参数传入的config 2. 数据库（带缓存） 3. 环境变量
    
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
    
    # 2. 从数据库获取（使用缓存）
    api_key = get_api_key_from_db(provider, user_id, fallback_to_env=False, use_cache=True)
    if api_key:
        return api_key
    
    # 3. 如果允许，回退到环境变量
    if fallback_to_env:
        return get_api_key_from_db(provider, user_id, fallback_to_env=True, use_cache=True)
    
    return None


