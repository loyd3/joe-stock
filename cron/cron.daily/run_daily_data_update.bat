@echo off
REM 每天2:30执行数据更新任务 (Windows版本)
REM 执行完整的数据更新流程

REM 设置项目路径（根据实际路径调整）
set PROJECT_PATH=D:\projects\joe-stock
set PYTHON_PATH=python

REM 执行数据更新任务
%PYTHON_PATH% %PROJECT_PATH%\joestock\job\execute_daily_job.py

REM 记录执行日志
if not exist "%PROJECT_PATH%\logs" mkdir "%PROJECT_PATH%\logs"
echo [%date% %time%] Daily data update job completed >> "%PROJECT_PATH%\logs\daily_data_update.log"

