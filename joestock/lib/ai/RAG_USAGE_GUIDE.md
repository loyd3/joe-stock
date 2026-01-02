# RAG 功能使用指南

## 快速开始

### 1. 基础使用（最简单）

```python
from joestock.lib.ai import create_rag_store, enhance_prompt_with_rag

# 创建 RAG 存储（自动选择最佳后端）
rag_store = create_rag_store(backend="auto")

# 添加文档
documents = [
    "股票A（600519）是一家白酒公司，主要产品是茅台酒。公司财务状况优秀，ROE持续保持在30%以上。",
    "股票B（000001）是一家银行，主要业务包括存贷款、理财等。公司资产规模庞大，但增长较慢。",
    "股票C（300585）是一家科技公司，专注于人工智能芯片研发。公司处于成长期，营收增长迅速。"
]

rag_store.add_documents(documents)

# 搜索相关文档
results = rag_store.search("白酒公司", top_k=2)
for result in results:
    print(f"相似度: {result['similarity']:.3f}")
    print(f"文档: {result['document']}\n")

# 增强提示词
enhanced = enhance_prompt_with_rag(
    query="分析股票A的投资价值",
    rag_store=rag_store
)
print("增强后的提示词:")
print(enhanced)
```

### 2. 使用文档分块（处理长文档）

```python
from joestock.lib.ai import create_rag_store, chunk_documents

rag_store = create_rag_store(backend="auto")

# 长文档示例
long_documents = [
    """
    股票A（600519）深度分析报告
    
    一、公司概况
    股票A是一家知名的白酒生产企业，成立于1951年，总部位于贵州省。
    公司主要产品包括高端白酒、中端白酒等系列产品。
    
    二、财务状况
    2023年公司实现营业收入1000亿元，同比增长15%。
    净利润500亿元，同比增长20%。ROE达到35%，处于行业领先水平。
    
    三、市场表现
    公司股价在过去一年中表现稳定，市盈率约30倍，略高于行业平均。
    公司分红率保持在50%以上，对股东回报良好。
    
    四、投资建议
    基于公司优秀的财务状况和稳定的市场表现，建议长期持有。
    适合风险偏好较低的投资者。
    """
]

# 将长文档分块（每块500字符，重叠50字符）
chunked_docs = chunk_documents(
    long_documents,
    chunk_size=500,      # 每块大小
    chunk_overlap=50     # 重叠大小（避免信息丢失）
)

print(f"原始文档数: {len(long_documents)}")
print(f"分块后文档数: {len(chunked_docs)}")

# 添加分块后的文档
rag_store.add_documents(chunked_docs)

# 搜索
results = rag_store.search("财务状况", top_k=3)
for i, result in enumerate(results, 1):
    print(f"\n结果 {i}:")
    print(f"相似度: {result['similarity']:.3f}")
    print(f"内容: {result['document'][:200]}...")
```

### 3. 使用 ChromaDB 后端（大规模文档）

```python
from joestock.lib.ai import create_rag_store

# 使用 ChromaDB 后端（支持持久化）
rag_store = create_rag_store(
    backend="chromadb",
    collection_name="stock_analysis",
    persist_directory="./data/rag_chromadb"  # 数据会保存到这里
)

# 添加大量文档
documents = [
    f"股票{i}的分析报告：这是一家优秀的公司..." 
    for i in range(1000)  # 1000个文档
]

rag_store.add_documents(documents)
print(f"已添加 {rag_store.get_document_count()} 个文档")

# 搜索（ChromaDB 使用 embedding 模型，检索精度更高）
results = rag_store.search("优秀公司", top_k=5)

# 下次启动时，数据仍然存在（持久化）
```

### 4. 使用混合模式（最高精度）

```python
from joestock.lib.ai import create_rag_store

# 混合模式：同时使用 TF-IDF 和 ChromaDB
rag_store = create_rag_store(backend="hybrid")

documents = [
    "股票A：科技公司，专注于AI芯片",
    "股票B：金融公司，主要业务是银行",
    "股票C：制造业，生产电子产品"
]

rag_store.add_documents(documents)

# 搜索会从两个后端获取结果并合并
results = rag_store.search("科技", top_k=3)

for result in results:
    print(f"相似度: {result['similarity']:.3f}")
    print(f"来源: {result.get('source', 'unknown')}")  # 显示来源
    print(f"文档: {result['document']}\n")
```

### 5. 结合 AI 分析使用

```python
from joestock.lib.ai import (
    create_rag_store, enhance_prompt_with_rag, ai_analyze
)

# 创建 RAG 存储并添加文档
rag_store = create_rag_store(backend="auto")

# 添加股票分析文档
stock_docs = [
    "600519：茅台酒，ROE 35%，分红率 50%，适合长期持有",
    "000001：平安银行，资产规模大，增长稳定",
    "300585：AI芯片公司，成长性强，但风险较高"
]

rag_store.add_documents(stock_docs)

# 使用 RAG 增强查询
query = "推荐一只适合长期持有的股票"
enhanced_query = enhance_prompt_with_rag(
    query=query,
    rag_store=rag_store,
    top_k=2
)

print("原始查询:", query)
print("\n增强后的查询:")
print(enhanced_query)

# 使用增强后的查询进行 AI 分析
try:
    result = ai_analyze(
        data_csv="股票代码,ROE,分红率\n600519,35%,50%\n000001,15%,30%",
        prompt=enhanced_query,
        provider="deepseek"
    )
    print("\nAI 分析结果:")
    print(result)
except Exception as e:
    print(f"AI 分析失败: {e}")
```

### 6. 文档管理

```python
from joestock.lib.ai import create_rag_store

rag_store = create_rag_store(backend="auto")

# 添加文档
documents = ["文档1", "文档2", "文档3"]
rag_store.add_documents(documents)

# 获取文档数量
print(f"文档数量: {rag_store.get_document_count()}")

# 搜索并查看结果
results = rag_store.search("文档", top_k=3)
for result in results:
    print(f"索引: {result.get('index', 'N/A')}")
    print(f"文档: {result['document']}")

# 删除文档（TF-IDF 后端）
if hasattr(rag_store, 'delete_documents'):
    # 删除索引为 0 和 1 的文档
    rag_store.delete_documents(indices=[0, 1])
    print(f"删除后文档数量: {rag_store.get_document_count()}")

# 清空所有文档
rag_store.clear()
print(f"清空后文档数量: {rag_store.get_document_count()}")
```

### 7. 添加元数据

```python
from joestock.lib.ai import create_rag_store

rag_store = create_rag_store(backend="auto")

# 添加文档时包含元数据
documents = [
    "股票A的分析报告：这是一家优秀的公司",
    "股票B的分析报告：公司财务状况良好",
    "股票C的分析报告：成长性较强"
]

metadata = [
    {"stock_code": "600519", "date": "2024-01-01", "analyst": "张三"},
    {"stock_code": "000001", "date": "2024-01-02", "analyst": "李四"},
    {"stock_code": "300585", "date": "2024-01-03", "analyst": "王五"}
]

rag_store.add_documents(documents, metadata=metadata)

# 搜索时，结果会包含元数据
results = rag_store.search("优秀公司", top_k=2)
for result in results:
    print(f"文档: {result['document']}")
    print(f"元数据: {result['metadata']}")
    print(f"股票代码: {result['metadata'].get('stock_code', 'N/A')}\n")
```

### 8. 完整示例：股票分析 RAG 系统

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析 RAG 系统示例
"""

from joestock.lib.ai import (
    create_rag_store,
    chunk_documents,
    enhance_prompt_with_rag,
    ai_analyze
)

def build_stock_rag_system():
    """构建股票分析 RAG 系统"""
    
    # 1. 创建 RAG 存储
    rag_store = create_rag_store(
        backend="auto",  # 自动选择最佳后端
        collection_name="stock_analysis_rag"
    )
    
    # 2. 准备股票分析文档
    stock_analyses = [
        """
        600519 贵州茅台 深度分析
        
        公司概况：
        贵州茅台是中国白酒行业的龙头企业，主要产品是茅台酒。
        公司拥有强大的品牌影响力和市场地位。
        
        财务状况：
        2023年营收1000亿元，净利润500亿元，ROE 35%。
        现金流充裕，负债率低，财务状况优秀。
        
        投资建议：
        适合长期持有，风险较低，收益稳定。
        建议在合理估值区间买入。
        """,
        """
        000001 平安银行 分析报告
        
        公司概况：
        平安银行是中国领先的股份制商业银行之一。
        业务涵盖存贷款、理财、投资银行等。
        
        财务状况：
        2023年资产规模5万亿元，净利润300亿元。
        不良贷款率控制在1.5%以下，资产质量良好。
        
        投资建议：
        适合稳健型投资者，分红稳定。
        关注利率环境和监管政策变化。
        """,
        """
        300585 奥飞数据 科技股分析
        
        公司概况：
        奥飞数据是一家专注于数据中心和云计算服务的公司。
        受益于数字化转型和AI发展。
        
        财务状况：
        2023年营收50亿元，净利润5亿元，增长迅速。
        但估值较高，PE约60倍。
        
        投资建议：
        适合成长型投资者，风险较高。
        需要关注行业竞争和技术变化。
        """
    ]
    
    # 3. 文档分块
    chunked_docs = chunk_documents(
        stock_analyses,
        chunk_size=300,      # 每块300字符
        chunk_overlap=30     # 重叠30字符
    )
    
    print(f"✅ 文档分块完成：{len(stock_analyses)} 个原始文档 -> {len(chunked_docs)} 个块")
    
    # 4. 添加元数据
    metadata = []
    for i, doc in enumerate(chunked_docs):
        # 根据内容判断股票代码
        if "600519" in doc or "茅台" in doc:
            stock_code = "600519"
            stock_name = "贵州茅台"
        elif "000001" in doc or "平安银行" in doc:
            stock_code = "000001"
            stock_name = "平安银行"
        elif "300585" in doc or "奥飞" in doc:
            stock_code = "300585"
            stock_name = "奥飞数据"
        else:
            stock_code = "unknown"
            stock_name = "未知"
        
        metadata.append({
            "stock_code": stock_code,
            "stock_name": stock_name,
            "chunk_index": i,
            "source": "manual_analysis"
        })
    
    # 5. 添加到 RAG 存储
    rag_store.add_documents(chunked_docs, metadata=metadata)
    print(f"✅ 已添加 {rag_store.get_document_count()} 个文档块到 RAG 存储\n")
    
    return rag_store


def query_stock_analysis(rag_store, query: str):
    """查询股票分析"""
    
    print(f"🔍 查询: {query}\n")
    
    # 1. 搜索相关文档
    results = rag_store.search(query, top_k=3, threshold=0.1)
    
    if not results:
        print("❌ 未找到相关文档")
        return
    
    print(f"✅ 找到 {len(results)} 条相关文档:\n")
    for i, result in enumerate(results, 1):
        print(f"--- 结果 {i} (相似度: {result['similarity']:.3f}) ---")
        print(f"股票: {result['metadata'].get('stock_name', 'N/A')} ({result['metadata'].get('stock_code', 'N/A')})")
        print(f"内容: {result['document'][:200]}...")
        if 'source' in result:
            print(f"来源: {result['source']}")
        print()
    
    # 2. 增强提示词
    enhanced = enhance_prompt_with_rag(
        query=query,
        rag_store=rag_store,
        top_k=3
    )
    
    print("=" * 50)
    print("增强后的提示词:")
    print("=" * 50)
    print(enhanced)
    print()
    
    # 3. 使用 AI 分析（可选）
    try:
        print("🤖 使用 AI 进行分析...")
        ai_result = ai_analyze(
            data_csv="",  # 可以传入股票数据
            prompt=enhanced,
            provider="deepseek"
        )
        print("\nAI 分析结果:")
        print(ai_result)
    except Exception as e:
        print(f"AI 分析失败: {e}")


if __name__ == "__main__":
    # 构建 RAG 系统
    rag_store = build_stock_rag_system()
    
    # 查询示例
    queries = [
        "推荐一只适合长期持有的股票",
        "哪只股票的财务状况最好",
        "科技股的投资建议"
    ]
    
    for query in queries:
        query_stock_analysis(rag_store, query)
        print("\n" + "=" * 50 + "\n")
```

## 后端选择指南

### 何时使用 TF-IDF
- ✅ 文档数量 < 1000 篇
- ✅ 不需要持久化
- ✅ 追求最快速度
- ✅ 内存有限

```python
rag_store = create_rag_store(backend="tfidf")
```

### 何时使用 ChromaDB
- ✅ 文档数量 > 1000 篇
- ✅ 需要持久化存储
- ✅ 需要更高的检索精度
- ✅ 有足够的磁盘空间

```python
rag_store = create_rag_store(
    backend="chromadb",
    persist_directory="./data/rag"
)
```

### 何时使用混合模式
- ✅ 需要最高检索精度
- ✅ 可以接受较慢的速度
- ✅ 有足够的资源

```python
rag_store = create_rag_store(backend="hybrid")
```

### 自动选择（推荐）
- ✅ 不确定文档规模
- ✅ 希望系统自动优化

```python
rag_store = create_rag_store(backend="auto")
```

## 参数调优

### 搜索参数

```python
results = rag_store.search(
    query="查询文本",
    top_k=5,           # 返回前5个结果（默认3）
    threshold=0.2      # 最小相似度阈值（默认0.1）
)
```

**调优建议**：
- `top_k`：根据需求调整，一般 3-10 个
- `threshold`：提高阈值可以过滤低质量结果，但可能漏掉相关文档

### 分块参数

```python
chunked = chunk_documents(
    documents,
    chunk_size=500,      # 每块大小（字符数）
    chunk_overlap=50     # 重叠大小
)
```

**调优建议**：
- `chunk_size`：根据文档类型调整
  - 短文本（新闻、摘要）：200-500
  - 长文本（报告、论文）：500-1000
- `chunk_overlap`：通常为 `chunk_size` 的 10-20%

## 常见问题

### Q: 如何选择后端？
A: 使用 `backend="auto"` 让系统自动选择，或根据文档规模选择：
- 小规模（<1000）：`tfidf`
- 大规模（>1000）：`chromadb`

### Q: ChromaDB 初始化很慢？
A: 首次使用需要下载 embedding 模型，这是正常的。后续使用会很快。

### Q: 检索结果不准确？
A: 尝试：
1. 调整 `threshold` 参数
2. 使用 `hybrid` 模式
3. 优化文档分块参数
4. 添加更多相关文档

### Q: 如何持久化数据？
A: ChromaDB 后端自动持久化，只需指定 `persist_directory` 参数。

### Q: 可以同时使用多个 RAG 存储吗？
A: 可以，每个存储使用不同的 `collection_name`。

```python
rag_store1 = create_rag_store(collection_name="stocks")
rag_store2 = create_rag_store(collection_name="news")
```

## 完整工作流示例

```python
from joestock.lib.ai import (
    create_rag_store,
    chunk_documents,
    enhance_prompt_with_rag,
    ai_analyze,
    search_web
)

# 1. 创建 RAG 存储
rag_store = create_rag_store(backend="auto")

# 2. 从网络搜索获取信息
search_results = search_web("股票分析", engine="duckduckgo")
if "items" in search_results:
    # 提取搜索结果作为文档
    web_docs = [item.get('snippet', '') for item in search_results['items']]
    rag_store.add_documents(web_docs)

# 3. 添加本地文档
local_docs = ["本地分析文档..."]
chunked = chunk_documents(local_docs)
rag_store.add_documents(chunked)

# 4. 搜索并增强查询
query = "分析股票市场"
enhanced = enhance_prompt_with_rag(query, rag_store)

# 5. 使用 AI 分析
result = ai_analyze("", enhanced, provider="deepseek")
print(result)
```

## 性能优化建议

1. **文档预处理**：添加前清理和格式化文本
2. **合理分块**：根据内容类型调整分块大小
3. **批量添加**：一次性添加多个文档，而不是逐个添加
4. **定期清理**：删除过时或无效的文档
5. **使用元数据**：添加元数据便于后续过滤和管理

