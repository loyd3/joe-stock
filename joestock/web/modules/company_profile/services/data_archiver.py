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
        归档新闻数据到档案
        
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
            
            # 从AI分析表获取新闻
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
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
                                news_item.get('type', 'general'),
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
        归档所有数据到档案
        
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
            
            logger.info(f"归档所有数据完成: code={code}, profile_id={profile_id}")
            return True
            
        except Exception as e:
            logger.error(f"归档所有数据失败: {e}", exc_info=True)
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
