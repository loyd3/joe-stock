"""
缓存管理服务
负责每日数据概况的缓存读写和失效管理
"""

import logging
import json
from datetime import datetime, date, timedelta
from typing import Dict, Optional, Any
import joestock.lib.database as mdb

logger = logging.getLogger(__name__)


class CacheManager:
    """缓存管理器"""

    # 当日数据缓存时间（小时）
    CURRENT_DAY_CACHE_HOURS = 2

    def __init__(self):
        pass

    def get_cache(self, target_date: date) -> Optional[Dict[str, Any]]:
        """
        获取缓存数据

        Args:
            target_date: 目标日期

        Returns:
            缓存的数据，如果不存在或已失效则返回None
        """
        date_str = target_date.strftime('%Y-%m-%d')

        sql = """
            SELECT overview_data, updated_at
            FROM daily_overview_cache
            WHERE date = %s
        """

        results = mdb.executeSqlFetch(sql, (date_str,))

        if not results or len(results) == 0:
            logger.debug(f"缓存未命中: {date_str}")
            return None

        result = results[0]

        # 检查缓存是否有效
        updated_at = result[1] if len(result) > 1 else None
        if not self.is_cache_valid(target_date, updated_at):
            logger.debug(f"缓存已失效: {date_str}")
            return None

        try:
            # 解析JSON数据
            overview_data = result[0] if len(result) > 0 else None
            if isinstance(overview_data, str):
                data = json.loads(overview_data)
            else:
                data = overview_data

            logger.info(f"缓存命中: {date_str}")
            return data
        except Exception as e:
            logger.error(f"解析缓存数据失败: {str(e)}", exc_info=True)
            return None

    def set_cache(self, target_date: date, data: Dict[str, Any]) -> bool:
        """
        设置缓存数据

        Args:
            target_date: 目标日期
            data: 要缓存的数据

        Returns:
            是否设置成功
        """
        date_str = target_date.strftime('%Y-%m-%d')

        try:
            # 将数据转换为JSON字符串
            json_data = json.dumps(data, ensure_ascii=False)

            # 使用INSERT ... ON DUPLICATE KEY UPDATE实现upsert
            sql = """
                INSERT INTO daily_overview_cache (date, overview_data, data_version)
                VALUES (%s, %s, 1)
                ON DUPLICATE KEY UPDATE
                    overview_data = VALUES(overview_data),
                    data_version = data_version + 1,
                    updated_at = CURRENT_TIMESTAMP
            """

            mdb.executeSql(sql, (date_str, json_data))
            logger.info(f"缓存已更新: {date_str}")
            return True
        except Exception as e:
            logger.error(f"设置缓存失败: {str(e)}", exc_info=True)
            return False

    def invalidate_cache(self, target_date: date) -> bool:
        """
        清除指定日期的缓存

        Args:
            target_date: 目标日期

        Returns:
            是否清除成功
        """
        date_str = target_date.strftime('%Y-%m-%d')

        try:
            sql = "DELETE FROM daily_overview_cache WHERE date = %s"
            mdb.executeSql(sql, (date_str,))
            logger.info(f"缓存已清除: {date_str}")
            return True
        except Exception as e:
            logger.error(f"清除缓存失败: {str(e)}", exc_info=True)
            return False

    def is_cache_valid(self, target_date: date, updated_at: datetime) -> bool:
        """
        检查缓存是否有效

        Args:
            target_date: 目标日期
            updated_at: 缓存更新时间

        Returns:
            缓存是否有效
        """
        if not updated_at:
            return False

        # 历史数据永久有效（数据不会变化）
        today = date.today()
        if target_date < today:
            return True

        # 当日数据检查缓存时间
        if target_date == today:
            cache_age = datetime.now() - updated_at
            max_age = timedelta(hours=self.CURRENT_DAY_CACHE_HOURS)
            return cache_age < max_age

        # 未来日期的缓存无效
        return False

    def get_cache_info(self, target_date: date) -> Optional[Dict[str, Any]]:
        """
        获取缓存信息（不包含数据内容）

        Args:
            target_date: 目标日期

        Returns:
            缓存信息
        """
        date_str = target_date.strftime('%Y-%m-%d')

        sql = """
            SELECT date, data_version, created_at, updated_at
            FROM daily_overview_cache
            WHERE date = %s
        """

        results = mdb.executeSqlFetch(sql, (date_str,))

        if not results or len(results) == 0:
            return None

        result = results[0]

        return {
            'date': result[0].strftime('%Y-%m-%d') if isinstance(result[0], date) else str(result[0]),
            'data_version': result[1] if len(result) > 1 else None,
            'created_at': result[2].strftime('%Y-%m-%d %H:%M:%S') if len(result) > 2 and result[2] else None,
            'updated_at': result[3].strftime('%Y-%m-%d %H:%M:%S') if len(result) > 3 and result[3] else None,
            'is_valid': self.is_cache_valid(target_date, result[3] if len(result) > 3 else None)
        }

    def get_all_cache_dates(self, limit: int = 30) -> list:
        """
        获取所有已缓存的日期列表

        Args:
            limit: 限制返回数量

        Returns:
            日期列表
        """
        sql = """
            SELECT date, data_version, updated_at
            FROM daily_overview_cache
            ORDER BY date DESC
            LIMIT %s
        """

        results = mdb.executeSqlFetch(sql, (limit,))

        return [
            {
                'date': result[0].strftime('%Y-%m-%d') if isinstance(result[0], date) else str(result[0]),
                'data_version': result[1] if len(result) > 1 else None,
                'updated_at': result[2].strftime('%Y-%m-%d %H:%M:%S') if len(result) > 2 and result[2] else None
            }
            for result in results
        ]

    def clear_old_cache(self, days: int = 90) -> int:
        """
        清除过期的缓存数据

        Args:
            days: 保留最近多少天的缓存

        Returns:
            清除的记录数
        """
        try:
            cutoff_date = (date.today() - timedelta(days=days)).strftime('%Y-%m-%d')

            sql = "DELETE FROM daily_overview_cache WHERE date < %s"
            affected_rows = mdb.executeSql(sql, (cutoff_date,))

            logger.info(f"清除了 {affected_rows} 条过期缓存（{days}天前）")
            return affected_rows if affected_rows else 0
        except Exception as e:
            logger.error(f"清除过期缓存失败: {str(e)}", exc_info=True)
            return 0
