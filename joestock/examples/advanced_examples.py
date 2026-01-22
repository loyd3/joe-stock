#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级优化功能使用示例
展示异常处理、数据验证、性能监控等高级功能
"""

# ==================== 1. 异常处理示例 ====================

from joestock.lib.exceptions import (
    DatabaseConnectionError,
    DataValidationError,
    StrategyError,
    HTTPRequestError
)

# 抛出特定类型的异常
def connect_database():
    conn = None
    if not conn:
        raise DatabaseConnectionError(
            "无法连接到数据库",
            error_code="DB_CONN_001",
            details={'host': 'localhost', 'port': 3306}
        )

# 捕获和处理异常
try:
    connect_database()
except DatabaseConnectionError as e:
    print(f"数据库连接错误: {e}")
    print(f"错误代码: {e.error_code}")
    print(f"详细信息: {e.details}")
    print(f"异常字典: {e.to_dict()}")


# ==================== 2. 数据验证示例 ====================

from joestock.lib.utils.validation import (
    validate_dataframe,
    validate_stock_code,
    validate_in_range,
    validate_date_string,
    validate_positive
)
import pandas as pd

# 验证DataFrame
df = pd.DataFrame({
    'date': ['2024-01-01', '2024-01-02'],
    'close': [10.5, 11.2],
    'open': [10.0, 10.8]
})

try:
    validate_dataframe(
        df,
        required_columns=['date', 'close', 'open'],
        min_rows=1,
        name="股票数据"
    )
    print("DataFrame验证通过")
except ValueError as e:
    print(f"DataFrame验证失败: {e}")

# 验证股票代码
try:
    validate_stock_code("000001")
    print("股票代码验证通过")
except ValueError as e:
    print(f"股票代码验证失败: {e}")

# 验证数值范围
try:
    validate_in_range(50, min_value=0, max_value=100, name="价格")
    print("价格验证通过")
except ValueError as e:
    print(f"价格验证失败: {e}")

# 验证日期字符串
try:
    validate_date_string("2024-01-01", format="%Y-%m-%d", name="交易日期")
    print("日期验证通过")
except ValueError as e:
    print(f"日期验证失败: {e}")


# ==================== 3. 性能监控示例 ====================

from joestock.lib.utils.performance import (
    measure_time,
    measure_memory,
    profile_function,
    get_performance_monitor
)
import time

# 测量执行时间
with measure_time("数据处理操作"):
    time.sleep(0.1)  # 模拟处理时间
    # 执行数据处理
    result = sum(range(1000))

# 测量内存使用
with measure_memory("大数据加载"):
    # 模拟加载大数据
    large_data = list(range(100000))
    time.sleep(0.1)

# 函数性能分析装饰器
@profile_function
def expensive_computation(n):
    """计算密集型函数"""
    total = 0
    for i in range(n):
        total += i ** 2
    return total

result = expensive_computation(10000)

# 获取性能统计
monitor = get_performance_monitor()
monitor.print_summary()


# ==================== 4. 组合使用示例 ====================

from joestock.lib.decorators import handle_errors, retry, log_execution_time
from joestock.lib.logger_config import get_logger
from joestock.lib.utils.validation import validate_dataframe
from joestock.lib.exceptions import DataValidationError

logger = get_logger(__name__)

@handle_errors(default_return=None, reraise=False)
@retry(max_attempts=3, delay=1.0, exceptions=(ConnectionError,))
@log_execution_time()
def process_stock_data(df: pd.DataFrame):
    """处理股票数据（组合使用多个装饰器）"""
    logger.info("开始处理股票数据")
    
    # 数据验证
    try:
        validate_dataframe(df, required_columns=['date', 'close'], min_rows=1)
    except ValueError as e:
        raise DataValidationError(f"数据验证失败: {e}")
    
    # 业务逻辑
    result = df['close'].mean()
    logger.info(f"处理完成，平均收盘价: {result}")
    
    return result

# 使用
try:
    data = pd.DataFrame({
        'date': ['2024-01-01', '2024-01-02'],
        'close': [10.5, 11.2]
    })
    result = process_stock_data(data)
    print(f"处理结果: {result}")
except DataValidationError as e:
    print(f"数据验证错误: {e}")


# ==================== 5. 策略类完整示例 ====================

from joestock.core.strategy.base_strategy import BaseStrategy
from joestock.lib.decorators import handle_errors, log_execution_time
from joestock.lib.utils.validation import validate_dataframe
from joestock.lib.exceptions import StrategyError
import pandas as pd
from typing import Optional, Tuple
from datetime import datetime

class AdvancedStrategy(BaseStrategy):
    """高级策略示例：展示完整的功能组合"""
    
    def __init__(self):
        super().__init__(
            name="高级示例策略",
            description="展示异常处理、验证、性能监控等功能"
        )
    
    @handle_errors(default_return=False)
    @log_execution_time()
    def check(
        self,
        code_name: Tuple[str, str],
        data: pd.DataFrame,
        date: Optional[datetime] = None,
        threshold: int = 60
    ) -> bool:
        """检查股票是否符合策略条件"""
        try:
            # 使用基类工具方法
            end_date = self.get_end_date(code_name, date)
            data = self.filter_data_by_date(data, end_date, threshold)
            
            # 数据验证
            validate_dataframe(
                data,
                required_columns=['close', 'open', 'volume', 'p_change'],
                min_length=threshold
            )
            
            # 排除涨停股票
            if self.exclude_limit_up(data, max_p_change=7.0):
                self.log_strategy_result(code_name, False, "涨幅过大，排除")
                return False
            
            # 策略逻辑
            recent_data = data.tail(5)
            avg_p_change = recent_data['p_change'].mean()
            avg_volume = recent_data['volume'].mean()
            
            # 策略条件：平均涨幅>2% 且 平均成交量>1000万
            result = avg_p_change > 2.0 and avg_volume > 10000000
            
            # 记录结果
            self.log_strategy_result(
                code_name,
                result,
                f"平均涨幅: {avg_p_change:.2f}%, 平均成交量: {avg_volume:.0f}"
            )
            
            return result
            
        except Exception as e:
            raise StrategyError(
                f"策略执行失败: {str(e)}",
                error_code="STRATEGY_001",
                details={'code': code_name[1], 'date': str(date)}
            )


# 使用策略
strategy = AdvancedStrategy()
# code_name = ("2024-01-01", "000001")
# data = pd.DataFrame(...)
# result = strategy.check(code_name, data)
