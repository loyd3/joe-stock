# Docker 快速启动指南

## 🚀 一键启动（推荐）

### Linux/Mac

```bash
# 1. 克隆项目
git clone https://github.com/myhhub/stock.git
cd stock

# 2. 运行启动脚本
bash docker/start.sh
```

### Windows

```cmd
# 1. 克隆项目
git clone https://github.com/myhhub/stock.git
cd stock

# 2. 运行启动脚本
docker\start.bat
```

## 📝 手动启动步骤

### 1. 准备环境变量

```bash
# 复制环境变量示例文件
cp env.example .env

# 编辑 .env 文件（可选，使用默认值也可以）
# 修改数据库密码等配置
```

### 2. 启动服务

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 初始化数据库

```bash
# 首次启动需要初始化数据库
docker-compose exec joestock python main.py --init-db
```

### 4. 访问系统

打开浏览器访问：http://localhost:9988/

## 🔧 常用命令

```bash
# 查看日志
docker-compose logs -f joestock

# 停止服务
docker-compose stop

# 重启服务
docker-compose restart

# 进入容器
docker-compose exec joestock bash

# 执行命令
docker-compose exec joestock python joestock/job/execute_daily_job.py

# 停止并删除容器
docker-compose down

# 停止并删除容器和数据卷（⚠️ 会删除所有数据）
docker-compose down -v
```

## 📊 服务说明

- **joestock**: 主应用服务，运行在 9988 端口
- **mysql**: MySQL 数据库服务，运行在 3306 端口（仅内部访问）

## 🗄️ 数据持久化

所有数据存储在 Docker 数据卷中：

- `mysql_data`: 数据库数据
- `joestock_logs`: 应用日志
- `joestock_cache`: 缓存数据
- `joestock_export`: 导出文件

## ⚠️ 注意事项

1. **首次启动**：需要等待数据库初始化完成（约 10-30 秒）
2. **端口占用**：确保 9988 端口未被占用
3. **内存要求**：建议至少 2GB 可用内存
4. **磁盘空间**：建议至少 10GB 可用空间

## 🐛 故障排查

### 端口被占用

```bash
# Linux/Mac 查看端口占用
lsof -i :9988

# Windows 查看端口占用
netstat -ano | findstr :9988
```

### 查看详细日志

```bash
# 应用日志
docker-compose logs joestock

# 数据库日志
docker-compose logs mysql

# 所有日志
docker-compose logs
```

### 重启服务

```bash
# 重启应用
docker-compose restart joestock

# 重启所有服务
docker-compose restart
```

## 📚 更多信息

详细文档请参考：[docker/README.md](README.md)

