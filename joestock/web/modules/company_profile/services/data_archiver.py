#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
公司档案数据归档服务
自动收集并归档股票数据、新闻、指标等到公司档案
"""

import logging
import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, Dict, Any, List

import joestock.lib.database as mdb


logger = logging.getLogger(__name__)


class CompanyProfileDataArchiver:
    """公司档案数据归档服务"""
    
    def __init__(self):
        self.db = mdb.DB()
    
    def archive_stock_data(self, code: str, profile_id: Optional[int] = None, days: int = 30):
        """
        归档股票数据到档案
        
        Args:
            code: 股票代码
            profile_id: 档案ID（如果为None，会根据code查找）
            days: 归档天数（默认30天）
        """
        try:
            # 获取或创建档案
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    logger.error(f"无法获取或创建档案: {code}")
                    return False
            
            # 获取股票数据
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            sql = """
                SELECT * FROM cn_stock_spot 
                WHERE code = %s AND date >= %s AND date <= %s
                ORDER BY date DESC
            """
            stock_data = self.db.query(sql, code, start_date, end_date)
            
            archived_count = 0
            for item in stock_data:
                data_date = item.get('date')
                if isinstance(data_date, str):
                    data_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                
                # 检查是否已归档
                check_sql = """
                    SELECT id FROM company_profile_data 
                    WHERE profile_id = %s AND code = %s AND date = %s 
                    AND data_type = 'stock_data' AND data_key = 'daily_spot'
                """
                existing = self.db.query(check_sql, profile_id, code, data_date)
                
                if not existing or len(existing) == 0:
                    # 归档数据
                    insert_sql = """
                        INSERT INTO company_profile_data 
                        (profile_id, code, date, data_type, data_category, data_key, data_value, data_source)
                        VALUES (%s, %s, %s, 'stock_data', '基础数据', 'daily_spot', %s, 'cn_stock_spot')
                    """
                    self.db.execute(insert_sql, profile_id, code, data_date, 
                                  json.dumps(item, cls=self._MyEncoder, ensure_ascii=False))
                    archived_count += 1
            
            logger.info(f"归档股票数据完成: code={code}, profile_id={profile_id}, 归档{archived_count}条")
            return True
            
        except Exception as e:
            logger.error(f"归档股票数据失败: {e}", exc_info=True)
            return False
    
    def archive_indicators_data(self, code: str, profile_id: Optional[int] = None, days: int = 30):
        """
        归档指标数据到档案
        
        Args:
            code: 股票代码
            profile_id: 档案ID
            days: 归档天数
        """
        try:
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    return False
            
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            sql = """
                SELECT * FROM cn_stock_indicators 
                WHERE code = %s AND date >= %s AND date <= %s
                ORDER BY date DESC
            """
            indicators_data = self.db.query(sql, code, start_date, end_date)
            
            archived_count = 0
            for item in indicators_data:
                data_date = item.get('date')
                if isinstance(data_date, str):
                    data_date = datetime.strptime(data_date, '%Y-%m-%d').date()
                
                # 检查是否已归档
                check_sql = """
                    SELECT id FROM company_profile_data 
                    WHERE profile_id = %s AND code = %s AND date = %s 
                    AND data_type = 'indicators' AND data_key = 'technical_indicators'
                """
                existing = self.db.query(check_sql, profile_id, code, data_date)
                
                if not existing or len(existing) == 0:
                    insert_sql = """
                        INSERT INTO company_profile_data 
                        (profile_id, code, date, data_type, data_category, data_key, data_value, data_source)
                        VALUES (%s, %s, %s, 'indicators', '技术指标', 'technical_indicators', %s, 'cn_stock_indicators')
                    """
                    self.db.execute(insert_sql, profile_id, code, data_date,
                                  json.dumps(item, cls=self._MyEncoder, ensure_ascii=False))
                    archived_count += 1
            
            logger.info(f"归档指标数据完成: code={code}, 归档{archived_count}条")
            return True
            
        except Exception as e:
            logger.error(f"归档指标数据失败: {e}", exc_info=True)
            return False
    
    def archive_news_data(self, code: str, profile_id: Optional[int] = None, days: int = 30):
        """
        归档新闻数据到档案（优化版：智能数据获取）
        
        策略：
        1. 优先从数据库获取新闻数据
        2. 如果数据库数据不足一周，则从网络获取
        3. 新闻爬取不包含股吧等论坛内容
        
        Args:
            code: 股票代码
            profile_id: 档案ID
            days: 归档天数
        """
        try:
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    return False
            
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            # 1. 检查数据库中已有的新闻数据（至少需要一周的数据）
            check_sql = """
                SELECT COUNT(DISTINCT news_date) as day_count, COUNT(*) as total_count
                FROM company_profile_news 
                WHERE profile_id = %s AND code = %s 
                AND news_date >= %s AND news_date <= %s
                AND news_type != 'social_media'  -- 排除社交媒体类型
            """
            db_stats = self.db.query(check_sql, profile_id, code, start_date, end_date)
            db_day_count = db_stats[0].get('day_count', 0) if db_stats else 0
            db_total_count = db_stats[0].get('total_count', 0) if db_stats else 0
            
            # 2. 如果数据库数据不足一周（7天），则从网络获取
            min_required_days = 7
            if db_day_count < min_required_days:
                logger.info(f"数据库新闻数据不足一周（{db_day_count}天），将从网络获取: code={code}")
                
                # 使用 DataService 获取新闻（会自动排除股吧等论坛）
                from joestock.aianalysis.services.data_service import DataService
                data_service = DataService()
                
                # 获取新闻（DataService 会自动排除论坛类新闻）
                news_list = data_service.get_stock_news(
                    stock_code=code,
                    days=days,
                    max_news=100,  # 获取更多新闻以确保有足够数据
                    use_ai=True,
                    ai_provider="deepseek"
                )
                
                # 归档从网络获取的新闻
                if news_list:
                    archived_count = 0
                    for news_item in news_list:
                        try:
                            # 解析发布时间
                            publish_time = news_item.get('publish_time', '')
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
                                news_date = date.today()
                            if news_time is None:
                                news_time = datetime.now()
                            
                            # 检查是否已归档（通过URL）
                            url = news_item.get('url', '')
                            if url:
                                check_sql = """
                                    SELECT id FROM company_profile_news 
                                    WHERE profile_id = %s AND code = %s AND url = %s
                                """
                                existing = self.db.query(check_sql, profile_id, code, url)
                                if existing:
                                    continue  # 已存在，跳过
                            
                            # 归档新闻（确保不是社交媒体类型）
                            insert_sql = """
                                INSERT INTO company_profile_news 
                                (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                                 news_type, sentiment, importance, relevance_score)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """
                            self.db.execute(insert_sql,
                                profile_id, code, news_date, news_time,
                                news_item.get('title', '')[:500],
                                news_item.get('content', ''),
                                news_item.get('summary', ''),
                                news_item.get('source', '网络爬取'),
                                url[:500],
                                'news',  # 明确标记为新闻类型，不是社交媒体
                                news_item.get('sentiment', ''),
                                news_item.get('importance', 50),
                                news_item.get('relevance_score', 0.5)
                            )
                            archived_count += 1
                        except Exception as e:
                            logger.debug(f"归档单条新闻失败: {e}")
                            continue
                    
                    logger.info(f"✅ 从网络获取并归档新闻: code={code}, 归档{archived_count}条")
                else:
                    logger.warning(f"⚠️ 从网络获取新闻为空: code={code}")
            else:
                logger.info(f"✅ 数据库新闻数据充足（{db_day_count}天，{db_total_count}条），无需从网络获取: code={code}")
            
            # 3. 从AI分析表获取新闻（补充）
            sql = """
                SELECT date, news_report, market_report, social_report 
                FROM cn_stock_ai_analysis 
                WHERE code = %s AND date >= %s AND date <= %s
                AND (news_report IS NOT NULL OR market_report IS NOT NULL OR social_report IS NOT NULL)
                ORDER BY date DESC
            """
            news_data = self.db.query(sql, code, start_date, end_date)
            
            archived_count = 0
            for item in news_data:
                news_date = item.get('date')
                if isinstance(news_date, str):
                    news_date = datetime.strptime(news_date, '%Y-%m-%d').date()
                
                # 处理新闻报告
                news_report = item.get('news_report')
                if news_report:
                    # 简单解析新闻（实际应该更复杂）
                    news_items = self._parse_news_report(news_report)
                    for news_item in news_items:
                        # 检查是否已归档
                        check_sql = """
                            SELECT id FROM company_profile_news 
                            WHERE profile_id = %s AND code = %s AND news_date = %s 
                            AND title = %s
                        """
                        existing = self.db.query(check_sql, profile_id, code, news_date, news_item.get('title', ''))
                        
                        if not existing or len(existing) == 0:
                            insert_sql = """
                                INSERT INTO company_profile_news 
                                (profile_id, code, news_date, title, content, summary, source, 
                                 news_type, relevance_score, importance)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """
                            self.db.execute(insert_sql,
                                profile_id, code, news_date,
                                news_item.get('title', ''),
                                news_item.get('content', ''),
                                news_item.get('summary', ''),
                                news_item.get('source', 'AI分析'),
                                'news',  # 明确标记为新闻类型
                                news_item.get('relevance_score', 0.5),
                                news_item.get('importance', 50)
                            )
                            archived_count += 1
            
            logger.info(f"归档新闻数据完成: code={code}, 归档{archived_count}条")
            return True
            
        except Exception as e:
            logger.error(f"归档新闻数据失败: {e}", exc_info=True)
            return False
    
    def archive_all_data(self, code: str, profile_id: Optional[int] = None, days: int = 30):
        """
        归档所有数据到档案（增强版）
        
        包括：股票数据、财务数据、技术指标、新闻、社交媒体等
        
        Args:
            code: 股票代码
            profile_id: 档案ID
            days: 归档天数
        """
        try:
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    return False
            
            # 归档各类数据
            self.archive_stock_data(code, profile_id, days)
            self.archive_indicators_data(code, profile_id, days)
            self.archive_news_data(code, profile_id, days)
            self.archive_fundamentals_data(code, profile_id)
            self.archive_social_media_data(code, profile_id, days)
            
            logger.info(f"归档所有数据完成: code={code}, profile_id={profile_id}")
            return True
            
        except Exception as e:
            logger.error(f"归档所有数据失败: {e}", exc_info=True)
            return False
    
    def archive_fundamentals_data(self, code: str, profile_id: Optional[int] = None):
        """
        归档财务数据到档案
        
        Args:
            code: 股票代码
            profile_id: 档案ID
        """
        try:
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    return False
            
            # 使用 DataService 获取完整财务数据
            from joestock.aianalysis.services.data_service import DataService
            data_service = DataService()
            
            fundamentals = data_service.get_china_stock_fundamentals(code)
            if not fundamentals:
                logger.debug(f"财务数据为空，跳过归档: {code}")
                return True
            
            # 获取数据日期（使用最新日期）
            data_date = fundamentals.get('date')
            if not data_date:
                from datetime import datetime
                data_date = datetime.now().strftime('%Y-%m-%d')
            
            # 检查是否已归档
            check_sql = """
                SELECT id FROM company_profile_data 
                WHERE profile_id = %s AND code = %s AND date = %s 
                AND data_type = 'fundamentals' AND data_key = 'financial_data'
            """
            existing = self.db.query(check_sql, profile_id, code, data_date)
            
            if not existing or len(existing) == 0:
                insert_sql = """
                    INSERT INTO company_profile_data 
                    (profile_id, code, date, data_type, data_category, data_key, data_value, data_source, data_quality)
                    VALUES (%s, %s, %s, 'fundamentals', '财务数据', 'financial_data', %s, 'data_service', 'excellent')
                """
                self.db.execute(insert_sql, profile_id, code, data_date,
                              json.dumps(fundamentals, cls=self._MyEncoder, ensure_ascii=False))
                logger.info(f"✅ 财务数据已归档: {code}, date={data_date}")
            else:
                logger.debug(f"财务数据已存在，跳过: {code}, date={data_date}")
            
            return True
            
        except Exception as e:
            logger.warning(f"归档财务数据失败: {e}", exc_info=True)
            return False
    
    def archive_social_media_data(self, code: str, profile_id: Optional[int] = None, days: int = 30):
        """
        归档社交媒体数据到档案（优化版：智能数据获取）
        
        策略：
        1. 优先从数据库获取社交媒体数据
        2. 如果数据库数据不足一周，则从网络获取
        3. 与新闻爬取完全分离
        
        Args:
            code: 股票代码
            profile_id: 档案ID
            days: 归档天数
        """
        try:
            if not profile_id:
                profile_id = self._get_or_create_profile(code)
                if not profile_id:
                    return False
            
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            # 1. 检查数据库中已有的社交媒体数据（至少需要一周的数据）
            check_sql = """
                SELECT COUNT(DISTINCT news_date) as day_count, COUNT(*) as total_count
                FROM company_profile_news 
                WHERE profile_id = %s AND code = %s 
                AND news_date >= %s AND news_date <= %s
                AND news_type = 'social_media'  -- 只统计社交媒体类型
            """
            db_stats = self.db.query(check_sql, profile_id, code, start_date, end_date)
            db_day_count = db_stats[0].get('day_count', 0) if db_stats else 0
            db_total_count = db_stats[0].get('total_count', 0) if db_stats else 0
            
            # 2. 如果数据库数据不足一周（7天），则从网络获取
            min_required_days = 7
            if db_day_count < min_required_days:
                logger.info(f"数据库社交媒体数据不足一周（{db_day_count}天），将从网络获取: code={code}")
                
                # 使用 DataService 获取社交媒体数据（与新闻爬取分离）
                from joestock.aianalysis.services.data_service import DataService
                data_service = DataService()
                
                social_list = data_service.get_social_media(
                    stock_code=code,
                    days=days,
                    max_posts=100
                )
                
                if not social_list:
                    logger.debug(f"从网络获取的社交媒体数据为空: {code}")
                else:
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
                                news_date = date.today()
                            if news_time is None:
                                news_time = datetime.now()
                            
                            # 检查是否已归档（通过URL）
                            url = post.get('url', '')
                            if url:
                                check_sql = """
                                    SELECT id FROM company_profile_news 
                                    WHERE profile_id = %s AND code = %s AND url = %s
                                """
                                existing = self.db.query(check_sql, profile_id, code, url)
                                if existing:
                                    continue
                            
                            # 归档社交媒体（使用news表，通过news_type标识为social_media）
                            insert_sql = """
                                INSERT INTO company_profile_news 
                                (profile_id, code, news_date, news_time, title, content, summary, source, url, 
                                 news_type, sentiment)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """
                            self.db.execute(insert_sql,
                                profile_id, code, news_date, news_time,
                                post.get('title', '')[:500],
                                post.get('content', ''),
                                post.get('summary', ''),
                                post.get('source', ''),
                                url[:500],
                                'social_media',  # 明确标记为社交媒体类型
                                post.get('sentiment', '')
                            )
                            archived_count += 1
                        except Exception as e:
                            logger.debug(f"归档单条社交媒体失败: {e}")
                            continue
                    
                    if archived_count > 0:
                        logger.info(f"✅ 从网络获取并归档社交媒体: {code}, 共 {archived_count} 条")
            else:
                logger.info(f"✅ 数据库社交媒体数据充足（{db_day_count}天，{db_total_count}条），无需从网络获取: code={code}")
            
            return True
            
        except Exception as e:
            logger.warning(f"归档社交媒体数据失败: {e}", exc_info=True)
            return False
    
    def _get_or_create_profile(self, code: str) -> Optional[int]:
        """获取或创建档案"""
        try:
            # 先查找
            sql = "SELECT id FROM company_profile WHERE code = %s"
            result = self.db.query(sql, code)
            
            if result and len(result) > 0:
                return result[0]['id']
            
            # 获取股票名称
            name_sql = "SELECT name FROM cn_stock_spot WHERE code = %s ORDER BY date DESC LIMIT 1"
            name_result = self.db.query(name_sql, code)
            name = name_result[0]['name'] if name_result else code
            
            # 创建档案
            insert_sql = """
                INSERT INTO company_profile (code, name, market_type, profile_status)
                VALUES (%s, %s, 'A股', 'active')
            """
            profile_id = self.db.execute(insert_sql, code, name)
            
            logger.info(f"自动创建档案: code={code}, name={name}, profile_id={profile_id}")
            return profile_id
            
        except Exception as e:
            logger.error(f"获取或创建档案失败: {e}")
            return None
    
    def _parse_news_report(self, news_report: str) -> List[Dict[str, Any]]:
        """解析新闻报告（简单实现）"""
        news_items = []
        
        # 这里应该实现更复杂的新闻解析逻辑
        # 暂时返回一个简单的新闻项
        if news_report and len(news_report.strip()) > 50:
            news_items.append({
                'title': news_report[:100] + '...' if len(news_report) > 100 else news_report,
                'content': news_report,
                'summary': news_report[:200] + '...' if len(news_report) > 200 else news_report,
                'source': 'AI分析',
                'type': 'general',
                'relevance_score': 0.7,
                'importance': 60
            })
        
        return news_items
    
    class _MyEncoder(json.JSONEncoder):
        """自定义 JSON 编码器"""
        def default(self, obj):
            if isinstance(obj, datetime.date):
                return obj.strftime("%Y-%m-%d")
            elif isinstance(obj, datetime.datetime):
                return obj.strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(obj, Decimal):
                return float(obj)
            else:
                return json.JSONEncoder.default(self, obj)
