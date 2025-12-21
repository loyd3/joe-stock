#!/bin/bash
# Docker 容器启动脚本

set -e

echo "=========================================="
echo "joestock 股票系统 Docker 容器启动"
echo "=========================================="

# 等待数据库就绪（如果使用docker-compose）
if [ -n "$DB_HOST" ] && [ "$DB_HOST" != "localhost" ] && [ "$DB_HOST" != "127.0.0.1" ]; then
    echo "等待数据库服务就绪..."
    max_attempts=30
    attempt=0
    until python -c "import pymysql; pymysql.connect(host='$DB_HOST', user='$DB_USER', password='$DB_PASSWORD', port=${DB_PORT:-3306}, connect_timeout=5)" 2>/dev/null; do
        attempt=$((attempt + 1))
        if [ $attempt -ge $max_attempts ]; then
            echo "错误: 数据库连接超时，请检查数据库配置"
            exit 1
        fi
        echo "数据库未就绪，等待中... ($attempt/$max_attempts)"
        sleep 2
    done
    echo "数据库已就绪"
fi

# 检查前端资源
if [ ! -f "joestock/web/static/dist/assets/index.js" ]; then
    echo "警告: 前端资源未找到，某些功能可能不可用"
    echo "提示: 前端资源应该在构建时生成"
fi

# 执行传入的命令
exec "$@"
