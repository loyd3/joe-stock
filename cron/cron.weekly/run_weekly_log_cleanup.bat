@echo off
REM 每周清理日志文件 (Windows版本)
REM 执行日志清理脚本

REM 设置项目路径（根据实际路径调整）
set PROJECT_PATH=D:\projects\joe-stock
set PYTHON_PATH=python

REM 执行日志清理任务
%PYTHON_PATH% %PROJECT_PATH%\joestock\job\cleanup_logs_job.py

REM 记录执行日志
if not exist "%PROJECT_PATH%\logs" mkdir "%PROJECT_PATH%\logs"
echo [%date% %time%] Weekly log cleanup job completed >> "%PROJECT_PATH%\logs\weekly_log_cleanup.log"

