# 部署指南

本文档介绍如何在不同环境中部署 joestock 股票系统。

## 生产环境部署

### 1. 服务器要求

- Python 3.8+
- MySQL 5.7+ 或 MariaDB 10.3+
- 至少 4GB 内存
- 至少 50GB 磁盘空间（用于存储历史数据）

### 2. 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/myhhub/stock.git
cd stock

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 5. 初始化数据库
cd joestock/job
python init_job.py
```

### 3. 使用 Supervisor 管理服务

```bash
# 安装 supervisor
pip install supervisor

# 启动服务
supervisord -c supervisor/supervisord.conf

# 查看状态
supervisorctl -c supervisor/supervisord.conf status
```

### 4. 定时任务设置

使用 cron 设置定时任务：

```bash
# 编辑 crontab
crontab -e

# 添加以下任务（每天17:00执行数据抓取和分析）
0 17 * * 1-5 cd /path/to/stock/joestock/job && python execute_daily_job.py
```

## Docker 部署

### 1. 使用 Docker Compose（推荐）

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  db:
    image: mariadb:latest
    environment:
      MYSQL_ROOT_PASSWORD: ${DB_PASSWORD}
      MYSQL_DATABASE: ${DB_DATABASE}
    volumes:
      - db_data:/var/lib/mysql
    ports:
      - "3306:3306"

  joestock:
    image: mayanghua/joestock:latest
    depends_on:
      - db
    environment:
      db_host: db
      db_user: root
      db_password: ${DB_PASSWORD}
      db_database: ${DB_DATABASE}
    ports:
      - "9988:9988"
    volumes:
      - ./joestock/export:/data/joestock/joestock/export
      - ./joestock/log:/data/joestock/joestock/log

volumes:
  db_data:
```

启动服务：

```bash
docker-compose up -d
```

### 2. 单独使用 Docker

```bash
# 启动数据库
docker run -d --name joestock-db \
  -e MYSQL_ROOT_PASSWORD=your_password \
  -v db_data:/var/lib/mysql \
  mariadb:latest

# 启动应用
docker run -d --name joestock \
  --link joestock-db \
  -p 9988:9988 \
  -e db_host=joestock-db \
  -e db_password=your_password \
  mayanghua/joestock:latest
```

## 性能优化

1. **数据库优化**
   - 为常用查询字段添加索引
   - 定期清理历史数据
   - 使用数据库连接池

2. **计算优化**
   - 使用多线程/多进程并行计算
   - 缓存计算结果
   - 优化策略算法

3. **存储优化**
   - 定期归档历史数据
   - 压缩存储历史数据
   - 清理临时文件

## 监控和维护

1. **日志监控**
   - 定期检查 `joestock/log/` 目录下的日志文件
   - 设置日志轮转，避免日志文件过大

2. **数据备份**
   - 定期备份数据库
   - 备份配置文件

3. **健康检查**
   - 监控 Web 服务状态
   - 监控数据抓取任务执行情况
   - 监控磁盘空间使用

