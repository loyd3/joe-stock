#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 存储适配器
将 Supermemory 功能整合到 joe-stock 的存储流程中
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List, Union
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)

# 尝试导入 Supermemory SDK
try:
    from supermemory import Supermemory
    SUPERMEMORY_AVAILABLE = True
except ImportError:
    SUPERMEMORY_AVAILABLE = False
    logger.warning("⚠️ supermemory 未安装，Supermemory存储功能不可用。请运行: pip install supermemory")


class SupermemoryStore:
    """Supermemory 存储适配器类
    
    提供与 joe-stock 现有存储接口兼容的 Supermemory 存储实现
    支持股票数据、新闻、分析结果等的语义存储和检索
    """
    
    def __init__(self, 
                 api_key: Optional[str] = None,
                 base_url: Optional[str] = None,
                 default_container_tag: str = "joe-stock",
                 use_local_service: bool = False):
        """
        初始化 Supermemory 存储适配器
        
        Args:
            api_key: Supermemory API Key，默认从环境变量获取（本地服务时可选）
            base_url: Supermemory API 基础URL，可选（本地服务时建议设置为本地地址）
            default_container_tag: 默认容器标签
            use_local_service: 是否使用本地服务（本地服务不需要 API key）
        """
        if not SUPERMEMORY_AVAILABLE:
            raise ImportError("supermemory 包未安装，请运行: pip install supermemory")
        
        self.use_local_service = use_local_service or os.getenv("SUPERMEMORY_USE_LOCAL", "false").lower() == "true"
        
        # 本地服务不需要 API key
        if not self.use_local_service:
            self.api_key = api_key or os.getenv("SUPERMEMORY_API_KEY")
            if not self.api_key:
                raise ValueError("SUPERMEMORY_API_KEY 未设置，请设置环境变量或传入 api_key 参数。如果是本地服务，请设置 SUPERMEMORY_USE_LOCAL=true")
        else:
            # 本地服务，API key 可选
            self.api_key = api_key or os.getenv("SUPERMEMORY_API_KEY", "")
            logger.info("使用本地 Supermemory 服务，API key 可选")
        
        self.default_container_tag = default_container_tag
        
        # 构建客户端配置
        client_config = {}
        if self.api_key:
            client_config["api_key"] = self.api_key
        
        # 本地服务时，使用本地 URL
        if self.use_local_service:
            # 优先使用配置的 base_url，否则使用环境变量，最后使用默认本地地址
            local_base_url = base_url or os.getenv("SUPERMEMORY_BASE_URL") or os.getenv("SUPERMEMORY_LOCAL_URL") or "http://localhost:8787"
            client_config["base_url"] = local_base_url
            logger.info(f"使用本地 Supermemory 服务: {local_base_url}")
        elif base_url:
            client_config["base_url"] = base_url
        
        # 创建客户端
        self.client = Supermemory(**client_config)
        
        service_type = "本地服务" if self.use_local_service else "云端服务"
        logger.info(f"✅ Supermemory 存储适配器初始化成功 ({service_type}, container: {default_container_tag})")
    
    def save_stock_data(self, 
                       symbol: str, 
                       data: Union[pd.DataFrame, Dict, str],
                       data_type: str = "stock_data",
                       metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        保存股票数据到 Supermemory
        
        Args:
            symbol: 股票代码
            data: 股票数据，可以是 DataFrame、字典或字符串
            data_type: 数据类型（stock_data, indicators, kline_pattern, strategy等）
            metadata: 额外的元数据
        
        Returns:
            保存的记忆ID，失败返回None
        """
        try:
            # 转换数据为字符串格式
            if isinstance(data, pd.DataFrame):
                content = data.to_json(orient='records', date_format='iso')
            elif isinstance(data, dict):
                content = json.dumps(data, ensure_ascii=False, default=str)
            elif isinstance(data, str):
                content = data
            else:
                content = str(data)
            
            # 构建容器标签
            container_tag = f"{self.default_container_tag}-{symbol}-{data_type}"
            
            # 构建元数据
            memory_metadata = {
                "symbol": symbol,
                "data_type": data_type,
                "saved_at": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            # 保存到 Supermemory
            response = self.client.memories.add(
                content=content,
                container_tag=container_tag,
                metadata=memory_metadata
            )
            
            logger.info(f"✅ 股票数据已保存到 Supermemory: {symbol} ({data_type}), ID: {response.id}")
            return response.id
            
        except Exception as e:
            logger.error(f"❌ 保存股票数据到 Supermemory 失败: {symbol} ({data_type}) - {str(e)}")
            return None
    
    def save_stock_analysis(self,
                           symbol: str,
                           analysis_content: str,
                           analysis_type: str = "ai_analysis",
                           llm_provider: Optional[str] = None,
                           llm_model: Optional[str] = None,
                           metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        保存股票分析结果到 Supermemory
        
        Args:
            symbol: 股票代码
            analysis_content: 分析内容
            analysis_type: 分析类型（ai_analysis, technical_analysis, fundamental_analysis等）
            llm_provider: LLM提供商
            llm_model: LLM模型
            metadata: 额外的元数据
        
        Returns:
            保存的记忆ID，失败返回None
        """
        try:
            container_tag = f"{self.default_container_tag}-{symbol}-analysis"
            
            memory_metadata = {
                "symbol": symbol,
                "analysis_type": analysis_type,
                "saved_at": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            if llm_provider:
                memory_metadata["llm_provider"] = llm_provider
            if llm_model:
                memory_metadata["llm_model"] = llm_model
            
            response = self.client.memories.add(
                content=analysis_content,
                container_tag=container_tag,
                metadata=memory_metadata
            )
            
            logger.info(f"✅ 股票分析已保存到 Supermemory: {symbol} ({analysis_type}), ID: {response.id}")
            return response.id
            
        except Exception as e:
            logger.error(f"❌ 保存股票分析到 Supermemory 失败: {symbol} ({analysis_type}) - {str(e)}")
            return None
    
    def save_news(self,
                 symbol: Optional[str],
                 news_content: Union[str, Dict, List],
                 news_source: str = "default",
                 metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        保存新闻数据到 Supermemory
        
        Args:
            symbol: 股票代码（可选）
            news_content: 新闻内容
            news_source: 新闻来源
            metadata: 额外的元数据
        
        Returns:
            保存的记忆ID，失败返回None
        """
        try:
            # 转换新闻内容为字符串
            if isinstance(news_content, (dict, list)):
                content = json.dumps(news_content, ensure_ascii=False, default=str)
            else:
                content = str(news_content)
            
            # 构建容器标签
            if symbol:
                container_tag = f"{self.default_container_tag}-{symbol}-news"
            else:
                container_tag = f"{self.default_container_tag}-news"
            
            memory_metadata = {
                "news_source": news_source,
                "saved_at": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            if symbol:
                memory_metadata["symbol"] = symbol
            
            response = self.client.memories.add(
                content=content,
                container_tag=container_tag,
                metadata=memory_metadata
            )
            
            logger.info(f"✅ 新闻已保存到 Supermemory: {symbol or 'general'} ({news_source}), ID: {response.id}")
            return response.id
            
        except Exception as e:
            logger.error(f"❌ 保存新闻到 Supermemory 失败: {symbol or 'general'} ({news_source}) - {str(e)}")
            return None
    
    def save_strategy_result(self,
                            symbol: str,
                            strategy_name: str,
                            strategy_result: Union[Dict, str],
                            metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        保存策略选股结果到 Supermemory
        
        Args:
            symbol: 股票代码
            strategy_name: 策略名称
            strategy_result: 策略结果
            metadata: 额外的元数据
        
        Returns:
            保存的记忆ID，失败返回None
        """
        try:
            if isinstance(strategy_result, dict):
                content = json.dumps(strategy_result, ensure_ascii=False, default=str)
            else:
                content = str(strategy_result)
            
            container_tag = f"{self.default_container_tag}-{symbol}-strategy"
            
            memory_metadata = {
                "symbol": symbol,
                "strategy_name": strategy_name,
                "saved_at": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            response = self.client.memories.add(
                content=content,
                container_tag=container_tag,
                metadata=memory_metadata
            )
            
            logger.info(f"✅ 策略结果已保存到 Supermemory: {symbol} ({strategy_name}), ID: {response.id}")
            return response.id
            
        except Exception as e:
            logger.error(f"❌ 保存策略结果到 Supermemory 失败: {symbol} ({strategy_name}) - {str(e)}")
            return None
    
    def search_memories(self,
                       query: str,
                       symbol: Optional[str] = None,
                       data_type: Optional[str] = None,
                       limit: int = 10,
                       container_tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        搜索记忆
        
        Args:
            query: 搜索查询
            symbol: 股票代码（可选，用于过滤）
            data_type: 数据类型（可选，用于过滤）
            limit: 返回结果数量限制
            container_tags: 自定义容器标签列表
        
        Returns:
            搜索结果列表
        """
        try:
            # 构建容器标签
            if container_tags:
                tags = container_tags
            elif symbol and data_type:
                tags = [f"{self.default_container_tag}-{symbol}-{data_type}"]
            elif symbol:
                tags = [f"{self.default_container_tag}-{symbol}"]
            else:
                tags = [self.default_container_tag]
            
            # 执行搜索
            results = self.client.search.memories(
                q=query,
                limit=limit,
                container_tags=tags
            )
            
            # 转换为标准格式
            formatted_results = []
            for result in results.results:
                formatted_results.append({
                    "id": result.id,
                    "memory": result.memory,
                    "similarity": result.similarity,
                    "metadata": result.metadata or {},
                    "updated_at": result.updated_at
                })
            
            logger.info(f"✅ 搜索记忆完成: 查询='{query}', 找到 {len(formatted_results)} 条结果")
            return formatted_results
            
        except Exception as e:
            logger.error(f"❌ 搜索记忆失败: {str(e)}")
            return []
    
    def get_stock_context(self,
                         symbol: str,
                         query: Optional[str] = None,
                         limit: int = 5) -> str:
        """
        获取股票上下文信息（用于AI分析）
        
        Args:
            symbol: 股票代码
            query: 查询内容（可选）
            limit: 返回结果数量限制
        
        Returns:
            格式化的上下文字符串
        """
        try:
            if query:
                results = self.search_memories(
                    query=query,
                    symbol=symbol,
                    limit=limit
                )
            else:
                # 如果没有查询，获取最新的记忆
                results = self.search_memories(
                    query=f"{symbol} 股票",
                    symbol=symbol,
                    limit=limit
                )
            
            if not results:
                return f"未找到关于 {symbol} 的相关记忆。"
            
            # 格式化上下文
            context_parts = [f"关于 {symbol} 的相关信息：\n"]
            for i, result in enumerate(results, 1):
                context_parts.append(
                    f"[{i}] {result['memory']}\n"
                    f"   相似度: {result['similarity']:.2%}\n"
                    f"   更新时间: {result['updated_at']}\n"
                )
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"❌ 获取股票上下文失败: {symbol} - {str(e)}")
            return f"获取 {symbol} 上下文时出错: {str(e)}"
    
    def batch_save(self,
                  items: List[Dict[str, Any]],
                  save_func: callable) -> List[Optional[str]]:
        """
        批量保存数据
        
        Args:
            items: 要保存的数据项列表
            save_func: 保存函数
        
        Returns:
            保存结果ID列表
        """
        results = []
        for item in items:
            try:
                result_id = save_func(**item)
                results.append(result_id)
            except Exception as e:
                logger.error(f"❌ 批量保存失败: {str(e)}")
                results.append(None)
        
        success_count = sum(1 for r in results if r is not None)
        logger.info(f"✅ 批量保存完成: {success_count}/{len(items)} 成功")
        return results


# 全局实例（延迟初始化）
_global_supermemory_store: Optional[SupermemoryStore] = None


def get_supermemory_store() -> Optional[SupermemoryStore]:
    """
    获取全局 Supermemory 存储实例（单例模式）
    
    Returns:
        SupermemoryStore 实例，如果未配置或未启用则返回 None
    """
    global _global_supermemory_store
    
    # 使用通用模块检查是否启用
    try:
        from joestock.lib.storage._supermemory_common import is_supermemory_enabled, get_local_service_config
        if not is_supermemory_enabled():
            return None
        
        # 获取本地服务配置
        use_local, local_base_url = get_local_service_config()
    except ImportError:
        # 如果通用模块不可用，回退到原有逻辑
        try:
            from joestock.lib.storage.supermemory_config import SupermemoryConfig
            if not SupermemoryConfig.is_enabled():
                return None
            use_local = SupermemoryConfig.use_local_service()
            local_base_url = SupermemoryConfig.get_local_base_url() if use_local else None
        except ImportError:
            # 如果配置模块也不可用，从环境变量读取
            if os.getenv("SUPERMEMORY_ENABLED", "false").lower() != "true":
                return None
            use_local = os.getenv("SUPERMEMORY_USE_LOCAL", "false").lower() == "true"
            local_base_url = os.getenv("SUPERMEMORY_LOCAL_URL") or os.getenv("SUPERMEMORY_BASE_URL") or "http://localhost:8787" if use_local else None
    
    if _global_supermemory_store is None:
        try:
            _global_supermemory_store = SupermemoryStore(
                use_local_service=use_local,
                base_url=local_base_url if use_local else None
            )
        except (ImportError, ValueError) as e:
            logger.warning(f"⚠️ Supermemory 存储未初始化: {str(e)}")
            return None
    
    return _global_supermemory_store


def init_supermemory_store(api_key: Optional[str] = None,
                          base_url: Optional[str] = None,
                          default_container_tag: str = "joe-stock",
                          use_local_service: bool = False) -> SupermemoryStore:
    """
    初始化全局 Supermemory 存储实例
    
    Args:
        api_key: Supermemory API Key（本地服务时可选）
        base_url: Supermemory API 基础URL（本地服务时建议设置为本地地址）
        default_container_tag: 默认容器标签
        use_local_service: 是否使用本地服务（本地服务不需要 API key）
    
    Returns:
        SupermemoryStore 实例
    """
    global _global_supermemory_store
    
    _global_supermemory_store = SupermemoryStore(
        api_key=api_key,
        base_url=base_url,
        default_container_tag=default_container_tag,
        use_local_service=use_local_service
    )
    
    return _global_supermemory_store
