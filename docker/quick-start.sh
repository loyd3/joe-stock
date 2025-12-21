#!/bin/bash
# Docker 快速启动脚本

set -e

echo "=========================================="
echo "joestock Docker 快速启动"
echo "=========================================="

# 检查 Docker 和 Docker Compose
if ! command -v docker &> /dev/null; then
    echo "错误: 未安装 Docker，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "错误: 未安装 Docker Compose，请先安装 Docker Compose"
    exit 1
fi

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "创建 .env 文件..."
    cp env.example .env
    echo "请编辑 .env 文件设置数据库密码等配置"
    echo "按 Enter 继续，或 Ctrl+C 取消..."
    read
fi

# 构建并启动服务
echo "构建 Docker 镜像..."
docker-compose build

echo "启动服务..."
docker-compose up -d

echo "等待服务启动..."
sleep 10

# 检查服务状态
echo "检查服务状态..."
docker-compose ps

# 初始化数据库
echo ""
echo "是否初始化数据库？(y/n)"
read -r init_db
if [ "$init_db" = "y" ] || [ "$init_db" = "Y" ]; then
    echo "初始化数据库..."
    docker-compose exec -T web python main.py --init-db
fi

echo ""
echo "=========================================="
echo "启动完成！"
echo "=========================================="
echo "Web 界面: http://localhost:9988"
echo ""
echo "查看日志: docker-compose logs -f"
echo "停止服务: docker-compose down"
echo "=========================================="

