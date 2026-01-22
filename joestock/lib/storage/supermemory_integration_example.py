#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 整合使用示例
展示如何在 joe-stock 中使用 Supermemory 存储功能
"""

import pandas as pd
from datetime import datetime
from joestock.lib.storage.supermemory_store import (
    SupermemoryStore,
    get_supermemory_store,
    init_supermemory_store
)
from joestock.lib.storage.hybrid_store import HybridStore


def example_1_basic_usage():
    """示例1: 基本使用"""
    print("=" * 60)
    print("示例1: 基本使用")
    print("=" * 60)
    
    # 初始化 Supermemory 存储
    store = SupermemoryStore(
        api_key="your_supermemory_api_key",
        default_container_tag="joe-stock"
    )
    
    # 保存股票数据
    stock_data = pd.DataFrame({
        'date': ['2024-01-01', '2024-01-02'],
        'open': [10.5, 10.8],
        'close': [10.7, 10.9],
        'volume': [1000000, 1200000]
    })
    
    memory_id = store.save_stock_data(
        symbol="000001",
        data=stock_data,
        data_type="stock_data"
    )
    
    print(f"✅ 股票数据已保存，记忆ID: {memory_id}")


def example_2_save_analysis():
    """示例2: 保存分析结果"""
    print("\n" + "=" * 60)
    print("示例2: 保存分析结果")
    print("=" * 60)
    
    store = get_supermemory_store()
    if not store:
        print("❌ Supermemory 存储未初始化")
        return
    
    analysis_content = """
    股票代码: 000001
    分析日期: 2024-01-15
    
    技术分析:
    - MACD指标显示金叉信号
    - RSI指标处于超买区域
    - 成交量放大，资金流入明显
    
    投资建议:
    建议关注回调机会，可在支撑位附近考虑买入。
    """
    
    memory_id = store.save_stock_analysis(
        symbol="000001",
        analysis_content=analysis_content,
        analysis_type="ai_analysis",
        llm_provider="deepseek",
        llm_model="deepseek-chat"
    )
    
    print(f"✅ 分析结果已保存，记忆ID: {memory_id}")


def example_3_search_memories():
    """示例3: 搜索记忆"""
    print("\n" + "=" * 60)
    print("示例3: 搜索记忆")
    print("=" * 60)
    
    store = get_supermemory_store()
    if not store:
        print("❌ Supermemory 存储未初始化")
        return
    
    # 搜索关于某只股票的记忆
    results = store.search_memories(
        query="000001 股票的技术指标和投资建议",
        symbol="000001",
        limit=5
    )
    
    print(f"找到 {len(results)} 条相关记忆:")
    for i, result in enumerate(results, 1):
        print(f"\n[{i}] 相似度: {result['similarity']:.2%}")
        print(f"    内容: {result['memory'][:100]}...")
        print(f"    更新时间: {result['updated_at']}")


def example_4_get_context():
    """示例4: 获取股票上下文（用于AI分析）"""
    print("\n" + "=" * 60)
    print("示例4: 获取股票上下文")
    print("=" * 60)
    
    store = get_supermemory_store()
    if not store:
        print("❌ Supermemory 存储未初始化")
        return
    
    # 获取股票上下文
    context = store.get_stock_context(
        symbol="000001",
        query="技术分析和投资建议",
        limit=5
    )
    
    print("股票上下文信息:")
    print(context)


def example_5_hybrid_store():
    """示例5: 使用混合存储（同时保存到MySQL和Supermemory）"""
    print("\n" + "=" * 60)
    print("示例5: 混合存储")
    print("=" * 60)
    
    hybrid_store = HybridStore(use_supermemory=True)
    
    # 准备股票数据
    stock_data = pd.DataFrame({
        'date': ['2024-01-01', '2024-01-02'],
        'open': [10.5, 10.8],
        'close': [10.7, 10.9],
        'volume': [1000000, 1200000]
    })
    
    # 同时保存到MySQL和Supermemory
    result = hybrid_store.save_stock_data(
        symbol="000001",
        data=stock_data,
        table_name="stock_daily_data",
        data_type="stock_data",
        save_to_db=True,
        save_to_supermemory=True
    )
    
    print("保存结果:")
    print(f"  MySQL: {'✅ 成功' if result['db_success'] else '❌ 失败'}")
    print(f"  Supermemory: {'✅ 成功' if result['supermemory_success'] else '❌ 失败'}")
    if result['supermemory_id']:
        print(f"  Supermemory ID: {result['supermemory_id']}")


def example_6_integrate_with_ai_analysis():
    """示例6: 整合到AI分析流程"""
    print("\n" + "=" * 60)
    print("示例6: 整合到AI分析流程")
    print("=" * 60)
    
    hybrid_store = HybridStore(use_supermemory=True)
    
    # 1. 获取股票上下文（从Supermemory）
    symbol = "000001"
    context = hybrid_store.search_context(
        symbol=symbol,
        query="技术指标和基本面分析",
        limit=5
    )
    
    print("获取的上下文:")
    print(context)
    
    # 2. 使用上下文进行AI分析（这里只是示例）
    # 实际使用时，可以将context传递给AI模型
    analysis_prompt = f"""
    基于以下历史信息，对股票 {symbol} 进行分析：
    
    {context}
    
    请提供技术分析和投资建议。
    """
    
    # 3. 保存分析结果（同时保存到MySQL和Supermemory）
    analysis_result = "基于历史数据分析，该股票目前处于上升趋势..."
    
    result = hybrid_store.save_analysis(
        symbol=symbol,
        analysis_content=analysis_result,
        analysis_type="ai_analysis",
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        save_to_db=True,
        save_to_supermemory=True
    )
    
    print("\n分析结果保存:")
    print(f"  MySQL: {'✅ 成功' if result['db_success'] else '❌ 失败'}")
    print(f"  Supermemory: {'✅ 成功' if result['supermemory_success'] else '❌ 失败'}")


def example_7_save_news():
    """示例7: 保存新闻数据"""
    print("\n" + "=" * 60)
    print("示例7: 保存新闻数据")
    print("=" * 60)
    
    store = get_supermemory_store()
    if not store:
        print("❌ Supermemory 存储未初始化")
        return
    
    news_data = {
        "title": "某公司发布重大公告",
        "content": "公司今日发布公告，宣布...",
        "source": "证券时报",
        "publish_time": "2024-01-15 10:00:00",
        "url": "https://example.com/news/123"
    }
    
    memory_id = store.save_news(
        symbol="000001",
        news_content=news_data,
        news_source="证券时报",
        metadata={
            "sentiment": "positive",
            "importance": "high"
        }
    )
    
    print(f"✅ 新闻已保存，记忆ID: {memory_id}")


def example_8_save_strategy_result():
    """示例8: 保存策略选股结果"""
    print("\n" + "=" * 60)
    print("示例8: 保存策略选股结果")
    print("=" * 60)
    
    store = get_supermemory_store()
    if not store:
        print("❌ Supermemory 存储未初始化")
        return
    
    strategy_result = {
        "strategy_name": "放量上涨",
        "signal": "买入",
        "confidence": 0.85,
        "reason": "成交量放大，价格上涨，技术指标良好",
        "target_price": 12.5,
        "stop_loss": 11.0
    }
    
    memory_id = store.save_strategy_result(
        symbol="000001",
        strategy_name="放量上涨",
        strategy_result=strategy_result
    )
    
    print(f"✅ 策略结果已保存，记忆ID: {memory_id}")


if __name__ == "__main__":
    # 初始化 Supermemory（需要设置环境变量 SUPERMEMORY_API_KEY）
    # 或者直接传入 API Key
    try:
        init_supermemory_store(
            default_container_tag="joe-stock-demo"
        )
    except Exception as e:
        print(f"⚠️ Supermemory 初始化失败: {e}")
        print("请确保设置了 SUPERMEMORY_API_KEY 环境变量")
        exit(1)
    
    # 运行示例
    try:
        example_1_basic_usage()
        example_2_save_analysis()
        example_3_search_memories()
        example_4_get_context()
        example_5_hybrid_store()
        example_6_integrate_with_ai_analysis()
        example_7_save_news()
        example_8_save_strategy_result()
    except Exception as e:
        print(f"\n❌ 示例运行出错: {e}")
        import traceback
        traceback.print_exc()
