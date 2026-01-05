#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一数据获取服务

整合项目中现有的数据获取功能：
- core/crawling/stock_news_social_crawler.py
- core/data_fetcher/
- tradingagents/dataflows/ (作为适配层)
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class DataService:
    """
    统一数据获取服务
    
    封装项目中现有的数据获取功能，提供统一的接口
    """
    
    def __init__(self):
        """初始化数据服务"""
        self._news_crawler = None
        self._data_fetcher = None
        logger.info("数据服务初始化完成")
    
    def get_stock_news(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 7,
        max_news: int = 50,
        sources: Optional[List[str]] = None,
        use_ai: bool = True,
        ai_provider: str = "deepseek"
    ) -> List[Dict[str, Any]]:
        """
        获取股票新闻
        
        使用 core/crawling/stock_news_social_crawler.py 的功能
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选）
            days: 获取最近N天的新闻
            max_news: 最大新闻数量
            sources: 指定数据源列表（可选）
            use_ai: 是否使用AI智能解析
            ai_provider: AI提供商
            
        Returns:
            新闻列表，每个新闻包含：
            - title: 标题
            - content: 内容
            - url: 链接
            - source: 来源
            - publish_time: 发布时间
            - sentiment: 情绪分析（如果启用AI）
        """
        try:
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            if self._news_crawler is None:
                self._news_crawler = StockNewsSocialCrawler(
                    use_ai=use_ai,
                    ai_provider=ai_provider
                )
            
            news_items = self._news_crawler.crawl_stock_news(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                max_news=max_news,
                sources=sources
            )
            
            logger.info(f"✅ 数据服务获取新闻成功: {stock_code}, {len(news_items)} 条")
            return news_items
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取新闻失败: {e}", exc_info=True)
            return []
    
    def get_social_media(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 7,
        max_posts: int = 50,
        sources: Optional[List[str]] = None,
        use_ai: bool = True,
        ai_provider: str = "deepseek"
    ) -> List[Dict[str, Any]]:
        """
        获取社交媒体信息
        
        使用 core/crawling/stock_news_social_crawler.py 的功能
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选）
            days: 获取最近N天的信息
            max_posts: 最大帖子数量
            sources: 指定数据源列表（可选）
            use_ai: 是否使用AI智能解析
            ai_provider: AI提供商
            
        Returns:
            社交媒体信息列表，每个帖子包含：
            - title: 标题/内容
            - content: 详细内容
            - url: 链接
            - source: 来源
            - publish_time: 发布时间
            - author: 作者（如果有）
            - likes: 点赞数（如果有）
            - comments: 评论数（如果有）
            - sentiment: 情绪分析（如果启用AI）
        """
        try:
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            if self._news_crawler is None:
                self._news_crawler = StockNewsSocialCrawler(
                    use_ai=use_ai,
                    ai_provider=ai_provider
                )
            
            posts = self._news_crawler.crawl_social_media(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                max_posts=max_posts,
                sources=sources
            )
            
            logger.info(f"✅ 数据服务获取社交媒体成功: {stock_code}, {len(posts)} 条")
            return posts
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取社交媒体失败: {e}", exc_info=True)
            return []
    
    def get_stock_data(
        self,
        stock_code: str,
        date: Optional[datetime] = None,
        use_cache: bool = True,
        save_to_db: bool = True
    ) -> Optional[Any]:
        """
        获取股票数据
        
        使用 core/data_fetcher/ 的功能
        
        Args:
            stock_code: 股票代码
            date: 日期（可选，默认最新）
            use_cache: 是否使用缓存
            save_to_db: 是否保存到数据库
            
        Returns:
            股票数据（DataFrame 或其他格式）
        """
        try:
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
            
            if self._data_fetcher is None:
                self._data_fetcher = DataFetcherService()
            
            data = self._data_fetcher.get_stock_data(
                code=stock_code,
                date=date.date() if date else None,
                use_cache=use_cache,
                save_to_db=save_to_db
            )
            
            logger.info(f"✅ 数据服务获取股票数据成功: {stock_code}")
            return data
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取股票数据失败: {e}", exc_info=True)
            return None
    
    def get_china_stock_info(
        self,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取中国股票信息
        
        使用 core/data_fetcher 或数据库的功能
        
        Args:
            stock_code: 股票代码
            
        Returns:
            股票信息字典，包含 code 和 name
        """
        try:
            # 方法1: 从数据库获取（最快）
            try:
                import joestock.lib.database as mdb
                import joestock.core.tablestructure as tbs
                
                table_name = tbs.TABLE_CN_STOCK_SPOT['name']
                db = mdb.DB()
                
                # 尝试获取最新的股票信息
                sql = f"""
                    SELECT code, name FROM `{table_name}` 
                    WHERE code = %s 
                    ORDER BY date DESC 
                    LIMIT 1
                """
                result = db.query(sql, stock_code)
                
                if result and len(result) > 0:
                    stock_info = {
                        'code': stock_code,
                        'name': result[0].get('name', ''),
                        'stock_name': result[0].get('name', '')
                    }
                    if stock_info['name']:
                        logger.info(f"✅ 数据服务从数据库获取中国股票信息成功: {stock_code} - {stock_info['name']}")
                        return stock_info
            except Exception as e:
                logger.debug(f"从数据库获取股票信息失败: {e}")
            
            # 方法2: 使用 data_fetcher 从网络获取
            try:
                from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
                if self._data_fetcher is None:
                    self._data_fetcher = DataFetcherService()
                
                # 获取股票数据（会尝试从数据库和网络获取）
                stock_data = self._data_fetcher.get_stock_data(
                    code=stock_code,
                    date=None,
                    use_cache=True,
                    save_to_db=True  # 保存到数据库以便下次使用
                )
                
                if stock_data is not None and not stock_data.empty:
                    # 从 DataFrame 中提取信息
                    first_row = stock_data.iloc[0]
                    stock_info = {
                        'code': stock_code,
                        'name': first_row.get('name', '') if 'name' in first_row else '',
                        'stock_name': first_row.get('name', '') if 'name' in first_row else ''
                    }
                    if stock_info['name']:
                        logger.info(f"✅ 数据服务从网络获取中国股票信息成功: {stock_code} - {stock_info['name']}")
                        return stock_info
                    else:
                        logger.warning(f"⚠️ 数据服务获取的股票数据缺少名称字段: {stock_code}")
            except Exception as e:
                logger.warning(f"⚠️ 使用 data_fetcher 获取股票信息失败: {e}")
            
            logger.warning(f"⚠️ 数据服务获取中国股票信息为空: {stock_code}")
            return None
                
        except Exception as e:
            logger.error(f"❌ 数据服务获取中国股票信息失败: {e}", exc_info=True)
            return None
    
    def get_all_data(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 7,
        max_news: int = 50,
        max_social: int = 50
    ) -> Dict[str, Any]:
        """
        获取所有数据（新闻+社交媒体）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选）
            days: 获取最近N天的信息
            max_news: 最大新闻数量
            max_social: 最大社交媒体信息数量
            
        Returns:
            包含新闻和社交媒体信息的字典
        """
        try:
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            if self._news_crawler is None:
                self._news_crawler = StockNewsSocialCrawler(use_ai=True, ai_provider="deepseek")
            
            result = self._news_crawler.crawl_all(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                max_news=max_news,
                max_social=max_social
            )
            
            logger.info(f"✅ 数据服务获取所有数据成功: {stock_code}")
            return result
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取所有数据失败: {e}", exc_info=True)
            return {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'crawl_time': datetime.now().isoformat(),
                'news': [],
                'social_media': [],
                'summary': {}
            }


# 全局单例实例
_data_service_instance = None


def get_data_service() -> DataService:
    """
    获取数据服务单例实例
    
    Returns:
        DataService 实例
    """
    global _data_service_instance
    if _data_service_instance is None:
        _data_service_instance = DataService()
    return _data_service_instance

