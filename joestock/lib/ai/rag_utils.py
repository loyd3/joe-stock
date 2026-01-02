#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG 向量存储工具
支持多种后端：TF-IDF（轻量级）、ChromaDB（专业向量数据库）、Embedding模型
"""

import json
import logging
import numpy as np
import os
from typing import List, Dict, Any, Optional, Union
from abc import ABC, abstractmethod
import hashlib

logger = logging.getLogger(__name__)

# 尝试导入可选依赖
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn 未安装，TF-IDF 功能不可用")

try:
    import jieba
    JIEBA_AVAILABLE = True
except ImportError:
    JIEBA_AVAILABLE = False
    logger.warning("jieba 未安装，中文分词功能不可用")

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("chromadb 未安装，ChromaDB 后端不可用")


class BaseRAGStore(ABC):
    """RAG 存储基类"""
    
    @abstractmethod
    def add_documents(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """添加文档到存储"""
        pass
    
    @abstractmethod
    def search(self, query: str, top_k: int = 3, threshold: float = 0.1) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        pass
    
    @abstractmethod
    def clear(self):
        """清空存储"""
        pass
    
    @abstractmethod
    def get_document_count(self) -> int:
        """获取文档数量"""
        pass


class TfidfRAGStore(BaseRAGStore):
    """基于 TF-IDF 的 RAG 存储（轻量级，适合小规模文档）"""
    
    def __init__(self, collection_name: str = "rag_documents"):
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn 未安装，无法使用 TF-IDF 后端")
        if not JIEBA_AVAILABLE:
            raise ImportError("jieba 未安装，无法进行中文分词")
        
        self.collection_name = collection_name
        self.documents = []
        self.metadata = []
        self.vectorizer = TfidfVectorizer(max_features=5000)  # 限制特征数量以提高性能
        self.vectors = None
        self._is_fitted = False
    
    def add_documents(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """添加文档到向量存储"""
        if metadata and len(metadata) != len(documents):
            raise ValueError("Documents and metadata must have the same length")
        
        self.documents.extend(documents)
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{} for _ in range(len(documents))])
        
        # 重新训练向量器
        self._retrain_vectorizer()
        logger.info(f"✅ [TF-IDF RAG] 已添加 {len(documents)} 个文档，总计 {len(self.documents)} 个")
    
    def _retrain_vectorizer(self):
        """重新训练TF-IDF向量器"""
        if not self.documents:
            return
        
        # 对中文文档进行分词处理
        processed_docs = [" ".join(jieba.cut(doc)) for doc in self.documents]
        self.vectors = self.vectorizer.fit_transform(processed_docs)
        self._is_fitted = True
    
    def search(self, query: str, top_k: int = 3, threshold: float = 0.1) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        if not self._is_fitted or not self.documents:
            return []
        
        # 处理查询文本
        processed_query = " ".join(jieba.cut(query))
        query_vector = self.vectorizer.transform([processed_query])
        
        # 计算相似度
        similarities = cosine_similarity(query_vector, self.vectors).flatten()
        
        # 获取top-k结果
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > threshold:
                results.append({
                    'document': self.documents[idx],
                    'metadata': self.metadata[idx],
                    'similarity': float(similarities[idx]),
                    'index': int(idx)
                })
        
        return results
    
    def clear(self):
        """清空向量存储"""
        self.documents = []
        self.metadata = []
        self.vectors = None
        self._is_fitted = False
        logger.info("✅ [TF-IDF RAG] 已清空存储")
    
    def get_document_count(self) -> int:
        """获取文档数量"""
        return len(self.documents)
    
    def delete_documents(self, indices: List[int]):
        """删除指定索引的文档"""
        if not indices:
            return
        
        # 按索引从大到小排序，避免删除时索引变化
        sorted_indices = sorted(set(indices), reverse=True)
        for idx in sorted_indices:
            if 0 <= idx < len(self.documents):
                del self.documents[idx]
                del self.metadata[idx]
        
        # 重新训练
        if self.documents:
            self._retrain_vectorizer()
        else:
            self.vectors = None
            self._is_fitted = False
        
        logger.info(f"✅ [TF-IDF RAG] 已删除 {len(sorted_indices)} 个文档")


class ChromaDBRAGStore(BaseRAGStore):
    """基于 ChromaDB 的 RAG 存储（专业向量数据库，支持大规模文档）"""
    
    def __init__(
        self,
        collection_name: str = "rag_documents",
        persist_directory: Optional[str] = None,
        embedding_function = None
    ):
        if not CHROMADB_AVAILABLE:
            raise ImportError("chromadb 未安装，无法使用 ChromaDB 后端")
        
        self.collection_name = collection_name
        
        # 设置持久化目录
        if persist_directory is None:
            # 默认存储在项目根目录下的 data/rag_chromadb
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            persist_directory = os.path.join(project_root, "data", "rag_chromadb")
        
        os.makedirs(persist_directory, exist_ok=True)
        
        # 初始化 ChromaDB 客户端
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # 使用自定义 embedding 函数或默认函数
        if embedding_function is None:
            # 使用默认的 embedding 函数（sentence-transformers）
            try:
                from chromadb.utils import embedding_functions
                # 尝试使用中文 embedding 模型
                self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name="paraphrase-multilingual-MiniLM-L12-v2"  # 支持多语言
                )
            except Exception as e:
                logger.warning(f"无法加载 sentence-transformers，使用默认 embedding: {e}")
                self.embedding_function = None
        else:
            self.embedding_function = embedding_function
        
        # 获取或创建集合
        try:
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                embedding_function=self.embedding_function
            )
        except Exception as e:
            logger.error(f"创建 ChromaDB 集合失败: {e}")
            raise
    
    def add_documents(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """添加文档到 ChromaDB"""
        if metadata and len(metadata) != len(documents):
            raise ValueError("Documents and metadata must have the same length")
        
        # 生成文档ID
        ids = []
        metadatas = []
        
        for i, doc in enumerate(documents):
            # 使用文档内容的哈希作为ID（避免重复）
            doc_id = hashlib.md5(doc.encode('utf-8')).hexdigest()
            ids.append(doc_id)
            
            # 准备元数据
            meta = metadata[i] if metadata and i < len(metadata) else {}
            meta['index'] = i
            meta['document_length'] = len(doc)
            metadatas.append(meta)
        
        # 添加到 ChromaDB
        try:
            self.collection.add(
                documents=documents,
                ids=ids,
                metadatas=metadatas
            )
            logger.info(f"✅ [ChromaDB RAG] 已添加 {len(documents)} 个文档")
        except Exception as e:
            logger.error(f"❌ [ChromaDB RAG] 添加文档失败: {e}")
            raise
    
    def search(self, query: str, top_k: int = 3, threshold: float = 0.1) -> List[Dict[str, Any]]:
        """搜索相关文档"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k
            )
            
            # 转换结果格式
            items = []
            if results['documents'] and len(results['documents']) > 0:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0] if results['metadatas'] else [{}] * len(documents)
                distances = results['distances'][0] if results['distances'] else [0.0] * len(documents)
                
                for doc, meta, dist in zip(documents, metadatas, distances):
                    # ChromaDB 使用距离（越小越相似），转换为相似度（越大越相似）
                    similarity = 1.0 / (1.0 + dist) if dist > 0 else 1.0
                    
                    if similarity >= threshold:
                        items.append({
                            'document': doc,
                            'metadata': meta,
                            'similarity': float(similarity),
                            'distance': float(dist)
                        })
            
            return items
        except Exception as e:
            logger.error(f"❌ [ChromaDB RAG] 搜索失败: {e}")
            return []
    
    def clear(self):
        """清空存储"""
        try:
            # 删除集合并重新创建
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_function
            )
            logger.info("✅ [ChromaDB RAG] 已清空存储")
        except Exception as e:
            logger.error(f"❌ [ChromaDB RAG] 清空失败: {e}")
    
    def get_document_count(self) -> int:
        """获取文档数量"""
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"❌ [ChromaDB RAG] 获取文档数量失败: {e}")
            return 0
    
    def delete_documents(self, ids: List[str]):
        """删除指定ID的文档"""
        try:
            self.collection.delete(ids=ids)
            logger.info(f"✅ [ChromaDB RAG] 已删除 {len(ids)} 个文档")
        except Exception as e:
            logger.error(f"❌ [ChromaDB RAG] 删除文档失败: {e}")


class HybridRAGStore(BaseRAGStore):
    """混合 RAG 存储（结合 TF-IDF 和 Embedding）"""
    
    def __init__(
        self,
        collection_name: str = "rag_documents",
        use_chromadb: bool = True,
        use_tfidf: bool = True,
        **kwargs
    ):
        self.collection_name = collection_name
        self.stores = []
        
        if use_chromadb and CHROMADB_AVAILABLE:
            try:
                self.chromadb_store = ChromaDBRAGStore(collection_name=f"{collection_name}_chroma", **kwargs)
                self.stores.append(('chromadb', self.chromadb_store))
            except Exception as e:
                logger.warning(f"ChromaDB 初始化失败，将仅使用 TF-IDF: {e}")
        
        if use_tfidf and SKLEARN_AVAILABLE:
            self.tfidf_store = TfidfRAGStore(collection_name=f"{collection_name}_tfidf")
            self.stores.append(('tfidf', self.tfidf_store))
        
        if not self.stores:
            raise ValueError("至少需要启用一种存储后端（ChromaDB 或 TF-IDF）")
    
    def add_documents(self, documents: List[str], metadata: Optional[List[Dict]] = None):
        """添加文档到所有启用的存储"""
        for name, store in self.stores:
            try:
                store.add_documents(documents, metadata)
            except Exception as e:
                logger.warning(f"[{name}] 添加文档失败: {e}")
    
    def search(self, query: str, top_k: int = 3, threshold: float = 0.1) -> List[Dict[str, Any]]:
        """混合搜索：从所有存储中搜索并合并结果"""
        all_results = []
        
        for name, store in self.stores:
            try:
                results = store.search(query, top_k=top_k, threshold=threshold)
                # 标记结果来源
                for result in results:
                    result['source'] = name
                all_results.extend(results)
            except Exception as e:
                logger.warning(f"[{name}] 搜索失败: {e}")
        
        # 去重并排序（按相似度）
        seen_docs = set()
        unique_results = []
        for result in sorted(all_results, key=lambda x: x['similarity'], reverse=True):
            doc_hash = hashlib.md5(result['document'].encode('utf-8')).hexdigest()
            if doc_hash not in seen_docs:
                seen_docs.add(doc_hash)
                unique_results.append(result)
                if len(unique_results) >= top_k:
                    break
        
        return unique_results
    
    def clear(self):
        """清空所有存储"""
        for name, store in self.stores:
            try:
                store.clear()
            except Exception as e:
                logger.warning(f"[{name}] 清空失败: {e}")
    
    def get_document_count(self) -> int:
        """获取文档数量（返回最大数量）"""
        counts = []
        for name, store in self.stores:
            try:
                counts.append(store.get_document_count())
            except Exception as e:
                logger.warning(f"[{name}] 获取文档数量失败: {e}")
        return max(counts) if counts else 0


def create_rag_store(
    backend: str = "auto",
    collection_name: str = "rag_documents",
    **kwargs
) -> BaseRAGStore:
    """
    创建 RAG 存储实例（工厂函数）
    
    Args:
        backend: 后端类型
            - "auto": 自动选择（优先 ChromaDB，否则 TF-IDF）
            - "tfidf": 使用 TF-IDF（轻量级）
            - "chromadb": 使用 ChromaDB（专业）
            - "hybrid": 混合模式（同时使用两种）
        collection_name: 集合名称
        **kwargs: 其他参数（如 persist_directory, embedding_function）
    
    Returns:
        RAG 存储实例
    """
    if backend == "auto":
        # 自动选择：优先 ChromaDB，否则 TF-IDF
        if CHROMADB_AVAILABLE:
            try:
                return ChromaDBRAGStore(collection_name=collection_name, **kwargs)
            except Exception as e:
                logger.warning(f"ChromaDB 初始化失败，降级到 TF-IDF: {e}")
                return TfidfRAGStore(collection_name=collection_name)
        else:
            return TfidfRAGStore(collection_name=collection_name)
    
    elif backend == "tfidf":
        return TfidfRAGStore(collection_name=collection_name)
    
    elif backend == "chromadb":
        if not CHROMADB_AVAILABLE:
            raise ImportError("chromadb 未安装，无法使用 ChromaDB 后端")
        return ChromaDBRAGStore(collection_name=collection_name, **kwargs)
    
    elif backend == "hybrid":
        return HybridRAGStore(collection_name=collection_name, **kwargs)
    
    else:
        raise ValueError(f"不支持的后端类型: {backend}，支持: auto, tfidf, chromadb, hybrid")


# 为了向后兼容，保留原有的 RAGVectorStore 类
RAGVectorStore = TfidfRAGStore


def enhance_prompt_with_rag(
    query: str,
    rag_store: BaseRAGStore,
    context_template: str = "根据以下参考信息回答问题：\n{context}\n\n问题：{question}",
    top_k: int = 3,
    min_similarity: float = 0.1
) -> str:
    """
    使用RAG增强提示词
    
    Args:
        query: 查询文本
        rag_store: RAG 存储实例
        context_template: 上下文模板
        top_k: 返回前k个结果
        min_similarity: 最小相似度阈值
    
    Returns:
        增强后的提示词
    """
    if not rag_store:
        return query
    
    # 搜索相关文档
    results = rag_store.search(query, top_k=top_k, threshold=min_similarity)
    
    if not results:
        return query
    
    # 构建上下文
    context_parts = []
    for i, result in enumerate(results, 1):
        doc = result['document']
        similarity = result.get('similarity', 0.0)
        context_parts.append(f"参考信息 {i} (相似度: {similarity:.2f}): {doc}")
    
    context = "\n\n".join(context_parts)
    
    # 使用模板构建增强后的提示词
    enhanced_prompt = context_template.format(
        context=context,
        question=query
    )
    
    return enhanced_prompt


def load_documents_to_rag(
    rag_store: BaseRAGStore,
    documents: List[str],
    metadata: Optional[List[Dict]] = None
):
    """批量加载文档到RAG存储"""
    rag_store.add_documents(documents, metadata)
    logger.info(f"✅ 成功加载 {len(documents)} 个文档到RAG存储")


def chunk_documents(
    documents: List[str],
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> List[str]:
    """
    将长文档分块
    
    Args:
        documents: 文档列表
        chunk_size: 每块大小（字符数）
        chunk_overlap: 块之间的重叠大小
    
    Returns:
        分块后的文档列表
    """
    chunks = []
    
    for doc in documents:
        if len(doc) <= chunk_size:
            chunks.append(doc)
        else:
            # 分块处理
            start = 0
            while start < len(doc):
                end = start + chunk_size
                chunk = doc[start:end]
                chunks.append(chunk)
                start = end - chunk_overlap  # 重叠
    
    return chunks


# 全局RAG存储实例（使用自动选择的后端）
_global_rag_store = None

def get_global_rag_store(backend: str = "auto") -> BaseRAGStore:
    """
    获取全局RAG存储实例
    
    Args:
        backend: 后端类型（仅在首次调用时生效）
    
    Returns:
        全局RAG存储实例
    """
    global _global_rag_store
    if _global_rag_store is None:
        _global_rag_store = create_rag_store(backend=backend, collection_name="global_rag")
    return _global_rag_store
