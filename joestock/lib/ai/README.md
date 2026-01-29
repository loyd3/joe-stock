# AI 模块

本模块从 `joe-spider-scrapy` 项目迁移而来，提供了多种 LLM 客户端和 AI 工具。

## 目录结构

```
joestock/lib/ai/
├── __init__.py              # 模块入口
├── ai_utils.py              # AI 分析工具函数
├── rag_utils.py             # RAG 向量存储工具
├── web_search.py            # 网络搜索工具
├── deepseek/                # DeepSeek 客户端
│   ├── __init__.py
│   └── client.py
├── ollama/                   # Ollama 客户端
│   ├── __init__.py
│   └── client.py
└── qwen/                     # Qwen (通义千问) 客户端
    ├── __init__.py
    └── client.py
```

## 功能特性

1. **多 LLM 支持**：
   - DeepSeek API
   - Ollama（本地部署）
   - Qwen（通义千问）

2. **RAG 支持**（已优化）：
   - **多种后端**：
     - TF-IDF（轻量级，适合小规模文档）
     - ChromaDB（专业向量数据库，适合大规模文档）
     - 混合模式（同时使用多种后端）
   - **文档分块**：自动将长文档分块处理
   - **持久化存储**：ChromaDB 支持数据持久化
   - **文档管理**：支持添加、搜索、删除文档
   - **智能检索**：基于相似度的文档检索

3. **网络搜索**：
   - DuckDuckGo（推荐，免费无需配置）
   - Bing 搜索（需要 API Key）
   - Google 自定义搜索（需要 API Key）
   - 百度搜索（直接爬取，可能不稳定）

## 使用示例

### 1. 使用通用 AI 分析接口

```python
from joestock.lib.ai import ai_analyze

# 使用 DeepSeek（默认，配置从数据库读取）
result = ai_analyze(
    data_csv="股票代码,价格\n600519,100.5",
    prompt="分析这只股票的价格趋势",
    provider="deepseek"
)

# 使用 Qwen
result = ai_analyze(
    data_csv="股票数据...",
    prompt="分析数据",
    provider="qwen"
)

# 使用 Ollama（需要本地部署）
result = ai_analyze(
    data_csv="股票数据...",
    prompt="分析数据",
    provider="ollama"
)

# 使用 Qwen
result = ai_analyze(
    data_csv="股票数据...",
    prompt="分析数据",
    provider="qwen",
    api_key="your_api_key"
)
```

### 2. 直接使用客户端

```python
from joestock.lib.ai import DeepSeekClient, OllamaClient, QwenClient

# DeepSeek（默认，配置从数据库读取）
client = DeepSeekClient()  # 配置从数据库 ai_config 表读取
response = client.chat_completion(
    messages=[
        {"role": "user", "content": "分析这只股票"}
    ]
)
print(response["choices"][0]["message"]["content"])

# Qwen（配置从数据库读取）
client = QwenClient()  # 配置从数据库 ai_config 表读取
response = client.chat_completion(
    messages=[
        {"role": "user", "content": "分析数据"}
    ]
)

# Ollama（需要本地部署）
client = OllamaClient(model="qwen3:30b")
result = client.infer("分析股票数据")
```

### 3. 使用 RAG 工具

```python
from joestock.lib.ai import (
    create_rag_store, enhance_prompt_with_rag, chunk_documents
)

# 方式1：自动选择最佳后端（推荐）
rag_store = create_rag_store(backend="auto", collection_name="my_rag")

# 方式2：明确指定后端
# rag_store = create_rag_store(backend="tfidf")      # 轻量级，适合小规模
# rag_store = create_rag_store(backend="chromadb")   # 专业，适合大规模
# rag_store = create_rag_store(backend="hybrid")    # 混合模式

# 添加文档（支持长文档自动分块）
documents = [
    "股票A的基本面分析：公司财务状况良好，营收持续增长...",
    "股票B的技术指标：MACD金叉，RSI处于超买区域...",
]

# 如果文档较长，可以先分块
chunked_docs = chunk_documents(documents, chunk_size=500, chunk_overlap=50)
rag_store.add_documents(chunked_docs)

# 搜索相关文档
results = rag_store.search("股票A", top_k=3, threshold=0.1)
for result in results:
    print(f"相似度: {result['similarity']:.3f}")
    print(f"文档: {result['document']}")

# 增强提示词
enhanced_prompt = enhance_prompt_with_rag(
    query="分析股票A",
    rag_store=rag_store,
    top_k=3
)

# 文档管理
print(f"文档数量: {rag_store.get_document_count()}")
# rag_store.clear()  # 清空存储
```

### 4. 使用优化的网络搜索

```python
from joestock.lib.ai.web_search import (
    search_web, get_available_engines, get_recommended_engine, clear_search_cache
)

# 查看可用的搜索引擎
available = get_available_engines()
print(f"可用搜索引擎: {available}")

# 方式1：多引擎并行搜索（推荐，自动去重和排序）
results = search_web("股票分析", engine="multi", num_results=5)
# 返回合并、去重、排序后的结果，包含来源信息

# 方式2：使用推荐的搜索引擎（自动选择最佳方式）
results = search_web("股票分析", engine=get_recommended_engine())

# 方式3：单引擎搜索（带缓存）
results = search_web("股票分析", engine="duckduckgo", use_cache=True, num_results=10)

# 支持的搜索引擎
results = search_web("股票分析", engine="duckduckgo")  # 免费，无需API key
results = search_web("股票分析", engine="bing")        # 需要 BING_SEARCH_API_KEY
results = search_web("股票分析", engine="google")       # 需要 GOOGLE_API_KEY 和 GOOGLE_CX
results = search_web("股票分析", engine="baidu")       # 直接爬取
results = search_web("股票分析", engine="searx")       # 元搜索引擎

# 检查结果
if "items" in results:
    for item in results["items"]:
        print(f"{item['title']}: {item['snippet']}")
        if "source_engine" in item:
            print(f"来源: {item['source_engine']}")

# 清空缓存
clear_search_cache()
```

**优化特性**：
- ✅ **多引擎并行搜索**：同时使用多个搜索引擎，自动合并结果
- ✅ **智能去重**：自动去除重复的搜索结果
- ✅ **结果排序**：按相关性智能排序
- ✅ **结果缓存**：缓存搜索结果，提高性能
- ✅ **改进的解析**：更好的HTML解析，支持多种页面结构

## 配置

### 方式1：环境变量（推荐）

```bash
# DeepSeek
export DEEPSEEK_API_KEY="your_api_key"

# Qwen (通义千问)
export QWEN_API_KEY="your_api_key"
# 或使用 DashScope
export DASHSCOPE_API_KEY="your_api_key"

# 搜索 API Keys（可选）
export GOOGLE_API_KEY="your_api_key"      # Google 搜索（需要）
export GOOGLE_CX="your_cx"                # Google 搜索（需要）
export BING_SEARCH_API_KEY="your_api_key" # Bing 搜索（可选）

# 注意：DuckDuckGo 搜索无需配置，可直接使用
```

### 方式2：配置文件

在 `joestock/config/` 目录下创建配置文件：

- `deepseek_config.json`
- `ollama_config.json`
- `qwen_config.json`

配置文件格式：

**deepseek_config.json**:
```json
{
    "api_key": "your_api_key",
    "base_url": "https://api.deepseek.com/v1",
    "default_model": "deepseek-chat",
    "code_model": "deepseek-coder"
}
```

**ollama_config.json**:
```json
{
    "base_url": "http://localhost:11435/api/generate",
    "model": "qwen3:30b"
}
```

**qwen_config.json**:
```json
{
    "api_key": "your_api_key",
    "base_url": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
    "default_model": "qwen-turbo"
}
```

### 方式3：直接传入参数

```python
client = DeepSeekClient(api_key="your_api_key")
client = OllamaClient(base_url="http://localhost:11435", model="qwen3:30b")
client = QwenClient(api_key="your_api_key")
```

## 依赖安装

```bash
pip install requests scikit-learn jieba numpy
```

## 注意事项

1. **API Key 安全**：不要将 API Key 提交到代码仓库，使用环境变量或配置文件（已加入 .gitignore）

2. **Ollama 部署**：Ollama 需要本地部署，本应用默认监听 `http://localhost:11435`（可用 start-ollama.bat 启动）

3. **Qwen API**：Qwen 使用阿里云 DashScope API，需要申请 API Key

4. **RAG 性能**：
   - **TF-IDF 后端**：适合小规模文档（<1000 篇），内存占用小，速度快
   - **ChromaDB 后端**：适合大规模文档（>1000 篇），支持持久化，使用 embedding 模型
   - **混合模式**：结合两种后端的优势，提供更准确的检索结果
   - **文档分块**：长文档会自动分块，提高检索精度

## 与现有 AI 模块的集成

本模块可以与 `joe-stock` 中现有的 AI 功能集成：

- `joestock/tradingagents/` - 交易代理模块
- `joestock/web/aiAnalysisHandler.py` - AI 分析处理器

可以在这些模块中使用本 AI 模块提供的客户端。

## 迁移说明

本模块从 `joe-spider-scrapy` 项目迁移而来，主要变更：

1. 所有导入路径已调整为 `joestock.lib.ai.*` 格式
2. 配置文件路径调整为 `joestock/config/` 目录
3. 支持从环境变量读取 API Key
4. 移除了对原项目特定路径的依赖

