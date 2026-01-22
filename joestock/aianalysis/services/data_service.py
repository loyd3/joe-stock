#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一数据获取服务

整合项目中现有的数据获取功能：
- core/crawling/stock_news_social_crawler.py
- core/data_fetcher/
- tradingagents/dataflows/ (作为适配层)

优化策略：优先从数据库获取，如果数据不足再通过爬虫获取
"""

import logging
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class DataService:
    """
    统一数据获取服务
    
    封装项目中现有的数据获取功能，提供统一的接口
    优化策略：优先从数据库获取，如果数据不足再通过爬虫获取
    """
    
    def __init__(self):
        """初始化数据服务"""
        self._news_crawler = None
        self._data_fetcher = None
        self._db = None
        logger.info("数据服务初始化完成")
    
    def _get_db(self):
        """获取数据库连接（延迟初始化）"""
        if self._db is None:
            try:
                import joestock.lib.database as mdb
                self._db = mdb.DB()
            except Exception as e:
                logger.warning(f"数据库初始化失败: {e}")
                self._db = None
        return self._db
    
    def get_stock_news(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 30,
        max_news: int = 50,
        sources: Optional[List[str]] = None,
        use_ai: bool = True,
        ai_provider: str = "deepseek"
    ) -> List[Dict[str, Any]]:
        """
        获取股票新闻（数据库优先策略）
        
        1. 优先从数据库获取
        2. 如果数据不足，通过爬虫获取
        3. 爬取的数据保存到数据库
        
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
        failure_reasons = []  # 记录失败原因
        try:
            # 如果没有提供股票名称，尝试自动获取（提高搜索效果）
            if not stock_name:
                try:
                    stock_info = self.get_china_stock_info(stock_code)
                    if stock_info and stock_info.get('name'):
                        stock_name = stock_info['name']
                        logger.info(f"📰 [新闻获取] 自动获取股票名称: {stock_code} -> {stock_name}")
                    else:
                        logger.debug(f"📰 [新闻获取] 无法自动获取股票名称: {stock_code}，将仅使用股票代码搜索")
                except Exception as name_error:
                    logger.debug(f"📰 [新闻获取] 获取股票名称失败: {stock_code}, 错误: {name_error}，将仅使用股票代码搜索")
            
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            logger.info(f"📰 [新闻获取] 开始获取新闻: code={stock_code}, name={stock_name}, days={days}, max={max_news}")
            
            # 1. 优先从数据库获取
            try:
                db_news = self._get_news_from_database(stock_code, start_date, end_date, max_news)
                logger.info(f"📰 [新闻获取] 数据库查询完成: {stock_code}, 获取到 {len(db_news)} 条")
            except Exception as db_error:
                db_news = []
                failure_reasons.append(f"数据库查询失败: {str(db_error)}")
                logger.error(f"❌ [新闻获取] 数据库查询异常: {stock_code}, 错误: {db_error}", exc_info=True)
            
            # 检查数据是否充足（至少需要 max_news * 0.7 条，即70%）
            min_required = int(max_news * 0.7)
            if len(db_news) >= min_required:
                logger.info(f"✅ [新闻获取] 数据库数据充足: {stock_code}, {len(db_news)} 条（满足需求 {min_required} 条）")
                return db_news[:max_news]
            
            # 2. 数据不足，通过爬虫获取
            logger.info(f"⚠️ [新闻获取] 数据库数据不足: {stock_code}, {len(db_news)}/{max_news}（需要至少 {min_required} 条），将通过爬虫补充")
            failure_reasons.append(f"数据库数据不足（{len(db_news)}/{max_news}，需要至少 {min_required} 条）")
            
            crawled_news = []
            try:
                from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
                
                if self._news_crawler is None:
                    logger.debug(f"📰 [新闻获取] 初始化爬虫: use_ai={use_ai}, provider={ai_provider}")
                    self._news_crawler = StockNewsSocialCrawler(
                        use_ai=use_ai,
                        ai_provider=ai_provider
                    )
                
                # 爬取新闻
                logger.info(f"📰 [新闻获取] 开始爬取新闻: code={stock_code}, name={stock_name}, sources={sources}")
                crawled_news = self._news_crawler.crawl_stock_news(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    days=days,
                    max_news=max_news,
                    sources=sources
                )
                logger.info(f"📰 [新闻获取] 爬虫完成: {stock_code}, 获取到 {len(crawled_news)} 条")
                
                if not crawled_news:
                    failure_reasons.append("爬虫未获取到任何新闻")
                    logger.warning(f"⚠️ [新闻获取] 爬虫未获取到新闻: {stock_code}, 可能原因: 1) 数据源配置问题 2) 网络问题 3) 反爬虫限制 4) 搜索关键词无效")
                
            except ImportError as import_error:
                failure_reasons.append(f"爬虫模块导入失败: {str(import_error)}")
                logger.error(f"❌ [新闻获取] 爬虫模块导入失败: {stock_code}, 错误: {import_error}", exc_info=True)
            except Exception as crawl_error:
                failure_reasons.append(f"爬虫执行失败: {str(crawl_error)}")
                logger.error(f"❌ [新闻获取] 爬虫执行异常: {stock_code}, 错误: {crawl_error}", exc_info=True)
            
            # 合并数据库和爬取的数据（去重）
            all_news = self._merge_news(db_news, crawled_news)
            
            # 3. 保存新爬取的数据到数据库
            if crawled_news:
                try:
                    new_news = [n for n in crawled_news if not self._news_exists_in_list(n, db_news)]
                    if new_news:
                        self._save_news_to_database(stock_code, new_news)
                        logger.info(f"💾 [新闻获取] 已保存 {len(new_news)} 条新新闻到数据库: {stock_code}")
                except Exception as save_error:
                    failure_reasons.append(f"保存到数据库失败: {str(save_error)}")
                    logger.warning(f"⚠️ [新闻获取] 保存新闻到数据库失败: {stock_code}, 错误: {save_error}")
            
            result = all_news[:max_news]
            
            # 分析最终结果
            if len(result) == 0:
                logger.error(f"❌ [新闻获取] 最终未获取到任何新闻: {stock_code}")
                logger.error(f"❌ [新闻获取] 失败原因分析: {stock_code}")
                for i, reason in enumerate(failure_reasons, 1):
                    logger.error(f"   {i}. {reason}")
                logger.error(f"❌ [新闻获取] 建议检查: 1) 股票代码是否正确 2) 数据库是否有数据 3) 爬虫配置是否正确 4) 网络连接是否正常 5) 是否提供了股票名称（当前: {stock_name if stock_name else '未提供'}）")
                logger.error(f"❌ [新闻获取] 搜索参数详情: 代码={stock_code}, 名称={stock_name if stock_name else '未提供'}, 时间范围={start_date} 至 {end_date}, 数据源={sources if sources else '所有启用源'}")
            elif len(result) < min_required:
                logger.warning(f"⚠️ [新闻获取] 获取到的新闻数量不足: {stock_code}, {len(result)}/{max_news}（需要至少 {min_required} 条）")
                logger.warning(f"⚠️ [新闻获取] 部分失败原因: {stock_code}")
                for i, reason in enumerate(failure_reasons, 1):
                    logger.warning(f"   {i}. {reason}")
            else:
                logger.info(f"✅ [新闻获取] 获取新闻成功: {stock_code}, 共 {len(result)} 条（数据库: {len(db_news)}, 爬取: {len(crawled_news)}）")
            
            return result
            
        except Exception as e:
            failure_reasons.append(f"未知异常: {str(e)}")
            logger.error(f"❌ [新闻获取] 数据服务获取新闻失败: {stock_code}, 错误: {e}", exc_info=True)
            logger.error(f"❌ [新闻获取] 失败原因汇总: {stock_code}")
            for i, reason in enumerate(failure_reasons, 1):
                logger.error(f"   {i}. {reason}")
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
        获取社交媒体信息（数据库优先策略）
        
        1. 优先从数据库获取
        2. 如果数据不足，通过爬虫获取
        3. 爬取的数据保存到数据库
        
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
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            # 1. 优先从数据库获取
            db_posts = self._get_social_media_from_database(stock_code, start_date, end_date, max_posts)
            
            # 检查数据是否充足（至少需要 max_posts * 0.7 条，即70%）
            min_required = int(max_posts * 0.7)
            if len(db_posts) >= min_required:
                logger.info(f"✅ 数据服务从数据库获取社交媒体成功: {stock_code}, {len(db_posts)} 条（满足需求）")
                return db_posts[:max_posts]
            
            # 2. 数据不足，通过爬虫获取
            logger.info(f"⚠️ 数据库社交媒体数据不足（{len(db_posts)}/{max_posts}），将通过爬虫补充")
            
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            if self._news_crawler is None:
                self._news_crawler = StockNewsSocialCrawler(
                    use_ai=use_ai,
                    ai_provider=ai_provider
                )
            
            # 爬取社交媒体信息
            crawled_posts = self._news_crawler.crawl_social_media(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                max_posts=max_posts,
                sources=sources
            )
            
            # 合并数据库和爬取的数据（去重）
            all_posts = self._merge_social_media(db_posts, crawled_posts)
            
            # 3. 保存新爬取的数据到数据库
            if crawled_posts:
                new_posts = [p for p in crawled_posts if not self._social_media_exists_in_list(p, db_posts)]
                if new_posts:
                    self._save_social_media_to_database(stock_code, new_posts)
                    logger.info(f"💾 已保存 {len(new_posts)} 条新社交媒体信息到数据库")
            
            result = all_posts[:max_posts]
            logger.info(f"✅ 数据服务获取社交媒体成功: {stock_code}, 共 {len(result)} 条（数据库: {len(db_posts)}, 爬取: {len(crawled_posts)}）")
            return result
            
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
        获取股票交易数据（数据库优先策略）
        
        1. 优先从数据库获取指定日期的数据
        2. 如果数据库没有，从网络获取
        3. 网络获取的数据自动保存到数据库
        
        Args:
            stock_code: 股票代码
            date: 日期（可选，默认最新）
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            
        Returns:
            股票数据（DataFrame 或其他格式）
        """
        try:
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
            
            if self._data_fetcher is None:
                self._data_fetcher = DataFetcherService()
            
            # 使用 DataFetcherService，它已经实现了数据库优先策略
            data = self._data_fetcher.get_stock_data(
                code=stock_code,
                date=date.date() if date else None,
                use_cache=use_cache,
                save_to_db=save_to_db
            )
            
            if data is not None:
                logger.info(f"✅ 数据服务获取股票数据成功: {stock_code}, 日期: {date.date() if date else '最新'}")
            else:
                logger.warning(f"⚠️ 数据服务获取股票数据为空: {stock_code}")
            
            return data
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取股票数据失败: {e}", exc_info=True)
            return None
    
    def get_stock_history(
        self,
        stock_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        days: Optional[int] = None,
        use_cache: bool = True,
        save_to_db: bool = True
    ) -> Optional[Any]:
        """
        获取股票历史交易数据（数据库优先策略）
        
        1. 优先从数据库获取历史数据
        2. 检查数据完整性，如果数据不足，从网络补充
        3. 网络获取的数据自动保存到数据库
        
        Args:
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)，如果为None且days不为None，则从days天前开始
            end_date: 结束日期 (YYYY-MM-DD)，如果为None则使用今天
            days: 获取最近N天的数据（如果start_date为None时使用）
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            
        Returns:
            历史交易数据（DataFrame），如果失败则返回None
        """
        try:
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
            
            if self._data_fetcher is None:
                self._data_fetcher = DataFetcherService()
            
            # 处理日期参数
            if end_date is None:
                end_date = datetime.now().strftime('%Y-%m-%d')
            
            if start_date is None:
                if days is not None:
                    start_date_obj = datetime.now() - timedelta(days=days)
                    start_date = start_date_obj.strftime('%Y-%m-%d')
                else:
                    # 默认获取最近30天
                    start_date_obj = datetime.now() - timedelta(days=30)
                    start_date = start_date_obj.strftime('%Y-%m-%d')
            
            logger.info(f"📊 数据服务获取股票历史数据: {stock_code}, {start_date} 到 {end_date}")
            
            # 使用 DataFetcherService，它已经实现了数据库优先策略和数据完整性检查
            history_data = self._data_fetcher.get_stock_history(
                code=stock_code,
                start_date=start_date,
                end_date=end_date,
                use_cache=use_cache,
                save_to_db=save_to_db
            )
            
            if history_data is not None and not history_data.empty:
                logger.info(f"✅ 数据服务获取股票历史数据成功: {stock_code}, 共 {len(history_data)} 条记录")
            else:
                logger.warning(f"⚠️ 数据服务获取股票历史数据为空: {stock_code}")
            
            return history_data
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取股票历史数据失败: {e}", exc_info=True)
            return None
    
    def get_china_stock_info(
        self,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取中国股票基本信息（仅包含代码和名称）
        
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
    
    def get_china_stock_fundamentals(
        self,
        stock_code: str,
        date: Optional[datetime] = None
    ) -> Optional[Dict[str, Any]]:
        """
        获取中国股票完整财务数据（数据库优先策略）
        
        包含价格、估值指标、财务指标、营收利润等完整数据
        
        Args:
            stock_code: 股票代码
            date: 日期（可选，默认最新）
            
        Returns:
            完整的股票财务数据字典，包含：
            - 基本信息：code, name, industry, listing_date
            - 价格数据：open, close, high, low, pre_close, change_rate
            - 成交数据：volume, amount, turnoverrate, volume_ratio
            - 估值指标：pe, pe9, pb, dtsyl
            - 财务指标：roe_weight, basic_eps, bvps, sale_gpr, debt_asset_ratio
            - 营收利润：total_operate_income, toi_yoy_ratio, parent_netprofit, netprofit_yoy_ratio
            - 市值数据：total_market_cap, free_cap, total_shares, free_shares
        """
        try:
            import joestock.lib.database as mdb
            import joestock.core.tablestructure as tbs
            
            # 1. 优先从数据库获取
            try:
                table_name = tbs.TABLE_CN_STOCK_SPOT['name']
                db = mdb.DB()
                
                if date:
                    date_str = date.strftime('%Y-%m-%d') if isinstance(date, datetime) else str(date)
                    sql = f"""
                        SELECT * FROM `{table_name}` 
                        WHERE code = %s AND date = %s
                        LIMIT 1
                    """
                    result = db.query(sql, stock_code, date_str)
                else:
                    # 获取最新数据
                    sql = f"""
                        SELECT * FROM `{table_name}` 
                        WHERE code = %s 
                        ORDER BY date DESC 
                        LIMIT 1
                    """
                    result = db.query(sql, stock_code)
                
                if result and len(result) > 0:
                    row = result[0]
                    fundamentals = self._format_fundamentals_data(row)
                    logger.info(f"✅ 数据服务从数据库获取完整财务数据成功: {stock_code}")
                    return fundamentals
            except Exception as e:
                logger.debug(f"从数据库获取财务数据失败: {e}")
            
            # 2. 数据库没有，从网络获取
            logger.info(f"⚠️ 数据库中没有财务数据，将从网络获取: {stock_code}")
            try:
                from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
                if self._data_fetcher is None:
                    self._data_fetcher = DataFetcherService()
                
                # 获取股票数据（会尝试从数据库和网络获取，并自动保存）
                stock_data = self._data_fetcher.get_stock_data(
                    code=stock_code,
                    date=date.date() if date else None,
                    use_cache=True,
                    save_to_db=True
                )
                
                if stock_data is not None and not stock_data.empty:
                    # 从 DataFrame 转换为字典
                    first_row = stock_data.iloc[0]
                    fundamentals = self._format_fundamentals_data(first_row.to_dict())
                    logger.info(f"✅ 数据服务从网络获取完整财务数据成功: {stock_code}")
                    return fundamentals
            except Exception as e:
                logger.warning(f"⚠️ 从网络获取财务数据失败: {e}")
            
            logger.warning(f"⚠️ 数据服务获取完整财务数据为空: {stock_code}")
            return None
                
        except Exception as e:
            logger.error(f"❌ 数据服务获取完整财务数据失败: {e}", exc_info=True)
            return None
    
    def _format_fundamentals_data(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """格式化财务数据为统一格式"""
        try:
            fundamentals = {
                # 基本信息
                'code': row.get('code', ''),
                'name': row.get('name', ''),
                'date': str(row.get('date', '')),
                'industry': row.get('industry', ''),
                'listing_date': str(row.get('listing_date', '')) if row.get('listing_date') else None,
                
                # 价格数据
                'open': float(row.get('open_price', 0)) if row.get('open_price') else None,
                'close': float(row.get('new_price', 0)) if row.get('new_price') else None,
                'high': float(row.get('high_price', 0)) if row.get('high_price') else None,
                'low': float(row.get('low_price', 0)) if row.get('low_price') else None,
                'pre_close': float(row.get('pre_close_price', 0)) if row.get('pre_close_price') else None,
                'change_rate': float(row.get('change_rate', 0)) if row.get('change_rate') else None,
                'ups_downs': float(row.get('ups_downs', 0)) if row.get('ups_downs') else None,
                'amplitude': float(row.get('amplitude', 0)) if row.get('amplitude') else None,
                
                # 成交数据
                'volume': int(row.get('volume', 0)) if row.get('volume') else None,
                'amount': int(row.get('deal_amount', 0)) if row.get('deal_amount') else None,
                'turnoverrate': float(row.get('turnoverrate', 0)) if row.get('turnoverrate') else None,
                'volume_ratio': float(row.get('volume_ratio', 0)) if row.get('volume_ratio') else None,
                
                # 估值指标
                'pe': float(row.get('pe', 0)) if row.get('pe') else None,
                'pe9': float(row.get('pe9', 0)) if row.get('pe9') else None,  # PE TTM
                'pb': float(row.get('pbnewmrq', 0)) if row.get('pbnewmrq') else None,
                'dtsyl': float(row.get('dtsyl', 0)) if row.get('dtsyl') else None,  # 静态PE
                
                # 财务指标
                'roe': float(row.get('roe_weight', 0)) if row.get('roe_weight') else None,  # ROE
                'eps': float(row.get('basic_eps', 0)) if row.get('basic_eps') else None,  # 每股收益
                'bvps': float(row.get('bvps', 0)) if row.get('bvps') else None,  # 每股净资产
                'gross_margin': float(row.get('sale_gpr', 0)) if row.get('sale_gpr') else None,  # 毛利率
                'debt_ratio': float(row.get('debt_asset_ratio', 0)) if row.get('debt_asset_ratio') else None,  # 资产负债率
                
                # 营收利润
                'revenue': int(row.get('total_operate_income', 0)) if row.get('total_operate_income') else None,  # 营业收入
                'revenue_yoy': float(row.get('toi_yoy_ratio', 0)) if row.get('toi_yoy_ratio') else None,  # 营收同比增长
                'net_profit': int(row.get('parent_netprofit', 0)) if row.get('parent_netprofit') else None,  # 净利润
                'profit_yoy': float(row.get('netprofit_yoy_ratio', 0)) if row.get('netprofit_yoy_ratio') else None,  # 净利润同比增长
                'report_date': str(row.get('report_date', '')) if row.get('report_date') else None,
                
                # 市值数据
                'total_market_cap': int(row.get('total_market_cap', 0)) if row.get('total_market_cap') else None,  # 总市值
                'free_market_cap': int(row.get('free_cap', 0)) if row.get('free_cap') else None,  # 流通市值
                'total_shares': int(row.get('total_shares', 0)) if row.get('total_shares') else None,  # 总股本
                'free_shares': int(row.get('free_shares', 0)) if row.get('free_shares') else None,  # 流通股本
            }
            
            # 计算 PEG（如果可能）
            if fundamentals.get('pe9') and fundamentals.get('revenue_yoy'):
                try:
                    fundamentals['peg'] = fundamentals['pe9'] / fundamentals['revenue_yoy'] if fundamentals['revenue_yoy'] > 0 else None
                except Exception:
                    fundamentals['peg'] = None
            else:
                fundamentals['peg'] = None
            
            return fundamentals
            
        except Exception as e:
            logger.error(f"格式化财务数据失败: {e}", exc_info=True)
            return {}
    
    def get_all_data(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 30,
        max_news: int = 50,
        max_social: int = 50,
        include_stock_data: bool = True,
        include_history: bool = False,
        history_days: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        获取所有数据（新闻+社交媒体+股票交易数据，数据库优先策略）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选）
            days: 获取最近N天的信息
            max_news: 最大新闻数量
            max_social: 最大社交媒体信息数量
            include_stock_data: 是否包含股票交易数据（默认True）
            include_history: 是否包含历史交易数据（默认False）
            history_days: 如果包含历史数据，获取最近N天的历史数据
            
        Returns:
            包含新闻、社交媒体和股票交易数据的字典
        """
        try:
            result = {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'fetch_time': datetime.now().isoformat(),
                'news': [],
                'social_media': [],
                'stock_data': None,
                'stock_history': None,
                'summary': {}
            }
            
            # 1. 获取新闻（数据库优先）
            try:
                news_items = self.get_stock_news(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    days=days,
                    max_news=max_news
                )
                result['news'] = news_items
                logger.info(f"✅ 获取新闻成功: {len(news_items)} 条")
            except Exception as e:
                logger.warning(f"⚠️ 获取新闻失败: {e}")
            
            # 2. 获取社交媒体（数据库优先）
            try:
                social_items = self.get_social_media(
                stock_code=stock_code,
                stock_name=stock_name,
                days=days,
                    max_posts=max_social
                )
                result['social_media'] = social_items
                logger.info(f"✅ 获取社交媒体成功: {len(social_items)} 条")
            except Exception as e:
                logger.warning(f"⚠️ 获取社交媒体失败: {e}")
            
            # 3. 获取股票交易数据（数据库优先）
            if include_stock_data:
                try:
                    stock_data = self.get_stock_data(
                        stock_code=stock_code,
                        date=None,  # 最新数据
                        use_cache=True,
                        save_to_db=True
                    )
                    result['stock_data'] = stock_data
                    if stock_data is not None:
                        logger.info(f"✅ 获取股票交易数据成功")
                    else:
                        logger.warning(f"⚠️ 获取股票交易数据为空")
                except Exception as e:
                    logger.warning(f"⚠️ 获取股票交易数据失败: {e}")
            
            # 4. 获取历史交易数据（可选，数据库优先）
            if include_history:
                try:
                    history_data = self.get_stock_history(
                        stock_code=stock_code,
                        days=history_days or days,
                        use_cache=True,
                        save_to_db=True
                    )
                    result['stock_history'] = history_data
                    if history_data is not None and not history_data.empty:
                        logger.info(f"✅ 获取股票历史数据成功: {len(history_data)} 条记录")
                    else:
                        logger.warning(f"⚠️ 获取股票历史数据为空")
                except Exception as e:
                    logger.warning(f"⚠️ 获取股票历史数据失败: {e}")
            
            # 5. 生成摘要
            result['summary'] = {
                'news_count': len(result['news']),
                'social_media_count': len(result['social_media']),
                'has_stock_data': result['stock_data'] is not None,
                'has_stock_history': result['stock_history'] is not None and not result['stock_history'].empty if result['stock_history'] is not None else False,
                'history_records': len(result['stock_history']) if result['stock_history'] is not None and not result['stock_history'].empty else 0
            }
            
            logger.info(f"✅ 数据服务获取所有数据成功: {stock_code}")
            return result
            
        except Exception as e:
            logger.error(f"❌ 数据服务获取所有数据失败: {e}", exc_info=True)
            return {
                'stock_code': stock_code,
                'stock_name': stock_name,
                'fetch_time': datetime.now().isoformat(),
                'news': [],
                'social_media': [],
                'stock_data': None,
                'stock_history': None,
                'summary': {
                    'error': str(e)
                }
            }
    
    def _get_news_from_database(
        self, 
        stock_code: str, 
        start_date: datetime.date, 
        end_date: datetime.date, 
        limit: int
    ) -> List[Dict[str, Any]]:
        """从数据库获取新闻"""
        try:
            db = self._get_db()
            if db is None:
                logger.warning(f"⚠️ [数据库查询] 数据库连接不可用: {stock_code}, 日期范围: {start_date} 至 {end_date}")
                return []
            
            logger.debug(f"📰 [数据库查询] 查询新闻: code={stock_code}, 日期范围: {start_date} 至 {end_date}, 限制: {limit}")
            
            # 使用 company_profile_news 表，排除社交媒体类型和论坛来源
            # 确保新闻爬取不包含股吧等论坛内容
            # 注意：在 SQL 字符串中，% 字符需要转义为 %% 以避免 Python 字符串格式化问题
            sql = """
                SELECT title, content, url, source, news_time as publish_time, 
                       sentiment, summary, news_type, importance, relevance_score
                FROM company_profile_news
                WHERE code = %s 
                  AND news_date >= %s 
                  AND news_date <= %s
                  AND (news_type IS NULL OR news_type != 'social_media')  -- 排除社交媒体类型
                  AND (source NOT LIKE %s AND source NOT LIKE %s AND source NOT LIKE %s)  -- 排除论坛来源
                ORDER BY news_time DESC, importance DESC
                LIMIT %s
            """
            
            # 使用参数化查询，避免 % 字符格式化问题
            result = db.query(sql, stock_code, start_date, end_date, 
                            '%股吧%', '%guba%', '%论坛%', limit)
            
            if result:
                news_list = []
                for row in result:
                    news_item = {
                        'title': row.get('title', ''),
                        'content': row.get('content', ''),
                        'url': row.get('url', ''),
                        'source': row.get('source', ''),
                        'publish_time': row.get('publish_time', ''),
                        'sentiment': row.get('sentiment', ''),
                        'summary': row.get('summary', ''),
                        'news_type': row.get('news_type', ''),
                        'importance': row.get('importance', 0),
                        'relevance_score': float(row.get('relevance_score', 0)) if row.get('relevance_score') else None
                    }
                    news_list.append(news_item)
                
                logger.info(f"✅ [数据库查询] 成功获取新闻: {stock_code}, {len(news_list)} 条（日期范围: {start_date} 至 {end_date}）")
                
                # 分析数据质量
                if len(news_list) == 0:
                    logger.warning(f"⚠️ [数据库查询] 查询结果为空: {stock_code}, 可能原因: 1) 该日期范围内没有新闻 2) 所有新闻都被过滤（社交媒体/论坛） 3) 数据库中没有该股票的数据")
                elif len(news_list) < limit * 0.5:
                    logger.warning(f"⚠️ [数据库查询] 新闻数量较少: {stock_code}, {len(news_list)}/{limit}，可能数据不足")
                
                return news_list
            
            logger.warning(f"⚠️ [数据库查询] 查询结果为空: {stock_code}, 日期范围: {start_date} 至 {end_date}")
            return []
            
        except Exception as e:
            logger.error(f"❌ [数据库查询] 查询异常: {stock_code}, 错误: {e}", exc_info=True)
            logger.error(f"❌ [数据库查询] 可能原因: 1) SQL语法错误 2) 数据库连接问题 3) 表不存在或字段不匹配 4) 参数类型错误")
            return []
    
    def _save_news_to_database(self, stock_code: str, news_list: List[Dict[str, Any]]):
        """保存新闻到数据库"""
        try:
            db = self._get_db()
            if db is None or not news_list:
                return
            
            # 尝试获取或创建 profile_id
            profile_id = self._get_or_create_profile_id(stock_code)
            if profile_id is None:
                logger.debug(f"无法获取 profile_id，跳过保存新闻: {stock_code}")
                return
            
            # 使用 company_profile_news 表
            sql = """
                INSERT INTO company_profile_news 
                (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                 news_type, sentiment, importance, relevance_score)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    content = VALUES(content),
                    summary = VALUES(summary),
                    sentiment = VALUES(sentiment),
                    importance = VALUES(importance),
                    relevance_score = VALUES(relevance_score),
                    updated_at = NOW()
            """
            
            saved_count = 0
            for news in news_list:
                try:
                    # 解析发布时间
                    publish_time = news.get('publish_time', '')
                    news_date = None
                    news_time = None
                    
                    if publish_time:
                        try:
                            if isinstance(publish_time, str):
                                # 尝试解析不同的日期格式
                                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y/%m/%d %H:%M:%S', '%Y/%m/%d']:
                                    try:
                                        dt = datetime.strptime(publish_time, fmt)
                                        news_date = dt.date()
                                        news_time = dt
                                        break
                                    except ValueError:
                                        continue
                            elif isinstance(publish_time, datetime):
                                news_date = publish_time.date()
                                news_time = publish_time
                        except Exception:
                            pass
                    
                    if news_date is None:
                        news_date = datetime.now().date()
                    if news_time is None:
                        news_time = datetime.now()
                    
                    # 检查是否已存在（通过 URL）
                    url = news.get('url', '')
                    if url:
                        check_sql = "SELECT id FROM company_profile_news WHERE code = %s AND url = %s LIMIT 1"
                        existing = db.query(check_sql, stock_code, url)
                        if existing:
                            continue  # 已存在，跳过
                    
                    # 插入数据
                    db.execute(sql,
                        profile_id,
                        stock_code,
                        news_date,
                        news_time,
                        news.get('title', '')[:500],  # 限制长度
                        news.get('content', ''),
                        news.get('summary', ''),
                        news.get('source', ''),
                        url[:500],  # 限制长度
                        news.get('news_type', ''),
                        news.get('sentiment', ''),
                        news.get('importance', 0),
                        news.get('relevance_score')
                    )
                    saved_count += 1
                except Exception as e:
                    logger.debug(f"保存单条新闻失败: {e}")
                    continue
            
            if saved_count > 0:
                logger.info(f"已保存 {saved_count} 条新闻到数据库")
            
            # 尝试保存到 Supermemory
            try:
                from joestock.lib.storage.supermemory_integration_helper import save_news_with_supermemory
                supermemory_count = save_news_with_supermemory(
                    stock_code=stock_code,
                    news_list=news_list,
                    news_source="database"
                )
                if supermemory_count > 0:
                    logger.info(f"已保存 {supermemory_count} 条新闻到 Supermemory: {stock_code}")
            except Exception as sm_error:
                logger.debug(f"保存新闻到 Supermemory 失败（非关键）: {sm_error}")
            
        except Exception as e:
            logger.warning(f"保存新闻到数据库失败: {e}")
    
    def _get_social_media_from_database(
        self, 
        stock_code: str, 
        start_date: datetime.date, 
        end_date: datetime.date, 
        limit: int
    ) -> List[Dict[str, Any]]:
        """从数据库获取社交媒体信息"""
        try:
            db = self._get_db()
            if db is None:
                return []
            
            # 使用 company_profile_news 表，通过 source 字段区分社交媒体
            # 或者创建一个新表，这里暂时使用 company_profile_news 表
            sql = """
                SELECT title, content, url, source, news_time as publish_time, 
                       sentiment, summary
                FROM company_profile_news
                WHERE code = %s 
                  AND news_date >= %s 
                  AND news_date <= %s
                  AND (source LIKE %s OR source LIKE %s OR source LIKE %s)
                ORDER BY news_time DESC
                LIMIT %s
            """
            
            # 社交媒体来源关键词
            social_sources = ['%贴吧%', '%微博%', '%雪球%', '%股吧%', '%论坛%']
            result = db.query(sql, stock_code, start_date, end_date, 
                            social_sources[0], social_sources[1], social_sources[2], limit)
            
            if result:
                posts_list = []
                for row in result:
                    post_item = {
                        'title': row.get('title', ''),
                        'content': row.get('content', ''),
                        'url': row.get('url', ''),
                        'source': row.get('source', ''),
                        'publish_time': row.get('publish_time', ''),
                        'sentiment': row.get('sentiment', ''),
                        'summary': row.get('summary', '')
                    }
                    posts_list.append(post_item)
                
                logger.debug(f"从数据库获取到 {len(posts_list)} 条社交媒体信息")
                return posts_list
            
            return []
            
        except Exception as e:
            logger.debug(f"从数据库获取社交媒体失败: {e}")
            return []
    
    def _save_social_media_to_database(self, stock_code: str, posts_list: List[Dict[str, Any]]):
        """保存社交媒体信息到数据库"""
        try:
            db = self._get_db()
            if db is None or not posts_list:
                return
            
            # 尝试获取或创建 profile_id
            profile_id = self._get_or_create_profile_id(stock_code)
            if profile_id is None:
                logger.debug(f"无法获取 profile_id，跳过保存社交媒体: {stock_code}")
                return
            
            # 使用 company_profile_news 表，通过 source 字段标识为社交媒体
            sql = """
                INSERT INTO company_profile_news 
                (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                 news_type, sentiment)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    content = VALUES(content),
                    summary = VALUES(summary),
                    sentiment = VALUES(sentiment),
                    updated_at = NOW()
            """
            
            saved_count = 0
            for post in posts_list:
                try:
                    # 解析发布时间
                    publish_time = post.get('publish_time', '')
                    news_date = None
                    news_time = None
                    
                    if publish_time:
                        try:
                            if isinstance(publish_time, str):
                                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y/%m/%d %H:%M:%S', '%Y/%m/%d']:
                                    try:
                                        dt = datetime.strptime(publish_time, fmt)
                                        news_date = dt.date()
                                        news_time = dt
                                        break
                                    except ValueError:
                                        continue
                            elif isinstance(publish_time, datetime):
                                news_date = publish_time.date()
                                news_time = publish_time
                        except Exception:
                            pass
                    
                    if news_date is None:
                        news_date = datetime.now().date()
                    if news_time is None:
                        news_time = datetime.now()
                    
                    # 检查是否已存在（通过 URL）
                    url = post.get('url', '')
                    if url:
                        check_sql = "SELECT id FROM company_profile_news WHERE code = %s AND url = %s LIMIT 1"
                        existing = db.query(check_sql, stock_code, url)
                        if existing:
                            continue  # 已存在，跳过
                    
                    # 插入数据
                    db.execute(sql,
                        profile_id,
                        stock_code,
                        news_date,
                        news_time,
                        post.get('title', '')[:500],
                        post.get('content', ''),
                        post.get('summary', ''),
                        post.get('source', ''),
                        url[:500],
                        'social_media',  # 标识为社交媒体
                        post.get('sentiment', '')
                    )
                    saved_count += 1
                except Exception as e:
                    logger.debug(f"保存单条社交媒体信息失败: {e}")
                    continue
            
            if saved_count > 0:
                logger.info(f"已保存 {saved_count} 条社交媒体信息到数据库")
            
        except Exception as e:
            logger.warning(f"保存社交媒体到数据库失败: {e}")
    
    def _get_or_create_profile_id(self, stock_code: str) -> Optional[int]:
        """获取或创建 profile_id"""
        try:
            db = self._get_db()
            if db is None:
                return None
            
            # 先尝试获取现有的 profile_id
            sql = "SELECT id FROM company_profile WHERE code = %s LIMIT 1"
            result = db.query(sql, stock_code)
            
            if result and len(result) > 0:
                return result[0].get('id')
            
            # 如果没有，尝试创建（需要股票名称）
            try:
                # 获取股票名称
                import joestock.core.tablestructure as tbs
                table_name = tbs.TABLE_CN_STOCK_SPOT['name']
                stock_sql = f"SELECT name FROM `{table_name}` WHERE code = %s ORDER BY date DESC LIMIT 1"
                stock_result = db.query(stock_sql, stock_code)
                stock_name = stock_result[0].get('name', '') if stock_result else stock_code
            except Exception:
                stock_name = stock_code
            
            # 创建新的 profile
            insert_sql = """
                INSERT INTO company_profile (code, name, created_at, updated_at)
                VALUES (%s, %s, NOW(), NOW())
            """
            db.execute(insert_sql, stock_code, stock_name)
            
            # 获取新创建的 profile_id
            result = db.query(sql, stock_code)
            if result and len(result) > 0:
                return result[0].get('id')
            
            return None
            
        except Exception as e:
            logger.debug(f"获取或创建 profile_id 失败: {e}")
            return None
    
    def _merge_news(self, db_news: List[Dict], crawled_news: List[Dict]) -> List[Dict]:
        """合并新闻列表（去重）"""
        # 使用 URL 作为唯一标识
        seen_urls = set()
        merged = []
        
        # 先添加数据库中的新闻
        for news in db_news:
            url = news.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                merged.append(news)
        
        # 再添加爬取的新闻（去重）
        for news in crawled_news:
            url = news.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                merged.append(news)
            elif not url:
                # 没有URL的新闻，使用标题作为标识
                title = news.get('title', '')
                if title and title not in seen_urls:
                    seen_urls.add(title)
                    merged.append(news)
        
        # 按发布时间排序（最新的在前）
        try:
            merged.sort(key=lambda x: self._parse_time(x.get('publish_time', '')), reverse=True)
        except Exception:
            pass
        
        return merged
    
    def _merge_social_media(self, db_posts: List[Dict], crawled_posts: List[Dict]) -> List[Dict]:
        """合并社交媒体列表（去重）"""
        # 使用 URL 作为唯一标识
        seen_urls = set()
        merged = []
        
        # 先添加数据库中的帖子
        for post in db_posts:
            url = post.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                merged.append(post)
        
        # 再添加爬取的帖子（去重）
        for post in crawled_posts:
            url = post.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                merged.append(post)
            elif not url:
                # 没有URL的帖子，使用标题+内容作为标识
                title = post.get('title', '')
                content = post.get('content', '')
                key = f"{title}_{content}"[:100]
                if key and key not in seen_urls:
                    seen_urls.add(key)
                    merged.append(post)
        
        # 按发布时间排序（最新的在前）
        try:
            merged.sort(key=lambda x: self._parse_time(x.get('publish_time', '')), reverse=True)
        except Exception:
            pass
        
        return merged
    
    def _news_exists_in_list(self, news: Dict, news_list: List[Dict]) -> bool:
        """检查新闻是否已存在于列表中"""
        url = news.get('url', '')
        if url:
            return any(item.get('url') == url for item in news_list)
        title = news.get('title', '')
        if title:
            return any(item.get('title') == title for item in news_list)
        return False
    
    def _social_media_exists_in_list(self, post: Dict, posts_list: List[Dict]) -> bool:
        """检查社交媒体是否已存在于列表中"""
        url = post.get('url', '')
        if url:
            return any(item.get('url') == url for item in posts_list)
        title = post.get('title', '')
        content = post.get('content', '')
        if title or content:
            return any(
                item.get('title') == title and item.get('content') == content
                for item in posts_list
            )
        return False
    
    def _parse_time(self, time_str: str) -> datetime:
        """解析时间字符串"""
        if not time_str:
            return datetime.min
        
        if isinstance(time_str, datetime):
            return time_str
        
        for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y/%m/%d %H:%M:%S', '%Y/%m/%d']:
            try:
                return datetime.strptime(str(time_str), fmt)
            except ValueError:
                continue
        
        return datetime.min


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

