# 东方财富网 API 获取规则

## 概述

本项目使用东方财富网（EastMoney）的公开 API 获取股票数据。这些 API 是东方财富网网站内部使用的接口，并非官方公开 API，使用时需要注意以下规则。

## API 端点

### 1. 实时行情 API

**端点**: `http://82.push2.eastmoney.com/api/qt/clist/get`

**用途**: 获取沪深京 A 股实时行情数据

**请求参数**:
```python
{
    "pn": "1",           # 页码，从1开始
    "pz": "50000",       # 每页数量，最大50000
    "po": "1",           # 排序方式
    "np": "1",           # 是否分页
    "ut": "bd1d9ddb04089700cf9c27f6f7426281",  # 固定token
    "fltt": "2",         # 数据格式
    "invt": "2",         # 反转标志
    "fid": "f3",         # 字段ID
    "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",  # 市场筛选
    "fields": "f2,f3,f4,...",  # 需要返回的字段列表
    "_": "1623833739532",  # 时间戳（防缓存）
}
```

**市场筛选参数 (fs)**:
- `m:0 t:6` - 深证A股
- `m:0 t:80` - 深证主板
- `m:1 t:2` - 上证A股
- `m:1 t:23` - 科创板
- `m:0 t:81 s:2048` - 北交所

### 2. 历史K线数据 API

**端点**: `http://push2his.eastmoney.com/api/qt/stock/kline/get`

**用途**: 获取股票历史K线数据

**请求参数**:
```python
{
    "fields1": "f1,f2,f3,f4,f5,f6",  # 基础字段
    "fields2": "f51,f52,f53,...",     # 详细字段
    "ut": "7eea3edcaed734bea9cbfc24409ed989",  # 固定token
    "klt": "101",        # K线类型：101=日线, 102=周线, 103=月线, 5=5分钟
    "fqt": "0",          # 复权类型：0=不复权, 1=前复权, 2=后复权
    "secid": "1.000001", # 股票代码（格式：市场ID.股票代码）
    "beg": "20220101",   # 开始日期（YYYYMMDD）
    "end": "20221231",   # 结束日期（YYYYMMDD）
    "_": "1623766962675",  # 时间戳
}
```

### 3. 分时数据 API

**端点**: `https://push2his.eastmoney.com/api/qt/stock/trends2/get`

**用途**: 获取股票分时行情数据

## 请求头要求

**必须设置的请求头**:
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://quote.eastmoney.com/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}
```

**重要说明**:
- 必须设置 `User-Agent`，模拟浏览器访问
- 必须设置 `Referer`，指向东方财富网域名
- 缺少这些请求头可能导致连接被拒绝

## 频率限制与错误处理

### 常见错误

1. **连接被关闭** (`RemoteDisconnected`, `Connection aborted`)
   - **原因**: 请求频率过高，服务器主动关闭连接
   - **处理**: 实现重试机制，递增等待时间

2. **请求超时** (`Timeout`)
   - **原因**: 网络延迟或服务器响应慢
   - **处理**: 设置合理的超时时间（30秒），并重试

3. **数据为空**
   - **原因**: API返回成功但数据为空
   - **处理**: 检查参数是否正确，或稍后重试

### 重试机制

**当前实现**:
- 最大重试次数: 3次
- 重试延迟: 递增（2秒、4秒、6秒）
- 超时设置: 30秒

**建议**:
- 避免频繁请求（建议间隔至少1-2秒）
- 在非交易时间减少请求频率
- 实现请求队列，避免并发过多

## 数据格式

### 响应格式

```json
{
    "data": {
        "diff": [
            {
                "f2": 最新价,
                "f3": 涨跌幅,
                "f4": 涨跌额,
                "f12": 代码,
                "f14": 名称,
                ...
            }
        ],
        "total": 总记录数
    }
}
```

### 字段映射

| 字段代码 | 含义 | 示例 |
|---------|------|------|
| f2 | 最新价 | 10.50 |
| f3 | 涨跌幅 | 2.5 |
| f4 | 涨跌额 | 0.25 |
| f5 | 成交量 | 1000000 |
| f6 | 成交额 | 10500000 |
| f12 | 代码 | "000001" |
| f14 | 名称 | "平安银行" |
| f15 | 最高 | 10.60 |
| f16 | 最低 | 10.40 |
| f17 | 今开 | 10.45 |
| f18 | 昨收 | 10.25 |

## 最佳实践

### 1. 请求频率控制

```python
import time

# 在请求之间添加延迟
time.sleep(1)  # 至少1秒间隔
```

### 2. 错误处理

```python
try:
    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
except requests.exceptions.ConnectionError as e:
    # 处理连接错误，实现重试
    pass
except requests.exceptions.Timeout as e:
    # 处理超时错误
    pass
```

### 3. 数据验证

```python
if not data_json.get("data") or not data_json["data"].get("diff"):
    # 数据为空，记录日志并返回空DataFrame
    logger.warning("API返回数据为空")
    return pd.DataFrame()
```

### 4. 使用连接池

```python
import requests

session = requests.Session()
session.headers.update(headers)
response = session.get(url, params=params, timeout=30)
```

## IP封禁检测与处理

### 如何判断IP是否被封禁

如果遇到持续连接失败，可以使用诊断功能：

```python
from joestock.core.crawling.stock_hist_em import check_eastmoney_api_status

status = check_eastmoney_api_status()
print(f"状态: {status['status']}")
print(f"消息: {status['message']}")
print("建议:")
for suggestion in status['suggestions']:
    print(f"  - {suggestion}")
```

### 封禁症状

1. **HTTP 403**: 访问被拒绝
2. **HTTP 429**: 请求频率过高
3. **连接被立即关闭**: `RemoteDisconnected` 或 `Connection aborted`
4. **连续多次失败**: 所有重试都失败

### 解决方案

1. **等待恢复**:
   - 临时限流: 等待10-30分钟
   - IP封禁: 等待30-60分钟或更长时间

2. **更换网络**:
   - 使用移动网络（手机热点）
   - 使用VPN或代理
   - 更换网络环境

3. **降低请求频率**:
   - 增加请求间隔（至少5-10秒）
   - 减少并发请求
   - 避免在交易时间频繁请求

4. **检查浏览器访问**:
   - 尝试用浏览器访问 https://quote.eastmoney.com/
   - 如果浏览器也无法访问，可能是网络问题而非IP封禁

## 注意事项

1. **非官方API**: 这些API是东方财富网内部使用的，可能随时变更
2. **无服务保障**: 不保证稳定性和可用性
3. **仅供学习**: 仅用于学习和研究，不得用于商业用途
4. **遵守robots.txt**: 建议遵守网站的robots.txt规则
5. **IP限制**: 频繁请求可能导致IP被临时封禁
6. **请求频率**: 建议每次请求间隔至少5-10秒，避免触发限流

## 替代方案

如果东方财富网API不可用，可以考虑：

1. **Tushare**: 官方金融数据平台（需要注册和积分）
2. **AKShare**: 开源金融数据接口库
3. **Yahoo Finance**: 国际股票数据（通过yfinance库）
4. **自建数据源**: 通过爬虫或购买数据服务

## 相关文件

- `joestock/core/crawling/stock_hist_em.py` - 东方财富网股票数据获取实现
- `joestock/core/stockfetch.py` - 股票数据获取封装
- `joestock/core/crawling/fund_etf_em.py` - ETF数据获取

## 更新日志

- **2025-01-XX**: 添加请求头和重试机制，提高稳定性
- **2025-01-XX**: 优化错误处理，区分不同类型的错误

