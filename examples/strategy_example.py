#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略开发示例
这是一个简单的策略示例，展示如何开发自定义选股策略
"""

import numpy as np
import talib as tl

__author__ = 'myh '
__date__ = '2023/3/10 '


# 示例策略：连续上涨策略
# 策略逻辑：最近5个交易日连续上涨，且累计涨幅超过10%
def check(code_name, data, date=None, threshold=60):
    """
    检查股票是否符合策略条件
    
    Args:
        code_name: 股票代码和名称的元组 (date, code, name)
        data: pandas DataFrame，包含股票历史数据
        date: 检查日期（datetime.date对象），如果为None则使用最新日期
        threshold: 需要的历史数据天数（默认60天）
        
    Returns:
        bool: True表示符合策略条件，False表示不符合
    """
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    
    # 检查是否有足够的历史数据
    if len(data.index) < threshold:
        return False
    
    # 取最近5个交易日的数据
    recent_data = data.tail(n=5)
    
    # 检查是否连续5日上涨
    if not all(recent_data['p_change'] > 0):
        return False
    
    # 计算累计涨幅
    first_close = recent_data.iloc[0]['close']
    last_close = recent_data.iloc[-1]['close']
    total_change = (last_close - first_close) / first_close * 100
    
    # 累计涨幅必须超过10%
    if total_change < 10:
        return False
    
    # 检查成交量是否放大（可选条件）
    # 可以添加更多条件...
    
    return True


# 使用示例：
# 1. 将此文件复制到 joestock/core/strategy/ 目录
# 2. 在 tablestructure.py 中注册策略
# 3. 运行策略选股作业进行测试

