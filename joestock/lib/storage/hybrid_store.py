#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
混合存储适配器
同时支持 MySQL 和 Supermemory 存储，提供统一的存储接口
"""

import logging
from typing import Optional, Dict, Any, List, Union
import pandas as pd

from joestock.lib.database import insert_db_from_df, get_connection
from joestock.lib.storage.supermemory_store import get_supermemory_store

logger = logging.getLogger(__name__)


class HybridStore:
    """混合存储适配器
    
    同时将数据保存到 MySQL 和 Supermemory，提供双重保障和语义搜索能力
    """
    
    def __init__(self, use_supermemory: bool = None):
        """
        初始化混合存储适配器
        
        Args:
            use_supermemory: 是否使用 Supermemory 存储（None 时从配置读取）
        """
        # 如果未指定，从配置读取
        if use_supermemory is None:
            try:
                from joestock.lib.storage._supermemory_common import is_supermemory_enabled
                use_supermemory = is_supermemory_enabled()
            except ImportError:
                # 回退到原有逻辑
                try:
                    from joestock.lib.storage.supermemory_config import SupermemoryConfig
                    use_supermemory = SupermemoryConfig.is_enabled()
                except ImportError:
                    use_supermemory = False
        
        self.use_supermemory = use_supermemory
        self.supermemory_store = get_supermemory_store() if use_supermemory else None
        
        if use_supermemory and self.supermemory_store is None:
            logger.warning("⚠️ Supermemory 存储不可用，将仅使用 MySQL 存储")
            self.use_supermemory = False
    
    def save_stock_data(self,
                       symbol: str,
                       data: pd.DataFrame,
                       table_name: str,
                       data_type: str = "stock_data",
                       save_to_db: bool = True,
                       save_to_supermemory: Optional[bool] = None) -> Dict[str, Any]:
        """
        保存股票数据（同时保存到 MySQL 和 Supermemory）
        
        Args:
            symbol: 股票代码
            data: 股票数据 DataFrame
            table_name: MySQL 表名
            data_type: 数据类型
            save_to_db: 是否保存到 MySQL
            save_to_supermemory: 是否保存到 Supermemory（None 时使用默认设置）
        
        Returns:
            保存结果字典
        """
        result = {
            "db_success": False,
            "supermemory_success": False,
            "db_id": None,
            "supermemory_id": None
        }
        
        # 保存到 MySQL
        if save_to_db:
            try:
                # 这里需要根据实际的表结构来调整
                # 假设使用现有的 insert_db_from_df 方法
                success = insert_db_from_df(
                    data=data,
                    table_name=table_name,
                    cols_type=None,
                    write_index=False,
                    primary_keys="id"
                )
                result["db_success"] = success
                logger.info(f"✅ 股票数据已保存到 MySQL: {symbol} ({table_name})")
            except Exception as e:
                logger.error(f"❌ 保存股票数据到 MySQL 失败: {symbol} ({table_name}) - {str(e)}")
        
        # 保存到 Supermemory
        if save_to_supermemory is None:
            save_to_supermemory = self.use_supermemory
        
        if save_to_supermemory and self.supermemory_store:
            try:
                memory_id = self.supermemory_store.save_stock_data(
                    symbol=symbol,
                    data=data,
                    data_type=data_type
                )
                result["supermemory_success"] = memory_id is not None
                result["supermemory_id"] = memory_id
            except Exception as e:
                logger.error(f"❌ 保存股票数据到 Supermemory 失败: {symbol} ({data_type}) - {str(e)}")
        
        return result
    
    def save_analysis(self,
                     symbol: str,
                     analysis_content: str,
                     analysis_type: str = "ai_analysis",
                     llm_provider: Optional[str] = None,
                     llm_model: Optional[str] = None,
                     save_to_db: bool = True,
                     save_to_supermemory: Optional[bool] = None) -> Dict[str, Any]:
        """
        保存分析结果（同时保存到 MySQL 和 Supermemory）
        
        Args:
            symbol: 股票代码
            analysis_content: 分析内容
            analysis_type: 分析类型
            llm_provider: LLM提供商
            llm_model: LLM模型
            save_to_db: 是否保存到 MySQL
            save_to_supermemory: 是否保存到 Supermemory
        
        Returns:
            保存结果字典
        """
        result = {
            "db_success": False,
            "supermemory_success": False,
            "db_id": None,
            "supermemory_id": None
        }
        
        # 保存到 MySQL（这里需要根据实际的表结构来实现）
        if save_to_db:
            try:
                # 示例：保存到分析表
                # 实际实现需要根据表结构调整
                conn = get_connection()
                if conn:
                    with conn.cursor() as cursor:
                        sql = """
                            INSERT INTO stock_ai_analysis 
                            (code, name, date, market_type, llm_provider, llm_model, analysis_content)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """
                        # 这里需要根据实际情况获取股票名称等信息
                        cursor.execute(sql, (
                            symbol, "", "", "", llm_provider, llm_model, analysis_content
                        ))
                        conn.commit()
                        result["db_success"] = True
                        result["db_id"] = cursor.lastrowid
                    conn.close()
                    logger.info(f"✅ 分析结果已保存到 MySQL: {symbol} ({analysis_type})")
            except Exception as e:
                logger.error(f"❌ 保存分析结果到 MySQL 失败: {symbol} ({analysis_type}) - {str(e)}")
        
        # 保存到 Supermemory
        if save_to_supermemory is None:
            save_to_supermemory = self.use_supermemory
        
        if save_to_supermemory and self.supermemory_store:
            try:
                memory_id = self.supermemory_store.save_stock_analysis(
                    symbol=symbol,
                    analysis_content=analysis_content,
                    analysis_type=analysis_type,
                    llm_provider=llm_provider,
                    llm_model=llm_model
                )
                result["supermemory_success"] = memory_id is not None
                result["supermemory_id"] = memory_id
            except Exception as e:
                logger.error(f"❌ 保存分析结果到 Supermemory 失败: {symbol} ({analysis_type}) - {str(e)}")
        
        return result
    
    def search_context(self,
                      symbol: str,
                      query: Optional[str] = None,
                      limit: int = 5) -> str:
        """
        搜索股票上下文（从 Supermemory）
        
        Args:
            symbol: 股票代码
            query: 查询内容
            limit: 结果数量限制
        
        Returns:
            格式化的上下文字符串
        """
        if self.supermemory_store:
            return self.supermemory_store.get_stock_context(
                symbol=symbol,
                query=query,
                limit=limit
            )
        else:
            return f"Supermemory 存储不可用，无法获取 {symbol} 的上下文信息。"
