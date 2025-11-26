@echo off
REM 每周清理日志文件 (Windows版本)
REM 使用统一的任务执行器

REM 获取脚本所在目录（cron/cron.weekly）
cd /d "%~dp0"
REM 获取项目根目录（cron/cron.weekly -> cron -> 项目根目录）
cd ..\..
set PROJECT_ROOT=%CD%

REM 执行统一的任务执行器
python "%PROJECT_ROOT%\cron\task_runner.py" weekly

