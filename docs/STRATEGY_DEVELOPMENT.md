# 策略开发指南

本文档介绍如何开发自定义选股策略。

## 策略文件结构

策略文件应放在 `joestock/core/strategy/` 目录下，文件名使用小写字母和下划线。

## 策略函数签名

所有策略函数必须遵循以下签名：

```python
def check(code_name, data, date=None, threshold=60):
    """
    策略检查函数
    
    Args:
        code_name: 股票代码和名称的元组 (date, code, name)
        data: pandas DataFrame，包含股票历史数据
        date: 检查日期（datetime.date对象），如果为None则使用最新日期
        threshold: 需要的历史数据天数
        
    Returns:
        bool: True表示符合策略条件，False表示不符合
    """
    pass
```

## 数据格式

`data` DataFrame 包含以下列：
- `date`: 日期
- `code`: 股票代码
- `name`: 股票名称
- `open`: 开盘价
- `close`: 收盘价
- `high`: 最高价
- `low`: 最低价
- `volume`: 成交量
- `p_change`: 涨跌幅

## 示例：简单策略

```python
#!/usr/local/bin/python
# -*- coding: utf-8 -*-

def check(code_name, data, date=None, threshold=60):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    
    if len(data.index) < threshold:
        return False
    
    # 策略逻辑
    # 例如：最近5日连续上涨
    recent_data = data.tail(n=5)
    if all(recent_data['p_change'] > 0):
        return True
    
    return False
```

## 注册策略

在 `joestock/core/tablestructure.py` 中的 `TABLE_CN_STOCK_STRATEGIES` 列表中添加：

```python
from joestock.core.strategy import your_strategy

TABLE_CN_STOCK_STRATEGIES = [
    # ... 其他策略
    {'name': 'cn_stock_strategy_your_name', 'cn': '策略中文名', 'size': 70, 
     'func': your_strategy.check, 'columns': _tmp_columns}
]
```

## 测试策略

1. 运行策略选股作业：
   ```bash
   python joestock/job/strategy_data_daily_job.py
   ```

2. 查看结果：
   - 通过 Web 界面查看
   - 通过导出功能导出到 Excel

3. 回测验证：
   ```bash
   python joestock/job/backtest_data_daily_job.py
   ```

## 最佳实践

1. **性能优化**：使用向量化操作，避免循环
2. **错误处理**：添加异常处理，避免单个股票错误影响整体
3. **数据验证**：检查数据完整性，确保有足够的历史数据
4. **文档说明**：在策略文件中添加详细的策略逻辑说明

