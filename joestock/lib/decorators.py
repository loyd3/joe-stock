#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用装饰器模块
提供错误处理、重试、日志记录等常用装饰器
"""

import functools
import time
import logging
from typing import Callable, Any, Optional, Type, Tuple, Union
from typing_extensions import ParamSpec

P = ParamSpec('P')
logger = logging.getLogger(__name__)


def handle_errors(
    default_return: Any = None,
    log_level: int = logging.ERROR,
    reraise: bool = False,
    error_message: Optional[str] = None
):
    """
    错误处理装饰器，捕获异常并记录日志
    
    Args:
        default_return: 发生错误时返回的默认值
        log_level: 日志级别，默认为ERROR
        reraise: 是否重新抛出异常，默认False
        error_message: 自定义错误消息模板，可以使用 {func_name} 和 {error} 占位符
    
    Example:
        >>> @handle_errors(default_return=False, log_level=logging.WARNING)
        ... def risky_function():
        ...     return 1 / 0
        >>> result = risky_function()  # 返回False，不会抛出异常
    """
    def decorator(func: Callable[P, Any]) -> Callable[P, Any]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                msg = error_message or f"{func.__name__} 执行失败: {{error}}"
                formatted_msg = msg.format(func_name=func.__name__, error=str(e))
                logger.log(log_level, formatted_msg, exc_info=True)
                
                if reraise:
                    raise
                return default_return
        return wrapper
    return decorator


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[Exception, int], None]] = None
):
    """
    重试装饰器，在发生异常时自动重试
    
    Args:
        max_attempts: 最大尝试次数，默认3次
        delay: 初始延迟时间（秒），默认1秒
        backoff: 延迟时间倍数，每次重试延迟时间 = delay * (backoff ^ attempt)
        exceptions: 需要重试的异常类型元组，默认捕获所有异常
        on_retry: 重试时的回调函数，接收(exception, attempt)参数
    
    Example:
        >>> @retry(max_attempts=5, delay=2.0, exceptions=(ConnectionError,))
        ... def connect_to_server():
        ...     # 连接服务器的代码
        ...     pass
    """
    def decorator(func: Callable[P, Any]) -> Callable[P, Any]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            last_exception = None
            current_delay = delay
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts:
                        if on_retry:
                            on_retry(e, attempt)
                        logger.warning(
                            f"{func.__name__} 第 {attempt} 次尝试失败: {e}，"
                            f"{current_delay:.2f}秒后重试..."
                        )
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        logger.error(
                            f"{func.__name__} 重试 {max_attempts} 次后仍然失败: {e}",
                            exc_info=True
                        )
            
            raise last_exception
        return wrapper
    return decorator


def log_execution_time(log_level: int = logging.INFO):
    """
    记录函数执行时间的装饰器
    
    Args:
        log_level: 日志级别，默认为INFO
    
    Example:
        >>> @log_execution_time()
        ... def slow_function():
        ...     time.sleep(1)
        >>> slow_function()  # 会记录执行时间
    """
    def decorator(func: Callable[P, Any]) -> Callable[P, Any]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                elapsed_time = time.time() - start_time
                logger.log(
                    log_level,
                    f"{func.__name__} 执行时间: {elapsed_time:.3f}秒"
                )
        return wrapper
    return decorator


def cache_result(ttl: Optional[float] = None, max_size: int = 128):
    """
    缓存函数结果的装饰器（简单实现，生产环境建议使用functools.lru_cache）
    
    Args:
        ttl: 缓存过期时间（秒），None表示不过期
        max_size: 最大缓存条目数，默认128
    
    Example:
        >>> @cache_result(ttl=3600)  # 缓存1小时
        ... def expensive_computation(x):
        ...     return x * 2
    """
    def decorator(func: Callable[P, Any]) -> Callable[P, Any]:
        cache = {}
        cache_times = {}
        
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            # 生成缓存键
            key = str(args) + str(sorted(kwargs.items()))
            
            # 检查缓存
            if key in cache:
                if ttl is None:
                    return cache[key]
                elif time.time() - cache_times[key] < ttl:
                    return cache[key]
                else:
                    # 缓存过期，删除
                    del cache[key]
                    del cache_times[key]
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            
            # 如果缓存已满，删除最旧的条目
            if len(cache) >= max_size:
                oldest_key = min(cache_times.items(), key=lambda x: x[1])[0]
                del cache[oldest_key]
                del cache_times[oldest_key]
            
            cache[key] = result
            cache_times[key] = time.time()
            
            return result
        return wrapper
    return decorator


def validate_args(**validators: Callable[[Any], bool]):
    """
    参数验证装饰器
    
    Args:
        **validators: 参数名到验证函数的映射
    
    Example:
        >>> @validate_args(x=lambda v: v > 0, y=lambda v: isinstance(v, str))
        ... def func(x, y):
        ...     return x, y
        >>> func(1, "hello")  # 正常
        >>> func(-1, "hello")  # 抛出ValueError
    """
    def decorator(func: Callable[P, Any]) -> Callable[P, Any]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
            import inspect
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            
            for param_name, validator in validators.items():
                if param_name in bound_args.arguments:
                    value = bound_args.arguments[param_name]
                    if not validator(value):
                        raise ValueError(
                            f"参数 {param_name} 验证失败: {value}"
                        )
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


def singleton(cls: Type) -> Type:
    """
    单例模式装饰器
    
    Example:
        >>> @singleton
        ... class MyClass:
        ...     pass
        >>> a = MyClass()
        >>> b = MyClass()
        >>> a is b  # True
    """
    instances = {}
    
    @functools.wraps(cls)
    def get_instance(*args, **kwargs):
        if cls not in instances:
            instances[cls] = cls(*args, **kwargs)
        return instances[cls]
    
    return get_instance
