#!/bin/bash
# joestock 股票系统启动脚本 (Linux/Mac)
# 使用方法: ./start.sh [选项]
# 选项:
#   --port 端口号    指定Web服务端口（默认9988）
#   --init-db       初始化数据库
#   --check          检查系统环境

echo "========================================"
echo "joestock 股票系统启动脚本"
echo "========================================"
echo ""

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.7+"
    exit 1
fi

# 切换到脚本所在目录
cd "$(dirname "$0")"

# 运行主程序
python3 main.py "$@"

