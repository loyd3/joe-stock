# Crawling模块使用示例

## 重构后的使用方式

### 1. 使用EastMoneyAPI获取数据

```python
from joestock.core.crawling.crawling_utils import EastMoneyAPI
import pandas as pd

# 创建API客户端（自动加载配置）
api = EastMoneyAPI('eastmoney.json')

# 获取JSON数据
url = "http://82.push2.eastmoney.com/api/qt/clist/get"
params = {
    "pn": "1",
    "pz": "50000",
    "po": "1",
    "np": "1",
    "ut": "bd1d9ddb04089700cf9c27f6f7426281",
    "fltt": "2",
    "invt": "2",
    "fid": "f3",
    "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
    "fields": "f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f14",
    "_": "1623833739532",
}

data_json = api.get_json(url, params)
if data_json and data_json.get("data") and data_json["data"].get("diff"):
    df = pd.DataFrame(data_json["data"]["diff"])
    print(f"获取到 {len(df)} 条数据")
```

### 2. 检查API状态

```python
from joestock.core.crawling.crawling_utils import EastMoneyAPI

api = EastMoneyAPI('eastmoney.json')
status = api.check_api_status()

print(f"状态: {status['status']}")
print(f"消息: {status['message']}")
if status['suggestions']:
    print("建议:")
    for suggestion in status['suggestions']:
        print(f"  - {suggestion}")
```

### 3. 使用配置类

```python
from joestock.core.crawling.crawling_utils import CrawlingConfig

# 加载配置
config = CrawlingConfig('eastmoney.json')

# 获取配置项
headers = config.get_headers()
proxy = config.get_proxy()  # 优先从环境变量读取
timeout = config.get_timeout()
retry_config = config.get_retry_config()

print(f"超时时间: {timeout}秒")
print(f"最大重试次数: {retry_config['max_retries']}")
```

### 4. 使用HTTP客户端

```python
from joestock.core.crawling.crawling_utils import get_http_client

http_client = get_http_client()

# 发送请求
response = http_client.requests_request(
    method='GET',
    url='https://api.example.com/data',
    params={'key': 'value'},
    timeout=10
)

if response:
    data = response.json()
    print(data)
```

### 5. 数据标准化

```python
from joestock.core.crawling.crawling_utils import normalize_dataframe
import pandas as pd

# 原始数据
df = pd.DataFrame({
    '代码': ['000001', '000002'],
    '名称': ['平安银行', '万科A'],
    '最新价': [10.5, 20.3]
})

# 字段映射
column_mapping = {
    '代码': 'code',
    '名称': 'name',
    '最新价': 'new_price'
}

# 标准化
normalized_df = normalize_dataframe(df, column_mapping, date_str='2024-01-01')
print(normalized_df.columns)  # ['code', 'name', 'new_price', 'date']
```

## 配置说明

### 环境变量配置

代理配置优先从环境变量读取：
```bash
export EASTMONEY_PROXY=http://proxy.example.com:8080
# 或
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
```

### JSON配置文件

配置文件位于 `joestock/core/crawling/config/` 目录：

- `eastmoney.json`: 东方财富API配置
- `sina.json`: 新浪财经API配置
- `stock_spot.json`: 股票实时行情多数据源配置

修改配置后无需修改代码，只需更新JSON文件即可。

## 优势对比

### 重构前
```python
import requests
import os
import time

headers = {
    "User-Agent": "Mozilla/5.0...",
    "Referer": "https://quote.eastmoney.com/",
}
proxy_url = os.environ.get('EASTMONEY_PROXY')
proxies = {'http': proxy_url, 'https': proxy_url} if proxy_url else None

max_retries = 2
for attempt in range(max_retries):
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10, proxies=proxies)
        if r.status_code == 200:
            data = r.json()
            break
    except Exception as e:
        if attempt < max_retries - 1:
            time.sleep(2)
        else:
            return None
```

### 重构后
```python
from joestock.core.crawling.crawling_utils import EastMoneyAPI

api = EastMoneyAPI('eastmoney.json')
data_json = api.get_json(url, params)
```

**优势：**
- 代码更简洁（从30+行减少到3行）
- 配置集中管理
- 统一的错误处理和重试逻辑
- 易于扩展和维护

