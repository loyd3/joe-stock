# PostgreSQL 快速安装指南（Supermemory）

## 🚀 5分钟快速安装

### Windows（推荐使用 Docker）

```powershell
# 1. 拉取包含 pgvector 的 PostgreSQL 镜像
docker pull pgvector/pgvector:pg16

# 2. 运行 PostgreSQL 容器
docker run -d `
  --name postgres-supermemory `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=your_password `
  -e POSTGRES_DB=supermemory_db `
  -p 5432:5432 `
  pgvector/pgvector:pg16

# 3. 验证运行
docker ps
```

### Linux/macOS

```bash
# 1. 安装 PostgreSQL
# Ubuntu/Debian
sudo apt install postgresql postgresql-contrib -y

# macOS (Homebrew)
brew install postgresql@16

# 2. 安装 pgvector
# Ubuntu/Debian
sudo apt install build-essential git postgresql-server-dev-16 -y
cd /tmp && git clone https://github.com/pgvector/pgvector.git
cd pgvector && make && sudo make install

# macOS
brew install pgvector

# 3. 启动服务
# Linux
sudo systemctl start postgresql

# macOS
brew services start postgresql@16
```

---

## ⚙️ 配置数据库

### 1. 创建数据库和启用扩展

```bash
# 连接到 PostgreSQL
psql -U postgres

# 在 psql 中运行
CREATE DATABASE supermemory_db;
\c supermemory_db
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

**或使用提供的 SQL 脚本：**

```bash
psql -U postgres -f scripts/setup_postgresql_for_supermemory.sql
```

### 2. 配置环境变量

编辑 `.env` 文件：

```bash
# PostgreSQL 连接字符串
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/supermemory_db

# Supermemory 配置
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

---

## ✅ 验证安装

### 方法1: 使用测试脚本

```bash
python scripts/test_postgresql_connection.py
```

### 方法2: 手动测试

```bash
# 测试连接
psql "postgresql://postgres:your_password@localhost:5432/supermemory_db"

# 在 psql 中验证
\c supermemory_db
\dx  # 应该看到 vector 扩展
SELECT version();
\q
```

---

## 📚 详细文档

完整安装指南请查看：[PostgreSQL 安装与配置指南](docs/POSTGRESQL_SETUP_FOR_SUPERMEMORY.md)

---

## 🔧 常见问题

**Q: 忘记密码怎么办？**
A: Windows 可以重置 postgres 用户密码，Linux/macOS 使用 `sudo -u postgres psql` 连接

**Q: 端口 5432 被占用？**
A: 更改 PostgreSQL 端口或停止冲突的服务

**Q: pgvector 安装失败？**
A: 确保 PostgreSQL 开发包已安装，或使用 Docker 镜像（已包含 pgvector）

---

**完成！** 现在可以配置 Supermemory 使用这个数据库了。
