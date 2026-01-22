# 存储模块说明

本模块提供多种存储后端支持，包括文件存储和 Supermemory 语义存储。

## 模块结构

- `file_store.py` - 文件存储实现
- `supermemory_store.py` - Supermemory 存储适配器
- `hybrid_store.py` - 混合存储适配器（MySQL + Supermemory）
- `supermemory_integration_helper.py` - 整合辅助函数
- `supermemory_config.py` - 配置管理

## 快速使用

### 基本使用

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

store = get_supermemory_store()
if store:
    # 保存数据
    memory_id = store.save_stock_data(
        symbol="000001",
        data=stock_data,
        data_type="stock_data"
    )
```

### 使用辅助函数

```python
from joestock.lib.storage.supermemory_integration_helper import (
    save_analysis_with_supermemory,
    save_news_with_supermemory,
    get_stock_context_for_ai
)

# 保存分析结果
save_analysis_with_supermemory(
    code="000001",
    name="平安银行",
    analysis_result=result,
    llm_provider="deepseek"
)

# 获取上下文
context = get_stock_context_for_ai(
    code="000001",
    query="技术分析和投资建议"
)
```

### 使用混合存储

```python
from joestock.lib.storage.hybrid_store import HybridStore

hybrid_store = HybridStore(use_supermemory=True)

# 同时保存到MySQL和Supermemory
result = hybrid_store.save_stock_data(
    symbol="000001",
    data=stock_data_df,
    table_name="stock_daily_data",
    data_type="stock_data"
)
```

## 配置

通过环境变量配置：

```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
```

详细配置说明请参考 `supermemory_config.py`。

## 更多信息

- [Supermemory 整合指南](../../docs/SUPERMEMORY_INTEGRATION.md)
- [使用示例](supermemory_integration_example.py)
