# RAG 功能优化说明

## 优化概述

RAG（Retrieval-Augmented Generation）功能已全面优化，支持多种后端和更强大的功能。

## 主要改进

### 1. 多后端支持

#### TF-IDF 后端（轻量级）
- **适用场景**：小规模文档（<1000 篇）
- **优点**：无需额外依赖，内存占用小，速度快
- **缺点**：不适合大规模文档，不支持持久化

```python
from joestock.lib.ai import create_rag_store

rag_store = create_rag_store(backend="tfidf")
```

#### ChromaDB 后端（专业）
- **适用场景**：大规模文档（>1000 篇）
- **优点**：支持持久化，使用 embedding 模型，检索精度高
- **缺点**：需要安装 chromadb，首次使用需要下载模型

```python
from joestock.lib.ai import create_rag_store

rag_store = create_rag_store(
    backend="chromadb",
    collection_name="my_rag",
    persist_directory="./data/rag_chromadb"  # 可选，指定持久化目录
)
```

#### 混合模式
- **适用场景**：需要最高检索精度
- **优点**：结合 TF-IDF 和 ChromaDB 的优势
- **缺点**：资源占用较大

```python
rag_store = create_rag_store(backend="hybrid")
```

#### 自动选择（推荐）
```python
rag_store = create_rag_store(backend="auto")  # 自动选择最佳后端
```

### 2. 文档分块功能

长文档自动分块，提高检索精度：

```python
from joestock.lib.ai import chunk_documents

long_documents = ["很长的文档内容..."]

# 分块：每块500字符，重叠50字符
chunked = chunk_documents(
    long_documents,
    chunk_size=500,
    chunk_overlap=50
)

rag_store.add_documents(chunked)
```

### 3. 持久化存储

ChromaDB 后端支持数据持久化：

```python
rag_store = create_rag_store(
    backend="chromadb",
    persist_directory="./data/rag_chromadb"  # 数据会保存到这里
)

# 添加文档后，数据会自动持久化
rag_store.add_documents(["文档1", "文档2"])

# 下次启动时，数据仍然存在
```

### 4. 文档管理

```python
# 获取文档数量
count = rag_store.get_document_count()

# 清空存储
rag_store.clear()

# 删除文档（ChromaDB 后端）
if isinstance(rag_store, ChromaDBRAGStore):
    rag_store.delete_documents(ids=["doc_id_1", "doc_id_2"])

# 删除文档（TF-IDF 后端）
if isinstance(rag_store, TfidfRAGStore):
    rag_store.delete_documents(indices=[0, 1, 2])
```

### 5. 增强的搜索功能

```python
# 搜索相关文档
results = rag_store.search(
    query="股票分析",
    top_k=5,           # 返回前5个结果
    threshold=0.2      # 最小相似度阈值
)

# 结果包含：
# - document: 文档内容
# - metadata: 元数据
# - similarity: 相似度分数
# - source: 来源（混合模式下）
```

### 6. 改进的提示词增强

```python
from joestock.lib.ai import enhance_prompt_with_rag

enhanced = enhance_prompt_with_rag(
    query="分析股票A",
    rag_store=rag_store,
    top_k=3,                    # 使用前3个相关文档
    min_similarity=0.2,          # 最小相似度
    context_template="根据以下参考信息回答问题：\n{context}\n\n问题：{question}"
)
```

## 性能对比

| 后端 | 文档规模 | 检索速度 | 内存占用 | 持久化 | Embedding |
|------|---------|---------|---------|--------|-----------|
| TF-IDF | <1000 | 快 | 小 | ❌ | ❌ |
| ChromaDB | >1000 | 中等 | 中等 | ✅ | ✅ |
| Hybrid | 任意 | 慢 | 大 | ✅ | ✅ |

## 使用建议

1. **小规模文档（<1000篇）**：使用 `backend="tfidf"` 或 `backend="auto"`
2. **大规模文档（>1000篇）**：使用 `backend="chromadb"`
3. **需要最高精度**：使用 `backend="hybrid"`
4. **不确定规模**：使用 `backend="auto"`（自动选择）

## 迁移指南

### 从旧版本迁移

旧代码：
```python
from joestock.lib.ai.rag_utils import RAGVectorStore

rag_store = RAGVectorStore()
```

新代码（向后兼容）：
```python
from joestock.lib.ai import RAGVectorStore  # 仍然可用

rag_store = RAGVectorStore()  # 默认使用 TF-IDF
```

或使用新接口：
```python
from joestock.lib.ai import create_rag_store

rag_store = create_rag_store(backend="auto")  # 推荐
```

## 配置选项

### ChromaDB 配置

```python
from joestock.lib.ai import ChromaDBRAGStore

# 使用自定义 embedding 函数
from chromadb.utils import embedding_functions

custom_embedding = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

rag_store = ChromaDBRAGStore(
    collection_name="my_rag",
    persist_directory="./data/rag",
    embedding_function=custom_embedding
)
```

### TF-IDF 配置

```python
from joestock.lib.ai import TfidfRAGStore

rag_store = TfidfRAGStore(
    collection_name="my_rag"
)
```

## 最佳实践

1. **文档预处理**：添加文档前，清理和格式化文本
2. **合理分块**：根据文档类型调整 `chunk_size` 和 `chunk_overlap`
3. **元数据利用**：为文档添加元数据（如来源、日期等），便于过滤
4. **相似度阈值**：根据实际效果调整 `threshold` 参数
5. **定期清理**：删除过时或无效的文档

## 故障排除

### ChromaDB 初始化失败
- 检查是否安装了 `chromadb`：`pip install chromadb`
- 检查磁盘空间是否充足
- 检查是否有写入权限

### TF-IDF 分词失败
- 检查是否安装了 `jieba`：`pip install jieba`
- 检查是否安装了 `scikit-learn`：`pip install scikit-learn`

### 检索结果不准确
- 尝试调整 `threshold` 参数
- 尝试使用混合模式
- 检查文档分块是否合理
- 考虑使用 ChromaDB 后端（使用 embedding 模型）

