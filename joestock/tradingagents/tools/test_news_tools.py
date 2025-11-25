#!/usr/bin/env python3
"""
新闻工具诊断脚本
用于排查新闻源不可用的问题
"""

import sys
import os
from datetime import datetime
import pytest

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from joestock.tradingagents.agents.utils.agent_utils import Toolkit
from joestock.tradingagents.tools.unified_news_tool import create_unified_news_tool


@pytest.fixture
def toolkit():
    """创建并返回 Toolkit 实例"""
    return Toolkit()

def test_toolkit_methods():
    """测试 Toolkit 中的方法是否存在"""
    print("=" * 80)
    print("测试 1: 检查 Toolkit 方法是否存在")
    print("=" * 80)
    
    toolkit = Toolkit()
    
    # 检查方法是否存在
    methods_to_check = [
        'get_realtime_stock_news',
        'get_google_news',
        'get_global_news_openai'
    ]
    
    for method_name in methods_to_check:
        has_method = hasattr(toolkit, method_name)
        print(f"  {method_name}: {'✅ 存在' if has_method else '❌ 不存在'}")
        
        if has_method:
            method = getattr(toolkit, method_name)
            print(f"    类型: {type(method)}")
            print(f"    是否可调用: {callable(method)}")
            if hasattr(method, 'invoke'):
                print(f"    有 invoke 方法: ✅")
            else:
                print(f"    有 invoke 方法: ❌")
    
    return toolkit

def test_direct_call(toolkit):
    """测试直接调用工具方法"""
    print("\n" + "=" * 80)
    print("测试 2: 直接调用工具方法")
    print("=" * 80)
    
    test_ticker = "000678"
    curr_date = datetime.now().strftime("%Y-%m-%d")
    
    # 测试 get_realtime_stock_news
    print(f"\n测试 get_realtime_stock_news (ticker={test_ticker}, date={curr_date})...")
    try:
        if hasattr(toolkit, 'get_realtime_stock_news'):
            method = toolkit.get_realtime_stock_news
            # LangChain 工具需要使用 invoke 方法
            result = method.invoke({"ticker": test_ticker, "curr_date": curr_date})
            print(f"  ✅ 调用成功")
            print(f"  返回类型: {type(result)}")
            print(f"  返回长度: {len(str(result))} 字符")
            print(f"  返回预览 (前200字符): {str(result)[:200]}")
            
            # 检查是否包含错误信息
            result_str = str(result)
            if "❌" in result_str or "错误" in result_str or "失败" in result_str:
                print(f"  ⚠️ 返回包含错误信息")
            else:
                print(f"  ✅ 返回内容正常")
        else:
            print(f"  ❌ 方法不存在")
    except Exception as e:
        print(f"  ❌ 调用失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 测试 get_google_news
    print(f"\n测试 get_google_news (query='{test_ticker} 股票 新闻', date={curr_date})...")
    try:
        if hasattr(toolkit, 'get_google_news'):
            method = toolkit.get_google_news
            query = f"{test_ticker} 股票 新闻 财报 业绩"
            # LangChain 工具需要使用 invoke 方法
            result = method.invoke({"query": query, "curr_date": curr_date})
            print(f"  ✅ 调用成功")
            print(f"  返回类型: {type(result)}")
            print(f"  返回长度: {len(str(result))} 字符")
            print(f"  返回预览 (前200字符): {str(result)[:200]}")
        else:
            print(f"  ❌ 方法不存在")
    except Exception as e:
        print(f"  ❌ 调用失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 测试 get_global_news_openai
    print(f"\n测试 get_global_news_openai (date={curr_date})...")
    try:
        if hasattr(toolkit, 'get_global_news_openai'):
            method = toolkit.get_global_news_openai
            # LangChain 工具需要使用 invoke 方法
            result = method.invoke({"curr_date": curr_date})
            print(f"  ✅ 调用成功")
            print(f"  返回类型: {type(result)}")
            print(f"  返回长度: {len(str(result))} 字符")
            print(f"  返回预览 (前200字符): {str(result)[:200]}")
        else:
            print(f"  ❌ 方法不存在")
    except Exception as e:
        print(f"  ❌ 调用失败: {e}")
        import traceback
        traceback.print_exc()

def test_unified_tool(toolkit):
    """测试统一新闻工具"""
    print("\n" + "=" * 80)
    print("测试 3: 统一新闻工具")
    print("=" * 80)
    
    test_ticker = "000678"
    
    try:
        unified_tool = create_unified_news_tool(toolkit)
        print(f"  ✅ 统一工具创建成功")
        print(f"  工具类型: {type(unified_tool)}")
        print(f"  工具名称: {getattr(unified_tool, 'name', 'N/A')}")
        
        print(f"\n调用统一工具 (stock_code={test_ticker})...")
        result = unified_tool(stock_code=test_ticker, max_news=10, model_info="")
        print(f"  ✅ 调用成功")
        print(f"  返回类型: {type(result)}")
        print(f"  返回长度: {len(str(result))} 字符")
        print(f"  返回预览 (前500字符):\n{str(result)[:500]}")
        
        # 检查是否包含错误信息
        result_str = str(result)
        if "❌" in result_str or "无法获取" in result_str:
            print(f"\n  ⚠️ 返回包含错误信息，分析失败原因...")
            if "所有新闻源均不可用" in result_str:
                print(f"    原因: 所有新闻源均不可用")
                if "失败详情" in result_str:
                    print(f"    详细失败信息:")
                    # 提取失败详情
                    if "📋 失败详情:" in result_str:
                        details_start = result_str.find("📋 失败详情:")
                        details_end = result_str.find("\n\n💡", details_start)
                        if details_end > 0:
                            details = result_str[details_start:details_end]
                            print(f"    {details}")
        else:
            print(f"  ✅ 返回内容正常")
            
    except Exception as e:
        print(f"  ❌ 调用失败: {e}")
        import traceback
        traceback.print_exc()

def test_invoke_method(toolkit):
    """测试 invoke 方法调用"""
    print("\n" + "=" * 80)
    print("测试 4: 测试 invoke 方法调用")
    print("=" * 80)
    
    test_ticker = "000678"
    curr_date = datetime.now().strftime("%Y-%m-%d")
    
    # 测试 get_realtime_stock_news 的 invoke
    print(f"\n测试 get_realtime_stock_news.invoke...")
    try:
        if hasattr(toolkit, 'get_realtime_stock_news'):
            method = toolkit.get_realtime_stock_news
            if hasattr(method, 'invoke'):
                result = method.invoke({"ticker": test_ticker, "curr_date": curr_date})
                print(f"  ✅ invoke 调用成功")
                print(f"  返回类型: {type(result)}")
                print(f"  返回长度: {len(str(result))} 字符")
            else:
                print(f"  ⚠️ 方法没有 invoke 属性，尝试直接调用")
                result = method(ticker=test_ticker, curr_date=curr_date)
                print(f"  ✅ 直接调用成功")
                print(f"  返回类型: {type(result)}")
                print(f"  返回长度: {len(str(result))} 字符")
        else:
            print(f"  ❌ 方法不存在")
    except Exception as e:
        print(f"  ❌ 调用失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("新闻工具诊断脚本")
    print("=" * 80)
    
    # 测试 1: 检查方法是否存在
    toolkit = test_toolkit_methods()
    
    # 测试 2: 直接调用
    test_direct_call(toolkit)
    
    # 测试 3: 统一工具
    test_unified_tool(toolkit)
    
    # 测试 4: invoke 方法
    test_invoke_method(toolkit)
    
    print("\n" + "=" * 80)
    print("诊断完成")
    print("=" * 80)

