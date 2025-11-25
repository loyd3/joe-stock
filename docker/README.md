# Docker 部署指南

本文档介绍如何使用 Docker 部署 joestock 股票分析系统。

## 📋 目录

- [快速开始](#快速开始)
- [环境要求](#环境要求)
- [网络问题解决](#网络问题解决) ⚠️ **重要**
- [部署方式](#部署方式)
  - [方式一：使用 docker-compose（推荐）](#方式一使用-docker-compose推荐)
  - [方式二：使用 Dockerfile 单独构建](#方式二使用-dockerfile-单独构建)
- [配置说明](#配置说明)
- [数据持久化](#数据持久化)
- [常用操作](#常用操作)
- [故障排查](#故障排查)

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/myhhub/stock.git
cd stock
```

### 2. 配置环境变量（可选）

复制环境变量示例文件：

```bash
cp env.example .env
```

编辑 `.env` 文件，修改数据库密码等配置：

```bash
# 数据库配置
DB_PASSWORD=your_secure_password
DB_DATABASE=stock
DB_USER=root
DB_PORT=3306

# Web 服务配置
WEB_PORT=9988
```

### 3. 配置 Docker 镜像加速器 ⚠️ **重要**

**如果遇到网络连接问题，必须先配置 Docker 镜像加速器！**

详细步骤请参考：[DOCKER_MIRROR_SETUP.md](DOCKER_MIRROR_SETUP.md)

**快速配置（Windows Docker Desktop）：**
1. 打开 Docker Desktop
2. 设置 → Docker Engine
3. 添加镜像加速器配置：
```json
{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com"
  ]
}
```
4. 点击 Apply & Restart

### 4. 启动服务

使用 docker-compose 一键启动：

```bash
# Linux/Mac
bash docker/start.sh

# Windows
docker\start.bat
```

或手动启动：

```bash
docker-compose up -d
```

### 5. 初始化数据库

首次启动需要初始化数据库：

```bash
docker-compose exec joestock python main.py --init-db
```

### 6. 访问系统

打开浏览器访问：http://localhost:9988/

## 网络问题解决

### 常见错误

如果遇到以下错误：
```
failed to resolve source metadata for docker.io/library/python:3.11-slim
dial tcp: connectex: A connection attempt failed
```

### 解决方案

1. **配置 Docker 镜像加速器**（推荐）
   - 参考：[DOCKER_MIRROR_SETUP.md](DOCKER_MIRROR_SETUP.md)

2. **使用国内镜像 Dockerfile**
   ```bash
   docker build -f Dockerfile.cn -t joestock:latest .
   ```

3. **使用代理**
   - 在 Docker Desktop 中配置代理设置

详细说明请查看：[DOCKER_MIRROR_SETUP.md](DOCKER_MIRROR_SETUP.md)

## 环境要求

- Docker 20.10+
- Docker Compose 2.0+
- 至少 2GB 可用内存
- 至少 10GB 可用磁盘空间
- **稳定的网络连接**（或已配置镜像加速器）

## 部署方式

### 方式一：使用 docker-compose（推荐）

这是最简单的部署方式，会自动处理数据库和应用服务的依赖关系。

#### 1. 启动所有服务

```bash
docker-compose up -d
```

#### 2. 查看服务状态

```bash
docker-compose ps
```

#### 3. 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看应用日志
docker-compose logs -f joestock

# 查看数据库日志
docker-compose logs -f mysql
```

#### 4. 停止服务

```bash
docker-compose stop
```

#### 5. 停止并删除容器

```bash
docker-compose down
```

#### 6. 停止并删除容器和数据卷

```bash
docker-compose down -v
```

### 方式二：使用 Dockerfile 单独构建

如果需要单独构建镜像或使用外部数据库：

#### 1. 构建镜像

```bash
# 使用默认 Dockerfile
docker build -t joestock:latest .

# 或使用国内镜像版本（推荐，如果网络有问题）
docker build -f Dockerfile.cn -t joestock:latest .
```

#### 2. 运行容器（使用外部数据库）

```bash
docker run -d \
  --name joestock \
  -p 9988:9988 \
  -e DB_HOST=your_db_host \
  -e DB_USER=root \
  -e DB_PASSWORD=your_password \
  -e DB_DATABASE=stock \
  -e DB_PORT=3306 \
  -v joestock_logs:/app/joestock/log \
  -v joestock_cache:/app/joestock/cache \
  -v joestock_export:/app/joestock/export \
  joestock:latest
```

#### 3. 运行容器（使用 Docker 网络连接数据库）

如果数据库也在 Docker 中：

```bash
# 创建网络
docker network create joestock-network

# 运行数据库容器
docker run -d \
  --name joestock-mysql \
  --network joestock-network \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=stock \
  -v mysql_data:/var/lib/mysql \
  mysql:8.0

# 运行应用容器
docker run -d \
  --name joestock-app \
  --network joestock-network \
  -p 9988:9988 \
  -e DB_HOST=joestock-mysql \
  -e DB_USER=root \
  -e DB_PASSWORD=root \
  -e DB_DATABASE=stock \
  -e DB_PORT=3306 \
  -v joestock_logs:/app/joestock/log \
  -v joestock_cache:/app/joestock/cache \
  -v joestock_export:/app/joestock/export \
  joestock:latest
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DB_HOST` | 数据库主机地址 | `mysql` (docker-compose) 或 `127.0.0.1` |
| `DB_USER` | 数据库用户名 | `root` |
| `DB_PASSWORD` | 数据库密码 | `root` |
| `DB_DATABASE` | 数据库名称 | `stock` |
| `DB_PORT` | 数据库端口 | `3306` |
| `DB_CHARSET` | 数据库字符集 | `utf8mb4` |
| `WEB_HOST` | Web 服务监听地址 | `0.0.0.0` |
| `WEB_PORT` | Web 服务端口 | `9988` |
| `TZ` | 时区 | `Asia/Shanghai` |

### 端口映射

- `9988`: Web 服务端口
- `3306`: MySQL 数据库端口（仅在需要外部访问时映射）

### 数据卷

| 卷名 | 说明 |
|------|------|
| `mysql_data` | MySQL 数据存储 |
| `joestock_logs` | 应用日志文件 |
| `joestock_cache` | 缓存数据 |
| `joestock_export` | 导出文件 |
| `joestock_results` | 结果数据 |
| `joestock_eval_results` | 评估结果 |

## 数据持久化

所有重要数据都存储在 Docker 数据卷中，即使删除容器也不会丢失数据。

### 查看数据卷

```bash
docker volume ls
```

### 备份数据

```bash
# 备份数据库
docker-compose exec mysql mysqldump -u root -p stock > backup.sql

# 备份数据卷
docker run --rm -v joestock_logs:/data -v $(pwd):/backup alpine tar czf /backup/logs_backup.tar.gz /data
```

### 恢复数据

```bash
# 恢复数据库
docker-compose exec -T mysql mysql -u root -p stock < backup.sql
```

## 常用操作

### 进入容器

```bash
# 进入应用容器
docker-compose exec joestock bash

# 进入数据库容器
docker-compose exec mysql bash
```

### 执行命令

```bash
# 初始化数据库
docker-compose exec joestock python main.py --init-db

# 运行数据抓取任务
docker-compose exec joestock python joestock/job/execute_daily_job.py

# 查看日志
docker-compose exec joestock tail -f joestock/log/stock_web.log
```

### 更新应用

```bash
# 拉取最新代码
git pull

# 重新构建镜像
docker-compose build

# 重启服务
docker-compose up -d
```

### 查看资源使用

```bash
docker stats joestock-app joestock-mysql
```

## 故障排查

### 1. 容器无法启动

检查日志：

```bash
docker-compose logs joestock
```

常见问题：
- 端口被占用：修改 `docker-compose.yml` 中的端口映射
- 数据库连接失败：检查环境变量配置
- 内存不足：增加 Docker 内存限制

### 2. 数据库连接失败

检查数据库服务状态：

```bash
docker-compose ps mysql
docker-compose logs mysql
```

确保环境变量正确：

```bash
docker-compose exec joestock env | grep DB_
```

### 3. Web 服务无法访问

检查服务是否运行：

```bash
docker-compose ps
curl http://localhost:9988/
```

检查防火墙设置：

```bash
# Linux
sudo ufw allow 9988

# 或检查 iptables
sudo iptables -L -n | grep 9988
```

### 4. 前端资源未加载

确保前端已构建：

```bash
docker-compose exec joestock ls -la joestock/web/static/dist/
```

如果不存在，需要构建前端：

```bash
# 在本地构建前端
cd joestock/web/frontend
npm install
npm run build

# 然后重新构建 Docker 镜像
docker-compose build joestock
docker-compose up -d
```

### 5. 定时任务不执行

检查 cron 服务：

```bash
docker-compose exec joestock service cron status
```

查看 cron 日志：

```bash
docker-compose exec joestock tail -f /var/log/cron.log
```

### 6. 网络连接问题 ⚠️

如果遇到镜像拉取失败：

1. **配置镜像加速器**（必须）
   - 参考：[DOCKER_MIRROR_SETUP.md](DOCKER_MIRROR_SETUP.md)

2. **使用国内镜像 Dockerfile**
   ```bash
   docker build -f Dockerfile.cn -t joestock:latest .
   ```

3. **检查网络连接**
   ```bash
   # 测试 Docker Hub 连接
   curl -I https://registry-1.docker.io
   
   # 测试镜像加速器
   curl -I https://docker.mirrors.ustc.edu.cn
   ```

## 生产环境建议

1. **使用环境变量文件**：不要将敏感信息硬编码在 `docker-compose.yml` 中
2. **启用 HTTPS**：使用 Nginx 反向代理并配置 SSL 证书
3. **定期备份**：设置自动备份数据库和数据卷
4. **监控和日志**：集成日志收集系统（如 ELK、Loki）
5. **资源限制**：为容器设置 CPU 和内存限制
6. **安全加固**：使用非 root 用户运行容器，限制网络访问
7. **配置镜像加速器**：确保镜像拉取速度

## 相关文档

- [项目 README](../README.md)
- [部署文档](../docs/DEPLOYMENT.md)
- [系统架构](../docs/ARCHITECTURE.md)
- [Docker 镜像加速器配置](DOCKER_MIRROR_SETUP.md) ⚠️ **重要**

## 支持

如有问题，请提交 Issue 或查看项目文档。
