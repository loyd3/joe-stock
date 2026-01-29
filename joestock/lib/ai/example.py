#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 模块使用示例
"""

from joestock.lib.ai import (
    ai_analyze, DeepSeekClient, OllamaClient, QwenClient,
    create_rag_store, enhance_prompt_with_rag, chunk_documents,
    search_web, get_available_engines, get_recommended_engine
)

def example_ai_analyze():
    """示例：使用通用 AI 分析接口"""
    print("=" * 50)
    print("示例1: 使用通用 AI 分析接口")
    print("=" * 50)
    
    data = "股票代码,价格,涨跌幅\n600519,100.5,2.5%\n000001,15.3,-1.2%"
    prompt = "分析这些股票的价格趋势"
    
    try:
        # 使用 DeepSeek（默认，需要 API Key，从数据库读取）
        result = ai_analyze(data, prompt, provider="deepseek")
        print(f"DeepSeek 分析结果:\n{result}\n")
    except Exception as e:
        print(f"DeepSeek 分析失败: {e}\n")
    
    # 使用 Qwen（需要 API Key）
    # result = ai_analyze(data, prompt, provider="qwen")
    
    # 使用 Ollama（需要本地部署）
    # result = ai_analyze(data, prompt, provider="ollama")


def example_direct_client():
    """示例：直接使用客户端"""
    print("=" * 50)
    print("示例2: 直接使用客户端")
    print("=" * 50)
    
    # DeepSeek 客户端（默认，从数据库读取配置）
    try:
        client = DeepSeekClient()  # 配置从数据库读取
        response = client.chat_completion(
            messages=[
                {"role": "user", "content": "分析股票市场"}
            ]
        )
        if isinstance(response, dict) and "choices" in response:
            content = response["choices"][0]["message"]["content"]
            print(f"DeepSeek 响应:\n{content}\n")
        else:
            print(f"DeepSeek 响应: {response}\n")
    except Exception as e:
        print(f"DeepSeek 调用失败: {e}\n")
    
    # Qwen 客户端
    try:
        client = QwenClient()  # 配置从数据库读取
        response = client.chat_completion(
            messages=[
                {"role": "user", "content": "分析股票市场"}
            ]
        )
        if isinstance(response, dict) and "output" in response:
            content = response["output"]["choices"][0]["message"]["content"]
            print(f"Qwen 响应:\n{content}\n")
        else:
            print(f"Qwen 响应: {response}\n")
    except Exception as e:
        print(f"Qwen 调用失败: {e}\n")
    
    # Ollama 客户端（需要本地部署）
    try:
        client = OllamaClient(model="qwen3:30b")
        result = client.infer("分析股票数据")
        print(f"Ollama 响应: {result}\n")
    except Exception as e:
        print(f"Ollama 调用失败: {e}\n")


def example_rag():
    """示例：使用 RAG 工具"""
    print("=" * 50)
    print("示例3: 使用 RAG 工具")
    print("=" * 50)
    
    # 创建 RAG 存储（自动选择最佳后端）
    try:
        rag_store = create_rag_store(backend="auto", collection_name="example_rag")
        print(f"✅ 创建 RAG 存储成功，类型: {rag_store.__class__.__name__}\n")
    except Exception as e:
        print(f"❌ 创建 RAG 存储失败: {e}\n")
        return
    
    # 添加文档
    documents = [
        "股票A是一家科技公司，主要业务是软件开发。公司成立于2010年，专注于人工智能和云计算领域。",
        "股票B是一家制造业公司，主要生产电子产品。公司拥有完整的产业链，从设计到制造都有涉及。",
        "股票C是一家金融公司，主要提供银行服务。公司在中国市场有很强的竞争力，客户遍布全国。",
        "科技行业近年来发展迅速，人工智能、云计算、大数据等技术不断突破，为相关公司带来巨大机遇。",
        "制造业面临转型升级压力，需要向智能制造、绿色制造方向发展，提升产品竞争力。"
    ]
    
    # 如果文档较长，可以先分块
    chunked_docs = chunk_documents(documents, chunk_size=100, chunk_overlap=20)
    print(f"📄 原始文档数: {len(documents)}, 分块后: {len(chunked_docs)}")
    
    rag_store.add_documents(chunked_docs)
    print(f"✅ 已添加 {len(chunked_docs)} 个文档到 RAG 存储\n")
    
    # 搜索相关文档
    query = "科技公司"
    results = rag_store.search(query, top_k=3)
    print(f"🔍 搜索 '{query}' 的结果:")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. 相似度: {result['similarity']:.3f}")
        print(f"   文档: {result['document'][:100]}...")
        if 'source' in result:
            print(f"   来源: {result['source']}")
    print()
    
    # 增强提示词
    enhanced = enhance_prompt_with_rag(
        query="分析科技公司的投资价值",
        rag_store=rag_store,
        top_k=2
    )
    print(f"📝 增强后的提示词:\n{enhanced[:300]}...\n")
    
    # 显示统计信息
    print(f"📊 RAG 存储统计:")
    print(f"   文档数量: {rag_store.get_document_count()}")
    print(f"   存储类型: {rag_store.__class__.__name__}\n")


def example_web_search():
    """示例：使用优化的网络搜索"""
    print("=" * 50)
    print("示例4: 使用优化的网络搜索")
    print("=" * 50)
    
    # 显示可用的搜索引擎
    available = get_available_engines()
    recommended = get_recommended_engine()
    print(f"可用的搜索引擎: {', '.join(available)}")
    print(f"推荐使用: {recommended} (多引擎并行搜索)\n")
    
    # 示例1：多引擎并行搜索（推荐）
    print("=" * 50)
    print("示例1: 多引擎并行搜索（推荐）")
    print("=" * 50)
    try:
        results = search_web("股票分析", engine="multi", num_results=5)
        print(f"✅ 多引擎搜索完成")
        
        if "items" in results and len(results["items"]) > 0:
            print(f"找到 {len(results['items'])} 条结果（已去重）")
            if "total_found" in results:
                print(f"去重前总数: {results['total_found']}")
            if "engines_used" in results:
                print(f"使用的引擎: {', '.join(results['engines_used'])}")
            
            print("\n搜索结果:")
            for i, item in enumerate(results["items"][:3], 1):
                print(f"\n{i}. {item.get('title', '无标题')}")
                print(f"   摘要: {item.get('snippet', '无摘要')[:100]}")
                print(f"   链接: {item.get('link', '无链接')}")
                if "source_engine" in item:
                    print(f"   来源: {item['source_engine']}")
        elif "error" in results:
            print(f"❌ 搜索错误: {results['error']}")
        print()
    except Exception as e:
        print(f"❌ 多引擎搜索异常: {e}\n")
    
    # 示例2：单引擎搜索（带缓存）
    print("=" * 50)
    print("示例2: 单引擎搜索（带缓存）")
    print("=" * 50)
    try:
        # 第一次搜索（会缓存）
        print("第一次搜索（会缓存）...")
        results1 = search_web("股票投资", engine="duckduckgo", use_cache=True)
        
        # 第二次搜索（使用缓存）
        print("第二次搜索（使用缓存）...")
        results2 = search_web("股票投资", engine="duckduckgo", use_cache=True)
        
        if "items" in results1 and len(results1["items"]) > 0:
            print(f"✅ 找到 {len(results1['items'])} 条结果")
    except Exception as e:
        print(f"❌ 搜索异常: {e}\n")
    
    # 示例3：指定结果数量
    print("=" * 50)
    print("示例3: 指定结果数量")
    print("=" * 50)
    try:
        results = search_web("股票分析", engine="duckduckgo", num_results=10)
        if "items" in results:
            print(f"✅ 返回 {len(results['items'])} 条结果（请求10条）")
    except Exception as e:
        print(f"❌ 搜索异常: {e}\n")


if __name__ == "__main__":
    print("\nAI 模块使用示例\n")
    
    # 运行示例
    # example_ai_analyze()
    # example_direct_client()
    example_rag()
    # example_web_search()
    
    print("=" * 50)
    print("示例运行完成")
    print("=" * 50)
