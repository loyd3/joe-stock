#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多数据源股票实时行情获取器
支持多个数据源，自动降级，统一数据结构
"""

import logging
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any
from datetime import datetime, date
from enum import Enum
import time

logger = logging.getLogger(__name__)


class StockSpotDataSource(Enum):
    """股票实时行情数据源枚举"""
    EASTMONEY = "eastmoney"  # 东方财富（默认，但可能被封禁）
    AKSHARE = "akshare"      # AKShare
    TUSHARE = "tushare"      # Tushare（需要token）
    DATABASE = "database"    # 数据库缓存（降级方案）


class UnifiedStockSpotData:
    """统一的股票实时行情数据结构"""
    
    # 标准字段映射（内部字段名 -> 标准字段名）
    STANDARD_COLUMNS = {
        'code': 'code',                    # 股票代码
        'name': 'name',                    # 股票名称
        'date': 'date',                    # 日期
        'new_price': 'close',              # 最新价/收盘价
        'open_price': 'open',              # 今开
        'high_price': 'high',               # 最高
        'low_price': 'low',                 # 最低
        'pre_close_price': 'pre_close',    # 昨收
        'change_rate': 'pct_change',        # 涨跌幅
        'ups_downs': 'change',              # 涨跌额
        'volume': 'volume',                 # 成交量
        'deal_amount': 'amount',           # 成交额
        'amplitude': 'amplitude',           # 振幅
        'turnoverrate': 'turnover',         # 换手率
        'volume_ratio': 'volume_ratio',     # 量比
        'speed_increase': 'speed',          # 涨速
        'speed_increase_5': 'speed_5m',     # 5分钟涨跌
        'speed_increase_60': 'speed_60d',   # 60日涨跌幅
        'speed_increase_all': 'speed_ytd',  # 年初至今涨跌幅
        'pe': 'pe_dynamic',                 # 市盈率动
        'pe9': 'pe_ttm',                    # 市盈率TTM
        'dtsyl': 'pe_static',               # 市盈率静
        'pbnewmrq': 'pb',                   # 市净率
        'basic_eps': 'eps',                 # 每股收益
        'bvps': 'bps',                      # 每股净资产
        'per_capital_reserve': 'reserve_per_share',  # 每股公积金
        'per_unassign_profit': 'unassign_profit_per_share',  # 每股未分配利润
        'roe_weight': 'roe',                # 加权净资产收益率
        'sale_gpr': 'gross_margin',         # 毛利率
        'debt_asset_ratio': 'debt_ratio',   # 资产负债率
        'total_operate_income': 'revenue',  # 营业收入
        'toi_yoy_ratio': 'revenue_yoy',     # 营业收入同比增长
        'parent_netprofit': 'net_profit',   # 归属净利润
        'netprofit_yoy_ratio': 'profit_yoy', # 归属净利润同比增长
        'report_date': 'report_date',       # 报告期
        'total_shares': 'total_shares',     # 总股本
        'free_shares': 'free_shares',       # 已流通股份
        'total_market_cap': 'total_mv',     # 总市值
        'free_cap': 'free_mv',              # 流通市值
        'industry': 'industry',             # 所处行业
        'listing_date': 'list_date',       # 上市时间
    }
    
    @staticmethod
    def normalize_dataframe(df: pd.DataFrame, source: str, date_str: str = None) -> pd.DataFrame:
        """
        将不同数据源的DataFrame转换为统一格式
        
        Args:
            df: 原始DataFrame
            source: 数据源名称
            date_str: 日期字符串（YYYY-MM-DD）
            
        Returns:
            标准化后的DataFrame
        """
        if df is None or df.empty:
            return pd.DataFrame()
        
        try:
            # 创建副本
            normalized_df = df.copy()
            
            # 根据数据源进行字段映射
            if source == StockSpotDataSource.EASTMONEY.value:
                normalized_df = UnifiedStockSpotData._normalize_eastmoney(normalized_df, date_str)
            elif source == StockSpotDataSource.AKSHARE.value:
                normalized_df = UnifiedStockSpotData._normalize_akshare(normalized_df, date_str)
            elif source == StockSpotDataSource.TUSHARE.value:
                normalized_df = UnifiedStockSpotData._normalize_tushare(normalized_df, date_str)
            elif source == StockSpotDataSource.DATABASE.value:
                normalized_df = UnifiedStockSpotData._normalize_database(normalized_df, date_str)
            
            # 确保日期字段存在
            if date_str and 'date' not in normalized_df.columns:
                normalized_df['date'] = date_str
            
            # 确保代码和名称字段存在
            if 'code' not in normalized_df.columns:
                logger.warning("标准化后的DataFrame缺少'code'字段")
            if 'name' not in normalized_df.columns:
                logger.warning("标准化后的DataFrame缺少'name'字段")
            
            return normalized_df
            
        except Exception as e:
            logger.error(f"数据标准化失败: {e}", exc_info=True)
            return pd.DataFrame()
    
    @staticmethod
    def _normalize_eastmoney(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化东方财富数据"""
        # 东方财富数据已经是标准格式，只需要确保字段名正确
        column_mapping = {
            '代码': 'code',
            '名称': 'name',
            '最新价': 'new_price',
            '涨跌幅': 'change_rate',
            '涨跌额': 'ups_downs',
            '成交量': 'volume',
            '成交额': 'deal_amount',
            '振幅': 'amplitude',
            '换手率': 'turnoverrate',
            '量比': 'volume_ratio',
            '今开': 'open_price',
            '最高': 'high_price',
            '最低': 'low_price',
            '昨收': 'pre_close_price',
            '涨速': 'speed_increase',
            '5分钟涨跌': 'speed_increase_5',
            '60日涨跌幅': 'speed_increase_60',
            '年初至今涨跌幅': 'speed_increase_all',
            '市盈率动': 'pe',
            '市盈率TTM': 'pe9',
            '市盈率静': 'dtsyl',
            '市净率': 'pbnewmrq',
            '每股收益': 'basic_eps',
            '每股净资产': 'bvps',
            '每股公积金': 'per_capital_reserve',
            '每股未分配利润': 'per_unassign_profit',
            '加权净资产收益率': 'roe_weight',
            '毛利率': 'sale_gpr',
            '资产负债率': 'debt_asset_ratio',
            '营业收入': 'total_operate_income',
            '营业收入同比增长': 'toi_yoy_ratio',
            '归属净利润': 'parent_netprofit',
            '归属净利润同比增长': 'netprofit_yoy_ratio',
            '报告期': 'report_date',
            '总股本': 'total_shares',
            '已流通股份': 'free_shares',
            '总市值': 'total_market_cap',
            '流通市值': 'free_cap',
            '所处行业': 'industry',
            '上市时间': 'listing_date',
        }
        
        # 重命名列
        df = df.rename(columns=column_mapping)
        
        # 确保日期字段
        if date_str:
            df['date'] = date_str
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime('%Y-%m-%d')
        
        return df
    
    @staticmethod
    def _normalize_akshare(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化AKShare数据"""
        # AKShare字段映射
        column_mapping = {
            '代码': 'code',
            '名称': 'name',
            '最新价': 'new_price',
            '涨跌幅': 'change_rate',
            '涨跌额': 'ups_downs',
            '成交量': 'volume',
            '成交额': 'deal_amount',
            '振幅': 'amplitude',
            '换手率': 'turnoverrate',
            '量比': 'volume_ratio',
            '今开': 'open_price',
            '最高': 'high_price',
            '最低': 'low_price',
            '昨收': 'pre_close_price',
        }
        
        df = df.rename(columns=column_mapping)
        
        if date_str:
            df['date'] = date_str
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime('%Y-%m-%d')
        
        return df
    
    @staticmethod
    def _normalize_tushare(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化Tushare数据"""
        # Tushare字段映射
        column_mapping = {
            'ts_code': 'code',
            'name': 'name',
            'close': 'new_price',
            'pct_chg': 'change_rate',
            'change': 'ups_downs',
            'vol': 'volume',
            'amount': 'deal_amount',
            'open': 'open_price',
            'high': 'high_price',
            'low': 'low_price',
            'pre_close': 'pre_close_price',
            'turnover_rate': 'turnoverrate',
        }
        
        df = df.rename(columns=column_mapping)
        
        # 处理代码格式（Tushare使用 000001.SZ 格式）
        if 'code' in df.columns:
            df['code'] = df['code'].str.replace('.SZ', '').str.replace('.SH', '').str.replace('.SS', '')
        
        if date_str:
            df['date'] = date_str
        elif 'trade_date' in df.columns:
            # Tushare使用 trade_date 字段
            df['date'] = pd.to_datetime(df['trade_date']).dt.strftime('%Y-%m-%d')
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime('%Y-%m-%d')
        
        return df
    
    @staticmethod
    def _normalize_database(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化数据库数据（已经是标准格式，只需要确保字段存在）"""
        # 数据库数据应该已经是标准格式
        if date_str and 'date' not in df.columns:
            df['date'] = date_str
        return df


class MultiSourceStockSpotFetcher:
    """多数据源股票实时行情获取器"""
    
    def __init__(self, source_priority: List[StockSpotDataSource] = None):
        """
        初始化多数据源获取器
        
        Args:
            source_priority: 数据源优先级列表，如果为None则使用默认优先级
        """
        if source_priority is None:
            # 默认优先级：东方财富 -> AKShare -> Tushare -> 数据库
            self.source_priority = [
                StockSpotDataSource.EASTMONEY,
                StockSpotDataSource.AKSHARE,
                StockSpotDataSource.TUSHARE,
                StockSpotDataSource.DATABASE,
            ]
        else:
            self.source_priority = source_priority
        
        self.available_sources = self._check_available_sources()
        
        # 根据可用性调整优先级（移除不可用的数据源）
        self.source_priority = [s for s in self.source_priority if s in self.available_sources]
        
        logger.info(f"📊 多数据源获取器初始化完成")
        logger.info(f"   可用数据源: {[s.value for s in self.available_sources]}")
        logger.info(f"   数据源优先级: {[s.value for s in self.source_priority]}")
    
    def _check_available_sources(self) -> List[StockSpotDataSource]:
        """检查可用的数据源"""
        available = []
        
        # 检查东方财富（总是可用，但可能被封禁）
        available.append(StockSpotDataSource.EASTMONEY)
        
        # 检查AKShare
        try:
            import akshare as ak
            available.append(StockSpotDataSource.AKSHARE)
            logger.info("✅ AKShare数据源可用")
        except ImportError:
            logger.warning("⚠️ AKShare数据源不可用: 库未安装")
        
        # 检查Tushare
        try:
            import tushare as ts
            import os
            token = os.getenv('TUSHARE_TOKEN')
            if token:
                available.append(StockSpotDataSource.TUSHARE)
                logger.info("✅ Tushare数据源可用")
            else:
                logger.warning("⚠️ Tushare数据源不可用: 未设置TUSHARE_TOKEN")
        except ImportError:
            logger.warning("⚠️ Tushare数据源不可用: 库未安装")
        
        # 数据库总是可用（作为降级方案）
        available.append(StockSpotDataSource.DATABASE)
        
        return available
    
    def fetch_stock_spot_data(self, date: date = None, max_retries: int = 1, 
                              skip_blocked_sources: bool = True,
                              fast_fail: bool = True) -> Optional[pd.DataFrame]:
        """
        从多个数据源获取股票实时行情数据，自动降级（优化版：快速失败，避免阻塞）
        
        Args:
            date: 日期对象，如果为None则使用今天
            max_retries: 每个数据源的最大重试次数（默认1次，快速失败）
            skip_blocked_sources: 如果检测到IP封禁，是否跳过该数据源
            fast_fail: 是否快速失败（检测到封禁立即切换数据源，不重试）
            
        Returns:
            标准化的DataFrame，如果所有数据源都失败则返回None
        """
        if date is None:
            date = datetime.now().date()
        
        date_str = date.strftime('%Y-%m-%d')
        logger.info(f"📊 开始获取股票实时行情数据（日期: {date_str}）")
        
        blocked_sources = set()  # 记录被封禁的数据源
        
        # 按优先级尝试各个数据源
        for source in self.source_priority:
            if source not in self.available_sources:
                logger.debug(f"跳过不可用数据源: {source.value}")
                continue
            
            if source in blocked_sources:
                logger.debug(f"跳过被封禁的数据源: {source.value}")
                continue
            
            logger.info(f"🔄 尝试使用数据源: {source.value}")
            
            for attempt in range(max_retries):
                try:
                    df = self._fetch_from_source(source, date_str)
                    
                    if df is not None and not df.empty:
                        # 标准化数据
                        normalized_df = UnifiedStockSpotData.normalize_dataframe(df, source.value, date_str)
                        
                        if normalized_df is not None and not normalized_df.empty:
                            logger.info(f"✅ 从 {source.value} 成功获取 {len(normalized_df)} 条数据")
                            return normalized_df
                        else:
                            logger.warning(f"⚠️ {source.value} 数据标准化后为空")
                    else:
                        logger.warning(f"⚠️ {source.value} 返回空数据（尝试 {attempt + 1}/{max_retries}）")
                        
                except Exception as e:
                    error_msg = str(e)
                    if ("RemoteDisconnected" in error_msg or "Connection aborted" in error_msg) and skip_blocked_sources:
                        # IP被封禁，立即跳过这个数据源，不重试
                        logger.error(f"❌ {source.value} IP可能被封禁，立即跳过该数据源（避免阻塞）")
                        blocked_sources.add(source)
                        break  # 立即跳出重试循环，切换到下一个数据源
                    else:
                        logger.warning(f"⚠️ {source.value} 获取失败（尝试 {attempt + 1}/{max_retries}）: {e}")
                        # 如果是快速失败模式，且不是封禁错误，也只重试一次
                        if fast_fail and attempt == 0:
                            logger.warning(f"快速失败模式：跳过 {source.value}，尝试下一个数据源")
                            break
                
                # 只在非快速失败模式下，且不是封禁错误时，才等待重试
                if attempt < max_retries - 1 and not fast_fail:
                    time.sleep(1)  # 固定短延迟，不递增
        
        logger.warning(f"⚠️ 所有数据源都失败，返回None（避免阻塞）")
        return None
    
    def _fetch_from_source(self, source: StockSpotDataSource, date_str: str) -> Optional[pd.DataFrame]:
        """从指定数据源获取数据"""
        if source == StockSpotDataSource.EASTMONEY:
            return self._fetch_from_eastmoney()
        elif source == StockSpotDataSource.AKSHARE:
            return self._fetch_from_akshare()
        elif source == StockSpotDataSource.TUSHARE:
            return self._fetch_from_tushare(date_str)
        elif source == StockSpotDataSource.DATABASE:
            return self._fetch_from_database(date_str)
        else:
            return None
    
    def _fetch_from_eastmoney(self) -> Optional[pd.DataFrame]:
        """从东方财富获取数据"""
        try:
            from .stock_hist_em import stock_zh_a_spot_em
            return stock_zh_a_spot_em()
        except Exception as e:
            logger.error(f"东方财富数据获取失败: {e}")
            return None
    
    def _fetch_from_akshare(self) -> Optional[pd.DataFrame]:
        """从AKShare获取数据"""
        try:
            import akshare as ak
            # AKShare获取实时行情（使用与东方财富相同的接口，但通过AKShare调用）
            # 注意：AKShare的stock_zh_a_spot_em实际上也是调用东方财富API
            # 但可以作为备用方案，因为可能有不同的网络路径
            df = ak.stock_zh_a_spot_em()
            if df is not None and not df.empty:
                logger.info(f"✅ AKShare获取到 {len(df)} 条数据")
            return df
        except ImportError:
            logger.warning("AKShare库未安装")
            return None
        except Exception as e:
            logger.error(f"AKShare数据获取失败: {e}")
            return None
    
    def _fetch_from_tushare(self, date_str: str) -> Optional[pd.DataFrame]:
        """从Tushare获取数据"""
        try:
            import tushare as ts
            import os
            
            token = os.getenv('TUSHARE_TOKEN')
            if not token:
                logger.warning("Tushare token未设置")
                return None
            
            pro = ts.pro_api(token)
            # Tushare获取实时行情（使用daily接口获取最新数据）
            # 注意：Tushare的实时行情需要pro权限
            trade_date = date_str.replace('-', '')
            df = pro.daily(trade_date=trade_date)
            
            if df is not None and not df.empty:
                # 获取股票基本信息以补充名称
                try:
                    stock_basic = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name')
                    if stock_basic is not None and not stock_basic.empty:
                        df = df.merge(stock_basic, on='ts_code', how='left')
                except:
                    pass
            
            return df
        except Exception as e:
            logger.error(f"Tushare数据获取失败: {e}")
            return None
    
    def _fetch_from_database(self, date_str: str) -> Optional[pd.DataFrame]:
        """从数据库获取缓存数据"""
        try:
            import joestock.core.stockfetch as stf
            return stf._get_stocks_from_database(date_str)
        except Exception as e:
            logger.error(f"数据库数据获取失败: {e}")
            return None


# 单例模式
_fetcher_instance = None

def get_multi_source_fetcher() -> MultiSourceStockSpotFetcher:
    """获取多数据源获取器单例"""
    global _fetcher_instance
    if _fetcher_instance is None:
        _fetcher_instance = MultiSourceStockSpotFetcher()
    return _fetcher_instance

