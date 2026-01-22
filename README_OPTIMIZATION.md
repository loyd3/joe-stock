# 项目架构优化说明

## 🎯 优化目标

本次优化工作旨在：
- ✅ 消除重复代码
- ✅ 提升代码质量和健壮性
- ✅ 封装重复功能
- ✅ 改善项目架构

## 📦 新增模块

### 1. 统一日志配置 (`joestock/lib/logger_config.py`)
统一管理日志配置，消除重复代码。

### 2. 通用装饰器 (`joestock/lib/decorators.py`)
提供错误处理、重试、性能监控等装饰器。

### 3. 策略基类 (`joestock/core/strategy/base_strategy.py`)
统一策略接口，提取公共功能。

### 4. 数据库连接优化 (`joestock/lib/database.py`)
改进连接管理，添加上下文管理器支持。

## 📖 使用指南

详细使用说明请参考：
- [架构优化详细文档](ARCHITECTURE_OPTIMIZATION.md)
- [优化总结报告](OPTIMIZATION_SUMMARY.md)
- [使用示例代码](joestock/examples/optimization_examples.py)

## 🚀 快速开始

### 使用统一日志
```python
from joestock.lib.logger_config import get_logger
logger = get_logger(__name__)
```

### 使用错误处理装饰器
```python
from joestock.lib.decorators import handle_errors

@handle_errors(default_return=False)
def my_function():
    # 业务逻辑
    pass
```

### 使用策略基类
```python
from joestock.core.strategy.base_strategy import BaseStrategy

class MyStrategy(BaseStrategy):
    def check(self, code_name, data, date=None, threshold=60):
        # 使用基类提供的工具方法
        data = self.filter_data_by_date(data, end_date, threshold)
        # 实现策略逻辑
        return True
```

### 使用数据库连接
```python
from joestock.lib.database import DatabaseConnection

with DatabaseConnection() as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM table")
    result = cursor.fetchall()
```

## 📝 迁移建议

建议按以下优先级逐步迁移：
1. **高优先级**: 日志配置、错误处理装饰器
2. **中优先级**: 策略基类迁移、数据库连接优化
3. **低优先级**: 类型提示完善、单元测试

## 📚 相关文档

- [ARCHITECTURE_OPTIMIZATION.md](ARCHITECTURE_OPTIMIZATION.md) - 详细优化文档
- [OPTIMIZATION_SUMMARY.md](OPTIMIZATION_SUMMARY.md) - 优化总结报告
