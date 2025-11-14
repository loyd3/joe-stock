@echo off
REM joestock 股票系统启动脚本 (Windows)
REM 使用方法: start.bat [选项]
REM 选项:
REM   --port 端口号    指定Web服务端口（默认9988）
REM   --init-db       初始化数据库
REM   --check          检查系统环境

echo ========================================
echo joestock 股票系统启动脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 切换到脚本所在目录
cd /d %~dp0

REM 运行主程序
python main.py %*

pause

