# 多数据源股票数据获取系统

## 概述

系统已实现多数据源股票实时行情获取机制，支持自动降级和统一数据结构。当某个数据源不可用时，系统会自动尝试其他数据源，确保数据获取的可靠性。

## 支持的数据源

### 1. 东方财富（EastMoney）
- **优先级**: 最高（默认）
- **优点**: 数据全面、更新及时
- **缺点**: 可能被IP封禁
- **状态**: 总是可用，但可能被封禁

### 2. AKShare
- **优先级**: 第二
- **优点**: 开源免费、数据源多样
- **缺点**: 依赖第三方库
- **状态**: 需要安装 `akshare` 库

### 3. Tushare
- **优先级**: 第三
- **优点**: 官方数据、质量高
- **缺点**: 需要注册和token
- **状态**: 需要设置 `TUSHARE_TOKEN` 环境变量

### 4. 数据库缓存（Database）
- **优先级**: 最低（降级方案）
- **优点**: 稳定可靠、不依赖外部API
- **缺点**: 数据可能不是最新的
- **状态**: 总是可用

## 数据源优先级

默认优先级（按顺序尝试）：
1. 东方财富（EastMoney）
2. AKShare
3. Tushare
4. 数据库缓存

## 统一数据结构

所有数据源的数据都会被转换为统一的标准格式，字段包括：

### 基础字段
- `code`: 股票代码（6位数字）
- `name`: 股票名称
- `date`: 日期（YYYY-MM-DD）

### 价格字段
- `new_price` / `close`: 最新价/收盘价
- `open_price` / `open`: 今开
- `high_price` / `high`: 最高
- `low_price` / `low`: 最低
- `pre_close_price` / `pre_close`: 昨收

### 涨跌字段
- `change_rate` / `pct_change`: 涨跌幅（%）
- `ups_downs` / `change`: 涨跌额
- `amplitude`: 振幅（%）
- `speed_increase` / `speed`: 涨速
- `speed_increase_5` / `speed_5m`: 5分钟涨跌
- `speed_increase_60` / `speed_60d`: 60日涨跌幅
- `speed_increase_all` / `speed_ytd`: 年初至今涨跌幅

### 成交字段
- `volume`: 成交量
- `deal_amount` / `amount`: 成交额
- `turnoverrate` / `turnover`: 换手率（%）
- `volume_ratio`: 量比

### 估值字段
- `pe` / `pe_dynamic`: 市盈率动
- `pe9` / `pe_ttm`: 市盈率TTM
- `dtsyl` / `pe_static`: 市盈率静
- `pbnewmrq` / `pb`: 市净率

### 财务字段
- `basic_eps` / `eps`: 每股收益
- `bvps` / `bps`: 每股净资产
- `per_capital_reserve` / `reserve_per_share`: 每股公积金
- `per_unassign_profit` / `unassign_profit_per_share`: 每股未分配利润
- `roe_weight` / `roe`: 加权净资产收益率
- `sale_gpr` / `gross_margin`: 毛利率
- `debt_asset_ratio` / `debt_ratio`: 资产负债率
- `total_operate_income` / `revenue`: 营业收入
- `toi_yoy_ratio` / `revenue_yoy`: 营业收入同比增长
- `parent_netprofit` / `net_profit`: 归属净利润
- `netprofit_yoy_ratio` / `profit_yoy`: 归属净利润同比增长
- `report_date`: 报告期

### 股本字段
- `total_shares`: 总股本
- `free_shares`: 已流通股份
- `total_market_cap` / `total_mv`: 总市值
- `free_cap` / `free_mv`: 流通市值

### 其他字段
- `industry`: 所处行业
- `listing_date` / `list_date`: 上市时间

## 使用方法

### 基本使用

```python
from joestock.core.crawling.stock_spot_multi_source import get_multi_source_fetcher
from datetime import date

# 获取多数据源获取器
fetcher = get_multi_source_fetcher()

# 获取今天的股票数据
data = fetcher.fetch_stock_spot_data()

# 获取指定日期的股票数据
target_date = date(2024, 1, 15)
data = fetcher.fetch_stock_stock_data(target_date)
```

### 自定义数据源优先级

```python
from joestock.core.crawling.stock_spot_multi_source import (
    MultiSourceStockSpotFetcher, 
    StockSpotDataSource
)

# 自定义优先级：优先使用AKShare，然后是数据库
fetcher = MultiSourceStockSpotFetcher(
    source_priority=[
        StockSpotDataSource.AKSHARE,
        StockSpotDataSource.DATABASE,
    ]
)

data = fetcher.fetch_stock_spot_data()
```

### 在现有代码中使用

系统已自动集成到 `fetch_stocks()` 函数中：

```python
import joestock.core.stockfetch as stf
from datetime import date

# 自动使用多数据源获取
data = stf.fetch_stocks(date.today())
```

## 自动降级机制

系统按以下逻辑自动降级：

1. **尝试第一个数据源**（东方财富）
   - 如果成功，返回数据
   - 如果失败（IP封禁），标记为封禁并跳过
   - 如果失败（其他错误），重试最多3次

2. **尝试第二个数据源**（AKShare）
   - 如果成功，返回数据
   - 如果失败，重试最多3次

3. **尝试第三个数据源**（Tushare）
   - 如果成功，返回数据
   - 如果失败，重试最多3次

4. **最后降级到数据库**
   - 从数据库读取缓存数据
   - 优先读取指定日期的数据
   - 如果没有，读取最近的数据

## 配置选项

### 环境变量

```bash
# Tushare Token（如果使用Tushare数据源）
export TUSHARE_TOKEN=your_token_here

# 代理设置（如果IP被封禁）
export EASTMONEY_PROXY=http://proxy.example.com:8080
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
```

### 数据源优先级配置

可以通过代码自定义优先级：

```python
from joestock.core.crawling.stock_spot_multi_source import (
    get_multi_source_fetcher,
    StockSpotDataSource
)

fetcher = get_multi_source_fetcher()

# 如果东方财富被封禁，可以调整优先级
# 注意：需要重新创建fetcher实例
fetcher = MultiSourceStockSpotFetcher(
    source_priority=[
        StockSpotDataSource.AKSHARE,  # 优先使用AKShare
        StockSpotDataSource.DATABASE,  # 然后使用数据库
    ]
)
```

## 数据标准化

系统会自动将不同数据源的字段名映射到统一格式：

### 东方财富字段映射
- `代码` → `code`
- `名称` → `name`
- `最新价` → `new_price`
- `涨跌幅` → `change_rate`
- ...

### AKShare字段映射
- `代码` → `code`
- `名称` → `name`
- `最新价` → `new_price`
- ...

### Tushare字段映射
- `ts_code` → `code`（并移除.SZ/.SH后缀）
- `name` → `name`
- `close` → `new_price`
- `pct_chg` → `change_rate`
- ...

## 错误处理

### IP封禁检测

系统会自动检测IP封禁：
- 检测到 `RemoteDisconnected` 或 `Connection aborted` 错误
- 自动跳过被封禁的数据源
- 继续尝试其他数据源

### 重试机制

每个数据源最多重试3次：
- 第1次失败：等待2秒后重试
- 第2次失败：等待4秒后重试
- 第3次失败：跳过该数据源

## 性能优化

1. **单例模式**: 多数据源获取器使用单例模式，避免重复初始化
2. **智能跳过**: 自动跳过被封禁的数据源，避免无效重试
3. **数据缓存**: 数据库作为最后降级方案，提供稳定的数据访问

## 最佳实践

1. **优先使用默认配置**: 系统已优化默认优先级
2. **监控日志**: 关注数据源切换日志，了解系统状态
3. **定期更新数据库**: 确保数据库缓存是最新的
4. **配置代理**: 如果IP被封禁，配置代理或等待解封

## 相关文件

- `joestock/core/crawling/stock_spot_multi_source.py` - 多数据源管理器
- `joestock/core/stockfetch.py` - 股票数据获取接口（已集成）
- `joestock/core/crawling/stock_hist_em.py` - 东方财富数据源
- `docs/IP_BLOCK_SOLUTION.md` - IP封禁解决方案

## 更新日志

- **2025-01-XX**: 实现多数据源支持，统一数据结构
- **2025-01-XX**: 添加自动降级机制和IP封禁检测
- **2025-01-XX**: 集成到 `fetch_stocks()` 函数

