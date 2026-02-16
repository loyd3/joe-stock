"""
数据聚合服务
负责从各数据表聚合每日市场数据
"""

import logging
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import joestock.lib.database as mdb
from joestock.lib.trade_time import is_trade_date
from .data_fetch_service import DataFetchService

logger = logging.getLogger(__name__)


class DataAggregator:
    """数据聚合器"""

    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.fetch_service = DataFetchService()

    def aggregate_all(self, target_date: date) -> Dict[str, Any]:
        """
        聚合所有数据（并行执行）

        Args:
            target_date: 目标日期

        Returns:
            包含所有聚合数据的字典
        """
        date_str = target_date.strftime('%Y-%m-%d')
        logger.info(f"开始聚合 {date_str} 的数据")

        # 检查是否为交易日
        is_trading_day = is_trade_date(target_date)
        if not is_trading_day:
            logger.warning(f"{date_str} 不是交易日，数据可能为空")

        # 并行执行所有聚合任务
        futures = {
            'market_summary': self.executor.submit(self.aggregate_market_summary, target_date),
            'fund_flow': self.executor.submit(self.aggregate_fund_flow, target_date),
            'leading_stocks': self.executor.submit(self.aggregate_leading_stocks, target_date),
            'hot_topics': self.executor.submit(self.aggregate_hot_topics, target_date),
            'market_rankings': self.executor.submit(self.aggregate_market_rankings, target_date),
            'etf_data': self.executor.submit(self.aggregate_etf_data, target_date),
            'dragon_tiger_list': self.executor.submit(self.aggregate_dragon_tiger_list, target_date)
        }

        # 收集结果
        result = {
            'date': date_str,
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'is_trading_day': is_trading_day,
            'has_data': False
        }

        for key, future in futures.items():
            try:
                result[key] = future.result(timeout=30)
            except Exception as e:
                logger.error(f"聚合 {key} 数据失败: {str(e)}", exc_info=True)
                result[key] = self._get_empty_data(key)

        # 检查是否有有效数据（基于市场概览数据判断）
        market_summary = result.get('market_summary', {})
        result['has_data'] = market_summary.get('total_count', 0) > 0

        logger.info(f"完成 {date_str} 的数据聚合")
        return result

    def aggregate_history(self, days: int = None, start_date: str = None, end_date: str = None) -> List[Dict[str, Any]]:
        """
        聚合历史数据概况（用于趋势分析）

        Args:
            days: 查询最近多少天的数据，默认None
            start_date: 开始日期，格式 YYYY-MM-DD
            end_date: 结束日期，格式 YYYY-MM-DD

        Returns:
            历史数据列表，按日期升序排列
        """
        # 确定查询条件
        if start_date and end_date:
            logger.info(f"开始聚合日期范围 {start_date} 到 {end_date} 的历史数据")
            date_condition = "s.date >= %s AND s.date <= %s"
            date_params = (start_date, end_date)
        else:
            if days is None:
                days = 30
            logger.info(f"开始聚合最近 {days} 天的历史数据")
            date_condition = "s.date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)"
            date_params = (days,)

        # 查询市场概览数据
        sql = f"""
            SELECT
                s.date,
                COUNT(DISTINCT s.code) as total_count,
                SUM(CASE WHEN s.change_rate > 0 THEN 1 ELSE 0 END) as up_count,
                SUM(CASE WHEN s.change_rate < 0 THEN 1 ELSE 0 END) as down_count,
                SUM(CASE WHEN s.change_rate >= 9.5 THEN 1 ELSE 0 END) as limit_up_count,
                SUM(CASE WHEN s.change_rate <= -9.5 THEN 1 ELSE 0 END) as limit_down_count,
                AVG(s.change_rate) as avg_change_rate,
                SUM(s.volume) as total_volume,
                SUM(s.deal_amount) as total_amount
            FROM cn_stock_spot s
            WHERE {date_condition}
            GROUP BY s.date
            ORDER BY s.date ASC
        """

        market_results = mdb.executeSqlFetch(sql, date_params)

        # 查询资金流向数据
        fund_sql = f"""
            SELECT
                f.date,
                SUM(f.fund_amount_super + f.fund_amount_large) as main_inflow,
                SUM(f.fund_amount_medium + f.fund_amount_small) as retail_inflow,
                SUM(f.fund_amount_super) as super_large_inflow,
                SUM(f.fund_amount_large) as large_inflow
            FROM cn_stock_fund_flow f
            WHERE {date_condition.replace('s.date', 'f.date')}
            GROUP BY f.date
            ORDER BY f.date ASC
        """

        fund_results = mdb.executeSqlFetch(fund_sql, date_params)

        # 查询ETF数据
        etf_sql = f"""
            SELECT
                e.date,
                COUNT(*) as etf_count,
                AVG(e.change_rate) as etf_avg_change_rate,
                SUM(e.volume) as etf_total_volume,
                SUM(e.deal_amount) as etf_total_amount
            FROM cn_etf_spot e
            WHERE {date_condition.replace('s.date', 'e.date')}
            GROUP BY e.date
            ORDER BY e.date ASC
        """

        etf_results = mdb.executeSqlFetch(etf_sql, date_params)

        # 查询龙虎榜数据
        dragon_sql = f"""
            SELECT
                t.date,
                COUNT(*) as dragon_total_count,
                SUM(CASE WHEN t.net_amount > 0 THEN 1 ELSE 0 END) as dragon_net_buy_count,
                SUM(CASE WHEN t.net_amount < 0 THEN 1 ELSE 0 END) as dragon_net_sell_count,
                SUM(t.sum_buy) as dragon_total_buy,
                SUM(t.sum_sell) as dragon_total_sell,
                SUM(t.net_amount) as dragon_total_net
            FROM cn_stock_top t
            WHERE {date_condition.replace('s.date', 't.date')}
            GROUP BY t.date
            ORDER BY t.date ASC
        """

        dragon_results = mdb.executeSqlFetch(dragon_sql, date_params)

        # 将资金流向数据转换为字典，方便查找
        fund_dict = {}
        if fund_results:
            for row in fund_results:
                date_key = row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0])
                fund_dict[date_key] = {
                    'main_inflow': float(row[1] or 0),
                    'retail_inflow': float(row[2] or 0),
                    'super_large_inflow': float(row[3] or 0),
                    'large_inflow': float(row[4] or 0)
                }

        # 将ETF数据转换为字典
        etf_dict = {}
        if etf_results:
            for row in etf_results:
                date_key = row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0])
                etf_dict[date_key] = {
                    'etf_count': int(row[1] or 0),
                    'etf_avg_change_rate': round(float(row[2] or 0), 2),
                    'etf_total_volume': int(row[3] or 0),
                    'etf_total_amount': float(row[4] or 0)
                }

        # 将龙虎榜数据转换为字典
        dragon_dict = {}
        if dragon_results:
            for row in dragon_results:
                date_key = row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0])
                dragon_dict[date_key] = {
                    'dragon_total_count': int(row[1] or 0),
                    'dragon_net_buy_count': int(row[2] or 0),
                    'dragon_net_sell_count': int(row[3] or 0),
                    'dragon_total_buy': float(row[4] or 0),
                    'dragon_total_sell': float(row[5] or 0),
                    'dragon_total_net': float(row[6] or 0)
                }

        # 组装历史数据
        history_data = []
        if market_results:
            for row in market_results:
                date_obj = row[0]
                date_str = date_obj.strftime('%Y-%m-%d') if hasattr(date_obj, 'strftime') else str(date_obj)

                # 过滤非交易日
                if not is_trade_date(date_obj):
                    logger.debug(f"跳过非交易日: {date_str}")
                    continue

                # 获取对应日期的资金流向数据
                fund_data = fund_dict.get(date_str, {
                    'main_inflow': 0,
                    'retail_inflow': 0,
                    'super_large_inflow': 0,
                    'large_inflow': 0
                })

                # 获取对应日期的ETF数据
                etf_data = etf_dict.get(date_str, {
                    'etf_count': 0,
                    'etf_avg_change_rate': 0,
                    'etf_total_volume': 0,
                    'etf_total_amount': 0
                })

                # 获取对应日期的龙虎榜数据
                dragon_data = dragon_dict.get(date_str, {
                    'dragon_total_count': 0,
                    'dragon_net_buy_count': 0,
                    'dragon_net_sell_count': 0,
                    'dragon_total_buy': 0,
                    'dragon_total_sell': 0,
                    'dragon_total_net': 0
                })

                history_data.append({
                    'date': date_str,
                    'total_count': int(row[1] or 0),
                    'up_count': int(row[2] or 0),
                    'down_count': int(row[3] or 0),
                    'limit_up_count': int(row[4] or 0),
                    'limit_down_count': int(row[5] or 0),
                    'avg_change_rate': round(float(row[6] or 0), 2),
                    'total_volume': int(row[7] or 0),
                    'total_amount': float(row[8] or 0),
                    'main_inflow': fund_data['main_inflow'],
                    'retail_inflow': fund_data['retail_inflow'],
                    'super_large_inflow': fund_data['super_large_inflow'],
                    'large_inflow': fund_data['large_inflow'],
                    'etf_count': etf_data['etf_count'],
                    'etf_avg_change_rate': etf_data['etf_avg_change_rate'],
                    'etf_total_volume': etf_data['etf_total_volume'],
                    'etf_total_amount': etf_data['etf_total_amount'],
                    'dragon_total_count': dragon_data['dragon_total_count'],
                    'dragon_net_buy_count': dragon_data['dragon_net_buy_count'],
                    'dragon_net_sell_count': dragon_data['dragon_net_sell_count'],
                    'dragon_total_buy': dragon_data['dragon_total_buy'],
                    'dragon_total_sell': dragon_data['dragon_total_sell'],
                    'dragon_total_net': dragon_data['dragon_total_net']
                })

        logger.info(f"完成历史数据聚合，共 {len(history_data)} 天（已过滤非交易日）")
        return history_data

    def aggregate_frequent_items(self, days: int = None, start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """
        统计历史时间范围内高频出现的股票、ETF、题材和板块

        Args:
            days: 查询最近多少天的数据
            start_date: 开始日期，格式 YYYY-MM-DD
            end_date: 结束日期，格式 YYYY-MM-DD

        Returns:
            包含高频股票、ETF、行业、概念的统计数据
        """
        # 确定查询条件
        if start_date and end_date:
            logger.info(f"开始统计日期范围 {start_date} 到 {end_date} 的高频项")
            date_condition = "date >= %s AND date <= %s"
            date_params = (start_date, end_date)
        else:
            if days is None:
                days = 30
            logger.info(f"开始统计最近 {days} 天的高频项")
            date_condition = "date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)"
            date_params = (days,)

        # 统计龙虎榜高频股票（按上榜次数）
        dragon_stocks_sql = f"""
            SELECT
                code,
                name,
                COUNT(*) as appearance_count,
                SUM(net_amount) as total_net_amount,
                AVG(net_amount) as avg_net_amount
            FROM cn_stock_top
            WHERE {date_condition}
            GROUP BY code, name
            ORDER BY appearance_count DESC, total_net_amount DESC
            LIMIT 10
        """

        dragon_stocks = mdb.executeSqlFetch(dragon_stocks_sql, date_params)

        # 统计资金流入高频股票（在TOP10中出现次数）
        fund_flow_stocks_sql = f"""
            SELECT
                code,
                name,
                COUNT(*) as appearance_count,
                AVG(fund_amount) as avg_fund_amount,
                MAX(fund_amount) as max_fund_amount
            FROM (
                SELECT
                    code,
                    name,
                    date,
                    fund_amount,
                    ROW_NUMBER() OVER (PARTITION BY date ORDER BY fund_amount DESC) as rn
                FROM cn_stock_fund_flow
                WHERE {date_condition}
            ) ranked
            WHERE rn <= 10
            GROUP BY code, name
            ORDER BY appearance_count DESC, avg_fund_amount DESC
            LIMIT 10
        """

        fund_flow_stocks = mdb.executeSqlFetch(fund_flow_stocks_sql, date_params)

        # 统计高频行业
        industries_sql = f"""
            SELECT
                name,
                COUNT(*) as appearance_count,
                AVG(fund_amount) as avg_net_inflow,
                SUM(fund_amount) as total_net_inflow
            FROM (
                SELECT
                    name,
                    date,
                    fund_amount,
                    ROW_NUMBER() OVER (PARTITION BY date ORDER BY fund_amount DESC) as rn
                FROM cn_stock_fund_flow_industry
                WHERE {date_condition}
            ) ranked
            WHERE rn <= 10
            GROUP BY name
            ORDER BY appearance_count DESC, avg_net_inflow DESC
            LIMIT 10
        """

        industries = mdb.executeSqlFetch(industries_sql, date_params)

        # 统计高频概念
        concepts_sql = f"""
            SELECT
                name,
                COUNT(*) as appearance_count,
                AVG(fund_amount) as avg_net_inflow,
                SUM(fund_amount) as total_net_inflow
            FROM (
                SELECT
                    name,
                    date,
                    fund_amount,
                    ROW_NUMBER() OVER (PARTITION BY date ORDER BY fund_amount DESC) as rn
                FROM cn_stock_fund_flow_concept
                WHERE {date_condition}
            ) ranked
            WHERE rn <= 10
            GROUP BY name
            ORDER BY appearance_count DESC, avg_net_inflow DESC
            LIMIT 10
        """

        concepts = mdb.executeSqlFetch(concepts_sql, date_params)

        # 统计高频ETF（在涨幅榜或成交额榜中出现）
        etf_sql = f"""
            SELECT
                code,
                name,
                COUNT(*) as appearance_count,
                AVG(change_rate) as avg_change_rate,
                AVG(deal_amount) as avg_deal_amount
            FROM (
                SELECT
                    code,
                    name,
                    date,
                    change_rate,
                    deal_amount,
                    ROW_NUMBER() OVER (PARTITION BY date ORDER BY deal_amount DESC) as rn_amount
                FROM cn_etf_spot
                WHERE {date_condition}
            ) ranked
            WHERE rn_amount <= 10
            GROUP BY code, name
            ORDER BY appearance_count DESC, avg_deal_amount DESC
            LIMIT 10
        """

        etfs = mdb.executeSqlFetch(etf_sql, date_params)

        # 格式化结果
        result = {
            'dragon_stocks': [
                {
                    'code': item[0],
                    'name': item[1],
                    'appearance_count': int(item[2] or 0),
                    'total_net_amount': float(item[3] or 0),
                    'avg_net_amount': float(item[4] or 0)
                }
                for item in (dragon_stocks or [])
            ],
            'fund_flow_stocks': [
                {
                    'code': item[0],
                    'name': item[1],
                    'appearance_count': int(item[2] or 0),
                    'avg_fund_amount': float(item[3] or 0),
                    'max_fund_amount': float(item[4] or 0)
                }
                for item in (fund_flow_stocks or [])
            ],
            'industries': [
                {
                    'name': item[0],
                    'appearance_count': int(item[1] or 0),
                    'avg_net_inflow': float(item[2] or 0),
                    'total_net_inflow': float(item[3] or 0)
                }
                for item in (industries or [])
            ],
            'concepts': [
                {
                    'name': item[0],
                    'appearance_count': int(item[1] or 0),
                    'avg_net_inflow': float(item[2] or 0),
                    'total_net_inflow': float(item[3] or 0)
                }
                for item in (concepts or [])
            ],
            'etfs': [
                {
                    'code': item[0],
                    'name': item[1],
                    'appearance_count': int(item[2] or 0),
                    'avg_change_rate': round(float(item[3] or 0), 2),
                    'avg_deal_amount': float(item[4] or 0)
                }
                for item in (etfs or [])
            ]
        }

        logger.info(f"完成高频项统计")
        return result

    def aggregate_market_summary(self, target_date: date) -> Dict[str, Any]:
        """
        聚合市场概览数据

        Args:
            target_date: 目标日期

        Returns:
            市场概览数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 查询当日所有股票数据
        sql = """
            SELECT
                COUNT(*) as total_count,
                SUM(CASE WHEN change_rate > 0 THEN 1 ELSE 0 END) as up_count,
                SUM(CASE WHEN change_rate < 0 THEN 1 ELSE 0 END) as down_count,
                SUM(CASE WHEN change_rate = 0 THEN 1 ELSE 0 END) as flat_count,
                SUM(CASE WHEN change_rate >= 9.5 THEN 1 ELSE 0 END) as limit_up_count,
                SUM(CASE WHEN change_rate <= -9.5 THEN 1 ELSE 0 END) as limit_down_count,
                AVG(change_rate) as avg_change_rate,
                SUM(volume) as total_volume,
                SUM(deal_amount) as total_amount
            FROM cn_stock_spot
            WHERE date = %s
        """

        results = mdb.executeSqlFetch(sql, (date_str,))

        # 如果没有数据或数据量太少，尝试从网络获取
        if not results or len(results) == 0 or (results[0][0] and int(results[0][0]) < 10):
            logger.info(f"数据库中没有足够的股票现货数据，尝试从网络获取: {date_str}")

            # 调用数据获取服务
            if self.fetch_service.fetch_and_save_stock_spot(target_date):
                # 重新查询数据
                results = mdb.executeSqlFetch(sql, (date_str,))
            else:
                logger.warning(f"从网络获取股票现货数据失败: {date_str}")

        if not results or len(results) == 0:
            return self._get_empty_market_summary()

        result = results[0]

        return {
            'total_count': int(result[0] or 0),
            'up_count': int(result[1] or 0),
            'down_count': int(result[2] or 0),
            'flat_count': int(result[3] or 0),
            'limit_up_count': int(result[4] or 0),
            'limit_down_count': int(result[5] or 0),
            'avg_change_rate': round(float(result[6] or 0), 2),
            'total_volume': int(result[7] or 0),
            'total_amount': float(result[8] or 0)
        }

    def aggregate_fund_flow(self, target_date: date) -> Dict[str, Any]:
        """
        聚合资金流向数据

        Args:
            target_date: 目标日期

        Returns:
            资金流向数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 查询资金流向汇总
        # 主力资金 = 超大单 + 大单
        # 散户资金 = 中单 + 小单
        summary_sql = """
            SELECT
                SUM(fund_amount_super + fund_amount_large) as total_main_inflow,
                SUM(fund_amount_medium + fund_amount_small) as total_retail_inflow,
                SUM(fund_amount_super) as total_super_large_inflow,
                SUM(fund_amount_large) as total_large_inflow,
                SUM(fund_amount_medium) as total_medium_inflow,
                SUM(fund_amount_small) as total_small_inflow
            FROM cn_stock_fund_flow
            WHERE date = %s
        """

        summary_results = mdb.executeSqlFetch(summary_sql, (date_str,))

        # 如果没有数据，尝试从网络获取
        if not summary_results or len(summary_results) == 0 or summary_results[0][0] is None:
            logger.info(f"数据库中没有个股资金流向数据，尝试从网络获取: {date_str}")

            # 调用数据获取服务
            if self.fetch_service.fetch_and_save_fund_flow(target_date):
                # 重新查询数据
                summary_results = mdb.executeSqlFetch(summary_sql, (date_str,))
            else:
                logger.warning(f"从网络获取个股资金流向数据失败: {date_str}")

        summary = summary_results[0] if summary_results and len(summary_results) > 0 else None

        # 查询TOP10净流入股票（按主力资金排序）
        top_inflow_sql = """
            SELECT
                code,
                name,
                fund_amount,
                fund_rate,
                change_rate
            FROM cn_stock_fund_flow
            WHERE date = %s
            ORDER BY fund_amount DESC
            LIMIT 10
        """

        top_inflow = mdb.executeSqlFetch(top_inflow_sql, (date_str,))

        # 查询TOP10净流出股票（按主力资金排序）
        top_outflow_sql = """
            SELECT
                code,
                name,
                fund_amount,
                fund_rate,
                change_rate
            FROM cn_stock_fund_flow
            WHERE date = %s
            ORDER BY fund_amount ASC
            LIMIT 10
        """

        top_outflow = mdb.executeSqlFetch(top_outflow_sql, (date_str,))

        return {
            'summary': {
                'total_main_inflow': float(summary[0] or 0) if summary else 0,
                'total_retail_inflow': float(summary[1] or 0) if summary else 0,
                'total_super_large_inflow': float(summary[2] or 0) if summary else 0,
                'total_large_inflow': float(summary[3] or 0) if summary else 0,
                'total_medium_inflow': float(summary[4] or 0) if summary else 0,
                'total_small_inflow': float(summary[5] or 0) if summary else 0
            },
            'top_inflow': [self._format_fund_flow_item_from_tuple(item) for item in top_inflow],
            'top_outflow': [self._format_fund_flow_item_from_tuple(item) for item in top_outflow]
        }

    def aggregate_leading_stocks(self, target_date: date) -> Dict[str, Any]:
        """
        聚合龙头股票数据

        Args:
            target_date: 目标日期

        Returns:
            龙头股票数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 查询已爆发龙头
        leading_sql = """
            SELECT
                code,
                name,
                date
            FROM cn_stock_strategy_leading_dragon
            WHERE date = %s
            ORDER BY code
        """

        leading_stocks = mdb.executeSqlFetch(leading_sql, (date_str,))

        # 查询潜在龙头
        potential_sql = """
            SELECT
                code,
                name,
                date
            FROM cn_stock_strategy_leading_dragon_potential
            WHERE date = %s
            ORDER BY code
        """

        potential_stocks = mdb.executeSqlFetch(potential_sql, (date_str,))

        return {
            'leading_stocks': [self._format_stock_item_from_tuple(item) for item in leading_stocks],
            'potential_stocks': [self._format_stock_item_from_tuple(item) for item in potential_stocks],
            'leading_count': len(leading_stocks),
            'potential_count': len(potential_stocks)
        }

    def aggregate_hot_topics(self, target_date: date) -> Dict[str, Any]:
        """
        聚合热门题材数据

        Args:
            target_date: 目标日期

        Returns:
            热门题材数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 查询热门行业TOP5
        industry_sql = """
            SELECT
                name,
                fund_amount,
                fund_rate
            FROM cn_stock_fund_flow_industry
            WHERE date = %s
            ORDER BY fund_amount DESC
            LIMIT 5
        """

        hot_industries = mdb.executeSqlFetch(industry_sql, (date_str,))

        # 查询热门概念TOP5
        concept_sql = """
            SELECT
                name,
                fund_amount,
                fund_rate
            FROM cn_stock_fund_flow_concept
            WHERE date = %s
            ORDER BY fund_amount DESC
            LIMIT 5
        """

        hot_concepts = mdb.executeSqlFetch(concept_sql, (date_str,))

        # 如果行业或概念数据为空，尝试从网络获取
        if (not hot_industries or len(hot_industries) == 0) or (not hot_concepts or len(hot_concepts) == 0):
            logger.info(f"数据库中没有板块资金流向数据，尝试从网络获取: {date_str}")

            # 调用数据获取服务
            if self.fetch_service.fetch_and_save_sector_fund_flow(target_date):
                # 重新查询数据
                if not hot_industries or len(hot_industries) == 0:
                    hot_industries = mdb.executeSqlFetch(industry_sql, (date_str,))
                if not hot_concepts or len(hot_concepts) == 0:
                    hot_concepts = mdb.executeSqlFetch(concept_sql, (date_str,))
            else:
                logger.warning(f"从网络获取板块资金流向数据失败: {date_str}")

        # 查询热点新闻（从JSON字段中提取）
        news_sql = """
            SELECT
                news_data
            FROM hotspot_news_daily
            WHERE date = %s
            ORDER BY id DESC
            LIMIT 1
        """

        news_results = mdb.executeSqlFetch(news_sql, (date_str,))

        # 解析JSON数据并提取前10条新闻
        hot_news = []
        if news_results and len(news_results) > 0 and news_results[0][0]:
            import json
            try:
                news_data = json.loads(news_results[0][0]) if isinstance(news_results[0][0], str) else news_results[0][0]
                # 取前10条新闻
                for item in news_data[:10]:
                    hot_news.append({
                        'title': item.get('title', ''),
                        'content': item.get('url', ''),  # 使用URL作为content
                        'date': date_str
                    })
            except Exception as e:
                logger.error(f"解析热点新闻JSON失败: {str(e)}", exc_info=True)

        return {
            'hot_industries': [self._format_topic_item_from_tuple(item, 'industry') for item in (hot_industries or [])],
            'hot_concepts': [self._format_topic_item_from_tuple(item, 'concept') for item in (hot_concepts or [])],
            'hot_news': hot_news
        }

    def _format_fund_flow_item_from_tuple(self, item: tuple) -> Dict[str, Any]:
        """格式化资金流向项（从元组）"""
        return {
            'stock_code': item[0] if len(item) > 0 else '',
            'stock_name': item[1] if len(item) > 1 else '',
            'main_inflow': float(item[2]) if len(item) > 2 else 0,
            'main_inflow_rate': float(item[3]) if len(item) > 3 else 0,
            'change_rate': float(item[4]) if len(item) > 4 else 0
        }

    def _format_stock_item_from_tuple(self, item: tuple) -> Dict[str, Any]:
        """格式化股票项（从元组）"""
        return {
            'stock_code': item[0] if len(item) > 0 else '',
            'stock_name': item[1] if len(item) > 1 else '',
            'date': item[2].strftime('%Y-%m-%d') if len(item) > 2 and isinstance(item[2], date) else str(item[2]) if len(item) > 2 else ''
        }

    def _format_topic_item_from_tuple(self, item: tuple, topic_type: str) -> Dict[str, Any]:
        """格式化题材项（从元组）"""
        return {
            'name': item[0] if len(item) > 0 else '',
            'net_inflow': float(item[1]) if len(item) > 1 else 0,
            'net_inflow_rate': float(item[2]) if len(item) > 2 else 0,
            'up_count': 0,  # 表中没有此字段，设为0
            'down_count': 0  # 表中没有此字段，设为0
        }

    def _format_news_item_from_tuple(self, item: tuple) -> Dict[str, Any]:
        """格式化新闻项（从元组）"""
        return {
            'title': item[0] if len(item) > 0 else '',
            'content': item[1] if len(item) > 1 else '',
            'date': item[2].strftime('%Y-%m-%d') if len(item) > 2 and isinstance(item[2], date) else str(item[2]) if len(item) > 2 else ''
        }

    def _format_fund_flow_item(self, item: Dict) -> Dict[str, Any]:
        """格式化资金流向项"""
        return {
            'stock_code': item.get('stock_code', ''),
            'stock_name': item.get('stock_name', ''),
            'main_inflow': float(item.get('main_inflow', 0)),
            'main_inflow_rate': float(item.get('main_inflow_rate', 0)),
            'change_rate': float(item.get('change_rate', 0))
        }

    def _format_stock_item(self, item: Dict) -> Dict[str, Any]:
        """格式化股票项"""
        return {
            'stock_code': item.get('stock_code', ''),
            'stock_name': item.get('stock_name', ''),
            'date': item.get('date', '').strftime('%Y-%m-%d') if isinstance(item.get('date'), date) else str(item.get('date', ''))
        }

    def _format_topic_item(self, item: Dict, topic_type: str) -> Dict[str, Any]:
        """格式化题材项"""
        name_field = 'industry_name' if topic_type == 'industry' else 'concept_name'
        return {
            'name': item.get(name_field, ''),
            'net_inflow': float(item.get('net_inflow', 0)),
            'net_inflow_rate': float(item.get('net_inflow_rate', 0)),
            'up_count': int(item.get('up_count', 0)),
            'down_count': int(item.get('down_count', 0))
        }

    def _format_news_item(self, item: Dict) -> Dict[str, Any]:
        """格式化新闻项"""
        return {
            'title': item.get('title', ''),
            'content': item.get('content', ''),
            'date': item.get('date', '').strftime('%Y-%m-%d') if isinstance(item.get('date'), date) else str(item.get('date', ''))
        }

    def _get_empty_data(self, data_type: str) -> Dict[str, Any]:
        """获取空数据"""
        if data_type == 'market_summary':
            return self._get_empty_market_summary()
        elif data_type == 'fund_flow':
            return {
                'summary': {
                    'total_main_inflow': 0,
                    'total_retail_inflow': 0,
                    'total_super_large_inflow': 0,
                    'total_large_inflow': 0,
                    'total_medium_inflow': 0,
                    'total_small_inflow': 0
                },
                'top_inflow': [],
                'top_outflow': []
            }
        elif data_type == 'leading_stocks':
            return {
                'leading_stocks': [],
                'potential_stocks': [],
                'leading_count': 0,
                'potential_count': 0
            }
        elif data_type == 'hot_topics':
            return {
                'hot_industries': [],
                'hot_concepts': [],
                'hot_news': []
            }
        elif data_type == 'market_rankings':
            return {
                'top_gainers': [],
                'top_losers': [],
                'top_volume': []
            }
        elif data_type == 'etf_data':
            return {
                'summary': {
                    'total_count': 0,
                    'up_count': 0,
                    'down_count': 0,
                    'flat_count': 0,
                    'avg_change_rate': 0,
                    'total_volume': 0,
                    'total_amount': 0
                },
                'top_gainers': [],
                'top_losers': [],
                'top_volume': []
            }
        elif data_type == 'dragon_tiger_list':
            return {
                'stats': {
                    'total_count': 0,
                    'net_buy_count': 0,
                    'net_sell_count': 0,
                    'total_buy': 0,
                    'total_sell': 0,
                    'total_net': 0
                },
                'top_list': []
            }
        return {}

    def _get_empty_market_summary(self) -> Dict[str, Any]:
        """获取空的市场概览数据"""
        return {
            'total_count': 0,
            'up_count': 0,
            'down_count': 0,
            'flat_count': 0,
            'limit_up_count': 0,
            'limit_down_count': 0,
            'avg_change_rate': 0,
            'total_volume': 0,
            'total_amount': 0
        }

    def aggregate_market_rankings(self, target_date: date) -> Dict[str, Any]:
        """
        聚合市场排行榜数据

        Args:
            target_date: 目标日期

        Returns:
            包含涨幅榜、跌幅榜、成交额榜的数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 涨幅榜TOP10
        gainers_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_stock_spot
            WHERE date = %s AND change_rate > 0
            ORDER BY change_rate DESC
            LIMIT 10
        """

        # 跌幅榜TOP10
        losers_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_stock_spot
            WHERE date = %s AND change_rate < 0
            ORDER BY change_rate ASC
            LIMIT 10
        """

        # 成交额榜TOP10
        volume_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_stock_spot
            WHERE date = %s
            ORDER BY deal_amount DESC
            LIMIT 10
        """

        gainers = mdb.executeSqlFetch(gainers_sql, (date_str,))
        losers = mdb.executeSqlFetch(losers_sql, (date_str,))
        top_volume = mdb.executeSqlFetch(volume_sql, (date_str,))

        return {
            'top_gainers': [self._format_ranking_item(item) for item in (gainers or [])],
            'top_losers': [self._format_ranking_item(item) for item in (losers or [])],
            'top_volume': [self._format_ranking_item(item) for item in (top_volume or [])]
        }

    def _format_ranking_item(self, item: tuple) -> Dict[str, Any]:
        """格式化排行榜项"""
        return {
            'code': item[0] if len(item) > 0 else '',
            'name': item[1] if len(item) > 1 else '',
            'change_rate': round(float(item[2] or 0), 2),
            'price': round(float(item[3] or 0), 2),
            'amount': float(item[4] or 0),
            'volume': int(item[5] or 0)
        }

    def aggregate_etf_data(self, target_date: date) -> Dict[str, Any]:
        """
        聚合ETF数据

        Args:
            target_date: 目标日期

        Returns:
            包含ETF市场概览和排行榜的数据
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # ETF市场概览
        summary_sql = """
            SELECT
                COUNT(*) as total_count,
                SUM(CASE WHEN change_rate > 0 THEN 1 ELSE 0 END) as up_count,
                SUM(CASE WHEN change_rate < 0 THEN 1 ELSE 0 END) as down_count,
                SUM(CASE WHEN change_rate = 0 THEN 1 ELSE 0 END) as flat_count,
                AVG(change_rate) as avg_change_rate,
                SUM(volume) as total_volume,
                SUM(deal_amount) as total_amount
            FROM cn_etf_spot
            WHERE date = %s
        """

        summary_results = mdb.executeSqlFetch(summary_sql, (date_str,))

        # ETF涨幅榜TOP10
        gainers_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_etf_spot
            WHERE date = %s AND change_rate > 0
            ORDER BY change_rate DESC
            LIMIT 10
        """

        # ETF跌幅榜TOP10
        losers_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_etf_spot
            WHERE date = %s AND change_rate < 0
            ORDER BY change_rate ASC
            LIMIT 10
        """

        # ETF成交额榜TOP10
        volume_sql = """
            SELECT code, name, change_rate, new_price, deal_amount, volume
            FROM cn_etf_spot
            WHERE date = %s
            ORDER BY deal_amount DESC
            LIMIT 10
        """

        gainers = mdb.executeSqlFetch(gainers_sql, (date_str,))
        losers = mdb.executeSqlFetch(losers_sql, (date_str,))
        top_volume = mdb.executeSqlFetch(volume_sql, (date_str,))

        # 格式化市场概览数据
        summary = {}
        if summary_results and len(summary_results) > 0:
            result = summary_results[0]
            summary = {
                'total_count': int(result[0] or 0),
                'up_count': int(result[1] or 0),
                'down_count': int(result[2] or 0),
                'flat_count': int(result[3] or 0),
                'avg_change_rate': round(float(result[4] or 0), 2),
                'total_volume': int(result[5] or 0),
                'total_amount': float(result[6] or 0)
            }
        else:
            summary = {
                'total_count': 0,
                'up_count': 0,
                'down_count': 0,
                'flat_count': 0,
                'avg_change_rate': 0,
                'total_volume': 0,
                'total_amount': 0
            }

        return {
            'summary': summary,
            'top_gainers': [self._format_ranking_item(item) for item in (gainers or [])],
            'top_losers': [self._format_ranking_item(item) for item in (losers or [])],
            'top_volume': [self._format_ranking_item(item) for item in (top_volume or [])]
        }

    def aggregate_dragon_tiger_list(self, target_date: date) -> Dict[str, Any]:
        """
        聚合龙虎榜数据

        Args:
            target_date: 目标日期

        Returns:
            龙虎榜数据，包括净买入排名和统计信息
        """
        date_str = target_date.strftime('%Y-%m-%d')

        # 查询龙虎榜数据 - 按净额排序
        top_sql = """
            SELECT
                code, name, ranking_times, sum_buy, sum_sell,
                net_amount, buy_seat, sell_seat
            FROM cn_stock_top
            WHERE date = %s
            ORDER BY net_amount DESC
            LIMIT 20
        """

        top_results = mdb.executeSqlFetch(top_sql, (date_str,))

        # 统计信息
        stats_sql = """
            SELECT
                COUNT(*) as total_count,
                SUM(CASE WHEN net_amount > 0 THEN 1 ELSE 0 END) as net_buy_count,
                SUM(CASE WHEN net_amount < 0 THEN 1 ELSE 0 END) as net_sell_count,
                SUM(sum_buy) as total_buy,
                SUM(sum_sell) as total_sell,
                SUM(net_amount) as total_net
            FROM cn_stock_top
            WHERE date = %s
        """

        stats_results = mdb.executeSqlFetch(stats_sql, (date_str,))

        # 格式化统计数据
        stats = {}
        if stats_results and len(stats_results) > 0:
            result = stats_results[0]
            stats = {
                'total_count': int(result[0] or 0),
                'net_buy_count': int(result[1] or 0),
                'net_sell_count': int(result[2] or 0),
                'total_buy': float(result[3] or 0),
                'total_sell': float(result[4] or 0),
                'total_net': float(result[5] or 0)
            }
        else:
            stats = {
                'total_count': 0,
                'net_buy_count': 0,
                'net_sell_count': 0,
                'total_buy': 0,
                'total_sell': 0,
                'total_net': 0
            }

        return {
            'stats': stats,
            'top_list': [self._format_dragon_tiger_item(item) for item in (top_results or [])]
        }

    def _format_dragon_tiger_item(self, item: tuple) -> Dict[str, Any]:
        """格式化龙虎榜项"""
        return {
            'code': item[0] if len(item) > 0 else '',
            'name': item[1] if len(item) > 1 else '',
            'ranking_times': int(item[2] or 0),
            'sum_buy': float(item[3] or 0),
            'sum_sell': float(item[4] or 0),
            'net_amount': float(item[5] or 0),
            'buy_seat': int(item[6] or 0),
            'sell_seat': int(item[7] or 0)
        }
