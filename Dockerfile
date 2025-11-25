# joestock 股票分析系统 Dockerfile
# 基于 Python 3.11 构建，优化镜像大小
# 
# 如果遇到网络问题，可以：
# 1. 配置 Docker 镜像加速器（推荐）
# 2. 或使用国内镜像：FROM registry.cn-hangzhou.aliyuncs.com/acs/python:3.11-slim

FROM python:3.11-slim

# 维护者信息
LABEL maintainer="joe"
LABEL description="joestock 股票分析系统"
LABEL version="2.1"

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV LANG=zh_CN.UTF-8 \
    LC_CTYPE=zh_CN.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 使用国内镜像加速
RUN sed -i "s@http://\(deb\|security\).debian.org@https://mirrors.aliyun.com@g" /etc/apt/sources.list && \
    echo "[global]\n\
index-url = https://pypi.tuna.tsinghua.edu.cn/simple\n\
trusted-host = pypi.tuna.tsinghua.edu.cn" > /etc/pip.conf && \
    ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone

# 安装系统依赖
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        make \
        python3-dev \
        default-libmysqlclient-dev \
        curl \
        wget \
        cron \
        supervisor \
        && rm -rf /var/lib/apt/lists/*

# 安装 TA-Lib 库
RUN curl -SL https://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz | tar -xzC /tmp && \
    cd /tmp/ta-lib && \
    ./configure --prefix=/usr && \
    make && \
    make install && \
    cd / && \
    rm -rf /tmp/ta-lib*

# 复制依赖文件
COPY requirements.txt /app/requirements.txt

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 清理编译工具（减小镜像大小）
RUN apt-get purge -y gcc g++ make python3-dev default-libmysqlclient-dev curl wget && \
    apt-get autoremove -y && \
    apt-get clean && \
    rm -rf /root/.cache/pip

# 复制项目文件
COPY . /app/

# 复制 Supervisor 配置
COPY supervisor/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# 复制定时任务脚本
COPY cron/cron.hourly/* /etc/cron.hourly/ 2>/dev/null || true
COPY cron/cron.workdayly/* /etc/cron.workdayly/ 2>/dev/null || true
COPY cron/cron.monthly/* /etc/cron.monthly/ 2>/dev/null || true
COPY cron/cron.daily/* /etc/cron.daily/ 2>/dev/null || true

# 设置执行权限
RUN chmod +x /app/joestock/bin/*.sh 2>/dev/null || true && \
    chmod +x /etc/cron.hourly/* 2>/dev/null || true && \
    chmod +x /etc/cron.workdayly/* 2>/dev/null || true && \
    chmod +x /etc/cron.monthly/* 2>/dev/null || true && \
    chmod +x /etc/cron.daily/* 2>/dev/null || true

# 创建必要的目录
RUN mkdir -p /app/joestock/log \
             /app/joestock/cache \
             /app/joestock/export \
             /app/results \
             /app/eval_results

# 配置定时任务（如果需要）
# RUN echo "SHELL=/bin/sh\n\
# PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin\n\
# */30 9,10,11,13,14,15 * * 1-5 /bin/run-parts /etc/cron.hourly\n\
# 30 17 * * 1-5 /bin/run-parts /etc/cron.workdayly\n\
# 30 10 * * 3,6 /bin/run-parts /etc/cron.monthly" > /var/spool/cron/crontabs/root && \
#     chmod 600 /var/spool/cron/crontabs/root

# 暴露端口
EXPOSE 9988

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:9988/ || exit 1

# 使用 Supervisor 启动服务
CMD ["supervisord", "-n", "-c", "/etc/supervisor/conf.d/supervisord.conf"]

