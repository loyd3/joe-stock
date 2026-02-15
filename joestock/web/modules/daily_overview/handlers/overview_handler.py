"""
每日数据概况 API Handler
处理每日数据概况相关的API请求
"""

import logging
import json
from datetime import datetime, date
from typing import Optional
import tornado.web
import tornado.escape
from joestock.web.base import BaseHandler
from ..services.data_aggregator import DataAggregator
from ..services.cache_manager import CacheManager

logger = logging.getLogger(__name__)


class DailyOverviewHandler(BaseHandler):
    """每日数据概况主Handler"""

    def initialize(self):
        """初始化Handler"""
        self.aggregator = DataAggregator()
        self.cache_manager = CacheManager()

    async def get(self):
        """
        获取每日数据概况

        Query参数:
            - date: 日期，格式YYYY-MM-DD，默认今天
            - use_cache: 是否使用缓存，默认true
        """
        try:
            # 获取参数
            date_str = self.get_argument('date', None)
            use_cache = self.get_argument('use_cache', 'true').lower() == 'true'

            # 解析日期
            if date_str:
                try:
                    target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '日期格式错误，应为YYYY-MM-DD'
                    }, ensure_ascii=False))
                    return
            else:
                target_date = date.today()

            # 检查日期是否为未来日期
            if target_date > date.today():
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '不能查询未来日期的数据'
                }, ensure_ascii=False))
                return

            # 尝试从缓存获取
            overview_data = None
            if use_cache:
                overview_data = self.cache_manager.get_cache(target_date)

            # 如果缓存未命中，则聚合数据
            if overview_data is None:
                logger.info(f"缓存未命中，开始聚合数据: {target_date}")
                overview_data = self.aggregator.aggregate_all(target_date)

                # 保存到缓存
                self.cache_manager.set_cache(target_date, overview_data)

            # 添加缓存信息
            cache_info = self.cache_manager.get_cache_info(target_date)
            if cache_info:
                overview_data['cache_info'] = cache_info

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': overview_data
            }, ensure_ascii=False))

        except Exception as e:
            logger.error(f"获取每日数据概况失败: {str(e)}", exc_info=True)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'获取数据失败: {str(e)}'
            }, ensure_ascii=False))


class RefreshCacheHandler(BaseHandler):
    """刷新缓存Handler"""

    def initialize(self):
        """初始化Handler"""
        self.aggregator = DataAggregator()
        self.cache_manager = CacheManager()

    async def post(self):
        """
        刷新缓存

        Body参数:
            - date: 要刷新的日期，格式YYYY-MM-DD，默认今天
        """
        try:
            # 获取参数
            data = tornado.escape.json_decode(self.request.body) if self.request.body else {}
            date_str = data.get('date', None)

            # 解析日期
            if date_str:
                try:
                    target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '日期格式错误，应为YYYY-MM-DD'
                    }, ensure_ascii=False))
                    return
            else:
                target_date = date.today()

            # 检查日期是否为未来日期
            if target_date > date.today():
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '不能刷新未来日期的缓存'
                }, ensure_ascii=False))
                return

            # 清除旧缓存
            self.cache_manager.invalidate_cache(target_date)

            # 重新聚合数据
            logger.info(f"开始刷新缓存: {target_date}")
            overview_data = self.aggregator.aggregate_all(target_date)

            # 保存到缓存
            self.cache_manager.set_cache(target_date, overview_data)

            # 获取缓存信息
            cache_info = self.cache_manager.get_cache_info(target_date)

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'message': '缓存刷新成功',
                    'date': target_date.strftime('%Y-%m-%d'),
                    'cache_info': cache_info
                }
            }, ensure_ascii=False))

        except Exception as e:
            logger.error(f"刷新缓存失败: {str(e)}", exc_info=True)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'刷新缓存失败: {str(e)}'
            }, ensure_ascii=False))


class HistoryHandler(BaseHandler):
    """历史概况列表Handler"""

    def initialize(self):
        """初始化Handler"""
        self.cache_manager = CacheManager()

    async def get(self):
        """
        获取历史概况列表

        Query参数:
            - start_date: 开始日期，格式YYYY-MM-DD
            - end_date: 结束日期，格式YYYY-MM-DD
            - limit: 限制数量，默认30
        """
        try:
            # 获取参数
            start_date_str = self.get_argument('start_date', None)
            end_date_str = self.get_argument('end_date', None)
            limit = int(self.get_argument('limit', '30'))

            # 如果没有指定日期范围，则返回最近的缓存列表
            if not start_date_str and not end_date_str:
                cache_dates = self.cache_manager.get_all_cache_dates(limit)
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'success',
                    'data': {
                        'total': len(cache_dates),
                        'dates': cache_dates
                    }
                }, ensure_ascii=False))
                return

            # 解析日期范围
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
            except ValueError:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '日期格式错误，应为YYYY-MM-DD'
                }, ensure_ascii=False))
                return

            # 查询指定日期范围的缓存
            import joestock.lib.database as mdb
            sql = """
                SELECT date, data_version, updated_at
                FROM daily_overview_cache
                WHERE 1=1
            """
            params = []

            if start_date:
                sql += " AND date >= %s"
                params.append(start_date.strftime('%Y-%m-%d'))

            if end_date:
                sql += " AND date <= %s"
                params.append(end_date.strftime('%Y-%m-%d'))

            sql += " ORDER BY date DESC LIMIT %s"
            params.append(limit)

            results = mdb.executeSqlFetch(sql, tuple(params))

            dates = [
                {
                    'date': result[0].strftime('%Y-%m-%d') if isinstance(result[0], date) else str(result[0]),
                    'data_version': result[1] if len(result) > 1 else None,
                    'updated_at': result[2].strftime('%Y-%m-%d %H:%M:%S') if len(result) > 2 and result[2] else None
                }
                for result in results
            ]

            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'total': len(dates),
                    'start_date': start_date.strftime('%Y-%m-%d') if start_date else None,
                    'end_date': end_date.strftime('%Y-%m-%d') if end_date else None,
                    'dates': dates
                }
            }, ensure_ascii=False))

        except Exception as e:
            logger.error(f"获取历史概况列表失败: {str(e)}", exc_info=True)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'获取历史列表失败: {str(e)}'
            }, ensure_ascii=False))


class HistoryTrendHandler(BaseHandler):
    """历史趋势数据Handler"""

    def initialize(self):
        """初始化Handler"""
        self.aggregator = DataAggregator()

    async def get(self):
        """
        获取历史趋势数据（用于图表展示）

        Query参数:
            - days: 查询最近多少天的数据，默认30天
            - start_date: 开始日期，格式YYYY-MM-DD（与days互斥，优先使用日期范围）
            - end_date: 结束日期，格式YYYY-MM-DD
        """
        try:
            # 获取参数
            days_str = self.get_argument('days', None)
            start_date_str = self.get_argument('start_date', None)
            end_date_str = self.get_argument('end_date', None)

            # 如果指定了日期范围，则使用日期范围查询
            if start_date_str and end_date_str:
                try:
                    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                except ValueError:
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '日期格式错误，应为YYYY-MM-DD'
                    }, ensure_ascii=False))
                    return

                # 验证日期范围
                if start_date > end_date:
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '开始日期不能晚于结束日期'
                    }, ensure_ascii=False))
                    return

                if end_date > date.today():
                    self.set_header('Content-Type', 'application/json; charset=utf-8')
                    self.write(json.dumps({
                        'status': 'error',
                        'message': '结束日期不能晚于今天'
                    }, ensure_ascii=False))
                    return

                # 聚合历史数据（使用日期范围）
                logger.info(f"开始获取日期范围 {start_date_str} 到 {end_date_str} 的历史趋势数据")
                history_data = self.aggregator.aggregate_history(
                    start_date=start_date_str,
                    end_date=end_date_str
                )

                # 统计高频项
                frequent_items = self.aggregator.aggregate_frequent_items(
                    start_date=start_date_str,
                    end_date=end_date_str
                )

                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'success',
                    'data': {
                        'start_date': start_date_str,
                        'end_date': end_date_str,
                        'total': len(history_data),
                        'history': history_data,
                        'frequent_items': frequent_items
                    }
                }, ensure_ascii=False))

            else:
                # 使用天数查询
                days = int(days_str) if days_str else 30

                # 限制查询天数范围
                if days < 1:
                    days = 7
                elif days > 365:
                    days = 365

                # 聚合历史数据
                logger.info(f"开始获取最近 {days} 天的历史趋势数据")
                history_data = self.aggregator.aggregate_history(days=days)

                # 统计高频项
                frequent_items = self.aggregator.aggregate_frequent_items(days=days)

                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'success',
                    'data': {
                        'days': days,
                        'total': len(history_data),
                        'history': history_data,
                        'frequent_items': frequent_items
                    }
                }, ensure_ascii=False))

        except Exception as e:
            logger.error(f"获取历史趋势数据失败: {str(e)}", exc_info=True)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'获取历史趋势数据失败: {str(e)}'
            }, ensure_ascii=False))

