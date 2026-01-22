#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
架构优化使用示例
展示如何使用新的优化模块
"""

# ==================== 1. 日志配置示例 ====================

from joestock.lib.logger_config import get_logger, get_project_logger, setup_logger

# 方式1：简单使用（推荐）
logger = get_logger(__name__)
logger.info("这是一条日志")

# 方式2：项目模块专用logger（自动生成日志文件）
web_logger = get_project_logger('web')  # 日志保存到 joestock/log/web.log
web_logger.info("Web服务日志")

# 方式3：自定义配置
custom_logger = setup_logger(
    name='custom',
    log_file='logs/custom.log',
    level='DEBUG',
    console_output=True
)
custom_logger.debug("调试日志")


# ==================== 2. 装饰器使用示例 ====================

from joestock.lib.decorators import (
    handle_errors,
    retry,
    log_execution_time,
    cache_result,
    validate_args
)
import time
import logging

# 错误处理装饰器
@handle_errors(default_return=False, log_level=logging.WARNING)
def risky_function():
    """如果出错，返回False并记录警告日志"""
    return 1 / 0

result = risky_function()  # 返回False，不会抛出异常


# 重试装饰器
@retry(max_attempts=5, delay=2.0, exceptions=(ConnectionError,))
def connect_to_server():
    """连接失败会自动重试5次"""
    # 连接服务器的代码
    pass


# 执行时间记录
@log_execution_time()
def slow_function():
    """自动记录执行时间"""
    time.sleep(1)

slow_function()  # 会记录执行时间


# 结果缓存
@cache_result(ttl=3600)  # 缓存1小时
def expensive_computation(x):
    """计算结果会被缓存1小时"""
    return x * 2


# 参数验证
@validate_args(x=lambda v: v > 0, y=lambda v: isinstance(v, str))
def validated_function(x, y):
    """参数会被自动验证"""
    return x, y


# ==================== 3. 策略基类使用示例 ====================

from joestock.core.strategy.base_strategy import BaseStrategy
import pandas as pd
from datetime import datetime
from typing import Optional, Tuple

class ExampleStrategy(BaseStrategy):
    """示例策略：展示如何使用策略基类"""
    
    def __init__(self):
        super().__init__(
            name="示例策略",
            description="这是一个示例策略"
        )
    
    def check(
        self,
        code_name: Tuple[str, str],
        data: pd.DataFrame,
        date: Optional[datetime] = None,
        threshold: int = 60
    ) -> bool:
        """检查股票是否符合策略条件"""
        
        # 使用基类提供的工具方法
        end_date = self.get_end_date(code_name, date)
        data = self.filter_data_by_date(data, end_date, threshold)
        
        # 验证数据
        if not self.validate_data(data, ['close', 'open', 'volume'], min_length=threshold):
            return False
        
        # 排除涨停股票
        if self.exclude_limit_up(data, max_p_change=7.0):
            return False
        
        # 实现策略逻辑
        # 示例：检查最近5天的平均涨幅
        recent_data = data.tail(5)
        avg_p_change = recent_data['p_change'].mean()
        
        result = avg_p_change > 2.0  # 平均涨幅大于2%
        
        # 记录结果
        self.log_strategy_result(
            code_name,
            result,
            f"平均涨幅: {avg_p_change:.2f}%"
        )
        
        return result


# 使用策略
strategy = ExampleStrategy()
# code_name = ("2024-01-01", "000001")
# data = pd.DataFrame(...)  # 股票数据
# result = strategy.check(code_name, data)


# ==================== 4. 数据库连接使用示例 ====================

from joestock.lib.database import (
    DatabaseConnection,
    get_connection,
    executeSqlFetch,
    executeSqlCount
)

# 方式1：使用上下文管理器（推荐）
with DatabaseConnection() as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM stock_basic LIMIT 10")
    results = cursor.fetchall()
    # 连接自动关闭

# 方式2：使用便捷函数
results = executeSqlFetch("SELECT * FROM stock_basic LIMIT 10")
count = executeSqlCount("SELECT COUNT(*) FROM stock_basic")

# 方式3：手动管理连接（不推荐，但兼容旧代码）
conn = get_connection()
if conn:
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
    finally:
        conn.close()


# ==================== 5. 组合使用示例 ====================

from joestock.lib.decorators import handle_errors, log_execution_time
from joestock.lib.logger_config import get_logger

logger = get_logger(__name__)

@handle_errors(default_return=None)
@log_execution_time()
def complex_operation():
    """组合使用多个装饰器"""
    logger.info("开始执行复杂操作")
    # 业务逻辑
    return "结果"

result = complex_operation()
