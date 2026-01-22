# Supermemory 整合指南

本文档介绍如何将 Supermemory 功能整合到 joe-stock 项目中，并在存储模块中使用。

## 📋 目录

1. [概述](#概述)
2. [安装配置](#安装配置)
3. [基本使用](#基本使用)
4. [整合到现有流程](#整合到现有流程)
5. [API 参考](#api-参考)
6. [最佳实践](#最佳实践)

---

## 概述

Supermemory 是一个 AI 驱动的记忆层 API，提供：
- **语义搜索**：基于向量嵌入的智能搜索
- **记忆管理**：自动索引和版本控制
- **上下文检索**：为 AI 分析提供相关上下文

在 joe-stock 中整合 Supermemory 后，可以：
- 保存股票数据、分析结果、新闻等到 Supermemory
- 通过自然语言搜索历史数据和分析
- 为 AI 分析提供相关上下文信息
- 同时使用 MySQL 和 Supermemory，提供双重保障

---

## 安装配置

### 1. 安装依赖

```bash
pip install supermemory
```

或者添加到 `requirements.txt`：

```txt
supermemory>=1.0.0
```

### 2. 配置 API Key

#### 方式1: 环境变量（推荐）

```bash
# Windows
set SUPERMEMORY_API_KEY=your_api_key_here

# Linux/Mac
export SUPERMEMORY_API_KEY=your_api_key_here
```

#### 方式2: 在代码中配置

```python
from joestock.lib.storage.supermemory_store import init_supermemory_store

init_supermemory_store(
    api_key="your_api_key_here",
    default_container_tag="joe-stock"
)
```

### 3. 获取 API Key

1. 访问 [Supermemory Developer Console](https://console.supermemory.ai)
2. 注册并登录
3. 进入 **API Keys** 页面
4. 点击 **Create API Key** 生成新的 API Key

---

## 基本使用

### 初始化

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

# 使用全局单例（自动从环境变量读取配置）
store = get_supermemory_store()

# 或者手动初始化
from joestock.lib.storage.supermemory_store import SupermemoryStore

store = SupermemoryStore(
    api_key="your_api_key",
    default_container_tag="joe-stock"
)
```

### 保存股票数据

```python
import pandas as pd

# 准备股票数据
stock_data = pd.DataFrame({
    'date': ['2024-01-01', '2024-01-02'],
    'open': [10.5, 10.8],
    'close': [10.7, 10.9],
    'volume': [1000000, 1200000]
})

# 保存到 Supermemory
memory_id = store.save_stock_data(
    symbol="000001",
    data=stock_data,
    data_type="stock_data"
)
```

### 保存分析结果

```python
analysis_content = """
股票代码: 000001
分析日期: 2024-01-15

技术分析:
- MACD指标显示金叉信号
- RSI指标处于超买区域
- 成交量放大，资金流入明显

投资建议:
建议关注回调机会，可在支撑位附近考虑买入。
"""

memory_id = store.save_stock_analysis(
    symbol="000001",
    analysis_content=analysis_content,
    analysis_type="ai_analysis",
    llm_provider="deepseek",
    llm_model="deepseek-chat"
)
```

### 搜索记忆

```python
# 搜索关于某只股票的记忆
results = store.search_memories(
    query="000001 股票的技术指标和投资建议",
    symbol="000001",
    limit=5
)

for result in results:
    print(f"相似度: {result['similarity']:.2%}")
    print(f"内容: {result['memory']}")
    print(f"更新时间: {result['updated_at']}")
```

### 获取股票上下文（用于AI分析）

```python
# 获取股票上下文信息
context = store.get_stock_context(
    symbol="000001",
    query="技术分析和投资建议",
    limit=5
)

# 将上下文传递给AI模型
ai_prompt = f"""
基于以下历史信息，对股票 000001 进行分析：

{context}

请提供技术分析和投资建议。
"""
```

---

## 整合到现有流程

### 1. 整合到数据存储流程

修改现有的数据保存函数，添加 Supermemory 存储：

```python
from joestock.lib.storage.hybrid_store import HybridStore

# 初始化混合存储
hybrid_store = HybridStore(use_supermemory=True)

# 保存股票数据（同时保存到MySQL和Supermemory）
result = hybrid_store.save_stock_data(
    symbol="000001",
    data=stock_data_df,
    table_name="stock_daily_data",
    data_type="stock_data",
    save_to_db=True,
    save_to_supermemory=True
)
```

### 2. 整合到AI分析流程

在 AI 分析前获取相关上下文：

```python
from joestock.lib.storage.hybrid_store import HybridStore

hybrid_store = HybridStore(use_supermemory=True)

# 1. 获取股票上下文
context = hybrid_store.search_context(
    symbol="000001",
    query="技术指标和基本面分析",
    limit=5
)

# 2. 使用上下文进行AI分析
analysis_result = ai_analyze(symbol="000001", context=context)

# 3. 保存分析结果（同时保存到MySQL和Supermemory）
hybrid_store.save_analysis(
    symbol="000001",
    analysis_content=analysis_result,
    analysis_type="ai_analysis",
    llm_provider="deepseek",
    llm_model="deepseek-chat"
)
```

### 3. 整合到新闻存储流程

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

store = get_supermemory_store()

# 保存新闻
news_data = {
    "title": "某公司发布重大公告",
    "content": "公司今日发布公告...",
    "source": "证券时报",
    "publish_time": "2024-01-15 10:00:00"
}

memory_id = store.save_news(
    symbol="000001",
    news_content=news_data,
    news_source="证券时报"
)
```

### 4. 整合到策略选股流程

```python
# 保存策略选股结果
strategy_result = {
    "strategy_name": "放量上涨",
    "signal": "买入",
    "confidence": 0.85,
    "reason": "成交量放大，价格上涨"
}

memory_id = store.save_strategy_result(
    symbol="000001",
    strategy_name="放量上涨",
    strategy_result=strategy_result
)
```

---

## API 参考

### SupermemoryStore 类

#### 方法

##### `save_stock_data(symbol, data, data_type, metadata=None)`

保存股票数据到 Supermemory。

**参数：**
- `symbol` (str): 股票代码
- `data` (pd.DataFrame | Dict | str): 股票数据
- `data_type` (str): 数据类型（stock_data, indicators, kline_pattern等）
- `metadata` (Dict, optional): 额外的元数据

**返回：** 记忆ID（str）或 None

##### `save_stock_analysis(symbol, analysis_content, analysis_type, llm_provider=None, llm_model=None, metadata=None)`

保存股票分析结果。

**参数：**
- `symbol` (str): 股票代码
- `analysis_content` (str): 分析内容
- `analysis_type` (str): 分析类型
- `llm_provider` (str, optional): LLM提供商
- `llm_model` (str, optional): LLM模型
- `metadata` (Dict, optional): 额外的元数据

**返回：** 记忆ID（str）或 None

##### `search_memories(query, symbol=None, data_type=None, limit=10, container_tags=None)`

搜索记忆。

**参数：**
- `query` (str): 搜索查询
- `symbol` (str, optional): 股票代码
- `data_type` (str, optional): 数据类型
- `limit` (int): 结果数量限制
- `container_tags` (List[str], optional): 容器标签列表

**返回：** 搜索结果列表

##### `get_stock_context(symbol, query=None, limit=5)`

获取股票上下文信息。

**参数：**
- `symbol` (str): 股票代码
- `query` (str, optional): 查询内容
- `limit` (int): 结果数量限制

**返回：** 格式化的上下文字符串

### HybridStore 类

同时支持 MySQL 和 Supermemory 存储。

#### 方法

##### `save_stock_data(symbol, data, table_name, data_type, save_to_db=True, save_to_supermemory=None)`

同时保存到 MySQL 和 Supermemory。

**返回：** 包含保存结果的字典

##### `save_analysis(symbol, analysis_content, analysis_type, llm_provider=None, llm_model=None, save_to_db=True, save_to_supermemory=None)`

同时保存分析结果到 MySQL 和 Supermemory。

---

## 最佳实践

### 1. 使用混合存储

推荐使用 `HybridStore` 同时保存到 MySQL 和 Supermemory：
- MySQL：用于结构化查询和数据分析
- Supermemory：用于语义搜索和AI上下文

```python
hybrid_store = HybridStore(use_supermemory=True)
```

### 2. 合理使用容器标签

容器标签用于组织和隔离数据：

```python
# 按股票代码和数据类型组织
container_tag = f"joe-stock-{symbol}-{data_type}"
```

### 3. 添加元数据

充分利用元数据来组织和过滤：

```python
metadata = {
    "date": "2024-01-15",
    "source": "ai_analysis",
    "confidence": 0.85
}
```

### 4. 批量保存

对于大量数据，使用批量保存：

```python
items = [
    {"symbol": "000001", "data": data1, "data_type": "stock_data"},
    {"symbol": "000002", "data": data2, "data_type": "stock_data"},
]

results = store.batch_save(items, store.save_stock_data)
```

### 5. 错误处理

始终处理可能的错误：

```python
try:
    memory_id = store.save_stock_data(...)
    if memory_id:
        print(f"保存成功: {memory_id}")
    else:
        print("保存失败")
except Exception as e:
    logger.error(f"保存出错: {e}")
```

---

## 示例代码

完整示例请参考：
- `joestock/lib/storage/supermemory_integration_example.py`

运行示例：

```bash
python joestock/lib/storage/supermemory_integration_example.py
```

---

## 故障排除

### 问题1: ImportError

**错误：** `ImportError: supermemory 包未安装`

**解决：** 
```bash
pip install supermemory
```

### 问题2: ValueError: SUPERMEMORY_API_KEY 未设置

**错误：** API Key 未配置

**解决：** 设置环境变量或传入 api_key 参数

### 问题3: 连接失败

**错误：** 无法连接到 Supermemory API

**解决：** 
- 检查网络连接
- 验证 API Key 是否正确
- 检查 base_url 配置

---

## 更多资源

- [Supermemory 官方文档](https://docs.supermemory.ai)
- [Supermemory Python SDK](https://github.com/supermemoryai/supermemory-python)
- [使用与集成指南](../joe-ai-supermemory/使用与集成指南.md)
