# 项目架构优化总结

本文档记录了项目架构优化、代码质量提升和重复功能封装的工作。

## 优化概览

### 1. 统一日志配置模块 (`joestock/lib/logger_config.py`)

**问题**：
- 多个文件中重复配置logging
- 日志格式不统一
- 缺少日志轮转机制

**解决方案**：
- 创建统一的日志配置模块
- 提供便捷的logger创建函数
- 支持日志文件轮转（RotatingFileHandler）
- 统一日志格式和级别管理

**使用示例**：
```python
from joestock.lib.logger_config import get_logger, get_project_logger

# 简单使用
logger = get_logger(__name__)

# 项目模块专用logger（自动生成日志文件）
logger = get_project_logger('web')  # 日志保存到 joestock/log/web.log
```

**影响范围**：
- 所有使用logging的模块都可以迁移到新模块
- 建议逐步替换现有的logging配置

---

### 2. 通用装饰器模块 (`joestock/lib/decorators.py`)

**问题**：
- 错误处理代码重复
- 缺少统一的重试机制
- 没有统一的执行时间记录

**解决方案**：
提供以下装饰器：

#### 2.1 错误处理装饰器
```python
from joestock.lib.decorators import handle_errors

@handle_errors(default_return=False, log_level=logging.WARNING)
def risky_function():
    # 如果出错，返回False并记录警告日志
    return 1 / 0
```

#### 2.2 重试装饰器
```python
from joestock.lib.decorators import retry

@retry(max_attempts=5, delay=2.0, exceptions=(ConnectionError,))
def connect_to_server():
    # 连接失败会自动重试5次
    pass
```

#### 2.3 执行时间记录
```python
from joestock.lib.decorators import log_execution_time

@log_execution_time()
def slow_function():
    # 自动记录执行时间
    time.sleep(1)
```

#### 2.4 结果缓存
```python
from joestock.lib.decorators import cache_result

@cache_result(ttl=3600)  # 缓存1小时
def expensive_computation(x):
    return x * 2
```

**影响范围**：
- 可以应用到所有需要错误处理、重试、性能监控的函数
- 减少重复代码，提高代码可维护性

---

### 3. 策略基类 (`joestock/core/strategy/base_strategy.py`)

**问题**：
- 策略模块代码重复
- 缺少统一的策略接口
- 公共功能（如数据过滤、日期处理）重复实现

**解决方案**：
创建策略基类，提供：
- 统一的策略接口（`check`方法）
- 公共数据过滤方法
- 日期处理工具
- 数据验证方法
- 涨停排除逻辑
- 日志记录功能

**使用示例**：
```python
from joestock.core.strategy.base_strategy import BaseStrategy
import pandas as pd

class MyStrategy(BaseStrategy):
    def __init__(self):
        super().__init__(
            name="我的策略",
            description="策略描述"
        )
    
    def check(self, code_name, data, date=None, threshold=60):
        # 使用基类提供的工具方法
        end_date = self.get_end_date(code_name, date)
        data = self.filter_data_by_date(data, end_date, threshold)
        
        if not self.validate_data(data, ['close', 'open', 'volume']):
            return False
        
        # 排除涨停股票
        if self.exclude_limit_up(data):
            return False
        
        # 实现策略逻辑
        # ...
        
        result = True  # 或 False
        self.log_strategy_result(code_name, result, "符合条件")
        return result
```

**迁移建议**：
- 逐步将现有策略迁移到继承BaseStrategy
- 提取公共逻辑到基类方法
- 统一策略接口，便于管理和扩展

---

### 4. 数据库连接优化 (`joestock/lib/database.py`)

**问题**：
- 连接管理不够健壮
- 缺少上下文管理器支持
- 连接关闭可能遗漏

**解决方案**：
- 添加`DatabaseConnection`上下文管理器
- 确保连接自动关闭
- 改进错误处理

**使用示例**：
```python
from joestock.lib.database import DatabaseConnection

# 使用上下文管理器（推荐）
with DatabaseConnection() as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM table")
    result = cursor.fetchall()
# 连接自动关闭

# 旧方式（仍然支持）
conn = get_connection()
if conn:
    try:
        # 使用连接
        pass
    finally:
        conn.close()
```

---

## 新增工具模块

### 5. 自定义异常类 (`joestock/lib/exceptions.py`)

**功能**：
- 项目专用的异常类型
- 统一的异常处理接口
- 便于错误分类和调试

**提供的异常类**：
- `JoestockBaseException` - 基础异常类
- `DatabaseError` / `DatabaseConnectionError` / `DatabaseQueryError` - 数据库异常
- `DataValidationError` - 数据验证异常
- `StrategyError` - 策略执行异常
- `CrawlingError` - 数据抓取异常
- `ConfigurationError` - 配置错误异常
- `HTTPRequestError` - HTTP请求异常
- `DataProcessingError` - 数据处理异常

**使用示例**：
```python
from joestock.lib.exceptions import DatabaseConnectionError, DataValidationError

# 抛出特定类型的异常
if not conn:
    raise DatabaseConnectionError(
        "无法连接到数据库",
        error_code="DB_CONN_001",
        details={'host': 'localhost', 'port': 3306}
    )
```

---

### 6. 数据验证工具 (`joestock/lib/utils/validation.py`)

**功能**：
- 常用的数据验证函数
- 类型验证、范围验证、格式验证
- DataFrame验证
- 股票代码验证

**提供的验证函数**：
- `validate_not_none` - 验证不为None
- `validate_not_empty` - 验证不为空
- `validate_type` - 验证类型
- `validate_in_range` - 验证数值范围
- `validate_in_list` - 验证值在列表中
- `validate_dataframe` - 验证DataFrame
- `validate_date_string` - 验证日期字符串
- `validate_stock_code` - 验证股票代码
- `validate_percentage` - 验证百分比
- `validate_positive` - 验证正数
- `validate_non_negative` - 验证非负数

**使用示例**：
```python
from joestock.lib.utils.validation import (
    validate_dataframe,
    validate_stock_code,
    validate_in_range
)

# 验证DataFrame
validate_dataframe(df, required_columns=['date', 'close', 'open'], min_rows=10)

# 验证股票代码
validate_stock_code("000001")

# 验证数值范围
validate_in_range(price, min_value=0, max_value=1000)
```

---

### 7. 性能监控工具 (`joestock/lib/utils/performance.py`)

**功能**：
- 性能监控和统计
- 执行时间测量
- 内存使用监控
- 函数性能分析

**主要功能**：
- `PerformanceMonitor` - 性能监控器类
- `measure_time` - 测量代码块执行时间
- `measure_memory` - 测量内存使用
- `profile_function` - 函数性能分析装饰器

**使用示例**：
```python
from joestock.lib.utils.performance import (
    measure_time,
    measure_memory,
    profile_function,
    get_performance_monitor
)

# 测量执行时间
with measure_time("数据处理"):
    # 执行操作
    process_data()

# 测量内存使用
with measure_memory("大数据加载"):
    data = load_large_data()

# 函数性能分析
@profile_function
def expensive_function():
    # 函数逻辑
    pass

# 获取性能统计
monitor = get_performance_monitor()
monitor.print_summary()
```

---

## 待优化项目

### 1. HTTP请求封装统一

**现状**：
- `joestock/lib/http/http_client.py` 已有RequestMain类
- `joestock/core/crawling/crawling_utils.py` 有EastMoneyAPI和SinaAPI类
- 部分爬虫文件可能还有直接使用requests的代码

**建议**：
- 统一使用`RequestMain`或封装类
- 消除直接使用requests/httpx的代码
- 统一错误处理和重试逻辑

### 2. 配置管理统一

**现状**：
- `joestock/lib/config.py` 提供基础配置
- `CrawlingConfig` 类处理爬虫配置
- 部分模块可能还有自己的配置读取逻辑

**建议**：
- 扩展`Config`类支持更多配置项
- 统一配置读取接口
- 支持配置文件热重载

### 3. 类型提示完善

**现状**：
- 部分模块缺少类型提示
- 函数参数和返回值类型不明确

**建议**：
- 逐步为所有公共接口添加类型提示
- 使用mypy进行类型检查
- 提升代码可读性和IDE支持

### 4. 单元测试

**现状**：
- 测试覆盖不足

**建议**：
- 为核心模块添加单元测试
- 使用pytest框架
- 提高代码质量和可靠性

---

## 代码质量提升建议

### 1. 代码规范
- 统一使用Python 3.8+特性
- 遵循PEP 8代码风格
- 使用black或autopep8自动格式化

### 2. 文档完善
- 为所有公共函数和类添加docstring
- 使用Google或NumPy风格的docstring
- 添加使用示例

### 3. 错误处理
- 使用统一的错误处理装饰器
- 提供有意义的错误消息
- 记录详细的错误日志

### 4. 性能优化
- 使用装饰器记录执行时间
- 识别性能瓶颈
- 优化数据库查询和网络请求

---

## 迁移指南

### 步骤1：更新日志配置

**旧代码**：
```python
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
```

**新代码**：
```python
from joestock.lib.logger_config import get_logger
logger = get_logger(__name__)
```

### 步骤2：添加错误处理装饰器

**旧代码**：
```python
def risky_function():
    try:
        # 业务逻辑
        return result
    except Exception as e:
        logging.error(f"执行失败: {e}")
        return None
```

**新代码**：
```python
from joestock.lib.decorators import handle_errors

@handle_errors(default_return=None)
def risky_function():
    # 业务逻辑
    return result
```

### 步骤3：策略类迁移到基类

**旧代码**：
```python
def check(code_name, data, date=None, threshold=60):
    # 重复的数据过滤逻辑
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    # ...
```

**新代码**：
```python
from joestock.core.strategy.base_strategy import BaseStrategy

class MyStrategy(BaseStrategy):
    def check(self, code_name, data, date=None, threshold=60):
        end_date = self.get_end_date(code_name, date)
        data = self.filter_data_by_date(data, end_date, threshold)
        # ...
```

---

## 总结

本次优化工作主要聚焦于：

1. ✅ **消除重复代码**：统一日志、错误处理、策略接口
2. ✅ **提升代码质量**：添加类型提示、改进错误处理
3. ✅ **增强可维护性**：模块化设计、清晰的接口
4. ✅ **提高健壮性**：统一的错误处理和重试机制

**下一步工作**：
- 逐步迁移现有代码到新架构
- 添加单元测试
- 完善文档
- 持续优化和重构

---

**创建时间**：2025-01-27  
**最后更新**：2025-01-27
