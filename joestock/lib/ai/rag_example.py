#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG 功能完整示例
演示如何使用优化后的 RAG 功能
"""

from joestock.lib.ai import (
    create_rag_store,
    chunk_documents,
    enhance_prompt_with_rag,
    ai_analyze
)


def example_basic_rag():
    """示例1：基础 RAG 使用"""
    print("=" * 60)
    print("示例1: 基础 RAG 使用")
    print("=" * 60)
    
    # 创建 RAG 存储（自动选择最佳后端）
    rag_store = create_rag_store(backend="auto", collection_name="example_basic")
    print(f"✅ 创建 RAG 存储: {rag_store.__class__.__name__}\n")
    
    # 添加文档
    documents = [
        "股票A（600519）是一家白酒公司，主要产品是茅台酒。公司财务状况优秀，ROE持续保持在30%以上，适合长期投资。",
        "股票B（000001）是一家银行，主要业务包括存贷款、理财等。公司资产规模庞大，但增长较慢，适合稳健型投资者。",
        "股票C（300585）是一家科技公司，专注于人工智能芯片研发。公司处于成长期，营收增长迅速，但风险较高。"
    ]
    
    rag_store.add_documents(documents)
    print(f"✅ 已添加 {len(documents)} 个文档\n")
    
    # 搜索相关文档
    query = "推荐适合长期投资的股票"
    print(f"🔍 搜索查询: {query}\n")
    
    results = rag_store.search(query, top_k=2, threshold=0.1)
    
    if results:
        print(f"✅ 找到 {len(results)} 条相关文档:\n")
        for i, result in enumerate(results, 1):
            print(f"结果 {i}:")
            print(f"  相似度: {result['similarity']:.3f}")
            print(f"  文档: {result['document']}\n")
    else:
        print("❌ 未找到相关文档\n")
    
    # 增强提示词
    enhanced = enhance_prompt_with_rag(
        query=query,
        rag_store=rag_store,
        top_k=2
    )
    
    print("📝 增强后的提示词:")
    print("-" * 60)
    print(enhanced)
    print()


def example_chunking():
    """示例2：文档分块"""
    print("=" * 60)
    print("示例2: 文档分块处理")
    print("=" * 60)
    
    rag_store = create_rag_store(backend="auto", collection_name="example_chunking")
    
    # 长文档示例
    long_document = """
    股票A（600519）深度分析报告
    
    一、公司概况
    股票A是一家知名的白酒生产企业，成立于1951年，总部位于贵州省。
    公司主要产品包括高端白酒、中端白酒等系列产品。公司在行业内具有
    强大的品牌影响力和市场地位，是白酒行业的龙头企业。
    
    二、财务状况分析
    2023年公司实现营业收入1000亿元，同比增长15%，表现优异。
    净利润500亿元，同比增长20%，盈利能力强劲。
    ROE达到35%，处于行业领先水平，远超行业平均的20%。
    公司现金流充裕，负债率低，财务状况优秀。
    
    三、市场表现
    公司股价在过去一年中表现稳定，市盈率约30倍，略高于行业平均的25倍。
    公司分红率保持在50%以上，对股东回报良好，深受投资者青睐。
    
    四、投资建议
    基于公司优秀的财务状况和稳定的市场表现，建议长期持有。
    适合风险偏好较低的投资者，可以作为核心持仓。
    """
    
    print(f"原始文档长度: {len(long_document)} 字符\n")
    
    # 分块处理
    chunked = chunk_documents(
        [long_document],
        chunk_size=200,      # 每块200字符
        chunk_overlap=30     # 重叠30字符
    )
    
    print(f"分块后文档数: {len(chunked)}\n")
    for i, chunk in enumerate(chunked, 1):
        print(f"块 {i} ({len(chunk)} 字符):")
        print(f"  {chunk[:150]}...\n")
    
    # 添加到 RAG 存储
    rag_store.add_documents(chunked)
    print(f"✅ 已添加 {len(chunked)} 个文档块\n")
    
    # 搜索测试
    results = rag_store.search("财务状况", top_k=2)
    print(f"🔍 搜索 '财务状况' 的结果:\n")
    for i, result in enumerate(results, 1):
        print(f"结果 {i} (相似度: {result['similarity']:.3f}):")
        print(f"  {result['document'][:150]}...\n")


def example_metadata():
    """示例3：使用元数据"""
    print("=" * 60)
    print("示例3: 使用元数据")
    print("=" * 60)
    
    rag_store = create_rag_store(backend="auto", collection_name="example_metadata")
    
    # 文档和元数据
    documents = [
        "股票A：这是一家优秀的白酒公司，ROE 35%，适合长期持有。",
        "股票B：银行股，资产规模大，增长稳定，分红率高。",
        "股票C：科技股，成长性强，但估值较高，风险较大。"
    ]
    
    metadata = [
        {"stock_code": "600519", "stock_name": "贵州茅台", "category": "消费", "risk": "低"},
        {"stock_code": "000001", "stock_name": "平安银行", "category": "金融", "risk": "中"},
        {"stock_code": "300585", "stock_name": "奥飞数据", "category": "科技", "risk": "高"}
    ]
    
    rag_store.add_documents(documents, metadata=metadata)
    print(f"✅ 已添加 {len(documents)} 个文档（含元数据）\n")
    
    # 搜索并显示元数据
    results = rag_store.search("优秀公司", top_k=3)
    
    print("🔍 搜索结果（包含元数据）:\n")
    for i, result in enumerate(results, 1):
        print(f"结果 {i}:")
        print(f"  相似度: {result['similarity']:.3f}")
        print(f"  文档: {result['document']}")
        print(f"  股票代码: {result['metadata'].get('stock_code', 'N/A')}")
        print(f"  股票名称: {result['metadata'].get('stock_name', 'N/A')}")
        print(f"  类别: {result['metadata'].get('category', 'N/A')}")
        print(f"  风险: {result['metadata'].get('risk', 'N/A')}\n")


def example_ai_integration():
    """示例4：RAG + AI 分析集成"""
    print("=" * 60)
    print("示例4: RAG + AI 分析集成")
    print("=" * 60)
    
    rag_store = create_rag_store(backend="auto", collection_name="example_ai")
    
    # 添加股票分析文档
    documents = [
        "600519 贵州茅台：白酒龙头，ROE 35%，分红率 50%，适合长期持有",
        "000001 平安银行：银行股，资产规模大，增长稳定，适合稳健投资者",
        "300585 奥飞数据：科技股，成长性强，但估值高，适合成长型投资者"
    ]
    
    rag_store.add_documents(documents)
    print(f"✅ 已添加 {len(documents)} 个文档\n")
    
    # 用户查询
    user_query = "推荐一只适合长期持有的股票"
    print(f"👤 用户查询: {user_query}\n")
    
    # 使用 RAG 增强查询
    enhanced_query = enhance_prompt_with_rag(
        query=user_query,
        rag_store=rag_store,
        top_k=2
    )
    
    print("📝 增强后的查询（包含相关文档）:")
    print("-" * 60)
    print(enhanced_query)
    print()
    
    # 使用 AI 分析（需要配置 API Key）
    try:
        print("🤖 使用 AI 进行分析...\n")
        ai_result = ai_analyze(
            data_csv="股票代码,ROE,分红率\n600519,35%,50%\n000001,15%,30%",
            prompt=enhanced_query,
            provider="deepseek"
        )
        print("✅ AI 分析结果:")
        print("-" * 60)
        print(ai_result)
    except Exception as e:
        print(f"⚠️ AI 分析失败（需要配置 API Key）: {e}")
        print("   提示：可以在数据库中配置 deepseek_api_key")


def example_document_management():
    """示例5：文档管理"""
    print("=" * 60)
    print("示例5: 文档管理")
    print("=" * 60)
    
    rag_store = create_rag_store(backend="auto", collection_name="example_management")
    
    # 添加文档
    documents = [f"文档{i}：这是第{i}个文档的内容" for i in range(5)]
    rag_store.add_documents(documents)
    
    print(f"✅ 初始文档数量: {rag_store.get_document_count()}\n")
    
    # 搜索所有文档
    results = rag_store.search("文档", top_k=10)
    print(f"🔍 搜索到 {len(results)} 条结果\n")
    
    # 删除文档（TF-IDF 后端支持）
    if hasattr(rag_store, 'delete_documents'):
        print("🗑️  删除索引 0 和 1 的文档...")
        rag_store.delete_documents(indices=[0, 1])
        print(f"✅ 删除后文档数量: {rag_store.get_document_count()}\n")
    
    # 清空所有文档
    print("🗑️  清空所有文档...")
    rag_store.clear()
    print(f"✅ 清空后文档数量: {rag_store.get_document_count()}\n")


def example_backend_comparison():
    """示例6：后端对比"""
    print("=" * 60)
    print("示例6: 不同后端对比")
    print("=" * 60)
    
    documents = [
        "股票A：科技公司，专注于AI芯片研发，成长性强",
        "股票B：银行股，资产规模大，分红稳定",
        "股票C：消费股，品牌影响力强，ROE高"
    ]
    
    query = "科技公司"
    
    # 测试 TF-IDF 后端
    try:
        print("📊 测试 TF-IDF 后端:")
        tfidf_store = create_rag_store(backend="tfidf", collection_name="test_tfidf")
        tfidf_store.add_documents(documents)
        results = tfidf_store.search(query, top_k=2)
        print(f"  找到 {len(results)} 条结果")
        for r in results:
            print(f"    相似度: {r['similarity']:.3f}")
        print()
    except Exception as e:
        print(f"  ❌ TF-IDF 失败: {e}\n")
    
    # 测试 ChromaDB 后端
    try:
        print("📊 测试 ChromaDB 后端:")
        chroma_store = create_rag_store(backend="chromadb", collection_name="test_chroma")
        chroma_store.add_documents(documents)
        results = chroma_store.search(query, top_k=2)
        print(f"  找到 {len(results)} 条结果")
        for r in results:
            print(f"    相似度: {r['similarity']:.3f}")
        print()
    except Exception as e:
        print(f"  ⚠️ ChromaDB 不可用: {e}\n")
        print("  提示：安装 chromadb 以使用此功能: pip install chromadb\n")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("RAG 功能完整示例")
    print("=" * 60 + "\n")
    
    # 运行所有示例
    example_basic_rag()
    print("\n")
    
    example_chunking()
    print("\n")
    
    example_metadata()
    print("\n")
    
    example_ai_integration()
    print("\n")
    
    example_document_management()
    print("\n")
    
    example_backend_comparison()
    
    print("=" * 60)
    print("所有示例运行完成")
    print("=" * 60)

