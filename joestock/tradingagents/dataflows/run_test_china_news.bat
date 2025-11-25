@echo off
REM 运行国内新闻测试，解决 Windows 控制台乱码问题
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
python test_china_news_utils.py
pause

