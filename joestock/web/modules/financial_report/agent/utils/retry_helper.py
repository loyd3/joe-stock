# -*- coding: utf-8 -*-
"""重试机制 - 简化版"""

import time
from functools import wraps
from typing import Callable, Any

try:
    import requests
    _EXCEPTIONS = (
        requests.exceptions.RequestException,
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        ConnectionError,
        TimeoutError,
        Exception,
    )
except ImportError:
    _EXCEPTIONS = (ConnectionError, TimeoutError, Exception)


class RetryConfig:
    def __init__(self, max_retries=3, initial_delay=2.0, backoff_factor=2.0, max_delay=60.0):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay
        self.retry_on_exceptions = _EXCEPTIONS


LLM_RETRY_CONFIG = RetryConfig(max_retries=4, initial_delay=30.0, backoff_factor=2.0, max_delay=300.0)
SEARCH_API_RETRY_CONFIG = RetryConfig(max_retries=3, initial_delay=2.0, backoff_factor=1.5, max_delay=25.0)


def with_retry(config: RetryConfig = None):
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exc = None
            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except config.retry_on_exceptions as e:
                    last_exc = e
                    if attempt == config.max_retries:
                        raise e
                    delay = min(config.initial_delay * (config.backoff_factor ** attempt), config.max_delay)
                    time.sleep(delay)
            if last_exc:
                raise last_exc
        return wrapper
    return decorator


def with_graceful_retry(config: RetryConfig = None, default_return=None):
    if config is None:
        config = SEARCH_API_RETRY_CONFIG

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except config.retry_on_exceptions:
                    if attempt == config.max_retries:
                        return default_return
                    delay = min(config.initial_delay * (config.backoff_factor ** attempt), config.max_delay)
                    time.sleep(delay)
            return default_return
        return wrapper
    return decorator
