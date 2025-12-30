# 数据获取模块

## 概述

数据获取模块是一个独立的数据获取服务，封装了股票数据获取功能，支持：

1. **数据库优先策略**：优先从数据库获取数据，没有再从网络获取
2. **特定股票历史数据获取**：支持获取单个股票的历史数据并持久化
3. **市场历史数据获取**：支持批量获取市场历史数据并持久化
4. **兼容当前功能**：完全兼容现有的数据获取功能

## 主要功能

### 1. 获取股票数据（数据库优先）

```python
from joestock.core.data_fetcher import get_data_fetcher

fetcher = get_data_fetcher()

# 获取指定日期的股票数据（优先从数据库获取）
data = fetcher.get_stock_data(
    code='000001',  # 股票代码，None表示获取所有股票
    date='2024-01-15',  # 日期，None表示使用最新日期
    use_cache=True,  # 是否使用缓存（优先从数据库获取）
    save_to_db=True  # 如果从网络获取，是否保存到数据库
)
```

### 2. 获取特定股票历史数据

```python
# 获取特定股票的历史数据
history_data = fetcher.get_stock_history(
    code='000001',
    start_date='2024-01-01',
    end_date='2024-01-31',
    use_cache=True,  # 优先从数据库获取
    save_to_db=True  # 如果从网络获取，保存到数据库
)
```

### 3. 获取市场历史数据

```python
# 获取市场历史数据（所有股票）
market_data = fetcher.get_market_history(
    start_date='2024-01-01',
    end_date='2024-01-31',
    use_cache=True,  # 优先从数据库获取
    save_to_db=True,  # 如果从网络获取，保存到数据库
    batch_size=100  # 批量处理大小
)
```

## 优化分析模块

分析模块已优化为优先从数据库获取数据，如果没有再从网络获取。这样可以：

1. **加快分析速度**：数据库查询比网络请求快得多
2. **减少网络请求**：避免重复的网络请求
3. **提高稳定性**：减少对网络数据源的依赖

## 使用示例

### 在推荐模块中使用

推荐模块已经集成了数据获取服务，会自动优先从数据库获取数据：

```python
# 在 recommendation_handler.py 中
from joestock.core.data_fetcher import get_data_fetcher

fetcher = get_data_fetcher()
data = fetcher.get_stock_data(code='000001', date='2024-01-15')
```

### 在分析模块中使用

分析模块通过 `data_source_manager` 自动使用数据库优先策略：

```python
# 在 data_source_manager.py 中
# 自动优先从数据库获取数据，如果没有再从网络获取
from joestock.tradingagents.dataflows.interface import get_china_stock_data_unified

data = get_china_stock_data_unified('000001', '2024-01-01', '2024-01-31')
```

## 数据持久化

所有从网络获取的数据会自动保存到数据库的 `cn_stock_spot` 表中，包括：

- 股票代码
- 日期
- 价格数据（开盘、收盘、最高、最低等）
- 成交量、成交额
- 技术指标（PE、PB、ROE等）
- 基本面数据

## 注意事项

1. **数据库表结构**：确保 `cn_stock_spot` 表已创建
2. **数据完整性**：历史数据获取会检查数据完整性，自动补充缺失的交易日数据
3. **性能优化**：批量操作使用批量插入，提高性能
4. **错误处理**：所有方法都有完善的错误处理机制

## 技术实现

- **数据库优先策略**：先查询数据库，如果没有数据再从网络获取
- **自动持久化**：从网络获取的数据自动保存到数据库
- **数据标准化**：统一数据格式，兼容不同数据源
- **批量处理**：支持批量获取和保存，提高效率

