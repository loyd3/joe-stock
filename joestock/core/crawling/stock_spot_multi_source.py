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

from joestock.core.crawling.crawling_utils import CrawlingConfig

logger = logging.getLogger(__name__)


class StockSpotDataSource(Enum):
    """股票实时行情数据源枚举"""
    EASTMONEY = "eastmoney"  # 东方财富（默认，但可能被封禁）
    AKSHARE = "akshare"      # AKShare
    TUSHARE = "tushare"      # Tushare（需要token）
    DATABASE = "database"    # 数据库缓存（降级方案）


class UnifiedStockSpotData:
    """统一的股票实时行情数据结构"""
    
    _config = None
    _standard_columns = None
    
    @classmethod
    def _load_config(cls):
        """延迟加载配置"""
        if cls._config is None:
            cls._config = CrawlingConfig('stock_spot_multi_source.json')
            cls._standard_columns = cls._config.get('standard_columns', {})
        return cls._config, cls._standard_columns
    
    @classmethod
    def get_standard_columns(cls) -> Dict[str, str]:
        """获取标准字段映射"""
        _, standard_columns = cls._load_config()
        return standard_columns
    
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
        config, _ = UnifiedStockSpotData._load_config()
        column_mapping = config.get('column_mappings', {}).get('eastmoney', {})
        date_format = config.get('date_format', '%Y-%m-%d')
        
        # 重命名列
        if column_mapping:
            df = df.rename(columns=column_mapping)
        
        # 确保日期字段
        if date_str:
            df['date'] = date_str
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime(date_format)
        
        return df
    
    @staticmethod
    def _normalize_akshare(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化AKShare数据"""
        config, _ = UnifiedStockSpotData._load_config()
        column_mapping = config.get('column_mappings', {}).get('akshare', {})
        date_format = config.get('date_format', '%Y-%m-%d')
        
        if column_mapping:
            df = df.rename(columns=column_mapping)
        
        if date_str:
            df['date'] = date_str
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime(date_format)
        
        return df
    
    @staticmethod
    def _normalize_tushare(df: pd.DataFrame, date_str: str = None) -> pd.DataFrame:
        """标准化Tushare数据"""
        config, _ = UnifiedStockSpotData._load_config()
        column_mapping = config.get('column_mappings', {}).get('tushare', {})
        tushare_config = config.get('tushare', {})
        date_format = config.get('date_format', '%Y-%m-%d')
        code_replacements = tushare_config.get('code_replacements', ['.SZ', '.SH', '.SS'])
        date_field = tushare_config.get('date_field', 'trade_date')
        
        if column_mapping:
            df = df.rename(columns=column_mapping)
        
        # 处理代码格式（Tushare使用 000001.SZ 格式）
        if 'code' in df.columns and code_replacements:
            for replacement in code_replacements:
                df['code'] = df['code'].str.replace(replacement, '')
        
        if date_str:
            df['date'] = date_str
        elif date_field in df.columns:
            # Tushare使用 trade_date 字段
            df['date'] = pd.to_datetime(df[date_field]).dt.strftime(date_format)
        elif 'date' not in df.columns:
            df['date'] = datetime.now().strftime(date_format)
        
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
        self.config = CrawlingConfig('stock_spot_multi_source.json')
        
        if source_priority is None:
            # 从配置文件读取默认优先级
            priority_list = self.config.get('source_priority', ['eastmoney', 'akshare', 'tushare', 'database'])
            self.source_priority = [
                StockSpotDataSource(source) for source in priority_list
                if source in [ds.value for ds in StockSpotDataSource]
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
        
        # 检查Tushare（优先环境变量，未设置则从 ai_config 读取）
        try:
            import tushare as ts
            from joestock.lib.tushare_token import get_tushare_token
            token = get_tushare_token()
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
    
    def fetch_stock_spot_data(self, date: date = None, max_retries: int = None, 
                              skip_blocked_sources: bool = True,
                              fast_fail: bool = None) -> Optional[pd.DataFrame]:
        """
        从多个数据源获取股票实时行情数据，自动降级（优化版：快速失败，避免阻塞）
        
        Args:
            date: 日期对象，如果为None则使用今天
            max_retries: 每个数据源的最大重试次数（如果为None则从配置读取）
            skip_blocked_sources: 如果检测到IP封禁，是否跳过该数据源
            fast_fail: 是否快速失败（如果为None则从配置读取）
            
        Returns:
            标准化的DataFrame，如果所有数据源都失败则返回None
        """
        # 从配置读取重试和快速失败设置
        retry_config = self.config.get('retry', {})
        if max_retries is None:
            max_retries = retry_config.get('max_retries', 1)
        if fast_fail is None:
            fast_fail = retry_config.get('fast_fail', True)
        
        blocked_error_keywords = self.config.get('blocked_error_keywords', ['RemoteDisconnected', 'Connection aborted'])
        date_format = self.config.get('date_format', '%Y-%m-%d')
        
        if date is None:
            date = datetime.now().date()
        
        date_str = date.strftime(date_format)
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
                    # 检查是否是封禁错误
                    is_blocked = any(keyword in error_msg for keyword in blocked_error_keywords)
                    if is_blocked and skip_blocked_sources:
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
                    retry_delay = retry_config.get('retry_delay', 1)
                    time.sleep(retry_delay)  # 从配置读取延迟时间
        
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
            from joestock.lib.tushare_token import get_tushare_token
            
            token = get_tushare_token()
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
                    tushare_config = self.config.get('tushare', {})
                    stock_basic_fields = tushare_config.get('stock_basic_fields', 'ts_code,symbol,name')
                    stock_basic_exchange = tushare_config.get('stock_basic_exchange', '')
                    stock_basic_list_status = tushare_config.get('stock_basic_list_status', 'L')

                    stock_basic = pro.stock_basic(
                        exchange=stock_basic_exchange,
                        list_status=stock_basic_list_status,
                        fields=stock_basic_fields
                    )
                    if stock_basic is not None and not stock_basic.empty:
                        # 合并前记录原始数据量
                        original_count = len(df)
                        df = df.merge(stock_basic[['ts_code', 'name']], on='ts_code', how='left')
                        logger.info(f"Tushare: 成功合并股票名称，原始数据 {original_count} 条，合并后 {len(df)} 条")
                    else:
                        logger.warning("Tushare: stock_basic返回空数据，尝试从数据库补充股票名称")
                        df = self._补充股票名称_from_database(df)
                except Exception as e:
                    logger.error(f"Tushare: 获取股票基本信息失败: {e}，尝试从数据库补充股票名称")
                    df = self._补充股票名称_from_database(df)
            
            return df
        except Exception as e:
            logger.error(f"Tushare数据获取失败: {e}")
            return None

    def _补充股票名称_from_database(self, df: pd.DataFrame) -> pd.DataFrame:
        """从数据库补充股票名称"""
        try:
            import joestock.lib.database as mdb

            if df is None or df.empty:
                return df

            # 确定代码字段名
            code_field = 'ts_code' if 'ts_code' in df.columns else 'code'

            if code_field not in df.columns:
                logger.warning("DataFrame中没有代码字段，无法补充股票名称")
                return df

            # 如果已经有name字段且不全为空，则不需要补充
            if 'name' in df.columns and df['name'].notna().any():
                missing_count = df['name'].isna().sum()
                if missing_count == 0:
                    logger.info("所有股票都已有名称，无需补充")
                    return df
                logger.info(f"有 {missing_count} 个股票缺少名称，从数据库补充")

            # 从数据库查询股票名称
            # 使用cn_stock_spot表或stock_basic表
            codes = df[code_field].unique().tolist()

            # 处理tushare格式的代码（去除.SZ/.SH后缀）
            clean_codes = []
            for code in codes:
                if isinstance(code, str):
                    clean_code = code.replace('.SZ', '').replace('.SH', '').replace('.SS', '')
                    clean_codes.append(clean_code)
                else:
                    clean_codes.append(code)

            if not clean_codes:
                logger.warning("没有有效的股票代码，无法补充名称")
                return df

            # 构建SQL查询（批量查询）
            codes_str = "','".join([str(c) for c in clean_codes])
            sql = f"SELECT DISTINCT code, name FROM cn_stock_spot WHERE code IN ('{codes_str}') AND name IS NOT NULL ORDER BY date DESC"

            try:
                stock_names = mdb.executeSql(sql)
                if stock_names and len(stock_names) > 0:
                    # 转换为DataFrame
                    name_df = pd.DataFrame(stock_names, columns=['code', 'name'])

                    # 去重（保留最新的记录）
                    name_df = name_df.drop_duplicates(subset=['code'], keep='first')

                    # 创建代码映射（处理tushare格式）
                    if code_field == 'ts_code':
                        # 为tushare格式的代码创建映射
                        code_map = {}
                        for _, row in name_df.iterrows():
                            code = row['code']
                            name = row['name']
                            # 尝试匹配不同的后缀
                            for suffix in ['.SZ', '.SH', '.SS']:
                                code_map[code + suffix] = name
                            code_map[code] = name

                        # 补充名称
                        if 'name' not in df.columns:
                            df['name'] = None

                        for idx, row in df.iterrows():
                            if pd.isna(row.get('name')):
                                ts_code = row[code_field]
                                if ts_code in code_map:
                                    df.at[idx, 'name'] = code_map[ts_code]
                    else:
                        # 直接合并
                        if 'name' in df.columns:
                            # 只更新缺失的名称
                            df = df.merge(name_df, on='code', how='left', suffixes=('', '_new'))
                            df['name'] = df['name'].fillna(df['name_new'])
                            df = df.drop(columns=['name_new'])
                        else:
                            df = df.merge(name_df, on='code', how='left')

                    补充数量 = df['name'].notna().sum()
                    logger.info(f"从数据库成功补充 {补充数量} 个股票名称")
                else:
                    logger.warning("数据库中没有找到股票名称数据")
            except Exception as db_e:
                logger.error(f"从数据库查询股票名称失败: {db_e}")

            return df

        except Exception as e:
            logger.error(f"补充股票名称失败: {e}", exc_info=True)
            return df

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

