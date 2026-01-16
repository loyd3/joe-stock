#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公司档案自动建档服务

在AI分析时自动创建或更新公司档案，并归档所有相关数据
"""

import logging
import json
from typing import Optional, Dict, Any, List
from datetime import datetime, date, timedelta
from decimal import Decimal

import joestock.lib.database as mdb
from joestock.aianalysis.services.data_service import DataService

logger = logging.getLogger(__name__)


class ProfileService:
    """公司档案自动建档服务"""
    
    def __init__(self):
        self.db = mdb.DB()
        self.data_service = DataService()
    
    def auto_create_profile_from_analysis(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        analysis_date: Optional[str] = None,
        analysis_result: Optional[Dict[str, Any]] = None,
        background: bool = True
    ) -> Optional[int]:
        """
        从AI分析结果自动创建或更新公司档案
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选，会自动获取）
            analysis_date: 分析日期（可选，默认今天）
            analysis_result: AI分析结果（可选）
            background: 是否后台执行数据归档
            
        Returns:
            档案ID，如果失败则返回None
        """
        try:
            if not analysis_date:
                analysis_date = datetime.now().strftime('%Y-%m-%d')
            
            # 1. 获取或创建档案
            profile_id = self._get_or_create_profile(stock_code, stock_name)
            if not profile_id:
                logger.error(f"无法创建或获取档案: {stock_code}")
                return None
            
            logger.info(f"✅ 档案已就绪: code={stock_code}, profile_id={profile_id}")
            
            # 2. 归档所有数据（后台执行，不阻塞）
            if background:
                try:
                    # 使用异步方式执行，不阻塞当前请求
                    import threading
                    thread = threading.Thread(
                        target=self._archive_all_data_sync,
                        args=(profile_id, stock_code, analysis_date, analysis_result),
                        daemon=True
                    )
                    thread.start()
                    logger.info(f"📦 数据归档任务已在后台启动: {stock_code}")
                except Exception as e:
                    logger.warning(f"后台归档启动失败，改为同步执行: {e}")
                    self._archive_all_data_sync(profile_id, stock_code, analysis_date, analysis_result)
            else:
                self._archive_all_data_sync(profile_id, stock_code, analysis_date, analysis_result)
            
            return profile_id
            
        except Exception as e:
            logger.error(f"❌ 自动建档失败: {e}", exc_info=True)
            return None
    
    def _get_or_create_profile(self, stock_code: str, stock_name: Optional[str] = None) -> Optional[int]:
        """获取或创建档案"""
        try:
            # 先查找
            sql = "SELECT id, name FROM company_profile WHERE code = %s"
            result = self.db.query(sql, stock_code)
            
            if result and len(result) > 0:
                profile_id = result[0]['id']
                # 如果提供了新名称，更新名称
                if stock_name and stock_name != result[0].get('name'):
                    update_sql = "UPDATE company_profile SET name = %s, updated_at = NOW() WHERE id = %s"
                    self.db.execute(update_sql, stock_name, profile_id)
                return profile_id
            
            # 如果没有提供名称，尝试获取
            if not stock_name:
                stock_info = self.data_service.get_china_stock_info(stock_code)
                if stock_info:
                    stock_name = stock_info.get('name', stock_code)
                else:
                    # 从数据库获取
                    name_sql = "SELECT name FROM cn_stock_spot WHERE code = %s ORDER BY date DESC LIMIT 1"
                    name_result = self.db.query(name_sql, stock_code)
                    stock_name = name_result[0]['name'] if name_result else stock_code
            
            # 获取行业信息
            industry = None
            fundamentals = self.data_service.get_china_stock_fundamentals(stock_code)
            if fundamentals:
                industry = fundamentals.get('industry')
            
            # 创建档案
            insert_sql = """
                INSERT INTO company_profile 
                (code, name, market_type, industry, profile_status, created_at, updated_at)
                VALUES (%s, %s, 'A股', %s, 'active', NOW(), NOW())
            """
            profile_id = self.db.execute(insert_sql, stock_code, stock_name, industry)
            
            logger.info(f"✅ 自动创建档案: code={stock_code}, name={stock_name}, profile_id={profile_id}")
            return profile_id
            
        except Exception as e:
            logger.error(f"获取或创建档案失败: {e}", exc_info=True)
            return None
    
    def _archive_all_data_sync(
        self,
        profile_id: int,
        stock_code: str,
        analysis_date: str,
        analysis_result: Optional[Dict[str, Any]] = None
    ):
        """同步归档所有数据"""
        try:
            logger.info(f"📦 开始归档数据: code={stock_code}, date={analysis_date}")
            
            # 归档各类数据
            self._archive_fundamentals_data(profile_id, stock_code, analysis_date)
            self._archive_stock_data(profile_id, stock_code, analysis_date)
            self._archive_news_data(profile_id, stock_code, analysis_date)
            self._archive_social_media_data(profile_id, stock_code, analysis_date)
            self._archive_analysis_result(profile_id, stock_code, analysis_date, analysis_result)
            
            # 更新档案的更新时间（注意：company_profile 表中没有 last_analysis_date 字段）
            # 可以通过 updated_at 字段来追踪最后更新时间
            update_sql = "UPDATE company_profile SET updated_at = NOW() WHERE id = %s"
            self.db.execute(update_sql, profile_id)
            
            logger.info(f"✅ 数据归档完成: code={stock_code}, profile_id={profile_id}")
            
        except Exception as e:
            logger.error(f"❌ 数据归档失败: {e}", exc_info=True)
    
    def _archive_fundamentals_data(self, profile_id: int, stock_code: str, data_date: str):
        """归档财务数据"""
        try:
            fundamentals = self.data_service.get_china_stock_fundamentals(stock_code)
            if not fundamentals:
                logger.debug(f"财务数据为空，跳过归档: {stock_code}")
                return
            
            # 检查是否已归档
            check_sql = """
                SELECT id FROM company_profile_data 
                WHERE profile_id = %s AND code = %s AND date = %s 
                AND data_type = 'fundamentals' AND data_key = 'financial_data'
            """
            existing = self.db.query(check_sql, profile_id, stock_code, data_date)
            
            if not existing or len(existing) == 0:
                insert_sql = """
                    INSERT INTO company_profile_data 
                    (profile_id, code, date, data_type, data_category, data_key, data_value, data_source, data_quality)
                    VALUES (%s, %s, %s, 'fundamentals', '财务数据', 'financial_data', %s, 'data_service', 'excellent')
                """
                self.db.execute(insert_sql, profile_id, stock_code, data_date,
                              json.dumps(fundamentals, cls=self._MyEncoder, ensure_ascii=False))
                logger.info(f"✅ 财务数据已归档: {stock_code}, date={data_date}")
            else:
                logger.debug(f"财务数据已存在，跳过: {stock_code}, date={data_date}")
                
        except Exception as e:
            logger.warning(f"归档财务数据失败: {e}")
    
    def _archive_stock_data(self, profile_id: int, stock_code: str, data_date: str):
        """归档股票交易数据"""
        try:
            # 从数据库获取股票数据
            sql = """
                SELECT * FROM cn_stock_spot 
                WHERE code = %s AND date = %s
                LIMIT 1
            """
            stock_data = self.db.query(sql, stock_code, data_date)
            
            if stock_data and len(stock_data) > 0:
                item = stock_data[0]
                
                # 检查是否已归档
                check_sql = """
                    SELECT id FROM company_profile_data 
                    WHERE profile_id = %s AND code = %s AND date = %s 
                    AND data_type = 'stock_data' AND data_key = 'daily_spot'
                """
                existing = self.db.query(check_sql, profile_id, stock_code, data_date)
                
                if not existing or len(existing) == 0:
                    insert_sql = """
                        INSERT INTO company_profile_data 
                        (profile_id, code, date, data_type, data_category, data_key, data_value, data_source)
                        VALUES (%s, %s, %s, 'stock_data', '基础数据', 'daily_spot', %s, 'cn_stock_spot')
                    """
                    self.db.execute(insert_sql, profile_id, stock_code, data_date,
                                  json.dumps(item, cls=self._MyEncoder, ensure_ascii=False))
                    logger.info(f"✅ 股票数据已归档: {stock_code}, date={data_date}")
            else:
                logger.debug(f"股票数据不存在: {stock_code}, date={data_date}")
                
        except Exception as e:
            logger.warning(f"归档股票数据失败: {e}")
    
    def _archive_news_data(self, profile_id: int, stock_code: str, data_date: str):
        """归档新闻数据"""
        try:
            # 获取新闻数据（最近7天）
            news_list = self.data_service.get_stock_news(
                stock_code=stock_code,
                days=7,
                max_news=50
            )
            
            if not news_list:
                logger.debug(f"新闻数据为空，跳过归档: {stock_code}")
                return
            
            archived_count = 0
            for news in news_list:
                try:
                    # 解析发布时间
                    publish_time = news.get('publish_time', '')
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
                        news_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                    if news_time is None:
                        news_time = datetime.strptime(data_date, '%Y-%m-%d')
                    
                    # 检查是否已归档（通过URL）
                    url = news.get('url', '')
                    if url:
                        check_sql = """
                            SELECT id FROM company_profile_news 
                            WHERE profile_id = %s AND code = %s AND url = %s
                        """
                        existing = self.db.query(check_sql, profile_id, stock_code, url)
                        if existing:
                            continue
                    
                    # 归档新闻
                    insert_sql = """
                        INSERT INTO company_profile_news 
                        (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                         news_type, sentiment, importance, relevance_score)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    self.db.execute(insert_sql,
                        profile_id, stock_code, news_date, news_time,
                        news.get('title', '')[:500],
                        news.get('content', ''),
                        news.get('summary', ''),
                        news.get('source', ''),
                        url[:500],
                        news.get('news_type', 'general'),
                        news.get('sentiment', ''),
                        news.get('importance', 50),
                        news.get('relevance_score', 0.5)
                    )
                    archived_count += 1
                except Exception as e:
                    logger.debug(f"归档单条新闻失败: {e}")
                    continue
            
            if archived_count > 0:
                logger.info(f"✅ 新闻数据已归档: {stock_code}, 共 {archived_count} 条")
                
        except Exception as e:
            logger.warning(f"归档新闻数据失败: {e}")
    
    def _archive_social_media_data(self, profile_id: int, stock_code: str, data_date: str):
        """归档社交媒体数据"""
        try:
            # 获取社交媒体数据（最近7天）
            social_list = self.data_service.get_social_media(
                stock_code=stock_code,
                days=7,
                max_posts=50
            )
            
            if not social_list:
                logger.debug(f"社交媒体数据为空，跳过归档: {stock_code}")
                return
            
            archived_count = 0
            for post in social_list:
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
                        news_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                    if news_time is None:
                        news_time = datetime.strptime(data_date, '%Y-%m-%d')
                    
                    # 检查是否已归档（通过URL）
                    url = post.get('url', '')
                    if url:
                        check_sql = """
                            SELECT id FROM company_profile_news 
                            WHERE profile_id = %s AND code = %s AND url = %s
                        """
                        existing = self.db.query(check_sql, profile_id, stock_code, url)
                        if existing:
                            continue
                    
                    # 归档社交媒体（使用news表，通过news_type标识）
                    insert_sql = """
                        INSERT INTO company_profile_news 
                        (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                         news_type, sentiment)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    self.db.execute(insert_sql,
                        profile_id, stock_code, news_date, news_time,
                        post.get('title', '')[:500],
                        post.get('content', ''),
                        post.get('summary', ''),
                        post.get('source', ''),
                        url[:500],
                        'social_media',
                        post.get('sentiment', '')
                    )
                    archived_count += 1
                except Exception as e:
                    logger.debug(f"归档单条社交媒体失败: {e}")
                    continue
            
            if archived_count > 0:
                logger.info(f"✅ 社交媒体数据已归档: {stock_code}, 共 {archived_count} 条")
                
        except Exception as e:
            logger.warning(f"归档社交媒体数据失败: {e}")
    
    def _archive_analysis_result(
        self,
        profile_id: int,
        stock_code: str,
        analysis_date: str,
        analysis_result: Optional[Dict[str, Any]] = None
    ):
        """归档AI分析结果"""
        try:
            if not analysis_result:
                logger.debug(f"分析结果为空，跳过归档: {stock_code}")
                return
            
            # 检查是否已归档
            check_sql = """
                SELECT id FROM company_profile_analysis 
                WHERE profile_id = %s AND code = %s AND analysis_date = %s
            """
            existing = self.db.query(check_sql, profile_id, stock_code, analysis_date)
            
            if not existing or len(existing) == 0:
                # 归档分析结果
                # 注意：使用 recommendations 字段而不是 investment_recommendation
                insert_sql = """
                    INSERT INTO company_profile_analysis 
                    (profile_id, code, analysis_date, analysis_type, analysis_scope, 
                     analysis_result, key_findings, recommendations, risk_assessment, 
                     confidence_score, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'completed')
                """
                # 兼容 investment_recommendation 和 recommendations 两种字段名
                recommendation = analysis_result.get('recommendations') or analysis_result.get('investment_recommendation') or ''
                self.db.execute(insert_sql,
                    profile_id, stock_code, analysis_date,
                    analysis_result.get('analysis_type', 'comprehensive'),
                    analysis_result.get('analysis_scope', 'full'),
                    json.dumps(analysis_result, cls=self._MyEncoder, ensure_ascii=False),
                    analysis_result.get('key_findings', ''),
                    recommendation,
                    analysis_result.get('risk_assessment', ''),
                    analysis_result.get('confidence_score', 0.5)
                )
                logger.info(f"✅ 分析结果已归档: {stock_code}, date={analysis_date}")
            else:
                logger.debug(f"分析结果已存在，跳过: {stock_code}, date={analysis_date}")
                
        except Exception as e:
            logger.warning(f"归档分析结果失败: {e}")
    
    class _MyEncoder(json.JSONEncoder):
        """自定义 JSON 编码器"""
        def default(self, obj):
            if isinstance(obj, date):
                return obj.strftime("%Y-%m-%d")
            elif isinstance(obj, datetime):
                return obj.strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(obj, Decimal):
                return float(obj)
            else:
                return json.JSONEncoder.default(self, obj)


# 全局单例实例
_profile_service_instance = None


def get_profile_service() -> ProfileService:
    """
    获取档案服务单例实例
    
    Returns:
        ProfileService 实例
    """
    global _profile_service_instance
    if _profile_service_instance is None:
        _profile_service_instance = ProfileService()
    return _profile_service_instance

