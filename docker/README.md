# Docker 部署指南

本文档说明如何使用 Docker 部署 joestock 股票系统。

## 前置要求

- Docker 20.10+
- Docker Compose 2.0+

## 快速开始

### 1. 配置环境变量

复制环境变量示例文件并修改：

```bash
cp env.example .env
```

编辑 `.env` 文件，设置数据库密码等配置：

```env
DB_PASSWORD=your_password_here
DB_DATABASE=stock
WEB_PORT=9988
```

### 2. 启动服务

使用 docker-compose 启动所有服务：

```bash
docker-compose up -d
```

这将启动：
- MySQL 数据库服务
- Web 应用服务

### 3. 初始化数据库

首次启动后，需要初始化数据库：

```bash
# 进入容器
docker-compose exec web python main.py --init-db

# 或者直接执行
docker-compose exec web python main.py --init-db --start
```

### 4. 访问应用

启动完成后，访问：
- Web界面: http://localhost:9988
- 如果修改了端口，使用对应的端口号

## 常用命令

### 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看 Web 服务日志
docker-compose logs -f web

# 查看 MySQL 日志
docker-compose logs -f mysql
```

### 停止服务

```bash
docker-compose down
```

### 停止并删除数据卷（包括数据库数据）

```bash
docker-compose down -v
```

### 重启服务

```bash
docker-compose restart
```

### 重新构建镜像

```bash
# 重新构建并启动
docker-compose up -d --build

# 仅构建，不启动
docker-compose build
```

### 进入容器

```bash
# 进入 Web 容器
docker-compose exec web bash

# 进入 MySQL 容器
docker-compose exec mysql bash
```

### 执行数据库操作

```bash
# 初始化数据库
docker-compose exec web python main.py --init-db

# 检查系统环境
docker-compose exec web python main.py --check
```

## 数据持久化

以下目录会被持久化到宿主机：

- `./logs` - 应用日志
- `./joestock/log` - 项目日志
- `./joestock/export` - 导出数据
- `./cache` - 缓存数据
- `./results` - 结果数据
- `./eval_results` - 评估结果
- `mysql_data` (Docker volume) - MySQL 数据

## 环境变量配置

主要环境变量（在 `.env` 文件中配置）：

### 数据库配置
- `DB_HOST` - 数据库主机（Docker 中自动设置为 `mysql`）
- `DB_USER` - 数据库用户（默认: root）
- `DB_PASSWORD` - 数据库密码
- `DB_DATABASE` - 数据库名称（默认: stock）
- `DB_PORT` - 数据库端口（默认: 3306）

### Web 服务配置
- `WEB_PORT` - Web 服务端口（默认: 9988）
- `WEB_DEBUG` - 调试模式（默认: False）

### AI API Keys（可选）
- `DEEPSEEK_API_KEY` - DeepSeek API 密钥
- `DASHSCOPE_API_KEY` - DashScope API 密钥
- `OPENAI_API_KEY` - OpenAI API 密钥
- `TUSHARE_TOKEN` - Tushare Token

## 仅使用 Dockerfile（不使用 docker-compose）

如果只想构建镜像而不使用 docker-compose：

```bash
# 构建镜像
docker build -t joestock:latest .

# 运行容器（需要先启动 MySQL）
docker run -d \
  --name joestock-web \
  -p 9988:9988 \
  -e DB_HOST=host.docker.internal \
  -e DB_USER=root \
  -e DB_PASSWORD=your_password \
  -e DB_DATABASE=stock \
  joestock:latest
```

## 故障排查

### 1. 数据库连接失败

检查 MySQL 容器是否正常运行：

```bash
docker-compose ps
docker-compose logs mysql
```

### 2. 前端资源未加载

检查前端构建是否成功：

```bash
docker-compose exec web ls -la joestock/web/static/dist/
```

如果不存在，重新构建：

```bash
docker-compose build --no-cache web
```

### 3. 端口被占用

修改 `.env` 文件中的 `WEB_PORT` 或 `DB_PORT`。

### 4. 查看详细日志

```bash
# 查看容器内日志
docker-compose exec web tail -f joestock/log/main.log

# 查看系统日志
docker-compose logs --tail=100 -f web
```

## 生产环境建议

1. **使用外部 MySQL**：生产环境建议使用独立的 MySQL 服务，而不是容器内的 MySQL
2. **配置反向代理**：使用 Nginx 作为反向代理
3. **启用 HTTPS**：配置 SSL 证书
4. **定期备份**：备份 MySQL 数据卷
5. **监控和日志**：配置日志收集和监控系统
6. **资源限制**：在 docker-compose.yml 中设置资源限制

## 更新应用

```bash
# 拉取最新代码
git pull

# 重新构建并启动
docker-compose up -d --build

# 如果数据库结构有变化，可能需要迁移
docker-compose exec web python main.py --init-db
```

