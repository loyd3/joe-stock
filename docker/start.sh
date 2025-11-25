#!/bin/bash
# joestock Docker 启动脚本

set -e

echo "=========================================="
echo "joestock Docker 部署脚本"
echo "=========================================="

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker，请先安装 Docker"
    echo "安装指南: https://docs.docker.com/get-docker/"
    exit 1
fi

# 检查 Docker Compose 是否安装
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker Compose，请先安装 Docker Compose"
    echo "安装指南: https://docs.docker.com/compose/install/"
    exit 1
fi

# 检查是否存在 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  警告: 未找到 .env 文件，将使用默认配置"
    echo "正在创建 .env 文件..."
    cp env.example .env
    echo "✅ 已创建 .env 文件，请根据需要修改配置"
fi

# 读取配置
source .env 2>/dev/null || true

# 设置默认值
DB_PASSWORD=${DB_PASSWORD:-root}
DB_DATABASE=${DB_DATABASE:-stock}
DB_USER=${DB_USER:-root}
WEB_PORT=${WEB_PORT:-9988}

echo ""
echo "📋 当前配置:"
echo "   数据库密码: ${DB_PASSWORD}"
echo "   数据库名称: ${DB_DATABASE}"
echo "   Web 端口: ${WEB_PORT}"
echo ""

# 询问是否继续
read -p "是否继续？(y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "已取消"
    exit 0
fi

# 检查端口是否被占用
if lsof -Pi :${WEB_PORT} -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "⚠️  警告: 端口 ${WEB_PORT} 已被占用"
    read -p "是否继续？可能会失败 (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 0
    fi
fi

# 停止现有容器（如果存在）
echo ""
echo "🛑 停止现有容器..."
docker-compose down 2>/dev/null || true

# 构建镜像
echo ""
echo "🔨 构建 Docker 镜像..."
echo "💡 提示: 如果遇到网络问题，请先配置 Docker 镜像加速器"
echo "💡 参考文档: docker/DOCKER_MIRROR_SETUP.md"
echo ""

# 检查是否存在 Dockerfile.cn（国内镜像版本）
if [ -f "Dockerfile.cn" ]; then
    read -p "是否使用国内镜像源构建？(y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "🔨 使用国内镜像源构建..."
        docker-compose build --build-arg DOCKERFILE=Dockerfile.cn || {
            echo "❌ 构建失败，尝试使用默认 Dockerfile..."
            docker-compose build
        }
    else
        docker-compose build
    fi
else
    docker-compose build
fi

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ 镜像构建失败"
    echo "💡 可能的原因："
    echo "   1. 网络连接问题 - 请配置 Docker 镜像加速器"
    echo "   2. 端口被占用 - 请检查端口 ${WEB_PORT} 是否可用"
    echo "   3. 磁盘空间不足 - 请清理磁盘空间"
    echo ""
    echo "📚 解决方案: 请查看 docker/DOCKER_MIRROR_SETUP.md"
    exit 1
fi

# 启动服务
echo ""
echo "🚀 启动服务..."
docker-compose up -d

# 等待数据库就绪
echo ""
echo "⏳ 等待数据库就绪..."
sleep 10

# 检查服务状态
echo ""
echo "📊 服务状态:"
docker-compose ps

# 初始化数据库
echo ""
read -p "是否初始化数据库？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "📦 初始化数据库..."
    docker-compose exec -T joestock python main.py --init-db || {
        echo "⚠️  数据库初始化可能失败，请检查日志"
    }
fi

# 显示访问信息
echo ""
echo "=========================================="
echo "✅ 部署完成！"
echo "=========================================="
echo ""
echo "🌐 访问地址:"
echo "   主页: http://localhost:${WEB_PORT}/"
echo "   数据管理: http://localhost:${WEB_PORT}/joestock/data/management"
echo ""
echo "📝 常用命令:"
echo "   查看日志: docker-compose logs -f"
echo "   停止服务: docker-compose stop"
echo "   重启服务: docker-compose restart"
echo "   进入容器: docker-compose exec joestock bash"
echo ""
echo "=========================================="

