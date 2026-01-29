#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务情况记忆系统

使用 ChromaDB 存储和检索历史财务情况和投资建议
迁移自 tradingagents，使用 aianalysis 的配置管理器
"""

import chromadb
from chromadb.config import Settings
from openai import OpenAI
import os
import threading
from typing import Dict, Optional, List, Tuple, Any

import logging
logger = logging.getLogger(__name__)

# 抑制ChromaDB的telemetry错误（这些错误不影响功能，只是日志噪音）
chromadb_logger = logging.getLogger('chromadb.telemetry.product.posthog')
chromadb_logger.setLevel(logging.CRITICAL)  # 只显示CRITICAL级别，忽略ERROR

# 导入 aianalysis 的配置管理器
from joestock.lib.ai.config_manager import AIConfigManager


class ChromaDBManager:
    """单例ChromaDB管理器，避免并发创建集合的冲突"""

    _instance = None
    _lock = threading.Lock()
    _collections: Dict[str, any] = {}
    _client = None

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(ChromaDBManager, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            try:
                # 使用标准配置，禁用telemetry以避免错误
                # 注意：某些ChromaDB版本可能有telemetry相关的bug，但不影响功能
                try:
                    settings = Settings(
                        allow_reset=True,
                        anonymized_telemetry=False,
                        is_persistent=False
                    )
                    self._client = chromadb.Client(settings)
                except Exception as settings_error:
                    # 如果Settings初始化失败，尝试使用最简配置
                    logger.debug(f"[ChromaDB] Settings配置失败: {settings_error}，使用默认配置")
                    try:
                        self._client = chromadb.Client()
                    except Exception as simple_error:
                        # 如果最简配置也失败，尝试使用环境变量禁用telemetry
                        import os
                        os.environ['ANONYMIZED_TELEMETRY'] = 'False'
                        self._client = chromadb.Client()
                
                logger.info(f"📚 [ChromaDB] 初始化完成")
                self._initialized = True
            except Exception as e:
                logger.error(f"❌ [ChromaDB] 初始化失败: {e}")
                # 使用最简单的配置作为备用
                try:
                    self._client = chromadb.Client()
                    logger.info(f"📚 [ChromaDB] 使用最简配置初始化完成")
                except Exception as backup_error:
                    logger.error(f"❌ [ChromaDB] 最简配置也失败: {backup_error}")
                    self._client = None
                self._initialized = True

    def get_or_create_collection(self, name: str):
        """线程安全地获取或创建集合"""
        if self._client is None:
            raise RuntimeError("ChromaDB客户端未初始化")
            
        with self._lock:
            if name in self._collections:
                logger.debug(f"📚 [ChromaDB] 使用缓存集合: {name}")
                return self._collections[name]

            try:
                # 尝试获取现有集合
                collection = self._client.get_collection(name=name)
                logger.info(f"📚 [ChromaDB] 获取现有集合: {name}")
            except Exception:
                try:
                    # 创建新集合
                    collection = self._client.create_collection(name=name)
                    logger.info(f"📚 [ChromaDB] 创建新集合: {name}")
                except Exception as e:
                    # 可能是并发创建，再次尝试获取
                    try:
                        collection = self._client.get_collection(name=name)
                        logger.info(f"📚 [ChromaDB] 并发创建后获取集合: {name}")
                    except Exception as final_error:
                        logger.error(f"❌ [ChromaDB] 集合操作失败: {name}, 错误: {final_error}")
                        raise final_error

            # 缓存集合
            self._collections[name] = collection
            return collection


class FinancialSituationMemory:
    """财务情况记忆系统，用于存储和检索历史财务情况和投资建议"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        """
        初始化财务情况记忆系统
        
        Args:
            name: 记忆集合名称
            config: 配置字典，包含 llm_provider 等信息
        """
        self.config = config
        self.llm_provider = config.get("llm_provider", "dashscope").lower()

        # 配置向量缓存的长度限制
        self.max_embedding_length = int(os.getenv('MAX_EMBEDDING_CONTENT_LENGTH', '50000'))
        self.enable_embedding_length_check = os.getenv('ENABLE_EMBEDDING_LENGTH_CHECK', 'true').lower() == 'true'
        
        # 初始化降级选项标志
        self.fallback_available = False
        
        # 根据LLM提供商选择嵌入模型和客户端
        self._init_embedding_client()
        
        # 使用单例ChromaDB管理器
        self.chroma_manager = ChromaDBManager()
        self.situation_collection = self.chroma_manager.get_or_create_collection(name)
    
    def _init_embedding_client(self):
        """初始化嵌入客户端"""
        if self.llm_provider in ["dashscope", "alibaba", "qwen"]:
            self.embedding = "text-embedding-v3"
            self.client = None  # DashScope不需要OpenAI客户端
            
            # 使用 aianalysis 的配置管理器获取 API key
            dashscope_key = AIConfigManager.get_config(
                provider='dashscope',
                config_key='api_key',
                fallback_to_env=True
            )
            
            if dashscope_key:
                try:
                    import dashscope
                    from dashscope import TextEmbedding
                    dashscope.api_key = dashscope_key
                    logger.info(f"✅ DashScope API密钥已配置，启用记忆功能")
                except ImportError as e:
                    logger.error(f"❌ DashScope包未安装: {e}")
                    self.client = "DISABLED"
                except Exception as e:
                    logger.error(f"❌ DashScope初始化失败: {e}")
                    self.client = "DISABLED"
            else:
                self.client = "DISABLED"
                logger.warning(f"⚠️ 未找到DASHSCOPE_API_KEY，记忆功能已禁用")
        
        elif self.llm_provider == "deepseek":
            # 优先使用阿里百炼嵌入
            dashscope_key = AIConfigManager.get_config(
                provider='dashscope',
                config_key='api_key',
                fallback_to_env=True
            )
            
            if dashscope_key:
                try:
                    import dashscope
                    from dashscope import TextEmbedding
                    dashscope.api_key = dashscope_key
                    self.embedding = "text-embedding-v3"
                    self.client = None
                    logger.info(f"✅ DeepSeek使用阿里百炼嵌入服务，记忆功能已启用")
                except ImportError as e:
                    logger.warning(f"⚠️ DashScope包未安装: {e}，尝试其他嵌入服务")
                    dashscope_key = None
                except Exception as e:
                    logger.warning(f"⚠️ DashScope初始化失败: {e}，尝试其他嵌入服务")
                    dashscope_key = None
            
            # 降级到OpenAI嵌入
            if not dashscope_key:
                self.embedding = "text-embedding-3-small"
                openai_key = AIConfigManager.get_config(
                    provider='openai',
                    config_key='api_key',
                    fallback_to_env=True
                )
                if openai_key:
                    try:
                        backend_url = self.config.get("backend_url", "https://api.openai.com/v1")
                        self.client = OpenAI(api_key=openai_key, base_url=backend_url)
                        logger.info(f"✅ DeepSeek使用OpenAI嵌入服务，记忆功能已启用")
                    except Exception as e:
                        logger.warning(f"⚠️ OpenAI客户端初始化失败: {e}")
                        self.client = "DISABLED"
                        logger.warning(f"⚠️ 未找到可用的嵌入服务，记忆功能已禁用")
                        logger.info(f"💡 提示：可以在配置页面设置API密钥，或设置环境变量：")
                        logger.info(f"   - DASHSCOPE_API_KEY（推荐，阿里百炼嵌入服务）")
                        logger.info(f"   - OPENAI_API_KEY（备用选项）")
                else:
                    self.client = "DISABLED"
                    logger.warning(f"⚠️ 未找到可用的嵌入服务（需要DASHSCOPE_API_KEY或OPENAI_API_KEY），记忆功能已禁用")
                    logger.info(f"💡 提示：可以在配置页面设置API密钥，或设置环境变量：")
                    logger.info(f"   - DASHSCOPE_API_KEY（推荐，阿里百炼嵌入服务）")
                    logger.info(f"   - OPENAI_API_KEY（备用选项）")
        
        elif self.llm_provider == "google":
            # Google AI使用阿里百炼嵌入（如果可用）
            dashscope_key = AIConfigManager.get_config(
                provider='dashscope',
                config_key='api_key',
                fallback_to_env=True
            )
            openai_key = AIConfigManager.get_config(
                provider='openai',
                config_key='api_key',
                fallback_to_env=True
            )
            
            if dashscope_key:
                try:
                    import dashscope
                    from dashscope import TextEmbedding
                    dashscope.api_key = dashscope_key
                    self.embedding = "text-embedding-v3"
                    self.client = None
                    
                    if openai_key:
                        self.fallback_available = True
                        backend_url = self.config.get("backend_url", "https://api.openai.com/v1")
                        self.fallback_client = OpenAI(api_key=openai_key, base_url=backend_url)
                        self.fallback_embedding = "text-embedding-3-small"
                        logger.info(f"💡 Google AI使用阿里百炼嵌入服务（OpenAI作为降级选项）")
                    else:
                        self.fallback_available = False
                        logger.info(f"💡 Google AI使用阿里百炼嵌入服务（无降级选项）")
                except Exception as e:
                    logger.error(f"❌ DashScope初始化失败: {e}")
                    self.client = "DISABLED"
            else:
                self.client = "DISABLED"
                logger.warning(f"⚠️ Google AI未找到DASHSCOPE_API_KEY，记忆功能已禁用")
        
        elif self.llm_provider == "openrouter":
            # OpenRouter支持：优先使用阿里百炼嵌入
            dashscope_key = AIConfigManager.get_config(
                provider='dashscope',
                config_key='api_key',
                fallback_to_env=True
            )
            if dashscope_key:
                try:
                    import dashscope
                    from dashscope import TextEmbedding
                    dashscope.api_key = dashscope_key
                    self.embedding = "text-embedding-v3"
                    self.client = None
                    logger.info(f"💡 OpenRouter使用阿里百炼嵌入服务")
                except Exception as e:
                    logger.error(f"❌ DashScope初始化失败: {e}")
                    self.client = "DISABLED"
            else:
                self.client = "DISABLED"
                logger.warning(f"⚠️ OpenRouter未找到DASHSCOPE_API_KEY，记忆功能已禁用")
        
        elif self.config.get("backend_url") in ("http://localhost:11434/v1", "http://localhost:11435/v1"):
            self.embedding = "nomic-embed-text"
            self.client = OpenAI(base_url=self.config["backend_url"])
        else:
            # 默认使用OpenAI嵌入
            self.embedding = "text-embedding-3-small"
            openai_key = AIConfigManager.get_config(
                provider='openai',
                config_key='api_key',
                fallback_to_env=True
            )
            if openai_key:
                backend_url = self.config.get("backend_url", "https://api.openai.com/v1")
                self.client = OpenAI(api_key=openai_key, base_url=backend_url)
            else:
                self.client = "DISABLED"
                logger.warning(f"⚠️ 未找到OPENAI_API_KEY，记忆功能已禁用")

    def get_embedding(self, text: str) -> List[float]:
        """获取文本的嵌入向量"""
        # 检查记忆功能是否被禁用
        if self.client == "DISABLED":
            # 只在第一次调用时输出警告，避免日志过多
            if not hasattr(self, '_embedding_disabled_warned'):
                logger.warning(f"⚠️ 记忆功能已禁用（未找到可用的嵌入服务），返回空向量")
                logger.info(f"💡 要启用记忆功能，请配置以下API密钥之一：")
                logger.info(f"   - DASHSCOPE_API_KEY（推荐，阿里百炼嵌入服务）")
                logger.info(f"   - OPENAI_API_KEY（备用选项）")
                logger.info(f"   可在配置页面或环境变量中设置")
                self._embedding_disabled_warned = True
            return [0.0] * 1024

        # 验证输入文本
        if not text or not isinstance(text, str) or len(text) == 0:
            logger.warning(f"⚠️ 输入文本为空或无效，返回空向量")
            return [0.0] * 1024

        text_length = len(text)
        
        # 检查是否启用长度限制
        if self.enable_embedding_length_check and text_length > self.max_embedding_length:
            logger.warning(f"⚠️ 文本过长({text_length:,}字符 > {self.max_embedding_length:,}字符)，跳过向量化")
            self._last_text_info = {
                'original_length': text_length,
                'processed_length': 0,
                'was_truncated': False,
                'was_skipped': True,
                'provider': self.llm_provider,
                'strategy': 'length_limit_skip',
                'max_length': self.max_embedding_length
            }
            return [0.0] * 1024
        
        # 记录文本信息
        if text_length > 8192:
            logger.info(f"📝 处理长文本: {text_length}字符，提供商: {self.llm_provider}")
        
        self._last_text_info = {
            'original_length': text_length,
            'processed_length': text_length,
            'was_truncated': False,
            'was_skipped': False,
            'provider': self.llm_provider,
            'strategy': 'no_truncation_with_fallback'
        }

        # 使用DashScope嵌入
        if (self.llm_provider in ["dashscope", "alibaba", "qwen"] or
            (self.llm_provider == "google" and self.client is None) or
            (self.llm_provider == "deepseek" and self.client is None) or
            (self.llm_provider == "openrouter" and self.client is None)):
            try:
                import dashscope
                from dashscope import TextEmbedding

                if not hasattr(dashscope, 'api_key') or not dashscope.api_key:
                    logger.warning(f"⚠️ DashScope API密钥未设置，记忆功能降级")
                    return [0.0] * 1024

                response = TextEmbedding.call(model=self.embedding, input=text)

                if response.status_code == 200:
                    embedding = response.output['embeddings'][0]['embedding']
                    logger.debug(f"✅ DashScope embedding成功，维度: {len(embedding)}")
                    return embedding
                else:
                    error_msg = f"{response.code} - {response.message}"
                    
                    # 检查是否为长度限制错误
                    if any(keyword in error_msg.lower() for keyword in ['length', 'token', 'limit', 'exceed']):
                        logger.warning(f"⚠️ DashScope长度限制: {error_msg}")
                        
                        # 检查是否有降级选项
                        if hasattr(self, 'fallback_available') and self.fallback_available:
                            logger.info(f"💡 尝试使用OpenAI降级处理长文本")
                            try:
                                response = self.fallback_client.embeddings.create(
                                    model=self.fallback_embedding,
                                    input=text
                                )
                                embedding = response.data[0].embedding
                                logger.info(f"✅ OpenAI降级成功，维度: {len(embedding)}")
                                return embedding
                            except Exception as fallback_error:
                                logger.error(f"❌ OpenAI降级失败: {str(fallback_error)}")
                                return [0.0] * 1024
                        else:
                            return [0.0] * 1024
                    else:
                        logger.error(f"❌ DashScope API错误: {error_msg}")
                        return [0.0] * 1024

            except Exception as e:
                error_str = str(e).lower()
                
                if any(keyword in error_str for keyword in ['length', 'token', 'limit', 'exceed', 'too long']):
                    logger.warning(f"⚠️ DashScope长度限制异常: {str(e)}")
                    
                    if hasattr(self, 'fallback_available') and self.fallback_available:
                        logger.info(f"💡 尝试使用OpenAI降级处理长文本")
                        try:
                            response = self.fallback_client.embeddings.create(
                                model=self.fallback_embedding,
                                input=text
                            )
                            embedding = response.data[0].embedding
                            logger.info(f"✅ OpenAI降级成功，维度: {len(embedding)}")
                            return embedding
                        except Exception:
                            return [0.0] * 1024
                    else:
                        return [0.0] * 1024
                else:
                    logger.error(f"❌ DashScope embedding异常: {str(e)}")
                    return [0.0] * 1024
        
        else:
            # 使用OpenAI兼容的嵌入模型
            if self.client is None or self.client == "DISABLED":
                logger.warning(f"⚠️ 嵌入客户端未初始化或已禁用，返回空向量")
                return [0.0] * 1024

            try:
                response = self.client.embeddings.create(
                    model=self.embedding,
                    input=text
                )
                embedding = response.data[0].embedding
                logger.debug(f"✅ {self.llm_provider} embedding成功，维度: {len(embedding)}")
                return embedding

            except Exception as e:
                error_str = str(e).lower()
                length_error_keywords = [
                    'token', 'length', 'too long', 'exceed', 'maximum', 'limit',
                    'context', 'input too large', 'request too large'
                ]
                
                if any(keyword in error_str for keyword in length_error_keywords):
                    logger.warning(f"⚠️ {self.llm_provider}长度限制: {str(e)}")
                else:
                    logger.error(f"❌ {self.llm_provider} embedding异常: {str(e)}")
                
                return [0.0] * 1024

    def get_embedding_config_status(self) -> Dict[str, Any]:
        """获取向量缓存配置状态"""
        return {
            'enabled': self.enable_embedding_length_check,
            'max_embedding_length': self.max_embedding_length,
            'max_embedding_length_formatted': f"{self.max_embedding_length:,}字符",
            'provider': self.llm_provider,
            'client_status': 'DISABLED' if self.client == "DISABLED" else 'ENABLED'
        }

    def get_last_text_info(self) -> Optional[Dict[str, Any]]:
        """获取最后处理的文本信息"""
        return getattr(self, '_last_text_info', None)

    def add_situations(self, situations_and_advice: List[Tuple[str, str]]):
        """
        添加财务情况和对应的建议
        
        Args:
            situations_and_advice: 列表，每个元素是 (situation, recommendation) 元组
        """
        situations = []
        advice = []
        ids = []
        embeddings = []

        offset = self.situation_collection.count()

        for i, (situation, recommendation) in enumerate(situations_and_advice):
            situations.append(situation)
            advice.append(recommendation)
            ids.append(str(offset + i))
            embeddings.append(self.get_embedding(situation))

        self.situation_collection.add(
            documents=situations,
            metadatas=[{"recommendation": rec} for rec in advice],
            embeddings=embeddings,
            ids=ids,
        )

    def get_memories(self, current_situation: str, n_matches: int = 1) -> List[Dict[str, Any]]:
        """
        查找匹配的建议
        
        Args:
            current_situation: 当前财务情况描述
            n_matches: 返回的匹配数量
            
        Returns:
            匹配的记忆列表，每个元素包含 situation, recommendation, similarity, distance
        """
        # 获取当前情况的embedding
        query_embedding = self.get_embedding(current_situation)
        
        # 检查是否为空向量
        if all(x == 0.0 for x in query_embedding):
            logger.debug(f"⚠️ 查询embedding为空向量，返回空结果")
            return []
        
        # 检查是否有足够的数据
        collection_count = self.situation_collection.count()
        if collection_count == 0:
            logger.debug(f"📭 记忆库为空，返回空结果")
            return []
        
        # 调整查询数量
        actual_n_matches = min(n_matches, collection_count)
        
        try:
            # 执行相似度查询
            results = self.situation_collection.query(
                query_embeddings=[query_embedding],
                n_results=actual_n_matches
            )
            
            # 处理查询结果
            memories = []
            if results and 'documents' in results and results['documents']:
                documents = results['documents'][0]
                metadatas = results.get('metadatas', [[]])[0]
                distances = results.get('distances', [[]])[0]
                
                for i, doc in enumerate(documents):
                    metadata = metadatas[i] if i < len(metadatas) else {}
                    distance = distances[i] if i < len(distances) else 1.0
                    
                    memory_item = {
                        'situation': doc,
                        'recommendation': metadata.get('recommendation', ''),
                        'similarity': 1.0 - distance,
                        'distance': distance
                    }
                    memories.append(memory_item)
                
                logger.debug(f"🔍 记忆查询完成，找到{len(memories)}个相关记忆")
            
            return memories
            
        except Exception as e:
            logger.error(f"❌ 记忆查询失败: {str(e)}")
            return []

    def get_cache_info(self) -> Dict[str, Any]:
        """获取缓存相关信息，用于调试和监控"""
        info = {
            'collection_count': self.situation_collection.count(),
            'client_status': 'enabled' if self.client != "DISABLED" else 'disabled',
            'embedding_model': self.embedding,
            'provider': self.llm_provider
        }
        
        if hasattr(self, '_last_text_info'):
            info['last_text_processing'] = self._last_text_info
            
        return info

