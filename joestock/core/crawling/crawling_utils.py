#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
爬虫工具类
封装spider模块的功能，供crawling模块使用，减少重复代码
"""

import os
import logging
import time
from typing import Optional, Dict, Any, Union
import pandas as pd

from joestock.lib.http.http_client import RequestMain
from joestock.lib.storage.file_store import FileStore
from joestock.lib.utils.os_main import get_abs_file_path

logger = logging.getLogger(__name__)

# 创建HTTP客户端单例
_http_client = None

def get_http_client(verify_ssl: bool = False) -> RequestMain:
    """获取HTTP客户端单例
    
    Args:
        verify_ssl: 是否验证SSL证书。默认为False（某些网站证书可能有问题，但功能正常）。
                    警告已被禁用，不会显示InsecureRequestWarning。
    
    Returns:
        RequestMain实例
    """
    global _http_client
    if _http_client is None:
        _http_client = RequestMain(verify_ssl=verify_ssl)
    return _http_client


class CrawlingConfig:
    """爬虫配置管理类，从JSON文件加载配置（带缓存机制）"""
    
    # 类级别的配置缓存：{文件路径: (配置内容, 文件修改时间)}
    _config_cache: Dict[str, tuple] = {}
    
    def __init__(self, config_file: str):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径（相对于crawling/config/目录或绝对路径）
        """
        self.config_file = config_file
        self.config_path = self._get_config_path()
        self.config = self._load_config()
    
    def _get_config_path(self) -> str:
        """获取配置文件的绝对路径"""
        # 如果是相对路径，尝试从crawling/config/目录加载
        if not os.path.isabs(self.config_file):
            config_dir = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), 
                'crawling', 'config'
            )
            config_path = os.path.join(config_dir, self.config_file)
        else:
            config_path = self.config_file
        return config_path
    
    def _get_file_mtime(self, file_path: str) -> float:
        """获取文件修改时间"""
        try:
            return os.path.getmtime(file_path)
        except OSError:
            return 0.0
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件（带缓存机制）"""
        try:
            # 确保文件存在
            if not os.path.exists(self.config_path):
                logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
                return {}
            
            # 获取文件修改时间
            current_mtime = self._get_file_mtime(self.config_path)
            
            # 检查缓存
            if self.config_path in CrawlingConfig._config_cache:
                cached_config, cached_mtime = CrawlingConfig._config_cache[self.config_path]
                
                # 如果文件没有被修改，直接返回缓存
                if cached_mtime == current_mtime:
                    logger.debug(f"从缓存加载配置文件: {self.config_path}")
                    return cached_config
                else:
                    # 文件被修改了，清除旧缓存
                    logger.debug(f"配置文件已更新，重新加载: {self.config_path}")
                    del CrawlingConfig._config_cache[self.config_path]
            
            # 从文件加载配置
            file_store = FileStore(self.config_path)
            config = file_store.read()
            config = config or {}
            
            # 存入缓存
            CrawlingConfig._config_cache[self.config_path] = (config, current_mtime)
            logger.info(f"成功加载配置文件并缓存: {self.config_path}")
            
            return config
            
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    @classmethod
    def clear_cache(cls, config_path: str = None):
        """
        清除配置缓存
        
        Args:
            config_path: 要清除的配置文件路径，如果为None则清除所有缓存
        """
        if config_path:
            if config_path in cls._config_cache:
                del cls._config_cache[config_path]
                logger.info(f"已清除配置缓存: {config_path}")
        else:
            cls._config_cache.clear()
            logger.info("已清除所有配置缓存")
    
    @classmethod
    def get_cache_size(cls) -> int:
        """获取缓存大小（缓存的配置文件数量）"""
        return len(cls._config_cache)
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self.config.get(key, default)
    
    def get_headers(self) -> Dict[str, str]:
        """获取HTTP请求头（东方财富等接口需 Referer/User-Agent，否则易被关闭连接）"""
        default_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://quote.eastmoney.com/",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
        h = self.config.get('headers', default_headers)
        return dict(h) if isinstance(h, dict) else dict(default_headers)
    
    def get_proxy(self) -> Optional[str]:
        """获取代理配置（优先从环境变量，其次从配置文件）"""
        # 优先从环境变量获取
        proxy = os.environ.get('EASTMONEY_PROXY') or os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
        if proxy:
            return proxy
        # 从配置文件获取
        return self.config.get('proxy')
    
    def get_timeout(self) -> int:
        """获取请求超时时间（秒）"""
        return self.config.get('timeout', 10)
    
    def get_retry_config(self) -> Dict[str, int]:
        """获取重试配置"""
        return {
            'max_retries': self.config.get('max_retries', 2),
            'retry_delay': self.config.get('retry_delay', 2),
            'max_consecutive_failures': self.config.get('max_consecutive_failures', 2),
        }
    
    def get_function_config(self, function_name: str) -> Dict[str, Any]:
        """
        获取函数级别的配置（URL、params、columns等）
        
        Args:
            function_name: 函数名称
            
        Returns:
            函数配置字典，包含url、params、columns等
        """
        functions = self.config.get('functions', {})
        return functions.get(function_name, {})
    
    def get_url(self, function_name: str, default: Optional[str] = None) -> Optional[str]:
        """获取函数的URL配置"""
        func_config = self.get_function_config(function_name)
        return func_config.get('url', default)
    
    def get_params(self, function_name: str, default: Optional[Dict] = None) -> Dict[str, Any]:
        """获取函数的默认params配置"""
        func_config = self.get_function_config(function_name)
        return func_config.get('params', default or {})
    
    def get_columns(self, function_name: str, default: Optional[list] = None) -> list:
        """获取函数的列名配置"""
        func_config = self.get_function_config(function_name)
        return func_config.get('columns', default or [])
    
    def get_value(self, key: str, default: Any = None) -> Any:
        """获取配置值（兼容旧接口）"""
        return self.get(key, default)


# 东方财富接口必需请求头，缺少时易被服务器关闭连接（RemoteDisconnected）
EASTMONEY_REQUIRED_HEADERS = {
    "Referer": "https://quote.eastmoney.com/",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}


class EastMoneyAPI:
    """东方财富API请求封装类"""
    
    def __init__(self, config_file: str = 'eastmoney.json'):
        """
        初始化东方财富API客户端

        Args:
            config_file: 配置文件路径
        """
        self.config = CrawlingConfig(config_file)
        self.http_client = get_http_client()
        self._consecutive_failures = 0
    
    def request(self, url: str, params: Optional[Dict] = None, 
                headers: Optional[Dict] = None, timeout: Optional[int] = None) -> Optional[Any]:
        """
        发送HTTP请求

        Args:
            url: 请求URL
            params: URL参数
            headers: 请求头（会与配置中的headers合并）
            timeout: 超时时间（秒）

        Returns:
            响应对象或None
        """
        # 合并请求头，并强制带上东方财富必需头（避免 RemoteDisconnected）
        request_headers = self.config.get_headers()
        if not isinstance(request_headers, dict):
            request_headers = {}
        else:
            request_headers = request_headers.copy()
        for k, v in EASTMONEY_REQUIRED_HEADERS.items():
            request_headers.setdefault(k, v)
        if headers:
            request_headers.update(headers)
        
        # 获取超时时间
        if timeout is None:
            timeout = self.config.get_timeout()
        
        # 获取代理
        proxy = self.config.get_proxy()
        
        # 获取重试配置
        retry_config = self.config.get_retry_config()
        max_retries = retry_config['max_retries']
        retry_delay = retry_config['retry_delay']
        max_consecutive_failures = retry_config['max_consecutive_failures']
        
        # 如果连续失败次数过多，快速失败
        if self._consecutive_failures >= max_consecutive_failures:
            logger.warning(f"连续失败{self._consecutive_failures}次，跳过请求")
            return None
        
        for attempt in range(max_retries):
            try:
                response = self.http_client.requests_request(
                    method='GET',
                    url=url,
                    params=params,
                    headers=request_headers,
                    timeout=timeout,
                    proxy=proxy
                )
                
                if response and response.status_code == 200:
                    self._consecutive_failures = 0  # 重置失败计数
                    return response
                else:
                    logger.warning(f"请求失败，状态码: {response.status_code if response else 'None'}")
                    
            except Exception as e:
                error_msg = str(e)
                logger.warning(f"请求失败（尝试 {attempt + 1}/{max_retries}）: {error_msg}")
                
                # 检查是否是IP封禁
                if "RemoteDisconnected" in error_msg or "Connection aborted" in error_msg:
                    logger.error("可能IP被封禁，立即停止重试")
                    self._consecutive_failures += 1
                    return None
                
                # 如果不是最后一次尝试，等待后重试
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
        
        self._consecutive_failures += 1
        return None
    
    def get_json(self, url: str, params: Optional[Dict] = None, 
                 headers: Optional[Dict] = None) -> Optional[Dict]:
        """
        获取JSON响应
        
        Returns:
            JSON字典或None
        """
        response = self.request(url, params, headers)
        if response:
            try:
                return response.json()
            except Exception as e:
                logger.error(f"解析JSON失败: {e}")
                return None
        return None
    
    def check_api_status(self) -> Dict[str, Any]:
        """
        检查API连接状态
        
        Returns:
            状态字典，包含status、message、suggestions
        """
        url = "http://82.push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": "1",
            "pz": "10",
            "po": "1",
            "np": "1",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:0 t:6",
            "fields": "f12,f14",
            "_": str(int(time.time() * 1000)),
        }
        
        try:
            response = self.request(url, params)
            if not response:
                return {
                    'status': 'error',
                    'message': '无法连接到API',
                    'suggestions': ['检查网络连接', '检查代理设置']
                }
            
            status_code = response.status_code
            
            if status_code == 200:
                try:
                    data_json = response.json()
                    if data_json.get("data") and data_json["data"].get("diff"):
                        return {
                            'status': 'ok',
                            'message': 'API连接正常',
                            'suggestions': []
                        }
                    else:
                        return {
                            'status': 'error',
                            'message': 'API返回数据为空',
                            'suggestions': ['检查API参数是否正确', '稍后重试']
                        }
                except ValueError:
                    return {
                        'status': 'error',
                        'message': 'API返回非JSON格式数据',
                        'suggestions': ['可能API接口变更', '检查网络连接']
                    }
            elif status_code == 403:
                return {
                    'status': 'blocked',
                    'message': 'HTTP 403: 访问被拒绝，可能IP被封禁',
                    'suggestions': [
                        '等待30-60分钟后重试',
                        '更换网络环境或使用代理',
                        '检查是否触发了反爬虫机制'
                    ]
                }
            elif status_code == 429:
                return {
                    'status': 'blocked',
                    'message': 'HTTP 429: 请求频率过高，被限流',
                    'suggestions': [
                        '等待10-30分钟后重试',
                        '降低请求频率',
                        '增加请求间隔时间'
                    ]
                }
            else:
                return {
                    'status': 'error',
                    'message': f'HTTP {status_code}: 未知错误',
                    'suggestions': ['检查网络连接', '稍后重试']
                }
                
        except Exception as e:
            error_msg = str(e)
            if "RemoteDisconnected" in error_msg or "Connection aborted" in error_msg:
                return {
                    'status': 'blocked',
                    'message': '连接被服务器主动关闭，可能IP被封禁或限流',
                    'suggestions': [
                        '等待30-60分钟后重试',
                        '更换网络环境或使用代理'
                    ]
                }
            else:
                return {
                    'status': 'error',
                    'message': f'未知错误: {error_msg}',
                    'suggestions': ['检查日志', '稍后重试']
                }


class SinaAPI:
    """新浪财经API请求封装类"""
    
    def __init__(self, config_file: str = 'sina.json'):
        """
        初始化新浪财经API客户端
        
        Args:
            config_file: 配置文件路径
        """
        self.config = CrawlingConfig(config_file)
        self.http_client = get_http_client()
    
    def request(self, url: str, params: Optional[Dict] = None, 
                headers: Optional[Dict] = None, timeout: Optional[int] = None) -> Optional[Any]:
        """
        发送HTTP请求
        
        Args:
            url: 请求URL
            params: URL参数
            headers: 请求头（会与配置中的headers合并）
            timeout: 超时时间（秒）
            
        Returns:
            响应对象或None
        """
        # 合并请求头
        request_headers = self.config.get_headers().copy()
        if headers:
            request_headers.update(headers)
        
        # 获取超时时间
        if timeout is None:
            timeout = self.config.get_timeout()
        
        # 获取代理
        proxy = self.config.get_proxy()
        
        try:
            response = self.http_client.requests_request(
                method='GET',
                url=url,
                params=params,
                headers=request_headers,
                timeout=timeout,
                proxy=proxy
            )
            return response
        except Exception as e:
            logger.error(f"新浪财经API请求失败: {e}")
            return None
    
    def get_text(self, url: str, params: Optional[Dict] = None, 
                 headers: Optional[Dict] = None) -> Optional[str]:
        """
        获取文本响应
        
        Returns:
            响应文本或None
        """
        response = self.request(url, params, headers)
        if response:
            return response.text
        return None


def normalize_dataframe(df: pd.DataFrame, column_mapping: Dict[str, str], 
                       date_str: Optional[str] = None) -> pd.DataFrame:
    """
    标准化DataFrame，重命名列并添加日期字段
    
    Args:
        df: 原始DataFrame
        column_mapping: 列名映射字典 {旧列名: 新列名}
        date_str: 日期字符串（YYYY-MM-DD）
        
    Returns:
        标准化后的DataFrame
    """
    if df is None or df.empty:
        return pd.DataFrame()
    
    try:
        normalized_df = df.copy()
        
        # 重命名列
        normalized_df = normalized_df.rename(columns=column_mapping)
        
        # 添加日期字段
        if date_str and 'date' not in normalized_df.columns:
            normalized_df['date'] = date_str
        
        return normalized_df
    except Exception as e:
        logger.error(f"数据标准化失败: {e}", exc_info=True)
        return pd.DataFrame()

