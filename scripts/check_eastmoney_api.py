#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东方财富网API连接诊断工具

用于检测IP是否被封禁或API是否可用
"""

import sys
import os

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from joestock.core.crawling.stock_hist_em import check_eastmoney_api_status

def main():
    print("=" * 60)
    print("东方财富网API连接诊断工具")
    print("=" * 60)
    print()
    
    print("正在检测API连接状态...")
    print()
    
    status = check_eastmoney_api_status()
    
    # 根据状态显示不同的颜色和图标
    if status['status'] == 'ok':
        print("✅ 状态: 正常")
        print(f"📝 消息: {status['message']}")
    elif status['status'] == 'blocked':
        print("❌ 状态: 可能被封禁")
        print(f"📝 消息: {status['message']}")
        print()
        print("💡 建议:")
        for i, suggestion in enumerate(status['suggestions'], 1):
            print(f"   {i}. {suggestion}")
    else:
        print("⚠️  状态: 错误")
        print(f"📝 消息: {status['message']}")
        print()
        print("💡 建议:")
        for i, suggestion in enumerate(status['suggestions'], 1):
            print(f"   {i}. {suggestion}")
    
    print()
    print("=" * 60)
    
    # 返回状态码
    if status['status'] == 'ok':
        return 0
    elif status['status'] == 'blocked':
        return 1
    else:
        return 2

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)

