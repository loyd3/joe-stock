# Crawling模块重构说明

## 重构目标

使用spider模块的功能重构crawling模块，实现：
1. **便于扩展** - 统一的工具类和配置管理
2. **减少重复代码** - 复用HTTP客户端、配置管理等通用功能
3. **配置外部化** - 将配置从代码中提取到JSON文件

## 重构内容

### 1. 新增工具类 (`crawling_utils.py`)

#### CrawlingConfig
配置管理类，从JSON文件加载配置
- 支持相对路径和绝对路径
- 自动从环境变量读取代理配置
- 提供统一的配置访问接口

#### EastMoneyAPI
东方财富API请求封装类
- 封装HTTP请求逻辑
- 自动重试机制
- IP封禁检测
- 统一的错误处理

#### 工具函数
- `get_http_client()`: 获取HTTP客户端单例
- `normalize_dataframe()`: 标准化DataFrame

### 2. 配置文件 (`config/`)

- `eastmoney.json`: 东方财富API配置
- `sina.json`: 新浪财经API配置
- `stock_spot.json`: 股票实时行情多数据源配置

### 3. 重构示例

#### stock_hist_em.py
- `check_eastmoney_api_status()`: 使用`EastMoneyAPI.check_api_status()`
- `stock_zh_a_spot_em()`: 使用`EastMoneyAPI.get_json()`

#### stock_lhb_em.py
- `stock_lhb_detail_em()`: 使用`EastMoneyAPI.get_json()`替代直接使用requests

## 使用方式

### 重构前
```python
import requests
import os

headers = {
    "User-Agent": "Mozilla/5.0...",
    "Referer": "https://quote.eastmoney.com/",
}
proxy_url = os.environ.get('EASTMONEY_PROXY')
proxies = {'http': proxy_url, 'https': proxy_url} if proxy_url else None
r = requests.get(url, params=params, headers=headers, timeout=10, proxies=proxies)
```

### 重构后
```python
from .crawling_utils import EastMoneyAPI

api = EastMoneyAPI('eastmoney.json')
data_json = api.get_json(url, params)
```

## 优势

1. **代码更简洁** - 减少重复的HTTP请求代码
2. **配置集中管理** - 所有配置在JSON文件中，易于修改
3. **统一错误处理** - 统一的异常处理和重试逻辑
4. **易于扩展** - 新增数据源只需添加配置文件和对应的API封装类
5. **便于测试** - 可以轻松mock配置和HTTP客户端

## 后续重构计划

1. 重构其他crawling模块（stock_fund_em.py, stock_dzjy_em.py等）
2. 为其他数据源创建API封装类（如SinaAPI）
3. 统一数据标准化逻辑
4. 添加更多配置选项（如请求频率限制、缓存策略等）

## 注意事项

1. 保持现有函数接口不变，只重构内部实现
2. 配置文件路径支持相对路径（相对于`config/`目录）
3. 代理配置优先从环境变量读取，其次从配置文件读取
4. 保持向后兼容，旧的调用方式仍然可用

