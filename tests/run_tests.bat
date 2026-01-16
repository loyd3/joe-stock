@echo off
REM 新闻爬取测试运行脚本 (Windows)

echo ========================================
echo   新闻爬取测试运行脚本
echo ========================================
echo.

REM 检查是否在项目根目录
if not exist "requirements.txt" (
    echo 错误: 请在项目根目录运行此脚本
    exit /b 1
)

REM 检查 Python 环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 python
    exit /b 1
)

echo Python 版本:
python --version
echo.

REM 运行测试
echo 开始运行测试...
echo.

REM 使用 unittest
python -m unittest tests.test_news_crawler -v

REM 检查退出码
if errorlevel 1 (
    echo.
    echo ========================================
    echo   测试失败！
    echo ========================================
    exit /b 1
) else (
    echo.
    echo ========================================
    echo   所有测试通过！
    echo ========================================
)
