# 多阶段构建 Dockerfile for joestock
# 阶段1: 构建前端
FROM node:18-alpine AS frontend-builder

WORKDIR /app/frontend

# 复制前端依赖文件
COPY joestock/web/frontend/package.json joestock/web/frontend/package-lock.json* ./

# 安装前端依赖
RUN npm ci --legacy-peer-deps || npm install --legacy-peer-deps

# 复制前端源码
COPY joestock/web/frontend/ ./

# 构建前端
RUN npm run build

# 阶段2: Python 后端
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libffi-dev \
    libssl-dev \
    default-libmysqlclient-dev \
    pkg-config \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 复制 Python 依赖文件
COPY requirements.txt ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 从前端构建阶段复制构建产物
COPY --from=frontend-builder /app/frontend/dist ./joestock/web/static/dist

# 复制项目代码
COPY . .

# 创建必要的目录
RUN mkdir -p joestock/log joestock/export joestock/cache cache logs results eval_results

# 复制启动脚本
COPY docker/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# 设置权限
RUN chmod +x start.sh || true

# 暴露端口
EXPOSE 9988

# 健康检查（使用python检查，因为可能没有curl）
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:9988/joestock/')" || exit 1

# 设置入口点
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# 启动命令
CMD ["python", "main.py", "--host", "0.0.0.0", "--port", "9988"]

