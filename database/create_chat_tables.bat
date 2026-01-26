@echo off
REM ============================================
REM 创建聊天对话和消息表 (Windows)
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
echo 创建聊天对话和消息表
echo ============================================
echo 数据库: %DB_NAME%
echo 主机: %DB_HOST%:%DB_PORT%
echo 用户: %DB_USER%
echo ============================================
echo.

REM 提示输入密码（如果未设置）
if "%DB_PASSWORD%"=="" (
    echo 请输入MySQL root密码（直接回车表示无密码）:
    set /p DB_PASSWORD=
)

REM 执行SQL文件
echo 正在创建聊天表...
if "%DB_PASSWORD%"=="" (
    mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% %DB_NAME% < "%~dp0create_chat_tables.sql"
) else (
    mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% -p%DB_PASSWORD% %DB_NAME% < "%~dp0create_chat_tables.sql"
)

if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo [成功] 聊天表创建完成！
    echo ============================================
    echo 已创建以下表：
    echo   - chat_conversation (聊天对话表)
    echo   - chat_message (聊天消息表)
    echo ============================================
) else (
    echo.
    echo ============================================
    echo [错误] 聊天表创建失败
    echo ============================================
    echo 请检查：
    echo   1. MySQL服务是否正在运行
    echo   2. 数据库连接信息是否正确
    echo   3. 用户是否有足够的权限
    echo   4. 数据库 '%DB_NAME%' 是否存在
    echo ============================================
)

echo.
pause
