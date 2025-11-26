@echo off
REM ============================================
REM joestock 数据库初始化脚本 (Windows)
REM ============================================
REM 此脚本将执行所有SQL文件，初始化完整的数据库结构
REM
REM 使用方法：
REM   1. 确保MySQL已安装并运行
REM   2. 修改下面的数据库连接信息（如果需要）
REM   3. 双击运行此脚本，或在命令行中执行
REM
REM ============================================

setlocal enabledelayedexpansion

REM 数据库连接配置
set DB_HOST=127.0.0.1
set DB_PORT=3306
set DB_USER=root
set DB_PASSWORD=
set DB_NAME=stock

REM 检查MySQL是否可用
where mysql >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到MySQL命令，请确保MySQL已安装并添加到PATH环境变量
    pause
    exit /b 1
)

echo ============================================
echo joestock 数据库初始化
echo ============================================
echo 数据库: %DB_NAME%
echo 主机: %DB_HOST%:%DB_PORT%
echo 用户: %DB_USER%
echo ============================================
echo.

REM 提示输入密码（如果未设置）
if "%DB_PASSWORD%"=="" (
    echo 请输入MySQL root密码:
    set /p DB_PASSWORD=
)

REM 执行整合的SQL文件
echo [1/1] 执行整合SQL文件: init_all.sql
if "%DB_PASSWORD%"=="" (
    mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% < "%~dp0init_all.sql"
) else (
    mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% -p%DB_PASSWORD% < "%~dp0init_all.sql"
)

if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo [成功] 数据库初始化完成！
    echo ============================================
    echo 数据库 '%DB_NAME%' 已创建，所有表结构已初始化
    echo.
    echo 默认管理员账户：
    echo   用户名: admin
    echo   密码: admin123
    echo   请在生产环境中修改默认密码！
    echo ============================================
) else (
    echo.
    echo ============================================
    echo [错误] 数据库初始化失败
    echo ============================================
    echo 请检查：
    echo   1. MySQL服务是否正在运行
    echo   2. 数据库连接信息是否正确
    echo   3. 用户是否有足够的权限
    echo ============================================
)

echo.
pause

