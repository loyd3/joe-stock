#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 整合辅助模块
提供便捷的整合函数，用于在现有代码中快速添加 Supermemory 支持
"""

import logging
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)

# 尝试导入 Supermemory 存储
try:
    from joestock.lib.storage.supermemory_store import get_supermemory_store
    from joestock.lib.storage.hybrid_store import HybridStore
    SUPERMEMORY_AVAILABLE = True
except ImportError:
    SUPERMEMORY_AVAILABLE = False
    logger.warning("⚠️ Supermemory 存储不可用")


def save_analysis_with_supermemory(
    code: str,
    name: str,
    analysis_result: Dict[str, Any],
    llm_provider: Optional[str] = None,
    llm_model: Optional[str] = None,
    **kwargs
) -> bool:
    """
    保存分析结果到 Supermemory（辅助函数）
    
    Args:
        code: 股票代码
        name: 股票名称
        analysis_result: 分析结果字典
        llm_provider: LLM提供商
        llm_model: LLM模型
        **kwargs: 其他参数
    
    Returns:
        是否成功保存
    """
    # 检查配置
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        if not SupermemoryConfig.should_save_analysis():
            return False
    except ImportError:
        pass  # 如果配置模块不存在，继续执行
    
    if not SUPERMEMORY_AVAILABLE:
        return False
    
    try:
        store = get_supermemory_store()
        if not store:
            return False
        
        # 构建分析内容
        analysis_content = _format_analysis_content(analysis_result, name)
        
        # 保存到 Supermemory
        memory_id = store.save_stock_analysis(
            symbol=code,
            analysis_content=analysis_content,
            analysis_type="ai_analysis",
            llm_provider=llm_provider,
            llm_model=llm_model,
            metadata={
                "stock_name": name,
                **kwargs
            }
        )
        
        return memory_id is not None
        
    except Exception as e:
        logger.error(f"保存分析结果到 Supermemory 失败: {code} - {str(e)}")
        return False


def save_news_with_supermemory(
    stock_code: str,
    news_list: List[Dict[str, Any]],
    news_source: str = "default"
) -> int:
    """
    保存新闻到 Supermemory（辅助函数）
    
    Args:
        stock_code: 股票代码
        news_list: 新闻列表
        news_source: 新闻来源
    
    Returns:
        成功保存的新闻数量
    """
    # 检查配置
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        if not SupermemoryConfig.should_save_news():
            return 0
    except ImportError:
        pass
    
    if not SUPERMEMORY_AVAILABLE:
        return 0
    
    if not news_list:
        return 0
    
    try:
        store = get_supermemory_store()
        if not store:
            return 0
        
        saved_count = 0
        for news in news_list:
            try:
                # 构建新闻内容
                news_content = {
                    "title": news.get('title', ''),
                    "content": news.get('content', ''),
                    "url": news.get('url', ''),
                    "source": news.get('source', news_source),
                    "publish_time": str(news.get('publish_time', '')),
                    "sentiment": news.get('sentiment', ''),
                    "importance": news.get('importance', 0)
                }
                
                # 保存到 Supermemory
                memory_id = store.save_news(
                    symbol=stock_code,
                    news_content=news_content,
                    news_source=news_source,
                    metadata={
                        "sentiment": news.get('sentiment'),
                        "importance": news.get('importance', 0)
                    }
                )
                
                if memory_id:
                    saved_count += 1
                    
            except Exception as e:
                logger.debug(f"保存单条新闻到 Supermemory 失败: {str(e)}")
                continue
        
        if saved_count > 0:
            logger.info(f"已保存 {saved_count} 条新闻到 Supermemory: {stock_code}")
        
        return saved_count
        
    except Exception as e:
        logger.error(f"保存新闻到 Supermemory 失败: {stock_code} - {str(e)}")
        return 0


def save_stock_data_with_supermemory(
    code: str,
    data: Any,
    data_type: str = "stock_data",
    **metadata
) -> bool:
    """
    保存股票数据到 Supermemory（辅助函数）
    
    Args:
        code: 股票代码
        data: 股票数据（DataFrame、字典或字符串）
        data_type: 数据类型
        **metadata: 额外的元数据
    
    Returns:
        是否成功保存
    """
    # 检查配置
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        if not SupermemoryConfig.should_save_stock_data():
            return False
    except ImportError:
        pass
    
    if not SUPERMEMORY_AVAILABLE:
        return False
    
    try:
        store = get_supermemory_store()
        if not store:
            return False
        
        memory_id = store.save_stock_data(
            symbol=code,
            data=data,
            data_type=data_type,
            metadata=metadata
        )
        
        return memory_id is not None
        
    except Exception as e:
        logger.error(f"保存股票数据到 Supermemory 失败: {code} ({data_type}) - {str(e)}")
        return False


def get_stock_context_for_ai(
    code: str,
    query: Optional[str] = None,
    limit: Optional[int] = None
) -> str:
    """
    获取股票上下文信息（用于AI分析）
    
    Args:
        code: 股票代码
        query: 查询内容（可选）
        limit: 结果数量限制（可选，默认从配置读取）
    
    Returns:
        格式化的上下文字符串
    """
    # 检查配置
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        if not SupermemoryConfig.should_retrieve_context():
            return ""
        if limit is None:
            limit = SupermemoryConfig.get_context_limit()
    except ImportError:
        if limit is None:
            limit = 5
    
    if not SUPERMEMORY_AVAILABLE:
        return ""
    
    try:
        store = get_supermemory_store()
        if not store:
            return ""
        
        context = store.get_stock_context(
            symbol=code,
            query=query or f"{code} 股票的技术指标、基本面和投资建议",
            limit=limit
        )
        
        return context
        
    except Exception as e:
        logger.error(f"获取股票上下文失败: {code} - {str(e)}")
        return ""


def _format_analysis_content(analysis_result: Dict[str, Any], stock_name: str) -> str:
    """
    格式化分析结果为文本内容
    
    Args:
        analysis_result: 分析结果字典
        stock_name: 股票名称
    
    Returns:
        格式化的文本内容
    """
    parts = []
    
    # 基本信息
    parts.append(f"股票代码: {analysis_result.get('code', '')}")
    parts.append(f"股票名称: {stock_name}")
    parts.append(f"分析日期: {analysis_result.get('date', '')}")
    parts.append("")
    
    # 决策信息
    decision = analysis_result.get('decision', {})
    if decision:
        parts.append("## 投资决策")
        parts.append(f"建议: {decision.get('action', '')}")
        parts.append(f"置信度: {decision.get('confidence', 0):.2%}")
        parts.append(f"推理: {decision.get('reasoning', '')}")
        parts.append("")
    
    # 状态信息
    state = analysis_result.get('state', {})
    if state:
        # 市场报告
        if 'market_report' in state:
            parts.append("## 市场报告")
            parts.append(str(state.get('market_report', '')))
            parts.append("")
        
        # 技术分析
        if 'technical_analysis' in state:
            parts.append("## 技术分析")
            parts.append(str(state.get('technical_analysis', '')))
            parts.append("")
        
        # 基本面分析
        if 'fundamental_analysis' in state:
            parts.append("## 基本面分析")
            parts.append(str(state.get('fundamental_analysis', '')))
            parts.append("")
        
        # 风险评估
        if 'risk_assessment' in state:
            parts.append("## 风险评估")
            parts.append(str(state.get('risk_assessment', '')))
            parts.append("")
        
        # 投资计划
        if 'plans' in state:
            plans = state.get('plans', {})
            if plans:
                parts.append("## 投资计划")
                parts.append(json.dumps(plans, ensure_ascii=False, indent=2))
                parts.append("")
    
    # 如果没有格式化内容，使用原始JSON
    if len(parts) <= 4:  # 只有基本信息
        parts.append("## 完整分析结果")
        parts.append(json.dumps(analysis_result, ensure_ascii=False, indent=2, default=str))
    
    return "\n".join(parts)


def search_memories_for_stock(
    code: str,
    query: str,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    搜索股票相关记忆
    
    Args:
        code: 股票代码
        query: 搜索查询
        limit: 结果数量限制
    
    Returns:
        搜索结果列表
    """
    if not SUPERMEMORY_AVAILABLE:
        return []
    
    try:
        store = get_supermemory_store()
        if not store:
            return []
        
        results = store.search_memories(
            query=query,
            symbol=code,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"搜索记忆失败: {code} - {str(e)}")
        return []
