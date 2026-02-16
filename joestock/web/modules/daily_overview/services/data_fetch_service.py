"""
数据获取服务
当数据库中没有数据时，自动从网络获取并保存到数据库
"""

import logging
from datetime import date
from typing import Optional, Dict
import pandas as pd
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

logger = logging.getLogger(__name__)


class DataFetchService:
    """数据获取服务，负责从网络获取数据并保存到数据库"""

    def __init__(self):
        pass

    def fetch_and_save_stock_spot(self, target_date: date) -> bool:
        """
        获取并保存股票现货数据

        Args:
            target_date: 目标日期

        Returns:
            bool: 是否成功
        """
        try:
            logger.info(f"开始从网络获取股票现货数据: {target_date}")

            # 导入数据获取模块
            from joestock.core import stockfetch

            # 从网络获取数据
            data = stockfetch.fetch_stocks(target_date)

            if data is None or len(data) == 0:
                logger.warning(f"未能从网络获取股票现货数据: {target_date}")
                return False

            # 保存到数据库
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_SPOT['columns'])
            success = mdb.insert_db_from_df(data, 'cn_stock_spot', cols_type, False, "`date`,`code`")

            if success:
                logger.info(f"成功保存 {len(data)} 条股票现货数据到数据库: {target_date}")
                return True
            else:
                logger.error(f"保存股票现货数据到数据库失败: {target_date}")
                return False

        except Exception as e:
            logger.error(f"获取并保存股票现货数据失败: {str(e)}", exc_info=True)
            return False

    def fetch_and_save_fund_flow(self, target_date: date) -> bool:
        """
        获取并保存个股资金流向数据

        Args:
            target_date: 目标日期

        Returns:
            bool: 是否成功
        """
        try:
            logger.info(f"开始从网络获取个股资金流向数据: {target_date}")

            # 导入数据获取模块
            from joestock.core import stockfetch

            # 从网络获取数据（今日资金流向）
            data = stockfetch.fetch_stocks_fund_flow(0)

            if data is None or len(data) == 0:
                logger.warning(f"未能从网络获取个股资金流向数据: {target_date}")
                return False

            # 添加日期字段
            date_str = target_date.strftime('%Y-%m-%d')
            if 'date' not in data.columns:
                data.insert(0, 'date', date_str)

            # 保存到数据库
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_FUND_FLOW['columns'])
            success = mdb.insert_db_from_df(data, 'cn_stock_fund_flow', cols_type, False, "`date`,`code`")

            if success:
                logger.info(f"成功保存 {len(data)} 条个股资金流向数据到数据库: {target_date}")
                return True
            else:
                logger.error(f"保存个股资金流向数据到数据库失败: {target_date}")
                return False

        except Exception as e:
            logger.error(f"获取并保存个股资金流向数据失败: {str(e)}", exc_info=True)
            return False

    def fetch_and_save_sector_fund_flow(self, target_date: date) -> bool:
        """
        获取并保存行业和概念资金流向数据

        Args:
            target_date: 目标日期

        Returns:
            bool: 是否成功
        """
        try:
            logger.info(f"开始从网络获取板块资金流向数据: {target_date}")

            # 导入数据获取模块
            from joestock.core import stockfetch

            date_str = target_date.strftime('%Y-%m-%d')
            success_count = 0

            # 获取行业资金流向（index_sector=0表示行业，index_indicator=0表示今日）
            try:
                industry_data = stockfetch.fetch_stocks_sector_fund_flow(0, 0)
                if industry_data is not None and len(industry_data) > 0:
                    # 添加日期字段
                    if 'date' not in industry_data.columns:
                        industry_data.insert(0, 'date', date_str)

                    # 保存到数据库
                    cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY['columns'])
                    if mdb.insert_db_from_df(industry_data, 'cn_stock_fund_flow_industry', cols_type, False, "`date`,`name`"):
                        logger.info(f"成功保存 {len(industry_data)} 条行业资金流向数据: {target_date}")
                        success_count += 1
            except Exception as e:
                logger.error(f"获取行业资金流向数据失败: {str(e)}", exc_info=True)

            # 获取概念资金流向（index_sector=1表示概念，index_indicator=0表示今日）
            try:
                concept_data = stockfetch.fetch_stocks_sector_fund_flow(1, 0)
                if concept_data is not None and len(concept_data) > 0:
                    # 添加日期字段
                    if 'date' not in concept_data.columns:
                        concept_data.insert(0, 'date', date_str)

                    # 保存到数据库
                    cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT['columns'])
                    if mdb.insert_db_from_df(concept_data, 'cn_stock_fund_flow_concept', cols_type, False, "`date`,`name`"):
                        logger.info(f"成功保存 {len(concept_data)} 条概念资金流向数据: {target_date}")
                        success_count += 1
            except Exception as e:
                logger.error(f"获取概念资金流向数据失败: {str(e)}", exc_info=True)

            return success_count > 0

        except Exception as e:
            logger.error(f"获取并保存板块资金流向数据失败: {str(e)}", exc_info=True)
            return False

    def fetch_all_data(self, target_date: date) -> Dict[str, bool]:
        """
        获取并保存所有数据

        Args:
            target_date: 目标日期

        Returns:
            Dict[str, bool]: 各类数据的获取结果
        """
        results = {}

        # 获取股票现货数据
        results['stock_spot'] = self.fetch_and_save_stock_spot(target_date)

        # 获取个股资金流向数据
        results['fund_flow'] = self.fetch_and_save_fund_flow(target_date)

        # 获取板块资金流向数据
        results['sector_fund_flow'] = self.fetch_and_save_sector_fund_flow(target_date)

        return results
