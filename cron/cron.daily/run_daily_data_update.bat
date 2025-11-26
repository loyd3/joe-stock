@echo off
REM 每天2:30执行数据更新任务 (Windows版本)
REM 使用统一的任务执行器

REM 获取脚本所在目录（cron/cron.daily）
cd /d "%~dp0"
REM 获取项目根目录（cron/cron.daily -> cron -> 项目根目录）
cd ..\..
set PROJECT_ROOT=%CD%

REM 执行统一的任务执行器
python "%PROJECT_ROOT%\cron\task_runner.py" daily

