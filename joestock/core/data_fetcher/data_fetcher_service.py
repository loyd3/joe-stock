#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据获取服务
封装股票数据获取功能，支持：
1. 数据库优先策略（优先从数据库获取，没有再从网络获取）
2. 特定股票历史数据获取和持久化
3. 市场历史数据获取和持久化
4. 兼容当前数据获取功能
"""

import logging
import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
import time

import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs
from joestock.core.crawling.stock_spot_multi_source import get_multi_source_fetcher
from joestock.core.stockfetch import fetch_stock_hist, stock_hist_cache

logger = logging.getLogger(__name__)


class DataFetcherService:
    """数据获取服务类"""
    
    def __init__(self):
        """初始化数据获取服务"""
        self.db = mdb.DB()
        self.multi_source_fetcher = get_multi_source_fetcher()
        self.spot_table_name = tbs.TABLE_CN_STOCK_SPOT['name']
        logger.info("数据获取服务初始化完成")
    
    def get_stock_data(self, code: str = None, date: date = None, 
                      use_cache: bool = True, save_to_db: bool = True) -> Optional[pd.DataFrame]:
        """
        获取股票数据（数据库优先策略）
        
        Args:
            code: 股票代码，如果为None则获取所有股票
            date: 日期，如果为None则使用最新日期
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            
        Returns:
            DataFrame: 股票数据，如果失败则返回None
        """
        try:
            # 转换日期格式
            if date is None:
                date = datetime.now().date()
            elif isinstance(date, str):
                date = datetime.strptime(date, '%Y-%m-%d').date()
            
            date_str = date.strftime('%Y-%m-%d')
            
            # 1. 优先从数据库获取
            if use_cache:
                logger.info(f"📊 [数据获取] 尝试从数据库获取股票数据 (code={code}, date={date_str})")
                db_data = self._get_from_database(code, date_str)
                if db_data is not None and not db_data.empty:
                    logger.info(f"✅ [数据获取] 从数据库获取成功: {len(db_data)} 条记录")
                    return db_data
                else:
                    logger.info(f"⚠️ [数据获取] 数据库中没有数据，将从网络获取")
            
            # 2. 从网络获取
            logger.info(f"📊 [数据获取] 从网络获取股票数据 (code={code}, date={date_str})")
            network_data = self._get_from_network(date)
            
            if network_data is not None and not network_data.empty:
                # 如果指定了股票代码，进行过滤
                if code:
                    network_data = network_data[network_data['code'] == code]
                    if network_data.empty:
                        logger.warning(f"⚠️ [数据获取] 网络数据中没有找到股票 {code}")
                        return None
                
                # 3. 保存到数据库
                if save_to_db:
                    logger.info(f"💾 [数据获取] 保存数据到数据库...")
                    saved_count = self._save_to_database(network_data, date_str)
                    logger.info(f"✅ [数据获取] 已保存 {saved_count} 条记录到数据库")
                
                logger.info(f"✅ [数据获取] 从网络获取成功: {len(network_data)} 条记录")
                return network_data
            else:
                logger.warning(f"❌ [数据获取] 网络获取失败")
                return None
                
        except Exception as e:
            logger.error(f"❌ [数据获取] 获取股票数据失败: {e}", exc_info=True)
            return None
    
    def get_stock_history(self, code: str, start_date: str = None, end_date: str = None,
                         use_cache: bool = True, save_to_db: bool = True) -> Optional[pd.DataFrame]:
        """
        获取特定股票的历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)，如果为None则获取最近30天
            end_date: 结束日期 (YYYY-MM-DD)，如果为None则使用今天
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            
        Returns:
            DataFrame: 历史数据，如果失败则返回None
        """
        try:
            # 处理日期
            if end_date is None:
                end_date_obj = datetime.now().date()
            else:
                end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start_date is None:
                start_date_obj = end_date_obj - timedelta(days=30)
            else:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            start_date_str = start_date_obj.strftime('%Y-%m-%d')
            end_date_str = end_date_obj.strftime('%Y-%m-%d')
            
            logger.info(f"📊 [历史数据] 获取股票 {code} 的历史数据 ({start_date_str} 到 {end_date_str})")
            
            # 初始化数据库数据变量
            db_data = None
            
            # 1. 优先从数据库获取
            if use_cache:
                logger.info(f"📊 [历史数据] 尝试从数据库获取历史数据...")
                db_data = self._get_history_from_database(code, start_date_str, end_date_str)
                if db_data is not None and not db_data.empty:
                    # 检查数据是否至少包含一个星期的数据（至少7个交易日）
                    db_dates = set(pd.to_datetime(db_data['date']).dt.date)
                    trading_days_count = len(db_dates)
                    
                    # 如果数据少于7个交易日，则从外部获取
                    if trading_days_count < 7:
                        logger.info(f"⚠️ [历史数据] 数据库数据不足一个星期（{trading_days_count}个交易日），将从外部获取数据")
                    else:
                        # 检查数据完整性（是否有缺失的交易日）
                        date_range = pd.date_range(start=start_date_str, end=end_date_str, freq='D')
                        trading_days = [d for d in date_range if d.weekday() < 5]  # 工作日
                        missing_dates = [d.date() for d in trading_days if d.date() not in db_dates]
                        
                        if not missing_dates:
                            logger.info(f"✅ [历史数据] 从数据库获取完整历史数据: {len(db_data)} 条记录（{trading_days_count}个交易日）")
                            return db_data
                        else:
                            logger.info(f"⚠️ [历史数据] 数据库数据不完整，缺少 {len(missing_dates)} 个交易日，将从网络补充")
                else:
                    logger.info(f"⚠️ [历史数据] 数据库中没有数据，将从外部获取")
            
            # 2. 从网络获取历史数据
            logger.info(f"📊 [历史数据] 从网络获取历史数据...")
            network_data = self._get_history_from_network(code, start_date_str, end_date_str)
            
            if network_data is not None and not network_data.empty:
                # 3. 保存到数据库
                if save_to_db:
                    logger.info(f"💾 [历史数据] 保存历史数据到数据库...")
                    saved_count = self._save_history_to_database(network_data, code)
                    logger.info(f"✅ [历史数据] 已保存 {saved_count} 条历史记录到数据库")
                
                logger.info(f"✅ [历史数据] 从网络获取成功: {len(network_data)} 条记录")
                return network_data
            else:
                logger.warning(f"❌ [历史数据] 网络获取失败")
                # 如果网络获取失败，但数据库有数据（即使少于7个交易日），返回数据库数据
                if use_cache and db_data is not None and not db_data.empty:
                    logger.info(f"⚠️ [历史数据] 网络获取失败，返回数据库中的部分数据: {len(db_data)} 条记录")
                    return db_data
                return None
                
        except Exception as e:
            logger.error(f"❌ [历史数据] 获取股票历史数据失败: {e}", exc_info=True)
            return None
    
    def get_market_history(self, start_date: str = None, end_date: str = None,
                          use_cache: bool = True, save_to_db: bool = True,
                          batch_size: int = 100) -> Optional[Dict[str, pd.DataFrame]]:
        """
        获取市场历史数据（所有股票）
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)，如果为None则获取最近7天
            end_date: 结束日期 (YYYY-MM-DD)，如果为None则使用今天
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            batch_size: 批量处理大小
            
        Returns:
            Dict[str, DataFrame]: 按日期分组的数据字典，如果失败则返回None
        """
        try:
            # 处理日期
            if end_date is None:
                end_date_obj = datetime.now().date()
            else:
                end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start_date is None:
                start_date_obj = end_date_obj - timedelta(days=7)
            else:
                start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
            
            start_date_str = start_date_obj.strftime('%Y-%m-%d')
            end_date_str = end_date_obj.strftime('%Y-%m-%d')
            
            logger.info(f"📊 [市场数据] 获取市场历史数据 ({start_date_str} 到 {end_date_str})")
            
            # 生成日期列表
            date_list = []
            current_date = start_date_obj
            while current_date <= end_date_obj:
                # 只包含工作日（周一到周五）
                if current_date.weekday() < 5:
                    date_list.append(current_date.strftime('%Y-%m-%d'))
                current_date += timedelta(days=1)
            
            result = {}
            
            # 按日期逐个获取
            for date_str in date_list:
                logger.info(f"📊 [市场数据] 获取日期 {date_str} 的市场数据...")
                
                # 1. 优先从数据库获取
                if use_cache:
                    db_data = self._get_from_database(None, date_str)
                    if db_data is not None and not db_data.empty:
                        result[date_str] = db_data
                        logger.info(f"✅ [市场数据] 从数据库获取 {date_str} 的数据: {len(db_data)} 条记录")
                        continue
                
                # 2. 从网络获取
                network_data = self._get_from_network(datetime.strptime(date_str, '%Y-%m-%d').date())
                if network_data is not None and not network_data.empty:
                    # 保存到数据库
                    if save_to_db:
                        saved_count = self._save_to_database(network_data, date_str)
                        logger.info(f"✅ [市场数据] 已保存 {date_str} 的数据到数据库: {saved_count} 条记录")
                    
                    result[date_str] = network_data
                    logger.info(f"✅ [市场数据] 从网络获取 {date_str} 的数据: {len(network_data)} 条记录")
                else:
                    logger.warning(f"⚠️ [市场数据] 无法获取 {date_str} 的数据")
                
                # 避免请求过快
                time.sleep(0.5)
            
            if result:
                logger.info(f"✅ [市场数据] 市场历史数据获取完成，共 {len(result)} 个交易日")
                return result
            else:
                logger.warning(f"❌ [市场数据] 市场历史数据获取失败")
                return None
                
        except Exception as e:
            logger.error(f"❌ [市场数据] 获取市场历史数据失败: {e}", exc_info=True)
            return None
    
    def _get_from_database(self, code: str = None, date_str: str = None) -> Optional[pd.DataFrame]:
        """从数据库获取股票数据"""
        try:
            where_parts = []
            params = []
            
            if date_str:
                where_parts.append('date = %s')
                params.append(date_str)
            
            if code:
                where_parts.append('code = %s')
                params.append(code)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = f"""
                SELECT * FROM `{self.spot_table_name}`
                WHERE {where_clause}
                ORDER BY code
            """
            
            if params:
                result = self.db.query(sql, *params)
            else:
                result = self.db.query(sql)
            
            if result and len(result) > 0:
                df = pd.DataFrame(result)
                logger.debug(f"从数据库获取到 {len(df)} 条记录")
                return df
            
            return None
            
        except Exception as e:
            logger.error(f"从数据库获取数据失败: {e}", exc_info=True)
            return None
    
    def _get_from_network(self, date: date) -> Optional[pd.DataFrame]:
        """从网络获取股票数据"""
        try:
            data = self.multi_source_fetcher.fetch_stock_spot_data(date)
            if data is not None and not data.empty:
                # 确保日期字段
                date_str = date.strftime('%Y-%m-%d')
                if 'date' not in data.columns:
                    data.insert(0, 'date', date_str)
                return data
            return None
        except Exception as e:
            logger.error(f"从网络获取数据失败: {e}", exc_info=True)
            return None
    
    def _get_history_from_database(self, code: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """从数据库获取历史数据"""
        try:
            sql = f"""
                SELECT * FROM `{self.spot_table_name}`
                WHERE code = %s AND date >= %s AND date <= %s
                ORDER BY date
            """
            
            result = self.db.query(sql, code, start_date, end_date)
            
            if result and len(result) > 0:
                df = pd.DataFrame(result)
                logger.debug(f"从数据库获取到 {len(df)} 条历史记录")
                return df
            
            return None
            
        except Exception as e:
            logger.error(f"从数据库获取历史数据失败: {e}", exc_info=True)
            return None
    
    def _get_history_from_network(self, code: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """从网络获取历史数据"""
        try:
            # 使用现有的历史数据获取函数
            # 注意：fetch_stock_hist 需要 (date, code) 元组作为参数
            current_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            data_base = (current_date, code)
            
            # 转换日期格式为 YYYYMMDD
            start_date_formatted = start_date.replace('-', '')
            
            # 获取历史数据
            hist_data = fetch_stock_hist(data_base, date_start=start_date_formatted, is_cache=True)
            
            if hist_data is not None and not hist_data.empty:
                # 确保日期字段格式正确
                if 'date' in hist_data.columns:
                    # 如果日期是索引，转换为列
                    if hist_data.index.name == 'date' or isinstance(hist_data.index, pd.DatetimeIndex):
                        hist_data = hist_data.reset_index()
                
                # 过滤日期范围
                if 'date' in hist_data.columns:
                    hist_data['date'] = pd.to_datetime(hist_data['date'])
                    hist_data = hist_data[
                        (hist_data['date'] >= start_date) & 
                        (hist_data['date'] <= end_date)
                    ]
                    hist_data['date'] = hist_data['date'].dt.strftime('%Y-%m-%d')
                
                # 添加股票代码
                if 'code' not in hist_data.columns:
                    hist_data['code'] = code
                
                logger.debug(f"从网络获取到 {len(hist_data)} 条历史记录")
                return hist_data
            
            return None
            
        except Exception as e:
            logger.error(f"从网络获取历史数据失败: {e}", exc_info=True)
            return None
    
    def _save_to_database(self, data: pd.DataFrame, date_str: str) -> int:
        """保存数据到数据库"""
        try:
            if data is None or data.empty:
                return 0
            
            # 确保日期字段
            if 'date' not in data.columns:
                data = data.copy()
                data['date'] = date_str
            
            # 获取表结构
            expected_columns = list(tbs.TABLE_CN_STOCK_SPOT['columns'].keys())
            
            # 只保留数据库表中存在的列
            available_columns = [col for col in expected_columns if col in data.columns]
            
            if not available_columns:
                logger.warning("没有可用的列保存到数据库")
                return 0
            
            # 准备插入数据
            saved_count = 0
            batch_size = 1000
            
            for i in range(0, len(data), batch_size):
                batch_data = data.iloc[i:i+batch_size]
                
                # 构建插入SQL（使用 ON DUPLICATE KEY UPDATE）
                columns_str = ', '.join([f'`{col}`' for col in available_columns])
                placeholders = ', '.join(['%s'] * len(available_columns))
                update_clause = ', '.join([f'`{col}` = VALUES(`{col}`)' for col in available_columns if col not in ['date', 'code']])
                
                sql = f"""
                    INSERT INTO `{self.spot_table_name}` ({columns_str})
                    VALUES ({placeholders})
                    ON DUPLICATE KEY UPDATE {update_clause}
                """
                
                # 准备参数
                params_list = []
                for _, row in batch_data.iterrows():
                    params = [row.get(col) for col in available_columns]
                    params_list.append(tuple(params))
                
                # 批量插入
                if params_list:
                    self.db.executemany(sql, params_list)
                    saved_count += len(params_list)
            
            logger.info(f"已保存 {saved_count} 条记录到数据库")
            
            # 尝试保存到 Supermemory（按股票代码分组）
            try:
                from joestock.lib.storage.supermemory_integration_helper import save_stock_data_with_supermemory
                if code:
                    # 单个股票，直接保存
                    save_stock_data_with_supermemory(
                        code=code,
                        data=data,
                        data_type="stock_data",
                        date=date_str
                    )
                else:
                    # 多个股票，按代码分组保存
                    for stock_code in data['code'].unique():
                        stock_data = data[data['code'] == stock_code]
                        save_stock_data_with_supermemory(
                            code=stock_code,
                            data=stock_data,
                            data_type="stock_data",
                            date=date_str
                        )
            except Exception as sm_error:
                logger.debug(f"保存股票数据到 Supermemory 失败（非关键）: {sm_error}")
            
            return saved_count
            
        except Exception as e:
            logger.error(f"保存数据到数据库失败: {e}", exc_info=True)
            return 0
    
    def _save_history_to_database(self, data: pd.DataFrame, code: str) -> int:
        """保存历史数据到数据库"""
        try:
            if data is None or data.empty:
                return 0
            
            # 确保日期和代码字段
            if 'date' not in data.columns:
                logger.warning("历史数据缺少日期字段")
                return 0
            
            if 'code' not in data.columns:
                data = data.copy()
                data['code'] = code
            
            # 按日期分组保存
            saved_count = 0
            for date_str in data['date'].unique():
                date_data = data[data['date'] == date_str]
                count = self._save_to_database(date_data, date_str)
                saved_count += count
            
            # 尝试保存到 Supermemory
            try:
                from joestock.lib.storage.supermemory_integration_helper import save_stock_data_with_supermemory
                save_stock_data_with_supermemory(
                    code=code,
                    data=data,
                    data_type="stock_history"
                )
            except Exception as sm_error:
                logger.debug(f"保存历史数据到 Supermemory 失败（非关键）: {sm_error}")
            
            return saved_count
            
        except Exception as e:
            logger.error(f"保存历史数据到数据库失败: {e}", exc_info=True)
            return 0


# 单例模式
_fetcher_instance = None

def get_data_fetcher() -> DataFetcherService:
    """获取数据获取服务实例（单例模式）"""
    global _fetcher_instance
    if _fetcher_instance is None:
        _fetcher_instance = DataFetcherService()
    return _fetcher_instance

