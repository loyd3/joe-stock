# Supermemory 数据存储位置说明

## 📍 数据存储架构

Supermemory 使用**多层存储架构**来存储不同类型的数据：

---

## 🗄️ 存储组件

### 1. PostgreSQL 数据库（主存储）

**用途：** 存储所有记忆（memories）、文档（documents）、元数据等结构化数据

**位置：**
- **云端服务：** Supermemory 托管的 PostgreSQL 数据库
- **本地服务：** 你配置的 PostgreSQL 数据库（通过 `DATABASE_URL` 环境变量）

**存储内容：**
- ✅ 记忆内容（memory content）
- ✅ 元数据（metadata）
- ✅ 容器标签（container tags）
- ✅ 用户和组织信息
- ✅ 连接配置（Google Drive、Notion、OneDrive 等）
- ✅ 向量嵌入（vector embeddings）- 使用 **pgvector** 扩展

**数据库要求：**
- 必须支持 **pgvector** 扩展（用于向量相似度搜索）
- 支持 SSL 连接
- 可从 Cloudflare Workers 访问

**连接方式：**
```bash
# 本地服务配置示例
DATABASE_URL=postgresql://username:password@hostname:port/database
```

---

### 2. Cloudflare KV（键值存储）

**用途：** 存储临时数据、缓存、会话信息等

**位置：** Cloudflare KV 存储（Cloudflare 的全球分布式键值存储）

**存储内容：**
- ✅ 临时缓存数据
- ✅ 会话信息
- ✅ 配置缓存
- ✅ 工作流状态

**特点：**
- 全球分布式
- 低延迟访问
- 自动复制

---

### 3. 向量嵌入存储（pgvector）

**用途：** 存储文本的向量嵌入，用于语义搜索

**位置：** PostgreSQL 数据库中的 pgvector 扩展

**存储内容：**
- ✅ 文本内容的向量嵌入（embeddings）
- ✅ 用于语义相似度搜索

**技术细节：**
- 使用 **pgvector** PostgreSQL 扩展
- 向量维度通常为 768 或 1536（取决于使用的模型）
- 支持高效的向量相似度搜索（cosine similarity）

---

## 🔍 数据存储流程

### 保存数据时的流程：

```
1. 客户端调用 API
   ↓
2. 数据发送到 Supermemory API（Cloudflare Workers）
   ↓
3. 内容处理：
   - 文本提取
   - AI 摘要生成
   - 向量嵌入生成（使用 Cloudflare AI）
   ↓
4. 存储到 PostgreSQL：
   - 原始内容 → documents 表
   - 元数据 → metadata 字段
   - 向量嵌入 → embeddings 字段（pgvector）
   - 容器标签 → container_tags
   ↓
5. 缓存到 Cloudflare KV（可选）
```

---

## 📂 数据组织方式

### 容器标签（Container Tags）

数据通过 **容器标签** 进行组织和隔离：

```python
# 示例：保存股票数据
container_tag = "joe-stock-000001-stock_data"
# 格式：{项目前缀}-{股票代码}-{数据类型}
```

**作用：**
- 数据隔离：不同项目/用户的数据分开存储
- 快速过滤：搜索时可以按标签过滤
- 组织管理：便于管理和清理数据

---

## 🏠 本地服务存储位置

### 如果你使用本地 Supermemory 服务：

**数据库：**
- 位置：你配置的 PostgreSQL 数据库
- 配置：通过 `DATABASE_URL` 环境变量指定
- 要求：必须支持 pgvector 扩展

**示例配置：**
```bash
# .env 文件
DATABASE_URL=postgresql://user:password@localhost:5432/supermemory_db
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

**数据表结构：**
- `documents` - 存储文档/记忆内容
- `embeddings` - 存储向量嵌入（pgvector）
- `metadata` - 存储元数据
- `container_tags` - 容器标签关联
- 其他相关表...

---

## 🔐 数据访问

### 云端服务

**数据位置：**
- Supermemory 托管的 PostgreSQL 数据库
- 通过 API Key 访问
- 数据按组织和用户隔离

**访问方式：**
```python
from supermemory import Supermemory

client = Supermemory(api_key="your_api_key")
# 数据自动存储到 Supermemory 的数据库
```

### 本地服务

**数据位置：**
- 你配置的 PostgreSQL 数据库
- 通过本地 API 访问
- 完全控制数据存储位置

**访问方式：**
```python
from supermemory import Supermemory

client = Supermemory(base_url="http://localhost:8787")
# 数据存储到你配置的数据库
```

---

## 📊 数据查询

### 语义搜索流程：

```
1. 用户查询："查找关于股票000001的分析"
   ↓
2. 查询文本转换为向量嵌入（使用 Cloudflare AI）
   ↓
3. 在 PostgreSQL 中使用 pgvector 进行向量相似度搜索
   ↓
4. 返回最相似的结果（按相似度排序）
```

**搜索位置：** PostgreSQL 数据库中的 pgvector 索引

---

## 🗂️ 数据文件位置

### 本地服务部署

如果你自己部署 Supermemory 服务，数据存储位置取决于：

1. **PostgreSQL 数据库位置**
   - 本地 PostgreSQL：数据文件在 PostgreSQL 数据目录
   - 远程 PostgreSQL：数据在远程服务器
   - Docker PostgreSQL：数据在 Docker volume

2. **Cloudflare Workers**
   - 代码运行在 Cloudflare Workers
   - 无本地文件存储（除了日志）

3. **日志文件**
   - 可能存储在 Cloudflare Workers 日志系统
   - 或配置的日志服务

---

## 🔍 如何查看存储的数据

### 方法1: 通过 API 查询

```python
from supermemory import Supermemory

client = Supermemory(api_key="your_key" or base_url="http://localhost:8787")

# 搜索记忆
results = client.search.memories(
    q="股票分析",
    container_tags=["joe-stock"],
    limit=10
)

# 列出所有记忆
memories = client.memories.list(
    container_tags=["joe-stock"]
)
```

### 方法2: 直接查询数据库（本地服务）

```sql
-- 连接到你的 PostgreSQL 数据库
psql -h localhost -U user -d supermemory_db

-- 查看所有文档
SELECT id, content, container_tags, created_at 
FROM documents 
WHERE container_tags @> ARRAY['joe-stock'];

-- 查看向量嵌入（需要 pgvector）
SELECT id, embedding 
FROM embeddings 
LIMIT 10;
```

---

## 📝 总结

### 数据存储位置：

| 数据类型 | 存储位置 | 说明 |
|---------|---------|------|
| **记忆内容** | PostgreSQL | 主数据库，结构化存储 |
| **向量嵌入** | PostgreSQL (pgvector) | 用于语义搜索 |
| **元数据** | PostgreSQL | 与记忆关联的元数据 |
| **缓存数据** | Cloudflare KV | 临时缓存和会话 |
| **配置文件** | 环境变量/配置 | 服务配置 |

### 本地服务：

- **数据库：** 你配置的 PostgreSQL（`DATABASE_URL`）
- **向量存储：** 同一数据库的 pgvector 扩展
- **完全控制：** 你可以直接访问和管理数据库

### 云端服务：

- **数据库：** Supermemory 托管的 PostgreSQL
- **向量存储：** 同一数据库的 pgvector 扩展
- **访问方式：** 仅通过 API

---

## 🔧 配置示例

### 本地服务完整配置

```bash
# .env 文件
# 数据库配置
DATABASE_URL=postgresql://user:password@localhost:5432/supermemory_db

# Supermemory 服务配置
SUPERMEMORY_LOCAL_URL=http://localhost:8787
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true

# Cloudflare 配置（如果需要）
CLOUDFLARE_ACCOUNT_ID=your_account_id
CLOUDFLARE_API_TOKEN=your_api_token
```

### 数据库初始化（本地服务）

```sql
-- 创建数据库
CREATE DATABASE supermemory_db;

-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 创建表（Supermemory 会自动创建，或使用迁移脚本）
```

---

## 📚 相关文档

- [本地服务部署指南](../SUPERMEMORY_LOCAL_SERVICE.md)
- [配置说明](SUPERMEMORY_CONFIGURATION.md)
- [API 文档](https://docs.supermemory.ai)

---

**注意：** 如果你使用本地服务，数据完全存储在你自己的数据库中，你可以完全控制数据的存储位置和访问方式。
