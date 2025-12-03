#!/usr/bin/env python3
"""
热点一览Handler
提供热点新闻数据的API接口
"""

import logging
import json
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict

from tornado import gen
from abc import ABC

import joestock.web.base as webBase
import joestock.lib.database as mdb
from joestock.tradingagents.dataflows.trendradar_data_service import get_trendradar_service

logger = logging.getLogger(__name__)


class HotspotOverviewHandler(webBase.BaseHandler, ABC):
    """热点一览Handler"""
    
    def _get_cached_news(self, target_date: date, filter_finance: bool, limit: int, max_cache_hours: int = 2) -> Optional[List[Dict]]:
        """
        从数据库获取缓存的热点新闻
        
        Args:
            target_date: 目标日期
            filter_finance: 是否过滤财经相关
            limit: 新闻条数限制
            max_cache_hours: 缓存最大有效时间（小时），超过此时间则视为过期，默认2小时
            
        Returns:
            新闻列表，如果不存在或已过期则返回None
        """
        try:
            sql = """
                SELECT news_data, total_count, updated_at 
                FROM hotspot_news_daily 
                WHERE date = %s AND filter_finance = %s AND news_limit = %s
                ORDER BY updated_at DESC 
                LIMIT 1
            """
            result = self.db.query(sql, target_date, 1 if filter_finance else 0, limit)
            if result and len(result) > 0:
                row = result[0]
                news_data = row.get('news_data')
                updated_at = row.get('updated_at')
                
                # 检查缓存是否过期
                if updated_at:
                    if isinstance(updated_at, str):
                        updated_at = datetime.strptime(updated_at, "%Y-%m-%d %H:%M:%S")
                    elif hasattr(updated_at, 'replace'):
                        # 处理 datetime 对象
                        pass
                    
                    # 计算时间差
                    time_diff = datetime.now() - updated_at
                    hours_diff = time_diff.total_seconds() / 3600
                    
                    if hours_diff > max_cache_hours:
                        logger.info(f"缓存数据已过期（{hours_diff:.1f}小时前更新），需要重新获取")
                        return None
                
                if news_data:
                    if isinstance(news_data, str):
                        news_list = json.loads(news_data)
                    else:
                        news_list = news_data
                    logger.info(f"从数据库获取缓存的热点新闻: {target_date}, 共 {len(news_list)} 条（{hours_diff:.1f}小时前更新）")
                    return news_list
        except Exception as e:
            logger.warning(f"从数据库获取缓存新闻失败: {e}")
        return None
    
    def _save_news_to_db(self, target_date: date, filter_finance: bool, limit: int, news_list: List[Dict]):
        """
        保存热点新闻到数据库
        
        Args:
            target_date: 目标日期
            filter_finance: 是否过滤财经相关
            limit: 新闻条数限制
            news_list: 新闻列表
        """
        try:
            # 先检查是否存在
            check_sql = """
                SELECT id FROM hotspot_news_daily 
                WHERE date = %s AND filter_finance = %s AND news_limit = %s
                LIMIT 1
            """
            existing = self.db.query(check_sql, target_date, 1 if filter_finance else 0, limit)
            
            news_json = json.dumps(news_list, ensure_ascii=False, default=str)
            total_count = len(news_list)
            
            if existing and len(existing) > 0:
                # 更新
                update_sql = """
                    UPDATE hotspot_news_daily 
                    SET news_data = %s, total_count = %s, updated_at = NOW()
                    WHERE date = %s AND filter_finance = %s AND news_limit = %s
                """
                self.db.execute(update_sql, news_json, total_count, target_date, 1 if filter_finance else 0, limit)
                logger.info(f"更新数据库热点新闻: {target_date}, 共 {total_count} 条")
            else:
                # 插入
                insert_sql = """
                    INSERT INTO hotspot_news_daily 
                    (date, filter_finance, news_limit, news_data, total_count)
                    VALUES (%s, %s, %s, %s, %s)
                """
                self.db.execute(insert_sql, target_date, 1 if filter_finance else 0, limit, news_json, total_count)
                logger.info(f"保存热点新闻到数据库: {target_date}, 共 {total_count} 条")
        except Exception as e:
            logger.error(f"保存热点新闻到数据库失败: {e}", exc_info=True)
    
    @gen.coroutine
    def get(self):
        """获取热点一览数据"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            date_str = self.get_argument("date", default=None, strip=True)
            platforms = self.get_argument("platforms", default=None, strip=True)
            limit = int(self.get_argument("limit", default=50, strip=True))
            mode = self.get_argument("mode", default="current", strip=True)  # current 或 daily
            filter_finance = self.get_argument("filter_finance", default="true", strip=True).lower() == "true"
            
            # 确定目标日期（如果没有指定，使用今天）
            if date_str:
                try:
                    target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                except ValueError:
                    self.write(json.dumps({
                        "status": "error",
                        "message": "日期格式错误，请使用 YYYY-MM-DD 格式",
                        "data": []
                    }, ensure_ascii=False))
                    self.finish()
                    return
            else:
                target_date = date.today()
            
            # 判断是否有搜索条件（平台筛选也算搜索条件）
            has_search_conditions = platforms is not None and platforms.strip() != ""
            
            # 只有在没有搜索条件的情况下才使用缓存（第一次进入页面）
            # 如果有搜索条件，每次都调用接口获取
            cached_news = None
            from_cache = False
            
            if not has_search_conditions:
                # 1. 没有搜索条件：先尝试从数据库获取当日数据
                cached_news = self._get_cached_news(target_date, filter_finance, limit)
                from_cache = cached_news is not None
                logger.info(f"无搜索条件，{'使用缓存' if from_cache else '缓存不存在，需要重新获取'}")
            else:
                logger.info(f"有搜索条件（platforms={platforms}），跳过缓存，直接调用接口")
            
            # 2. 如果数据库中没有当日数据，或者有搜索条件，则重新获取
            if cached_news is None:
                logger.info(f"数据库中没有 {target_date} 的数据，开始重新获取...")
                
                # 获取TrendRadar服务
                trendradar_service = get_trendradar_service()
                
                if not trendradar_service.is_available():
                    self.write(json.dumps({
                        "status": "error",
                        "message": "TrendRadar服务不可用，请检查配置",
                        "data": []
                    }, ensure_ascii=False))
                    self.finish()
                    return
                
                # 根据参数获取数据
                if date_str:
                    # 按日期获取
                    target_datetime = datetime.combine(target_date, datetime.min.time())
                    news_list = trendradar_service.get_hotspots_by_date(
                        target_date=target_datetime,
                        platforms=platforms.split(",") if platforms else None,
                        limit=limit,
                        include_url=True,
                        filter_finance=filter_finance
                    )
                else:
                    # 获取最新热点（默认过滤财经、股票、时政相关）
                    news_list = trendradar_service.get_latest_hotspots(
                        platforms=platforms.split(",") if platforms else None,
                        limit=limit,
                        include_url=True,
                        filter_finance=filter_finance
                    )
                
                # 3. 只有在没有搜索条件的情况下才保存到数据库（避免保存筛选后的数据）
                if not has_search_conditions and news_list and len(news_list) > 0:
                    self._save_news_to_db(target_date, filter_finance, limit, news_list)
                    logger.info(f"成功获取并保存 {target_date} 的热点新闻，共 {len(news_list)} 条")
            else:
                # 使用缓存数据
                news_list = cached_news
                logger.info(f"使用数据库缓存数据: {target_date}, 共 {len(news_list)} 条")
            
            # 格式化返回数据
            result = {
                "status": "success",
                "data": news_list or [],
                "total": len(news_list) if news_list else 0,
                "timestamp": datetime.now().isoformat(),
                "from_cache": from_cache
            }
            
            self.write(json.dumps(result, ensure_ascii=False, default=str))
            self.finish()
            
        except Exception as e:
            logger.error(f"获取热点一览数据失败: {e}", exc_info=True)
            self.write(json.dumps({
                "status": "error",
                "message": f"获取数据失败: {str(e)}",
                "data": []
            }, ensure_ascii=False))
            self.finish()


class HotspotSearchHandler(webBase.BaseHandler, ABC):
    """热点搜索Handler"""
    
    @gen.coroutine
    def get(self):
        """搜索热点新闻"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            keyword = self.get_argument("keyword", default="", strip=True)
            if not keyword:
                self.write(json.dumps({
                    "status": "error",
                    "message": "请提供搜索关键词",
                    "data": {}
                }, ensure_ascii=False))
                self.finish()
                return
            
            days = int(self.get_argument("days", default=7, strip=True))
            platforms = self.get_argument("platforms", default=None, strip=True)
            limit = int(self.get_argument("limit", default=50, strip=True))
            filter_finance = self.get_argument("filter_finance", default="true", strip=True).lower() == "true"
            
            # 获取TrendRadar服务
            trendradar_service = get_trendradar_service()
            
            if not trendradar_service.is_available():
                self.write(json.dumps({
                    "status": "error",
                    "message": "TrendRadar服务不可用，请检查配置",
                    "data": {}
                }, ensure_ascii=False))
                self.finish()
                return
            
            # 计算日期范围
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # 搜索（默认过滤财经相关）
            result = trendradar_service.search_hotspots_by_keyword(
                keyword=keyword,
                date_range=(start_date, end_date),
                platforms=platforms.split(",") if platforms else None,
                limit=limit,
                filter_finance=filter_finance
            )
            
            # 格式化返回数据
            response = {
                "status": "success",
                "data": result,
                "timestamp": datetime.now().isoformat()
            }
            
            self.write(json.dumps(response, ensure_ascii=False, default=str))
            self.finish()
            
        except Exception as e:
            logger.error(f"搜索热点新闻失败: {e}", exc_info=True)
            self.write(json.dumps({
                "status": "error",
                "message": f"搜索失败: {str(e)}",
                "data": {}
            }, ensure_ascii=False))
            self.finish()


class TrendingTopicsHandler(webBase.BaseHandler, ABC):
    """热门话题Handler"""
    
    @gen.coroutine
    def get(self):
        """获取热门话题"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取查询参数
            top_n = int(self.get_argument("top_n", default=10, strip=True))
            mode = self.get_argument("mode", default="current", strip=True)
            
            # 获取TrendRadar服务
            trendradar_service = get_trendradar_service()
            
            if not trendradar_service.is_available():
                self.write(json.dumps({
                    "status": "error",
                    "message": "TrendRadar服务不可用，请检查配置",
                    "data": {}
                }, ensure_ascii=False))
                self.finish()
                return
            
            # 获取热门话题
            result = trendradar_service.get_trending_topics(
                top_n=top_n,
                mode=mode
            )
            
            # 格式化返回数据
            response = {
                "status": "success",
                "data": result,
                "timestamp": datetime.now().isoformat()
            }
            
            self.write(json.dumps(response, ensure_ascii=False, default=str))
            self.finish()
            
        except Exception as e:
            logger.error(f"获取热门话题失败: {e}", exc_info=True)
            self.write(json.dumps({
                "status": "error",
                "message": f"获取数据失败: {str(e)}",
                "data": {}
            }, ensure_ascii=False))
            self.finish()


class HotspotDateRangeHandler(webBase.BaseHandler, ABC):
    """热点日期范围Handler"""
    
    @gen.coroutine
    def get(self):
        """获取可用的日期范围"""
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            
            # 获取TrendRadar服务
            trendradar_service = get_trendradar_service()
            
            if not trendradar_service.is_available():
                self.write(json.dumps({
                    "status": "error",
                    "message": "TrendRadar服务不可用，请检查配置",
                    "data": {
                        "earliest_date": None,
                        "latest_date": None
                    }
                }, ensure_ascii=False))
                self.finish()
                return
            
            # 获取日期范围
            earliest, latest = trendradar_service.get_available_date_range()
            
            result = {
                "status": "success",
                "data": {
                    "earliest_date": earliest.strftime("%Y-%m-%d") if earliest else None,
                    "latest_date": latest.strftime("%Y-%m-%d") if latest else None
                }
            }
            
            self.write(json.dumps(result, ensure_ascii=False, default=str))
            self.finish()
            
        except Exception as e:
            logger.error(f"获取日期范围失败: {e}", exc_info=True)
            self.write(json.dumps({
                "status": "error",
                "message": f"获取数据失败: {str(e)}",
                "data": {
                    "earliest_date": None,
                    "latest_date": None
                }
            }, ensure_ascii=False))
            self.finish()

