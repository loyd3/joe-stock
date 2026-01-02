# rate_stats.py 功能说明

## 文件概述

`rate_stats.py` 是一个**股票收益率统计模块**，主要用于**回测分析**，计算股票在指定时间段内的累计涨跌幅。

## 核心功能

### `get_rates()` 函数

**功能**：计算股票从指定开始日期起的累计涨跌幅序列

**参数**：
- `code_name`: 元组 `(start_date, code)`，包含开始日期和股票代码
- `data`: DataFrame，包含股票历史数据（必须有 `date` 和 `close` 列）
- `stock_column`: 列名列表，定义返回 Series 的索引
- `threshold`: 最大计算天数（默认101，约5个月交易日）

**返回值**：
- `pd.Series`: 包含开始日期、股票代码和每天的累计涨跌幅

## 计算逻辑

1. **数据筛选**：
   ```python
   # 筛选从 start_date 开始的数据
   mask = (data['date'] >= start_date)
   data = data.loc[mask].copy()
   data = data.head(n=threshold)  # 最多取101条
   ```

2. **计算累计涨跌幅**：
   ```python
   close1 = data.iloc[0]['close']  # 起始日收盘价
   # 计算每天相对于起始日的累计涨跌幅
   sum_pct_change = 100 * (close - close1) / close1
   ```

3. **返回格式**：
   ```
   [start_date, code, day1_pct, day2_pct, day3_pct, ..., dayN_pct, None, None, ...]
   ```
   - 前两个元素：开始日期和股票代码
   - 后续元素：每天的累计涨跌幅（从第二天开始）
   - 如果数据不足，用 None 填充

## 使用场景

### 1. 回测分析

在 `backtest_data_daily_job.py` 中使用：

```python
import joestock.core.backtest.rate_stats as rate

# 计算股票的收益率序列
result = rate.get_rates(
    code_name=(start_date, stock_code),
    data=stock_data,
    stock_column=backtest_column,
    threshold=101
)

# result 是一个 Series，包含：
# - 开始日期
# - 股票代码  
# - 每天的累计涨跌幅（相对于起始日）
```

### 2. 策略回测

用于评估买入信号后的收益表现：

```python
# 假设在 2024-01-01 买入某股票
code_name = ('2024-01-01', '600519')
data = get_stock_data('600519')  # 获取历史数据

# 计算买入后100天的收益率序列
rates = get_rates(code_name, data, columns, threshold=100)

# rates 包含：
# - date: '2024-01-01'
# - code: '600519'
# - day1: 0.0 (第一天，无变化)
# - day2: 1.5 (第二天涨1.5%)
# - day3: 2.3 (第三天累计涨2.3%)
# - ...
```

## 示例

```python
import pandas as pd
from joestock.core.backtest.rate_stats import get_rates

# 准备数据
data = pd.DataFrame({
    'date': ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04'],
    'close': [100.0, 101.5, 102.3, 98.5]
})

# 定义返回列
columns = ['date', 'code', 'day1', 'day2', 'day3', 'day4', 'day5']

# 计算收益率
code_name = ('2024-01-01', '600519')
result = get_rates(code_name, data, columns, threshold=5)

# 结果：
# date     2024-01-01
# code     600519
# day1     0.0      (第一天，基准)
# day2     1.5      (第二天：101.5/100 - 1 = 1.5%)
# day3     2.3      (第三天：102.3/100 - 1 = 2.3%)
# day4     -1.5     (第四天：98.5/100 - 1 = -1.5%)
# day5     None     (数据不足)
```

## 应用场景

1. **策略回测**：评估买入信号后的收益表现
2. **收益率分析**：计算不同时间段的累计收益率
3. **风险分析**：分析持有期间的收益波动
4. **批量回测**：在 `backtest_data_daily_job.py` 中批量计算多只股票的收益率

## 注意事项

1. **数据要求**：
   - `data` 必须包含 `date` 和 `close` 列
   - 数据应按日期排序

2. **返回值**：
   - 如果数据为空或不足，返回 `None`
   - 如果数据只有1条或更少，返回 `None`

3. **性能**：
   - 使用 numpy 向量化计算，性能较好
   - 在 `backtest_data_daily_job.py` 中使用多线程并行处理

4. **数据填充**：
   - 如果实际数据少于 `stock_column` 长度，用 `None` 填充
   - 确保返回的 Series 长度与 `stock_column` 一致

## 相关文件

- `joestock/job/backtest_data_daily_job.py` - 使用此函数进行批量回测
- `joestock/core/backtest/` - 回测相关模块

