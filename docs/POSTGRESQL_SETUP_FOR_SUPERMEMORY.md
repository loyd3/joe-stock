# PostgreSQL 本地安装与 Supermemory 配置指南

## 📋 目录

1. [PostgreSQL 安装](#postgresql-安装)
2. [pgvector 扩展安装](#pgvector-扩展安装)
3. [数据库创建与配置](#数据库创建与配置)
4. [Supermemory 配置](#supermemory-配置)
5. [验证与测试](#验证与测试)
6. [常见问题](#常见问题)

---

## 🚀 PostgreSQL 安装

### Windows 安装

#### 方法1: 官方安装程序（推荐）

1. **下载 PostgreSQL**
   - 访问：https://www.postgresql.org/download/windows/
   - 下载 PostgreSQL 安装程序（推荐最新稳定版，如 15.x 或 16.x）

2. **运行安装程序**
   - 双击下载的 `.exe` 文件
   - 选择安装路径（默认：`C:\Program Files\PostgreSQL\16`）
   - 选择组件：
     - ✅ PostgreSQL Server（必需）
     - ✅ pgAdmin 4（图形化管理工具，推荐）
     - ✅ Stack Builder（可选）
     - ✅ Command Line Tools（推荐）

3. **配置数据库**
   - **端口：** 默认 `5432`（保持默认即可）
   - **超级用户密码：** 设置 `postgres` 用户的密码（**请记住这个密码！**）
   - **区域设置：** 选择 `Chinese, China` 或 `English, United States`

4. **完成安装**
   - 等待安装完成
   - 取消勾选 "Launch Stack Builder"（如果不需要）
   - 点击 "Finish"

#### 方法2: 使用 Chocolatey

```powershell
# 安装 Chocolatey（如果未安装）
# 以管理员身份运行 PowerShell
Set-ExecutionPolicy Bypass -Scope Process -Force
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 安装 PostgreSQL
choco install postgresql16 -y
```

#### 方法3: 使用 Docker（推荐用于开发）

```bash
# 拉取 PostgreSQL 镜像（包含 pgvector）
docker pull pgvector/pgvector:pg16

# 运行 PostgreSQL 容器
docker run -d \
  --name postgres-supermemory \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=your_password \
  -e POSTGRES_DB=supermemory_db \
  -p 5432:5432 \
  pgvector/pgvector:pg16

# 验证运行
docker ps
```

---

### Linux 安装

#### Ubuntu/Debian

```bash
# 更新包列表
sudo apt update

# 安装 PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# 启动 PostgreSQL 服务
sudo systemctl start postgresql
sudo systemctl enable postgresql

# 检查状态
sudo systemctl status postgresql
```

#### CentOS/RHEL

```bash
# 安装 PostgreSQL
sudo yum install postgresql-server postgresql-contrib -y

# 初始化数据库
sudo postgresql-setup --initdb

# 启动服务
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

---

### macOS 安装

#### 方法1: 使用 Homebrew（推荐）

```bash
# 安装 Homebrew（如果未安装）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装 PostgreSQL
brew install postgresql@16

# 启动服务
brew services start postgresql@16
```

#### 方法2: 使用官方安装程序

1. 访问：https://www.postgresql.org/download/macosx/
2. 下载并运行安装程序
3. 按照向导完成安装

---

## 🔧 pgvector 扩展安装

pgvector 是 PostgreSQL 的扩展，用于存储和搜索向量嵌入。

### Windows 安装 pgvector

#### 方法1: 使用预编译版本（推荐）

1. **下载预编译扩展**
   - 访问：https://github.com/pgvector/pgvector/releases
   - 下载对应 PostgreSQL 版本的 `.zip` 文件
   - 例如：`pgvector-v0.5.1-pg16-windows-x64.zip`

2. **解压并复制文件**
   ```powershell
   # 解压到临时目录
   # 复制以下文件到 PostgreSQL 安装目录：
   # - vector.dll → C:\Program Files\PostgreSQL\16\lib\
   # - vector.control → C:\Program Files\PostgreSQL\16\share\extension\
   # - vector--*.sql → C:\Program Files\PostgreSQL\16\share\extension\
   ```

3. **重启 PostgreSQL 服务**
   ```powershell
   # 以管理员身份运行
   Restart-Service postgresql-x64-16
   ```

#### 方法2: 使用 Docker（最简单）

使用包含 pgvector 的 Docker 镜像（见上面的 Docker 方法）

---

### Linux 安装 pgvector

#### Ubuntu/Debian

```bash
# 安装构建依赖
sudo apt install build-essential git postgresql-server-dev-16 -y

# 克隆 pgvector 仓库
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector

# 编译安装
make
sudo make install

# 重启 PostgreSQL
sudo systemctl restart postgresql
```

#### CentOS/RHEL

```bash
# 安装构建依赖
sudo yum install gcc git postgresql16-devel -y

# 克隆并编译
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install

# 重启 PostgreSQL
sudo systemctl restart postgresql
```

---

### macOS 安装 pgvector

```bash
# 使用 Homebrew 安装
brew install pgvector

# 或者从源码编译
cd /tmp
git clone --branch v0.5.1 https://github.com/pgvector/pgvector.git
cd pgvector
make
make install
```

---

## 🗄️ 数据库创建与配置

### 1. 连接到 PostgreSQL

#### Windows（使用 psql）

```powershell
# 打开命令提示符或 PowerShell
# 切换到 PostgreSQL bin 目录
cd "C:\Program Files\PostgreSQL\16\bin"

# 连接到 PostgreSQL（使用 postgres 用户）
.\psql.exe -U postgres
# 输入安装时设置的密码
```

#### Linux/macOS

```bash
# 切换到 postgres 用户
sudo -u postgres psql

# 或直接连接
psql -U postgres
```

---

### 2. 创建数据库和用户

```sql
-- 创建数据库
CREATE DATABASE supermemory_db;

-- 创建专用用户（可选，推荐）
CREATE USER supermemory_user WITH PASSWORD 'your_secure_password';

-- 授予权限
GRANT ALL PRIVILEGES ON DATABASE supermemory_db TO supermemory_user;

-- 连接到新数据库
\c supermemory_db

-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 验证扩展安装
\dx vector

-- 退出
\q
```

---

### 3. 配置 PostgreSQL（可选优化）

#### 编辑配置文件

**Windows:**
```
C:\Program Files\PostgreSQL\16\data\postgresql.conf
```

**Linux:**
```bash
sudo nano /etc/postgresql/16/main/postgresql.conf
```

**macOS:**
```bash
# Homebrew 安装的位置
/opt/homebrew/var/postgresql@16/postgresql.conf
```

#### 推荐配置（用于 Supermemory）

```conf
# 内存设置（根据你的系统调整）
shared_buffers = 256MB          # 建议为系统内存的 25%
effective_cache_size = 1GB      # 建议为系统内存的 50-75%
work_mem = 16MB                 # 每个查询操作的内存
maintenance_work_mem = 128MB    # 维护操作的内存

# 连接设置
max_connections = 100           # 最大连接数

# 日志设置（便于调试）
logging_collector = on
log_directory = 'log'
log_filename = 'postgresql-%Y-%m-%d.log'
log_statement = 'all'           # 记录所有 SQL（生产环境可改为 'mod'）
```

#### 重启 PostgreSQL

**Windows:**
```powershell
Restart-Service postgresql-x64-16
```

**Linux:**
```bash
sudo systemctl restart postgresql
```

**macOS:**
```bash
brew services restart postgresql@16
```

---

## ⚙️ Supermemory 配置

### 1. 获取数据库连接字符串

格式：
```
postgresql://[用户名]:[密码]@[主机]:[端口]/[数据库名]
```

示例：
```
postgresql://supermemory_user:your_secure_password@localhost:5432/supermemory_db
```

### 2. 配置环境变量

#### 方法1: 在 `.env` 文件中配置

编辑 `joe-stock` 项目的 `.env` 文件：

```bash
# PostgreSQL 数据库配置（用于 Supermemory）
DATABASE_URL=postgresql://supermemory_user:your_secure_password@localhost:5432/supermemory_db

# Supermemory 配置
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

#### 方法2: 在系统环境变量中配置

**Windows:**
```powershell
# 以管理员身份运行 PowerShell
[System.Environment]::SetEnvironmentVariable("DATABASE_URL", "postgresql://supermemory_user:your_secure_password@localhost:5432/supermemory_db", "Machine")

# 重启 PowerShell 或重新登录
```

**Linux/macOS:**
```bash
# 编辑 ~/.bashrc 或 ~/.zshrc
export DATABASE_URL="postgresql://supermemory_user:your_secure_password@localhost:5432/supermemory_db"
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
export SUPERMEMORY_LOCAL_URL="http://localhost:8787"

# 重新加载配置
source ~/.bashrc  # 或 source ~/.zshrc
```

### 3. 配置 Supermemory 服务

确保你的 Supermemory 服务（运行在 `http://localhost:8787`）能够访问 PostgreSQL 数据库。

如果 Supermemory 服务在 Docker 中运行，需要配置网络连接：

```bash
# 如果 PostgreSQL 在宿主机上，使用 host.docker.internal
DATABASE_URL=postgresql://supermemory_user:your_secure_password@host.docker.internal:5432/supermemory_db

# 如果 PostgreSQL 也在 Docker 中，使用容器名
DATABASE_URL=postgresql://supermemory_user:your_secure_password@postgres-supermemory:5432/supermemory_db
```

---

## ✅ 验证与测试

### 1. 测试 PostgreSQL 连接

```bash
# 使用 psql 连接
psql -U supermemory_user -d supermemory_db -h localhost

# 或使用完整连接字符串
psql "postgresql://supermemory_user:your_secure_password@localhost:5432/supermemory_db"
```

### 2. 验证 pgvector 扩展

```sql
-- 连接到数据库
\c supermemory_db

-- 检查扩展
\dx

-- 应该看到 vector 扩展
-- 测试向量功能
CREATE TABLE test_vectors (id serial PRIMARY KEY, embedding vector(3));
INSERT INTO test_vectors (embedding) VALUES ('[1,2,3]');
SELECT * FROM test_vectors;
DROP TABLE test_vectors;
```

### 3. 测试 Supermemory 连接

```python
# test_supermemory_db.py
import os
from supermemory import Supermemory

# 测试连接
client = Supermemory(base_url="http://localhost:8787")

# 尝试添加一个记忆
try:
    response = client.memories.add(
        content="测试记忆",
        container_tag="test"
    )
    print(f"✅ 连接成功！记忆 ID: {response.id}")
except Exception as e:
    print(f"❌ 连接失败: {e}")
```

运行测试：
```bash
python test_supermemory_db.py
```

---

## 🔧 常见问题

### 问题1: 无法连接到 PostgreSQL

**错误：** `FATAL: password authentication failed`

**解决方案：**
1. 检查用户名和密码是否正确
2. 检查 `pg_hba.conf` 配置文件
3. 确保 PostgreSQL 服务正在运行

**检查服务状态：**
```bash
# Windows
Get-Service postgresql*

# Linux
sudo systemctl status postgresql

# macOS
brew services list
```

### 问题2: pgvector 扩展未找到

**错误：** `ERROR: extension "vector" does not exist`

**解决方案：**
1. 确认 pgvector 已正确安装
2. 检查 PostgreSQL 版本是否匹配
3. 重新安装 pgvector

**验证安装：**
```sql
-- 查看已安装的扩展
SELECT * FROM pg_available_extensions WHERE name = 'vector';
```

### 问题3: 权限不足

**错误：** `ERROR: permission denied to create extension`

**解决方案：**
```sql
-- 以超级用户身份运行
-- 授予用户创建扩展的权限
ALTER USER supermemory_user WITH SUPERUSER;

-- 或授予特定权限
GRANT CREATE ON DATABASE supermemory_db TO supermemory_user;
```

### 问题4: 端口被占用

**错误：** `port 5432 is already in use`

**解决方案：**
1. 查找占用端口的进程
2. 停止冲突的服务
3. 或更改 PostgreSQL 端口

**Windows:**
```powershell
netstat -ano | findstr :5432
taskkill /PID <进程ID> /F
```

**Linux/macOS:**
```bash
lsof -i :5432
kill -9 <进程ID>
```

### 问题5: Docker 容器无法连接宿主机 PostgreSQL

**解决方案：**
- 使用 `host.docker.internal`（Docker Desktop）
- 或使用 `--network host` 模式
- 或使用 Docker Compose 网络

---

## 📚 相关资源

- [PostgreSQL 官方文档](https://www.postgresql.org/docs/)
- [pgvector GitHub](https://github.com/pgvector/pgvector)
- [Supermemory 文档](https://docs.supermemory.ai)
- [PostgreSQL 下载页面](https://www.postgresql.org/download/)

---

## 🎯 快速检查清单

完成以下步骤后，你的 PostgreSQL 就配置好了：

- [ ] PostgreSQL 已安装并运行
- [ ] pgvector 扩展已安装
- [ ] 创建了 `supermemory_db` 数据库
- [ ] 创建了专用用户（可选）
- [ ] 启用了 `vector` 扩展
- [ ] 配置了 `DATABASE_URL` 环境变量
- [ ] 测试连接成功
- [ ] Supermemory 服务可以访问数据库

---

**完成！** 现在你的 PostgreSQL 已经配置好，可以供 Supermemory 使用了。
