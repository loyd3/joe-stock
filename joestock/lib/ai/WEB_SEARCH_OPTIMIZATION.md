# 网络搜索功能优化说明

## 优化概述

网络搜索功能已全面优化，支持多引擎并行搜索、智能去重、结果缓存等高级功能。

## 主要优化

### 1. 多引擎并行搜索（推荐）

同时使用多个搜索引擎，自动合并、去重、排序结果。

```python
from joestock.lib.ai.web_search import search_web

# 多引擎并行搜索
results = search_web("股票分析", engine="multi", num_results=5)

# 结果包含：
# - items: 去重后的结果列表
# - total_found: 去重前的总结果数
# - engines_used: 使用的搜索引擎列表
# - errors: 失败的引擎错误信息（如果有）
```

**优势**：
- 更全面的搜索结果
- 自动去重，避免重复信息
- 智能排序，最相关的结果在前
- 容错性强，部分引擎失败不影响整体

### 2. 智能去重

自动识别并去除重复的搜索结果。

```python
# 去重算法：
# 1. 规范化URL（移除fragment和部分query参数）
# 2. 比较URL相似度
# 3. 保留最相关的结果
```

### 3. 结果缓存

缓存搜索结果，避免重复请求，提高性能。

```python
# 启用缓存（默认开启）
results = search_web("股票分析", use_cache=True)

# 禁用缓存
results = search_web("股票分析", use_cache=False)

# 清空缓存
from joestock.lib.ai.web_search import clear_search_cache
clear_search_cache()
```

**缓存策略**：
- 缓存时间：1小时（可配置）
- 缓存大小：最多100条（自动清理最旧的）
- 缓存键：基于查询词、引擎、结果数量

### 4. 改进的搜索引擎

#### DuckDuckGo（改进版）
- 优先使用 Instant Answer API（更快）
- 备用HTML解析（更全面）
- 自动处理重定向链接
- 支持多种页面结构

#### Bing（增强版）
- 支持更多结果（最多50条）
- 包含发布日期信息
- 更好的错误处理

#### Google（增强版）
- 优化的参数配置
- 更好的错误提示

#### 百度（改进版）
- 支持多种页面结构
- 更好的链接处理

#### Searx（新增）
- 元搜索引擎
- 聚合多个搜索引擎结果
- 支持多个公共实例

### 5. 结果排序

按相关性智能排序：

```python
# 排序因素：
# 1. 标题匹配度（权重最高）
# 2. 摘要匹配度
# 3. 来源引擎权重（API结果更准确）
```

### 6. 参数优化

```python
results = search_web(
    query="股票分析",
    engine="multi",           # 搜索引擎
    num_results=5,            # 返回结果数量
    use_cache=True,           # 是否使用缓存
    timeout=10                # 超时时间（秒）
)
```

## 使用示例

### 示例1：多引擎搜索（推荐）

```python
from joestock.lib.ai.web_search import search_web

# 多引擎并行搜索
results = search_web("股票投资策略", engine="multi", num_results=5)

if "items" in results:
    print(f"找到 {len(results['items'])} 条结果")
    print(f"使用的引擎: {', '.join(results.get('engines_used', []))}")
    
    for i, item in enumerate(results["items"], 1):
        print(f"\n{i}. {item['title']}")
        print(f"   摘要: {item['snippet'][:100]}...")
        print(f"   链接: {item['link']}")
        if "source_engine" in item:
            print(f"   来源: {item['source_engine']}")
```

### 示例2：单引擎搜索

```python
# DuckDuckGo（免费，无需配置）
results = search_web("股票分析", engine="duckduckgo", num_results=10)

# Bing（需要API Key）
results = search_web("股票分析", engine="bing", num_results=5)

# Google（需要API Key和CX）
results = search_web("股票分析", engine="google", num_results=5)
```

### 示例3：使用缓存

```python
# 第一次搜索（会缓存）
results1 = search_web("股票投资", use_cache=True)

# 第二次搜索（使用缓存，很快）
results2 = search_web("股票投资", use_cache=True)

# 禁用缓存
results3 = search_web("股票投资", use_cache=False)
```

### 示例4：结合 RAG 使用

```python
from joestock.lib.ai import search_web, create_rag_store

# 搜索并添加到 RAG
rag_store = create_rag_store(backend="auto")

# 搜索
results = search_web("股票分析", engine="multi", num_results=5)

# 提取摘要作为文档
if "items" in results:
    documents = [item["snippet"] for item in results["items"]]
    rag_store.add_documents(documents)
    
    # 使用 RAG 搜索
    rag_results = rag_store.search("投资建议", top_k=3)
```

## 性能对比

| 功能 | 优化前 | 优化后 |
|------|--------|--------|
| 搜索速度 | 单引擎，较慢 | 多引擎并行，更快 |
| 结果质量 | 单一来源 | 多源合并，更全面 |
| 重复结果 | 有重复 | 自动去重 |
| 缓存支持 | 无 | 有（1小时） |
| 容错性 | 单点失败 | 多引擎容错 |

## 最佳实践

1. **优先使用多引擎搜索**：`engine="multi"` 获得最全面的结果
2. **启用缓存**：对于重复查询，使用缓存提高性能
3. **合理设置结果数**：根据需求设置 `num_results`（建议5-10）
4. **处理错误**：检查 `error` 字段，必要时重试
5. **结合 RAG**：将搜索结果添加到 RAG 存储，用于后续检索

## 配置要求

### 必需配置
- 无（DuckDuckGo 无需配置）

### 可选配置（提升体验）
```bash
# Bing 搜索
export BING_SEARCH_API_KEY="your_api_key"

# Google 搜索
export GOOGLE_API_KEY="your_api_key"
export GOOGLE_CX="your_cx"
```

## 故障排除

### 多引擎搜索部分失败
- 正常现象，系统会自动使用成功的引擎
- 检查 `errors` 字段查看失败原因

### 缓存不生效
- 检查 `use_cache` 参数是否为 `True`
- 缓存键基于查询词、引擎、结果数量，相同参数才会命中缓存

### 结果重复
- 系统已自动去重，如果仍有重复，可能是URL格式不同
- 可以手动过滤或调整去重算法

### 搜索速度慢
- 使用缓存：`use_cache=True`
- 减少结果数：`num_results=3`
- 使用单引擎：`engine="duckduckgo"`（最快）

## 未来优化方向

1. **持久化缓存**：使用数据库或文件系统持久化缓存
2. **结果验证**：验证链接有效性
3. **结果摘要**：使用AI生成更好的摘要
4. **搜索历史**：记录搜索历史
5. **个性化排序**：基于用户偏好排序

