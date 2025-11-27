@echo off
chcp 65001 > nul
set PYTHONIOENCODING=utf-8
echo ========================================
echo 社交媒体分析师模块测试
echo ========================================
echo.
python tests/test_social_media_analyst.py
echo.
pause

