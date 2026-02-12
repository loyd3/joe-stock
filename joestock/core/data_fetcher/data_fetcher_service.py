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
                         use_cache: bool = True, save_to_db: bool = True,
                         overwrite: bool = False, period: str = 'daily') -> Optional[pd.DataFrame]:
        """
        获取特定股票的历史数据
        
        Args:
            code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)，如果为None则获取最近30天
            end_date: 结束日期 (YYYY-MM-DD)，如果为None则使用今天
            use_cache: 是否使用缓存（优先从数据库获取）
            save_to_db: 如果从网络获取，是否保存到数据库
            overwrite: 保存时是否先删除该股票在该日期范围内旧数据再插入（覆盖）
            period: 数据周期，默认为 'daily'，支持 '30', '60' 等分钟级别
            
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
            
            logger.info(f"📊 [历史数据] 获取股票 {code} 的历史数据 ({start_date_str} 到 {end_date_str}, period={period})")
            
            # 初始化数据库数据变量
            db_data = None
            
            # 1. 优先从数据库获取（目前仅日线支持数据库缓存）
            if use_cache and period == 'daily':
                logger.info(f"📊 [历史数据] 尝试从数据库获取历史数据...")
                db_data = self._get_history_from_database(code, start_date_str, end_date_str)
                if db_data is not None and not db_data.empty:
                    # 校验K线关键字段（open/high/low/close）是否有效，大量 Null 则视为无效数据源
                    if not self._is_history_data_valid(db_data):
                        logger.warning(f"⚠️ [历史数据] 数据库K线数据无效(high/open等为Null)，将从网络获取")
                        db_data = None
                    else:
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
            logger.info(f"📊 [历史数据] 从网络获取历史数据 (period={period})...")
            network_data = self._get_history_from_network(code, start_date_str, end_date_str, period=period)
            
            if network_data is not None and not network_data.empty:
                # 3. 保存到数据库（目前仅日线保存到数据库）
                if save_to_db and period == 'daily':
                    logger.info(f"💾 [历史数据] 保存历史数据到数据库... (overwrite={overwrite})")
                    saved_count = self._save_history_to_database(
                        network_data, code,
                        start_date_str=start_date_str,
                        end_date_str=end_date_str,
                        overwrite=overwrite
                    )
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
    
    def _is_history_data_valid(self, df: pd.DataFrame, min_valid_ratio: float = 0.8) -> bool:
        """
        判断K线历史数据是否有效：open/high/low/close 等关键字段不能大量为 Null。
        若有效记录占比低于 min_valid_ratio 则判定为无效数据源。
        """
        if df is None or df.empty or len(df) == 0:
            return False
        # 兼容多种列名：open_price/open, high_price/high, low_price/low, new_price/close
        open_col = next((c for c in ['open_price', 'open', 'Open'] if c in df.columns), None)
        high_col = next((c for c in ['high_price', 'high', 'High'] if c in df.columns), None)
        low_col = next((c for c in ['low_price', 'low', 'Low'] if c in df.columns), None)
        close_col = next((c for c in ['new_price', 'close', 'Close', 'close_price'] if c in df.columns), None)
        if not all([open_col, high_col, low_col, close_col]):
            logger.warning(f"[历史数据校验] 缺少OHLC列: open={open_col}, high={high_col}, low={low_col}, close={close_col}")
            return False
        total = len(df)
        valid = 0
        for _, row in df.iterrows():
            o = row.get(open_col)
            h = row.get(high_col)
            l = row.get(low_col)
            c = row.get(close_col)
            if pd.isna(o) or pd.isna(h) or pd.isna(l) or pd.isna(c):
                continue
            if o is None or h is None or l is None or c is None:
                continue
            try:
                if float(o) != float(o) or float(h) != float(h) or float(l) != float(l) or float(c) != float(c):
                    continue  # NaN
            except (TypeError, ValueError):
                continue
            valid += 1
        ratio = valid / total if total else 0
        if ratio < min_valid_ratio:
            logger.warning(f"[历史数据校验] 无效数据源: 有效记录 {valid}/{total} ({ratio:.1%}) < {min_valid_ratio:.0%}")
            return False
        return True

    def _normalize_history_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """将各数据源的列名统一为 open_price, high_price, low_price, new_price, date"""
        if df is None or df.empty:
            return df
        df = df.copy()
        # 日期列
        if 'date' not in df.columns:
            for col in ['trade_date', 'date_time', '时间']:
                if col in df.columns:
                    df['date'] = pd.to_datetime(df[col])
                    break
        if 'date' in df.columns and hasattr(df['date'].dtype, 'str') is False:
            df['date'] = pd.to_datetime(df['date'])
        # OHLC 列（优先已有 open_price 等，否则用 open/close 等补充）
        if 'open_price' not in df.columns and 'open' in df.columns:
            df['open_price'] = df['open']
        if 'high_price' not in df.columns and 'high' in df.columns:
            df['high_price'] = df['high']
        if 'low_price' not in df.columns and 'low' in df.columns:
            df['low_price'] = df['low']
        if 'new_price' not in df.columns and 'close' in df.columns:
            df['new_price'] = df['close']
        # 成交量/成交额：兼容 vol/amount 等别名
        if 'volume' not in df.columns and 'vol' in df.columns:
            df['volume'] = df['vol']
        if 'amount' not in df.columns and 'deal_amount' in df.columns:
            df['amount'] = df['deal_amount']
        elif 'deal_amount' not in df.columns and 'amount' in df.columns:
            df['deal_amount'] = df['amount']
        return df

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
    
    def _get_history_from_network(self, code: str, start_date: str, end_date: str, period: str = 'daily') -> Optional[pd.DataFrame]:
        """
        从网络获取历史数据，多数据源：若某源返回的 high/open 等关键K线为 Null 则判定无效并换其他数据源。
        顺序：Tushare -> 东方财富(stockfetch) -> AKShare
        """
        start_date_formatted = start_date.replace('-', '')
        start_dt = start_date
        end_dt = end_date
        
        def filter_date_range(data: pd.DataFrame) -> pd.DataFrame:
            if data is None or data.empty or 'date' not in data.columns:
                return data
            d = data.copy()
            d['date'] = pd.to_datetime(d['date'])
            d = d[(d['date'] >= start_dt) & (d['date'] <= end_dt)]
            # 分钟线不转换日期格式，保持 datetime
            if period == 'daily':
                d['date'] = d['date'].dt.strftime('%Y-%m-%d')
            return d

        # 数据源1：Tushare (目前仅支持日线)
        if period == 'daily':
            try:
                from joestock.tradingagents.dataflows.tushare_utils import get_china_stock_data_tushare
                ts_df = get_china_stock_data_tushare(code, start_date_formatted, end_date.replace('-', ''))
                if ts_df is not None and not ts_df.empty:
                    ts_df = self._normalize_history_columns(ts_df)
                    if 'trade_date' in ts_df.columns and 'date' not in ts_df.columns:
                        ts_df['date'] = pd.to_datetime(ts_df['trade_date']).dt.strftime('%Y-%m-%d')
                    ts_df = filter_date_range(ts_df)
                    if ts_df is not None and not ts_df.empty and self._is_history_data_valid(ts_df):
                        if 'code' not in ts_df.columns:
                            ts_df = ts_df.copy()
                            ts_df['code'] = code
                        logger.info(f"✅ [历史数据] 从Tushare获取有效数据: {len(ts_df)} 条")
                        return ts_df
                    logger.warning(f"⚠️ [历史数据] Tushare数据无效(含Null等)，尝试下一数据源")
            except Exception as e:
                logger.warning(f"⚠️ [历史数据] Tushare获取异常: {e}，尝试下一数据源")

        # 数据源2：东方财富（当前 stockfetch）
        try:
            current_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            data_base = (current_date, code)
            # 支持传递 period 参数
            hist_data = fetch_stock_hist(data_base, date_start=start_date_formatted, is_cache=True, period=period)
            if hist_data is not None and not hist_data.empty:
                if hist_data.index.name == 'date' or isinstance(hist_data.index, pd.DatetimeIndex):
                    hist_data = hist_data.reset_index()
                hist_data = self._normalize_history_columns(hist_data)
                hist_data = filter_date_range(hist_data)
                if hist_data is not None and not hist_data.empty and self._is_history_data_valid(hist_data):
                    if 'code' not in hist_data.columns:
                        hist_data = hist_data.copy()
                        hist_data['code'] = code
                    logger.info(f"✅ [历史数据] 从东方财富获取有效数据 (period={period}): {len(hist_data)} 条")
                    return hist_data
                logger.warning(f"⚠️ [历史数据] 东方财富数据无效(含Null等)，尝试下一数据源")
        except Exception as e:
            logger.warning(f"⚠️ [历史数据] 东方财富获取异常: {e}，尝试下一数据源")

        # 数据源3：AKShare 日K（start_date/end_date 格式 YYYYMMDD）
        try:
            import akshare as ak
            start_ymd = start_date.replace('-', '')[:8]
            end_ymd = end_date.replace('-', '')[:8]
            ak_df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=start_ymd, end_date=end_ymd, adjust="qfq")
            if ak_df is not None and not ak_df.empty:
                # 列名一般为 日期、开盘、收盘、最高、最低、成交量、成交额 等
                col_map = {'日期': 'date', '开盘': 'open', '收盘': 'close', '最高': 'high', '最低': 'low',
                           '成交量': 'volume', '成交额': 'amount'}
                ak_df = ak_df.rename(columns={k: v for k, v in col_map.items() if k in ak_df.columns})
                if 'date' in ak_df.columns:
                    ak_df['date'] = pd.to_datetime(ak_df['date']).dt.strftime('%Y-%m-%d')
                ak_df = self._normalize_history_columns(ak_df)
                ak_df = filter_date_range(ak_df)
                if ak_df is not None and not ak_df.empty and self._is_history_data_valid(ak_df):
                    if 'code' not in ak_df.columns:
                        ak_df = ak_df.copy()
                        ak_df['code'] = code
                    logger.info(f"✅ [历史数据] 从AKShare获取有效数据: {len(ak_df)} 条")
                    return ak_df
                logger.warning(f"⚠️ [历史数据] AKShare数据无效(含Null等)")
        except Exception as e:
            logger.warning(f"⚠️ [历史数据] AKShare获取异常: {e}")

        logger.warning("❌ [历史数据] 所有数据源均未返回有效K线数据")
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
                code = data['code'].iloc[0] if 'code' in data.columns and len(data) > 0 else None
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
    
    def _save_history_to_database(self, data: pd.DataFrame, code: str,
                                   start_date_str: str = None, end_date_str: str = None,
                                   overwrite: bool = False) -> int:
        """保存历史数据到数据库。overwrite=True 时先删除该股票在该日期范围内旧数据再插入（覆盖）。"""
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
            
            # 覆盖模式：先删除该股票在该日期范围内的旧数据
            if overwrite:
                dates = pd.to_datetime(data['date'])
                min_d = dates.min().strftime('%Y-%m-%d') if hasattr(dates.min(), 'strftime') else str(dates.min())[:10]
                max_d = dates.max().strftime('%Y-%m-%d') if hasattr(dates.max(), 'strftime') else str(dates.max())[:10]
                if start_date_str is not None and end_date_str is not None:
                    min_d = min(min_d, start_date_str)
                    max_d = max(max_d, end_date_str)
                try:
                    del_sql = f"DELETE FROM `{self.spot_table_name}` WHERE code = %s AND date >= %s AND date <= %s"
                    self.db.execute(del_sql, code, min_d, max_d)
                    logger.info(f"[历史数据] 已删除该股票 {code} 在 {min_d}～{max_d} 范围内的旧数据，准备插入新数据")
                except Exception as e:
                    logger.warning(f"删除旧K线数据失败: {e}")
            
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

