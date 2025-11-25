@echo off
REM joestock Docker 启动脚本 (Windows)

echo ==========================================
echo joestock Docker 部署脚本
echo ==========================================

REM 检查 Docker 是否安装
where docker >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 未检测到 Docker，请先安装 Docker Desktop
    echo 下载地址: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM 检查 Docker Compose 是否安装
docker compose version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 未检测到 Docker Compose
    pause
    exit /b 1
)

REM 检查是否存在 .env 文件
if not exist .env (
    echo [警告] 未找到 .env 文件，将使用默认配置
    echo 正在创建 .env 文件...
    copy env.example .env >nul
    echo [成功] 已创建 .env 文件，请根据需要修改配置
)

echo.
echo [信息] 当前配置:
echo    数据库密码: root (默认)
echo    数据库名称: stock (默认)
echo    Web 端口: 9988 (默认)
echo.

REM 停止现有容器
echo.
echo [停止] 停止现有容器...
docker-compose down 2>nul

REM 构建镜像
echo.
echo [构建] 构建 Docker 镜像...
echo [提示] 如果遇到网络问题，请先配置 Docker 镜像加速器
echo [提示] 参考文档: docker\DOCKER_MIRROR_SETUP.md
echo.

REM 检查是否存在 Dockerfile.cn（国内镜像版本）
if exist Dockerfile.cn (
    set /p use_cn="是否使用国内镜像源构建？(y/n): "
    if /i "!use_cn!"=="y" (
        echo [构建] 使用国内镜像源构建...
        docker-compose build --build-arg DOCKERFILE=Dockerfile.cn
    ) else (
        docker-compose build
    )
) else (
    docker-compose build
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [错误] 镜像构建失败
    echo [提示] 可能的原因：
    echo    1. 网络连接问题 - 请配置 Docker 镜像加速器
    echo    2. 端口被占用 - 请检查端口 9988 是否可用
    echo    3. 磁盘空间不足 - 请清理磁盘空间
    echo.
    echo [解决方案] 请查看: docker\DOCKER_MIRROR_SETUP.md
    pause
    exit /b 1
)

REM 启动服务
echo.
echo [启动] 启动服务...
docker-compose up -d
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 服务启动失败
    pause
    exit /b 1
)

REM 等待数据库就绪
echo.
echo [等待] 等待数据库就绪...
timeout /t 10 /nobreak >nul

REM 检查服务状态
echo.
echo [状态] 服务状态:
docker-compose ps

REM 询问是否初始化数据库
echo.
set /p init_db="是否初始化数据库？(y/n): "
if /i "%init_db%"=="y" (
    echo [初始化] 初始化数据库...
    docker-compose exec -T joestock python main.py --init-db
)

REM 显示访问信息
echo.
echo ==========================================
echo [成功] 部署完成！
echo ==========================================
echo.
echo [访问] 访问地址:
echo    主页: http://localhost:9988/
echo    数据管理: http://localhost:9988/joestock/data/management
echo.
echo [命令] 常用命令:
echo    查看日志: docker-compose logs -f
echo    停止服务: docker-compose stop
echo    重启服务: docker-compose restart
echo    进入容器: docker-compose exec joestock bash
echo.
echo ==========================================
pause

