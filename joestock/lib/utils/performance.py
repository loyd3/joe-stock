#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
性能监控工具模块
提供性能分析、内存监控等功能
"""

import time
import functools
import tracemalloc
from typing import Callable, Any, Optional, Dict
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.metrics: Dict[str, Dict[str, Any]] = {}
        self._start_times: Dict[str, float] = {}
    
    def start(self, operation_name: str) -> None:
        """
        开始监控操作
        
        Args:
            operation_name: 操作名称
        """
        self._start_times[operation_name] = time.time()
        if operation_name not in self.metrics:
            self.metrics[operation_name] = {
                'count': 0,
                'total_time': 0.0,
                'min_time': float('inf'),
                'max_time': 0.0,
                'avg_time': 0.0
            }
    
    def stop(self, operation_name: str) -> float:
        """
        停止监控操作并返回耗时
        
        Args:
            operation_name: 操作名称
        
        Returns:
            float: 操作耗时（秒）
        """
        if operation_name not in self._start_times:
            logger.warning(f"操作 {operation_name} 未开始监控")
            return 0.0
        
        elapsed = time.time() - self._start_times[operation_name]
        del self._start_times[operation_name]
        
        metric = self.metrics[operation_name]
        metric['count'] += 1
        metric['total_time'] += elapsed
        metric['min_time'] = min(metric['min_time'], elapsed)
        metric['max_time'] = max(metric['max_time'], elapsed)
        metric['avg_time'] = metric['total_time'] / metric['count']
        
        return elapsed
    
    def get_stats(self, operation_name: str) -> Optional[Dict[str, Any]]:
        """
        获取操作的统计信息
        
        Args:
            operation_name: 操作名称
        
        Returns:
            统计信息字典，如果操作不存在则返回None
        """
        return self.metrics.get(operation_name)
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有操作的统计信息
        
        Returns:
            所有操作的统计信息字典
        """
        return self.metrics.copy()
    
    def reset(self, operation_name: Optional[str] = None) -> None:
        """
        重置统计信息
        
        Args:
            operation_name: 操作名称，如果为None则重置所有
        """
        if operation_name:
            if operation_name in self.metrics:
                del self.metrics[operation_name]
        else:
            self.metrics.clear()
            self._start_times.clear()
    
    def print_summary(self) -> None:
        """打印性能统计摘要"""
        if not self.metrics:
            logger.info("没有性能统计数据")
            return
        
        logger.info("=" * 60)
        logger.info("性能统计摘要")
        logger.info("=" * 60)
        
        for op_name, stats in self.metrics.items():
            logger.info(f"\n操作: {op_name}")
            logger.info(f"  执行次数: {stats['count']}")
            logger.info(f"  总耗时: {stats['total_time']:.3f}秒")
            logger.info(f"  平均耗时: {stats['avg_time']:.3f}秒")
            logger.info(f"  最小耗时: {stats['min_time']:.3f}秒")
            logger.info(f"  最大耗时: {stats['max_time']:.3f}秒")
        
        logger.info("=" * 60)


# 全局性能监控器实例
_global_monitor = PerformanceMonitor()


def get_performance_monitor() -> PerformanceMonitor:
    """获取全局性能监控器实例"""
    return _global_monitor


@contextmanager
def measure_time(operation_name: str, log_result: bool = True):
    """
    测量代码块执行时间的上下文管理器
    
    Args:
        operation_name: 操作名称
        log_result: 是否记录结果到日志
    
    Example:
        >>> with measure_time("数据处理"):
        ...     # 执行一些操作
        ...     pass
    """
    start_time = time.time()
    try:
        yield
    finally:
        elapsed = time.time() - start_time
        if log_result:
            logger.info(f"{operation_name} 耗时: {elapsed:.3f}秒")
        _global_monitor.metrics.setdefault(operation_name, {
            'count': 0,
            'total_time': 0.0,
            'min_time': float('inf'),
            'max_time': 0.0,
            'avg_time': 0.0
        })
        metric = _global_monitor.metrics[operation_name]
        metric['count'] += 1
        metric['total_time'] += elapsed
        metric['min_time'] = min(metric['min_time'], elapsed)
        metric['max_time'] = max(metric['max_time'], elapsed)
        metric['avg_time'] = metric['total_time'] / metric['count']


@contextmanager
def measure_memory(operation_name: str, log_result: bool = True):
    """
    测量代码块内存使用的上下文管理器
    
    Args:
        operation_name: 操作名称
        log_result: 是否记录结果到日志
    
    Example:
        >>> with measure_memory("数据处理"):
        ...     # 执行一些操作
        ...     pass
    """
    tracemalloc.start()
    try:
        yield
    finally:
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        current_mb = current / 1024 / 1024
        peak_mb = peak / 1024 / 1024
        
        if log_result:
            logger.info(
                f"{operation_name} 内存使用: "
                f"当前 {current_mb:.2f}MB, 峰值 {peak_mb:.2f}MB"
            )


def profile_function(func: Callable) -> Callable:
    """
    函数性能分析装饰器
    
    Args:
        func: 要分析的函数
    
    Returns:
        包装后的函数
    
    Example:
        >>> @profile_function
        ... def my_function():
        ...     pass
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func_name = f"{func.__module__}.{func.__name__}"
        _global_monitor.start(func_name)
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = _global_monitor.stop(func_name)
            logger.debug(f"{func_name} 执行时间: {elapsed:.3f}秒")
    return wrapper
