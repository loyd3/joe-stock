#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试多数据源股票数据获取功能
"""

import sys
import os

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from datetime import date
from joestock.core.crawling.stock_spot_multi_source import (
    get_multi_source_fetcher,
    StockSpotDataSource
)

def test_multi_source_fetch():
    """测试多数据源获取"""
    print("=" * 60)
    print("多数据源股票数据获取测试")
    print("=" * 60)
    print()
    
    # 获取多数据源获取器
    fetcher = get_multi_source_fetcher()
    
    print(f"可用数据源: {[s.value for s in fetcher.available_sources]}")
    print(f"数据源优先级: {[s.value for s in fetcher.source_priority]}")
    print()
    
    # 测试获取今天的股票数据
    print("正在获取今天的股票数据...")
    print()
    
    try:
        data = fetcher.fetch_stock_spot_data()
        
        if data is not None and not data.empty:
            print(f"✅ 成功获取 {len(data)} 条股票数据")
            print()
            print("数据预览（前5条）:")
            print(data.head())
            print()
            print("数据列名:")
            print(list(data.columns))
            print()
            print("数据统计:")
            print(f"  - 总记录数: {len(data)}")
            print(f"  - 总列数: {len(data.columns)}")
            if 'code' in data.columns:
                print(f"  - 股票代码范围: {data['code'].min()} - {data['code'].max()}")
            if 'new_price' in data.columns:
                print(f"  - 价格范围: {data['new_price'].min():.2f} - {data['new_price'].max():.2f}")
        else:
            print("❌ 获取数据失败或数据为空")
            return 1
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("=" * 60)
    return 0

if __name__ == '__main__':
    exit_code = test_multi_source_fetch()
    sys.exit(exit_code)

