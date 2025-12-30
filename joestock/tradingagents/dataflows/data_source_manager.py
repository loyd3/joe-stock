#!/usr/bin/env python3
"""
数据源管理器
统一管理中国股票数据源的选择和切换，支持Tushare、AKShare、BaoStock等
"""

import os
import time
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime
import warnings
import pandas as pd

# 导入日志模块
from joestock.tradingagents.utils.logging_manager import get_logger
logger = get_logger('agents')
warnings.filterwarnings('ignore')

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import setup_dataflow_logging
logger = setup_dataflow_logging()


class ChinaDataSource(Enum):
    """中国股票数据源枚举"""
    TUSHARE = "tushare"
    AKSHARE = "akshare"
    BAOSTOCK = "baostock"





class DataSourceManager:
    """数据源管理器"""

    def __init__(self):
        """初始化数据源管理器"""
        self.default_source = self._get_default_source()
        self.available_sources = self._check_available_sources()
        self.current_source = self.default_source

        logger.info(f"📊 数据源管理器初始化完成")
        logger.info(f"   默认数据源: {self.default_source.value}")
        logger.info(f"   可用数据源: {[s.value for s in self.available_sources]}")

    def _get_default_source(self) -> ChinaDataSource:
        """获取默认数据源"""
        # 从环境变量获取，默认使用AKShare作为第一优先级数据源
        env_source = os.getenv('DEFAULT_CHINA_DATA_SOURCE', 'akshare').lower()

        # 映射到枚举
        source_mapping = {
            'tushare': ChinaDataSource.TUSHARE,
            'akshare': ChinaDataSource.AKSHARE,
            'baostock': ChinaDataSource.BAOSTOCK
        }

        return source_mapping.get(env_source, ChinaDataSource.AKSHARE)

    # ==================== Tushare数据接口 ====================

    def get_china_stock_data_tushare(self, symbol: str, start_date: str, end_date: str) -> str:
        """
        使用Tushare获取中国A股历史数据

        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            str: 格式化的股票数据报告
        """
        # 临时切换到Tushare数据源
        original_source = self.current_source
        self.current_source = ChinaDataSource.TUSHARE

        try:
            result = self._get_tushare_data(symbol, start_date, end_date)
            return result
        finally:
            # 恢复原始数据源
            self.current_source = original_source

    def search_china_stocks_tushare(self, keyword: str) -> str:
        """
        使用Tushare搜索中国股票

        Args:
            keyword: 搜索关键词

        Returns:
            str: 搜索结果
        """
        try:
            from .tushare_adapter import get_tushare_adapter

            logger.debug(f"🔍 [Tushare] 搜索股票: {keyword}")

            adapter = get_tushare_adapter()
            results = adapter.search_stocks(keyword)

            if results is not None and not results.empty:
                result = f"搜索关键词: {keyword}\n"
                result += f"找到 {len(results)} 只股票:\n\n"

                # 显示前10个结果
                for idx, row in results.head(10).iterrows():
                    result += f"代码: {row.get('symbol', '')}\n"
                    result += f"名称: {row.get('name', '未知')}\n"
                    result += f"行业: {row.get('industry', '未知')}\n"
                    result += f"地区: {row.get('area', '未知')}\n"
                    result += f"上市日期: {row.get('list_date', '未知')}\n"
                    result += "-" * 30 + "\n"

                return result
            else:
                return f"❌ 未找到匹配'{keyword}'的股票"

        except Exception as e:
            logger.error(f"❌ [Tushare] 搜索股票失败: {e}")
            return f"❌ 搜索股票失败: {e}"

    def get_china_stock_fundamentals_tushare(self, symbol: str) -> str:
        """
        使用Tushare获取中国股票基本面数据

        Args:
            symbol: 股票代码

        Returns:
            str: 基本面分析报告
        """
        try:
            from .tushare_adapter import get_tushare_adapter

            logger.debug(f"📊 [Tushare] 获取{symbol}基本面数据...")

            adapter = get_tushare_adapter()
            fundamentals = adapter.get_fundamentals(symbol)

            if fundamentals:
                return fundamentals
            else:
                return f"❌ 未获取到{symbol}的基本面数据"

        except Exception as e:
            logger.error(f"❌ [Tushare] 获取基本面数据失败: {e}")
            return f"❌ 获取{symbol}基本面数据失败: {e}"

    def get_china_stock_info_tushare(self, symbol: str) -> str:
        """
        使用Tushare获取中国股票基本信息

        Args:
            symbol: 股票代码

        Returns:
            str: 股票基本信息
        """
        try:
            from .tushare_adapter import get_tushare_adapter

            logger.debug(f"📊 [Tushare] 获取{symbol}股票信息...")

            adapter = get_tushare_adapter()
            stock_info = adapter.get_stock_info(symbol)

            if stock_info:
                result = f"📊 {stock_info.get('name', '未知')}({symbol}) - 股票信息\n"
                result += f"股票代码: {stock_info.get('symbol', symbol)}\n"
                result += f"股票名称: {stock_info.get('name', '未知')}\n"
                result += f"所属行业: {stock_info.get('industry', '未知')}\n"
                result += f"所属地区: {stock_info.get('area', '未知')}\n"
                result += f"上市日期: {stock_info.get('list_date', '未知')}\n"
                result += f"市场类型: {stock_info.get('market', '未知')}\n"
                result += f"交易所: {stock_info.get('exchange', '未知')}\n"
                result += f"货币单位: {stock_info.get('curr_type', 'CNY')}\n"

                return result
            else:
                return f"❌ 未获取到{symbol}的股票信息"

        except Exception as e:
            logger.error(f"❌ [Tushare] 获取股票信息失败: {e}", exc_info=True)
            return f"❌ 获取{symbol}股票信息失败: {e}"
    
    def _check_available_sources(self) -> List[ChinaDataSource]:
        """检查可用的数据源"""
        available = []
        
        # 检查Tushare
        try:
            import tushare as ts
            token = os.getenv('TUSHARE_TOKEN')
            if token:
                available.append(ChinaDataSource.TUSHARE)
                logger.info("✅ Tushare数据源可用")
            else:
                logger.warning("⚠️ Tushare数据源不可用: 未设置TUSHARE_TOKEN")
        except ImportError:
            logger.warning("⚠️ Tushare数据源不可用: 库未安装")
        
        # 检查AKShare
        try:
            import akshare as ak
            available.append(ChinaDataSource.AKSHARE)
            logger.info("✅ AKShare数据源可用")
        except ImportError:
            logger.warning("⚠️ AKShare数据源不可用: 库未安装")
        
        # 检查BaoStock
        try:
            import baostock as bs
            available.append(ChinaDataSource.BAOSTOCK)
            logger.info(f"✅ BaoStock数据源可用")
        except ImportError:
            logger.warning(f"⚠️ BaoStock数据源不可用: 库未安装")
        
        return available
    
    def get_current_source(self) -> ChinaDataSource:
        """获取当前数据源"""
        return self.current_source
    
    def set_current_source(self, source: ChinaDataSource) -> bool:
        """设置当前数据源"""
        if source in self.available_sources:
            self.current_source = source
            logger.info(f"✅ 数据源已切换到: {source.value}")
            return True
        else:
            logger.error(f"❌ 数据源不可用: {source.value}")
            return False
    
    def get_data_adapter(self):
        """获取当前数据源的适配器"""
        if self.current_source == ChinaDataSource.TUSHARE:
            return self._get_tushare_adapter()
        elif self.current_source == ChinaDataSource.AKSHARE:
            return self._get_akshare_adapter()
        elif self.current_source == ChinaDataSource.BAOSTOCK:
            return self._get_baostock_adapter()
        else:
            raise ValueError(f"不支持的数据源: {self.current_source}")
    
    def _get_tushare_adapter(self):
        """获取Tushare适配器"""
        try:
            from .tushare_adapter import get_tushare_adapter
            return get_tushare_adapter()
        except ImportError as e:
            logger.error(f"❌ Tushare适配器导入失败: {e}")
            return None
    
    def _get_akshare_adapter(self):
        """获取AKShare适配器"""
        try:
            from .akshare_utils import get_akshare_provider
            return get_akshare_provider()
        except ImportError as e:
            logger.error(f"❌ AKShare适配器导入失败: {e}")
            return None
    
    def _get_baostock_adapter(self):
        """获取BaoStock适配器（直接使用baostock库）"""
        try:
            import baostock as bs
            # 返回一个简单的适配器对象
            class BaoStockAdapter:
                def __init__(self):
                    self.connected = True
                    self.bs = bs
            return BaoStockAdapter()
        except ImportError:
            logger.warning(f"⚠️ BaoStock库未安装")
            return None
        except Exception as e:
            logger.error(f"❌ BaoStock适配器初始化失败: {e}")
            return None
    
    def _is_index_code(self, symbol: str) -> bool:
        """判断是否为指数代码"""
        # A股主要指数代码
        index_codes = {
            "000001",  # 上证指数
            "399001",  # 深证成指
            "399006",  # 创业板指
            "000688",  # 科创50
            "000300",  # 沪深300
            "000905",  # 中证500
            "399005",  # 中小板指
        }
        # 移除可能的点号和后缀
        clean_symbol = str(symbol).replace('.SH', '').replace('.SZ', '').replace('.SS', '').strip()
        return clean_symbol in index_codes
    
    def _get_index_data(self, symbol: str, start_date: str = None, end_date: str = None) -> str:
        """获取指数数据"""
        # 指数代码映射
        index_mapping = {
            "000001": "000001.SH",  # 上证指数
            "399001": "399001.SZ",  # 深证成指
            "399006": "399006.SZ",  # 创业板指
            "000688": "000688.SH",  # 科创50
            "000300": "000300.SH",  # 沪深300
            "000905": "000905.SH",  # 中证500
            "399005": "399005.SZ",  # 中小板指
        }
        
        # 指数名称映射（用于akshare）
        index_name_mapping = {
            "000001": "sh000001",
            "399001": "sz399001",
            "399006": "sz399006",
            "000688": "sh000688",
            "000300": "sh000300",
            "000905": "sh000905",
            "399005": "sz399005",
        }
        
        clean_symbol = str(symbol).replace('.SH', '').replace('.SZ', '').replace('.SS', '').strip()
        ts_code = index_mapping.get(clean_symbol, f"{clean_symbol}.SH")
        ak_symbol = index_name_mapping.get(clean_symbol, clean_symbol)
        
        logger.info(f"📈 [指数数据] 检测到指数代码: {clean_symbol}, 使用指数数据接口")
        
        # 优先使用tushare获取指数数据
        try:
            from .tushare_utils import get_tushare_provider
            provider = get_tushare_provider()
            if provider and provider.connected:
                start_date_ts = start_date.replace('-', '') if start_date and '-' in start_date else start_date
                end_date_ts = end_date.replace('-', '') if end_date and '-' in end_date else end_date
                
                try:
                    # tushare指数日线数据接口
                    index_data = provider.api.index_daily(
                        ts_code=ts_code,
                        start_date=start_date_ts,
                        end_date=end_date_ts
                    )
                    if index_data is not None and not index_data.empty:
                        logger.info(f"✅ [指数数据] Tushare获取成功: {len(index_data)}条")
                        return self._format_index_data(index_data, clean_symbol, start_date, end_date)
                except Exception as e:
                    logger.warning(f"⚠️ [指数数据] Tushare获取失败，尝试akshare: {e}")
        except Exception as e:
            logger.warning(f"⚠️ [指数数据] Tushare不可用，尝试akshare: {e}")
        
        # 如果tushare失败，使用akshare（带超时保护）
        try:
            import akshare as ak
            import threading
            
            # 格式化日期为akshare需要的格式（YYYYMMDD）
            start_date_ak = start_date.replace('-', '') if start_date and '-' in start_date else (start_date if start_date else "20240101")
            end_date_ak = end_date.replace('-', '') if end_date and '-' in end_date else (end_date if end_date else datetime.now().strftime('%Y%m%d'))
            
            logger.info(f"📈 [指数数据] 使用AKShare获取指数数据: {ak_symbol}, {start_date_ak} 至 {end_date_ak}")
            
            # 使用线程超时保护（60秒超时）
            result = [None]
            exception = [None]
            
            def fetch_index_data():
                try:
                    result[0] = ak.index_zh_a_hist(
                        symbol=ak_symbol,
                        period="daily",
                        start_date=start_date_ak,
                        end_date=end_date_ak
                    )
                except Exception as e:
                    exception[0] = e
            
            # 启动线程
            thread = threading.Thread(target=fetch_index_data)
            thread.daemon = True
            thread.start()
            
            # 等待60秒
            thread.join(timeout=60)
            
            if thread.is_alive():
                # 超时了
                logger.warning(f"⚠️ [指数数据] AKShare获取超时（60秒），尝试下一个数据源")
                raise Exception(f"AKShare指数数据获取超时（60秒）")
            elif exception[0]:
                # 有异常
                raise exception[0]
            else:
                # 成功
                index_data = result[0]
                if index_data is not None and not index_data.empty:
                    logger.info(f"✅ [指数数据] AKShare获取成功: {len(index_data)}条")
                    return self._format_index_data(index_data, clean_symbol, start_date, end_date)
                else:
                    logger.warning(f"⚠️ [指数数据] AKShare返回空数据")
        except Exception as e:
            logger.warning(f"⚠️ [指数数据] AKShare获取失败: {e}")
        
        # 如果akshare也失败，尝试使用BaoStock获取指数数据
        try:
            import baostock as bs
            logger.info(f"📈 [指数数据] 尝试使用BaoStock获取指数数据: {clean_symbol}")
            
            # BaoStock指数代码格式
            if clean_symbol.startswith('000'):
                bs_code = f"sh.{clean_symbol}"  # 上海指数
            elif clean_symbol.startswith('399'):
                bs_code = f"sz.{clean_symbol}"  # 深圳指数
            else:
                bs_code = f"sh.{clean_symbol}"
            
            # 登录BaoStock
            lg = bs.login()
            if lg.error_code != '0':
                logger.warning(f"⚠️ [指数数据] BaoStock登录失败: {lg.error_msg}")
            else:
                # 格式化日期（BaoStock需要YYYY-MM-DD格式）
                if start_date and '-' in start_date:
                    start_date_bs = start_date
                elif start_date and len(start_date) == 8:
                    start_date_bs = f"{start_date[:4]}-{start_date[4:6]}-{start_date[6:8]}"
                else:
                    start_date_bs = start_date if start_date else "2024-01-01"
                
                if end_date and '-' in end_date:
                    end_date_bs = end_date
                elif end_date and len(end_date) == 8:
                    end_date_bs = f"{end_date[:4]}-{end_date[4:6]}-{end_date[6:8]}"
                else:
                    end_date_bs = end_date if end_date else datetime.now().strftime('%Y-%m-%d')
                
                logger.info(f"📈 [指数数据] BaoStock查询: {bs_code}, {start_date_bs} 至 {end_date_bs}")
                
                # 查询指数历史K线数据
                rs = bs.query_history_k_data_plus(
                    bs_code,
                    "date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus,pctChg",
                    start_date=start_date_bs,
                    end_date=end_date_bs,
                    frequency="d",
                    adjustflag="3"  # 前复权
                )
                
                if rs is None:
                    logger.warning(f"⚠️ [指数数据] BaoStock查询返回None")
                    bs.logout()
                elif rs.error_code == '0':
                    # 转换为DataFrame
                    data_list = []
                    while (rs.error_code == '0') & rs.next():
                        data_list.append(rs.get_row_data())
                    
                    bs.logout()
                    
                    if data_list:
                        data = pd.DataFrame(data_list, columns=rs.fields)
                        # 数据类型转换
                        if 'date' in data.columns:
                            data['date'] = pd.to_datetime(data['date'])
                        logger.info(f"✅ [指数数据] BaoStock获取成功: {len(data)}条")
                        return self._format_index_data(data, clean_symbol, start_date, end_date)
                    else:
                        logger.warning(f"⚠️ [指数数据] BaoStock返回空数据")
                else:
                    error_msg = rs.error_msg if hasattr(rs, 'error_msg') else "未知错误"
                    logger.warning(f"⚠️ [指数数据] BaoStock查询失败: {error_msg}")
                    bs.logout()
        except Exception as e:
            logger.warning(f"⚠️ [指数数据] BaoStock获取失败: {e}")
        
        return f"❌ 未能获取指数{clean_symbol}的数据"
    
    def _format_stock_data_from_dataframe(self, data: pd.DataFrame, symbol: str, start_date: str, end_date: str) -> str:
        """格式化从DataFrame获取的股票数据（用于数据库数据）"""
        try:
            # 确保数据按日期排序
            if 'date' in data.columns:
                data = data.sort_values('date')
            
            result = f"股票代码: {symbol}\n"
            result += f"数据期间: {start_date} 至 {end_date}\n"
            result += f"数据条数: {len(data)}条\n\n"
            
            # 显示最新5天数据
            display_rows = min(5, len(data))
            result += f"最新{display_rows}天数据:\n"
            
            # 选择要显示的列
            display_cols = []
            if 'date' in data.columns:
                display_cols.append('date')
            if 'open_price' in data.columns:
                display_cols.append('open_price')
            elif 'open' in data.columns:
                display_cols.append('open')
            if 'new_price' in data.columns:
                display_cols.append('new_price')
            elif 'close' in data.columns:
                display_cols.append('close')
            if 'high_price' in data.columns:
                display_cols.append('high_price')
            elif 'high' in data.columns:
                display_cols.append('high')
            if 'low_price' in data.columns:
                display_cols.append('low_price')
            elif 'low' in data.columns:
                display_cols.append('low')
            if 'change_rate' in data.columns:
                display_cols.append('change_rate')
            elif 'p_change' in data.columns:
                display_cols.append('p_change')
            if 'volume' in data.columns:
                display_cols.append('volume')
            if 'deal_amount' in data.columns:
                display_cols.append('deal_amount')
            elif 'amount' in data.columns:
                display_cols.append('amount')
            
            if display_cols:
                display_data = data[display_cols].tail(display_rows)
            else:
                display_data = data.tail(display_rows)
            
            with pd.option_context('display.max_rows', None,
                                 'display.max_columns', None,
                                 'display.width', None,
                                 'display.max_colwidth', None):
                result += display_data.to_string(index=False)
            
            return result
        except Exception as e:
            logger.error(f"❌ [股票数据] 格式化失败: {e}", exc_info=True)
            return f"❌ 股票数据格式化失败: {str(e)}"
    
    def _format_index_data(self, data: pd.DataFrame, symbol: str, start_date: str, end_date: str) -> str:
        """格式化指数数据"""
        try:
            # 标准化列名 - 处理不同数据源的列名差异
            # akshare返回的列名通常是中文：日期、开盘、收盘、最高、最低、成交量、成交额、涨跌幅、涨跌额
            # tushare返回的列名通常是英文：trade_date, open, high, low, close, vol, amount, pct_chg
            # baostock返回的列名通常是英文：date, open, high, low, close, volume, amount, pctChg
            
            # 处理日期列
            if 'trade_date' in data.columns:
                data['date'] = pd.to_datetime(data['trade_date'])
            elif '日期' in data.columns:
                data['date'] = pd.to_datetime(data['日期'])
            elif 'date' in data.columns:
                data['date'] = pd.to_datetime(data['date'])
            
            # 标准化列名映射（统一为英文列名）
            column_mapping = {}
            if '日期' in data.columns:
                column_mapping['日期'] = 'date'
            if '开盘' in data.columns:
                column_mapping['开盘'] = 'open'
            if '收盘' in data.columns:
                column_mapping['收盘'] = 'close'
            if '最高' in data.columns:
                column_mapping['最高'] = 'high'
            if '最低' in data.columns:
                column_mapping['最低'] = 'low'
            if '成交量' in data.columns:
                column_mapping['成交量'] = 'volume'
            if '成交额' in data.columns:
                column_mapping['成交额'] = 'amount'
            if '涨跌幅' in data.columns:
                column_mapping['涨跌幅'] = 'p_change'
            if '涨跌额' in data.columns:
                column_mapping['涨跌额'] = 'change'
            
            # 处理pctChg (BaoStock)
            if 'pctChg' in data.columns:
                column_mapping['pctChg'] = 'p_change'
            
            # 应用列名映射
            if column_mapping:
                data = data.rename(columns=column_mapping)
            
            result = f"指数代码: {symbol}\n"
            result += f"数据期间: {start_date} 至 {end_date}\n"
            result += f"数据条数: {len(data)}条\n\n"
            
            # 显示最新3天数据
            display_rows = min(3, len(data))
            result += f"最新{display_rows}天数据:\n"
            
            # 选择要显示的列
            display_cols = []
            if 'date' in data.columns:
                display_cols.append('date')
            if 'open' in data.columns:
                display_cols.append('open')
            if 'close' in data.columns:
                display_cols.append('close')
            if 'high' in data.columns:
                display_cols.append('high')
            if 'low' in data.columns:
                display_cols.append('low')
            if 'p_change' in data.columns:
                display_cols.append('p_change')
            if 'volume' in data.columns:
                display_cols.append('volume')
            
            if display_cols:
                display_data = data[display_cols].tail(display_rows)
            else:
                display_data = data.tail(display_rows)
            
            with pd.option_context('display.max_rows', None,
                                 'display.max_columns', None,
                                 'display.width', None,
                                 'display.max_colwidth', None):
                result += display_data.to_string(index=False)
            
            return result
        except Exception as e:
            logger.error(f"❌ [指数数据] 格式化失败: {e}", exc_info=True)
            return f"❌ 指数数据格式化失败: {str(e)}"
    
    def get_stock_data(self, symbol: str, start_date: str = None, end_date: str = None) -> str:
        """
        获取股票数据的统一接口（支持指数代码）
        优化版：优先从数据库获取数据，没有再从网络获取

        Args:
            symbol: 股票代码或指数代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            str: 格式化的股票数据或指数数据
        """
        # 记录详细的输入参数
        logger.info(f"📊 [数据获取] 开始获取数据",
                   extra={
                       'symbol': symbol,
                       'start_date': start_date,
                       'end_date': end_date,
                       'data_source': self.current_source.value,
                       'event_type': 'data_fetch_start'
                   })

        # 添加详细的股票代码追踪日志
        logger.info(f"🔍 [股票代码追踪] DataSourceManager.get_stock_data 接收到的代码: '{symbol}' (类型: {type(symbol)})")
        logger.info(f"🔍 [股票代码追踪] 代码长度: {len(str(symbol))}")
        logger.info(f"🔍 [股票代码追踪] 代码字符: {list(str(symbol))}")
        logger.info(f"🔍 [股票代码追踪] 当前数据源: {self.current_source.value}")

        # 优化：优先从数据库获取数据（仅对A股有效）
        if symbol and len(str(symbol)) == 6 and str(symbol).isdigit():
            try:
                from joestock.core.data_fetcher import get_data_fetcher
                fetcher = get_data_fetcher()
                
                # 尝试从数据库获取历史数据
                if start_date and end_date:
                    logger.info(f"📊 [数据获取] 尝试从数据库获取历史数据: {symbol} ({start_date} 到 {end_date})")
                    db_data = fetcher.get_stock_history(symbol, start_date, end_date, use_cache=True, save_to_db=False)
                    
                    if db_data is not None and not db_data.empty:
                        # 转换为格式化字符串
                        formatted_data = self._format_stock_data_from_dataframe(db_data, symbol, start_date, end_date)
                        if formatted_data and "❌" not in formatted_data:
                            logger.info(f"✅ [数据获取] 从数据库获取成功: {symbol}")
                            return formatted_data
            except Exception as e:
                logger.debug(f"从数据库获取数据失败（将使用网络数据源）: {e}")

        # 检查是否为指数代码
        if self._is_index_code(symbol):
            logger.info(f"📈 [指数数据] 检测到指数代码: {symbol}")
            try:
                result = self._get_index_data(symbol, start_date, end_date)
                if result and "❌" not in result:
                    logger.info(f"✅ [指数数据] 成功获取指数数据")
                    return result
                else:
                    logger.warning(f"⚠️ [指数数据] 获取失败，尝试作为普通股票处理")
            except Exception as e:
                logger.warning(f"⚠️ [指数数据] 获取异常: {e}，尝试作为普通股票处理")

        start_time = time.time()

        try:
            # 根据数据源调用相应的获取方法
            if self.current_source == ChinaDataSource.TUSHARE:
                logger.info(f"🔍 [股票代码追踪] 调用 Tushare 数据源，传入参数: symbol='{symbol}'")
                result = self._get_tushare_data(symbol, start_date, end_date)
            elif self.current_source == ChinaDataSource.AKSHARE:
                result = self._get_akshare_data(symbol, start_date, end_date)
            elif self.current_source == ChinaDataSource.BAOSTOCK:
                result = self._get_baostock_data(symbol, start_date, end_date)
            else:
                result = f"❌ 不支持的数据源: {self.current_source.value}"

            # 记录详细的输出结果
            duration = time.time() - start_time
            result_length = len(result) if result else 0
            is_success = result and "❌" not in result and "错误" not in result

            if is_success:
                logger.info(f"✅ [数据获取] 成功获取股票数据",
                           extra={
                               'symbol': symbol,
                               'start_date': start_date,
                               'end_date': end_date,
                               'data_source': self.current_source.value,
                               'duration': duration,
                               'result_length': result_length,
                               'result_preview': result[:200] + '...' if result_length > 200 else result,
                               'event_type': 'data_fetch_success'
                           })
                return result
            else:
                logger.warning(f"⚠️ [数据获取] 数据质量异常，尝试降级到其他数据源",
                              extra={
                                  'symbol': symbol,
                                  'start_date': start_date,
                                  'end_date': end_date,
                                  'data_source': self.current_source.value,
                                  'duration': duration,
                                  'result_length': result_length,
                                  'result_preview': result[:200] + '...' if result_length > 200 else result,
                                  'event_type': 'data_fetch_warning'
                              })

                # 数据质量异常时也尝试降级到其他数据源
                fallback_result = self._try_fallback_sources(symbol, start_date, end_date)
                if fallback_result and "❌" not in fallback_result and "错误" not in fallback_result:
                    logger.info(f"✅ [数据获取] 降级成功获取数据")
                    return fallback_result
                else:
                    logger.error(f"❌ [数据获取] 所有数据源都无法获取有效数据")
                    return result  # 返回原始结果（包含错误信息）

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ [数据获取] 异常失败: {e}",
                        extra={
                            'symbol': symbol,
                            'start_date': start_date,
                            'end_date': end_date,
                            'data_source': self.current_source.value,
                            'duration': duration,
                            'error': str(e),
                            'event_type': 'data_fetch_exception'
                        }, exc_info=True)
            return self._try_fallback_sources(symbol, start_date, end_date)
    
    def _get_tushare_data(self, symbol: str, start_date: str, end_date: str) -> str:
        """使用Tushare获取数据 - 直接调用适配器，避免循环调用"""
        logger.debug(f"📊 [Tushare] 调用参数: symbol={symbol}, start_date={start_date}, end_date={end_date}")

        # 添加详细的股票代码追踪日志
        logger.info(f"🔍 [股票代码追踪] _get_tushare_data 接收到的股票代码: '{symbol}' (类型: {type(symbol)})")
        logger.info(f"🔍 [股票代码追踪] 股票代码长度: {len(str(symbol))}")
        logger.info(f"🔍 [股票代码追踪] 股票代码字符: {list(str(symbol))}")
        logger.info(f"🔍 [DataSourceManager详细日志] _get_tushare_data 开始执行")
        logger.info(f"🔍 [DataSourceManager详细日志] 当前数据源: {self.current_source.value}")

        start_time = time.time()
        try:
            # 直接调用适配器，避免循环调用interface
            from .tushare_adapter import get_tushare_adapter
            logger.info(f"🔍 [股票代码追踪] 调用 tushare_adapter，传入参数: symbol='{symbol}'")
            logger.info(f"🔍 [DataSourceManager详细日志] 开始调用tushare_adapter...")

            adapter = get_tushare_adapter()
            data = adapter.get_stock_data(symbol, start_date, end_date)

            if data is not None and not data.empty:
                # 获取股票基本信息
                stock_info = adapter.get_stock_info(symbol)
                stock_name = stock_info.get('name', f'股票{symbol}') if stock_info else f'股票{symbol}'

                # 计算最新价格和涨跌幅
                latest_data = data.iloc[-1]
                latest_price = latest_data.get('close', 0)
                prev_close = data.iloc[-2].get('close', latest_price) if len(data) > 1 else latest_price
                change = latest_price - prev_close
                change_pct = (change / prev_close * 100) if prev_close != 0 else 0

                # 格式化数据报告
                result = f"📊 {stock_name}({symbol}) - Tushare数据\n"
                result += f"数据期间: {start_date} 至 {end_date}\n"
                result += f"数据条数: {len(data)}条\n\n"

                result += f"💰 最新价格: ¥{latest_price:.2f}\n"
                result += f"📈 涨跌额: {change:+.2f} ({change_pct:+.2f}%)\n\n"

                # 添加统计信息
                result += f"📊 价格统计:\n"
                result += f"   最高价: ¥{data['high'].max():.2f}\n"
                result += f"   最低价: ¥{data['low'].min():.2f}\n"
                result += f"   平均价: ¥{data['close'].mean():.2f}\n"
                # 防御性获取成交量数据
                volume_value = self._get_volume_safely(data)
                result += f"   成交量: {volume_value:,.0f}股\n"

                return result
            else:
                result = f"❌ 未获取到{symbol}的有效数据"

            duration = time.time() - start_time
            logger.info(f"🔍 [DataSourceManager详细日志] interface调用完成，耗时: {duration:.3f}秒")
            logger.info(f"🔍 [股票代码追踪] get_china_stock_data_tushare 返回结果前200字符: {result[:200] if result else 'None'}")
            logger.info(f"🔍 [DataSourceManager详细日志] 返回结果类型: {type(result)}")
            logger.info(f"🔍 [DataSourceManager详细日志] 返回结果长度: {len(result) if result else 0}")

            logger.debug(f"📊 [Tushare] 调用完成: 耗时={duration:.2f}s, 结果长度={len(result) if result else 0}")

            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ [Tushare] 调用失败: {e}, 耗时={duration:.2f}s", exc_info=True)
            logger.error(f"❌ [DataSourceManager详细日志] 异常类型: {type(e).__name__}")
            logger.error(f"❌ [DataSourceManager详细日志] 异常信息: {str(e)}")
            import traceback
            logger.error(f"❌ [DataSourceManager详细日志] 异常堆栈: {traceback.format_exc()}")
            raise
    
    def _get_akshare_data(self, symbol: str, start_date: str, end_date: str) -> str:
        """使用AKShare获取数据"""
        logger.debug(f"📊 [AKShare] 调用参数: symbol={symbol}, start_date={start_date}, end_date={end_date}")

        start_time = time.time()
        try:
            # 这里需要实现AKShare的统一接口
            from .akshare_utils import get_akshare_provider
            provider = get_akshare_provider()
            data = provider.get_stock_data(symbol, start_date, end_date)

            duration = time.time() - start_time

            if data is not None and not data.empty:
                result = f"股票代码: {symbol}\n"
                result += f"数据期间: {start_date} 至 {end_date}\n"
                result += f"数据条数: {len(data)}条\n\n"

                # 显示最新3天数据，确保在各种显示环境下都能完整显示
                display_rows = min(3, len(data))
                result += f"最新{display_rows}天数据:\n"

                # 使用pandas选项确保显示完整数据
                with pd.option_context('display.max_rows', None,
                                     'display.max_columns', None,
                                     'display.width', None,
                                     'display.max_colwidth', None):
                    result += data.tail(display_rows).to_string(index=False)

                # 如果数据超过3天，也显示一些统计信息
                if len(data) > 3:
                    latest_price = data.iloc[-1]['收盘'] if '收盘' in data.columns else data.iloc[-1].get('close', 'N/A')
                    first_price = data.iloc[0]['收盘'] if '收盘' in data.columns else data.iloc[0].get('close', 'N/A')
                    if latest_price != 'N/A' and first_price != 'N/A':
                        try:
                            change = float(latest_price) - float(first_price)
                            change_pct = (change / float(first_price)) * 100
                            result += f"\n\n📊 期间统计:\n"
                            result += f"期间涨跌: {change:+.2f} ({change_pct:+.2f}%)\n"
                            result += f"最高价: {data['最高'].max() if '最高' in data.columns else data.get('high', pd.Series()).max():.2f}\n"
                            result += f"最低价: {data['最低'].min() if '最低' in data.columns else data.get('low', pd.Series()).min():.2f}"
                        except (ValueError, TypeError):
                            pass

                logger.debug(f"📊 [AKShare] 调用成功: 耗时={duration:.2f}s, 数据条数={len(data)}, 结果长度={len(result)}")
                return result
            else:
                result = f"❌ 未能获取{symbol}的股票数据"
                logger.warning(f"⚠️ [AKShare] 数据为空: 耗时={duration:.2f}s")
                return result

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ [AKShare] 调用失败: {e}, 耗时={duration:.2f}s", exc_info=True)
            return f"❌ AKShare获取{symbol}数据失败: {e}"
    
    def _get_baostock_data(self, symbol: str, start_date: str, end_date: str) -> str:
        """使用BaoStock获取数据"""
        try:
            import baostock as bs
        except ImportError:
            logger.warning(f"⚠️ BaoStock库未安装，无法使用BaoStock数据源")
            raise ImportError("BaoStock库未安装")
        
        try:
            # 登录BaoStock
            lg = bs.login()
            if lg.error_code != '0':
                logger.error(f"❌ BaoStock登录失败: {lg.error_msg}")
                return f"❌ BaoStock登录失败: {lg.error_msg}"
            
            try:
                # 标准化股票代码格式（BaoStock需要带市场后缀）
                bs_code = symbol
                if len(symbol) == 6 and symbol.isdigit():
                    if symbol.startswith(('60', '68', '90')):
                        bs_code = f"sh.{symbol}"
                    elif symbol.startswith(('00', '30', '20')):
                        bs_code = f"sz.{symbol}"
                
                # 格式化日期（BaoStock需要YYYY-MM-DD格式）
                if start_date and '-' in start_date:
                    start_date_formatted = start_date
                elif start_date and len(start_date) == 8:
                    # YYYYMMDD格式转换为YYYY-MM-DD
                    start_date_formatted = f"{start_date[:4]}-{start_date[4:6]}-{start_date[6:8]}"
                else:
                    start_date_formatted = start_date if start_date else "2024-01-01"
                
                if end_date and '-' in end_date:
                    end_date_formatted = end_date
                elif end_date and len(end_date) == 8:
                    # YYYYMMDD格式转换为YYYY-MM-DD
                    end_date_formatted = f"{end_date[:4]}-{end_date[4:6]}-{end_date[6:8]}"
                else:
                    from datetime import datetime
                    end_date_formatted = end_date if end_date else datetime.now().strftime('%Y-%m-%d')
                
                logger.info(f"📊 [BaoStock] 查询数据: {bs_code}, {start_date_formatted} 至 {end_date_formatted}")
                
                # 查询历史K线数据
                rs = bs.query_history_k_data_plus(
                    bs_code,
                    "date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus,pctChg,isST",
                    start_date=start_date_formatted,
                    end_date=end_date_formatted,
                    frequency="d",
                    adjustflag="3"  # 前复权
                )
                
                if rs is None:
                    logger.error(f"❌ BaoStock查询返回None")
                    bs.logout()
                    return f"❌ BaoStock查询返回None"
                
                if rs.error_code != '0':
                    error_msg = rs.error_msg if hasattr(rs, 'error_msg') else "未知错误"
                    logger.error(f"❌ BaoStock查询失败: {error_msg}")
                    bs.logout()
                    return f"❌ BaoStock查询失败: {error_msg}"
                
                # 转换为DataFrame
                data_list = []
                while (rs.error_code == '0') & rs.next():
                    data_list.append(rs.get_row_data())
                
                if not data_list:
                    logger.warning(f"⚠️ BaoStock返回空数据: {symbol}")
                    return f"❌ BaoStock未能获取{symbol}的股票数据"
                
                # 创建DataFrame
                data = pd.DataFrame(data_list, columns=rs.fields)
                
                # 数据类型转换
                if 'date' in data.columns:
                    data['date'] = pd.to_datetime(data['date'])
                numeric_columns = ['open', 'high', 'low', 'close', 'preclose', 'volume', 'amount', 'pctChg']
                for col in numeric_columns:
                    if col in data.columns:
                        data[col] = pd.to_numeric(data[col], errors='coerce')
                
                # 重命名列以保持一致性
                column_mapping = {
                    'date': 'date',
                    'code': 'code',
                    'open': 'open',
                    'high': 'high',
                    'low': 'low',
                    'close': 'close',
                    'volume': 'volume',
                    'amount': 'amount',
                    'pctChg': 'p_change'
                }
                for old_col, new_col in column_mapping.items():
                    if old_col in data.columns:
                        data = data.rename(columns={old_col: new_col})
                
                if data is not None and not data.empty:
                    result = f"股票代码: {symbol}\n"
                    result += f"数据期间: {start_date} 至 {end_date}\n"
                    result += f"数据条数: {len(data)}条\n\n"

                    # 显示最新3天数据
                    display_rows = min(3, len(data))
                    result += f"最新{display_rows}天数据:\n"

                    # 使用pandas选项确保显示完整数据
                    with pd.option_context('display.max_rows', None,
                                         'display.max_columns', None,
                                         'display.width', None,
                                         'display.max_colwidth', None):
                        result += data.tail(display_rows).to_string(index=False)
                    return result
                else:
                    return f"❌ 未能获取{symbol}的股票数据"
                    
            finally:
                # 登出BaoStock
                bs.logout()
                
        except Exception as e:
            logger.error(f"❌ BaoStock获取数据失败: {e}", exc_info=True)
            return f"❌ BaoStock获取数据失败: {str(e)}"
    
    def _get_volume_safely(self, data) -> float:
        """安全地获取成交量数据，支持多种列名"""
        try:
            # 支持多种可能的成交量列名
            volume_columns = ['volume', 'vol', 'turnover', 'trade_volume']

            for col in volume_columns:
                if col in data.columns:
                    logger.info(f"✅ 找到成交量列: {col}")
                    return data[col].sum()

            # 如果都没找到，记录警告并返回0
            logger.warning(f"⚠️ 未找到成交量列，可用列: {list(data.columns)}")
            return 0

        except Exception as e:
            logger.error(f"❌ 获取成交量失败: {e}")
            return 0

    def _try_fallback_sources(self, symbol: str, start_date: str, end_date: str) -> str:
        """尝试备用数据源 - 避免递归调用"""
        logger.error(f"🔄 {self.current_source.value}失败，尝试备用数据源...")

        # 备用数据源优先级: AKShare > Tushare > BaoStock
        fallback_order = [
            ChinaDataSource.AKSHARE,
            ChinaDataSource.TUSHARE,
            ChinaDataSource.BAOSTOCK
        ]

        for source in fallback_order:
            if source != self.current_source and source in self.available_sources:
                try:
                    logger.info(f"🔄 尝试备用数据源: {source.value}")

                    # 直接调用具体的数据源方法，避免递归
                    if source == ChinaDataSource.TUSHARE:
                        result = self._get_tushare_data(symbol, start_date, end_date)
                    elif source == ChinaDataSource.AKSHARE:
                        result = self._get_akshare_data(symbol, start_date, end_date)
                    elif source == ChinaDataSource.BAOSTOCK:
                        result = self._get_baostock_data(symbol, start_date, end_date)
                    else:
                        logger.warning(f"⚠️ 未知数据源: {source.value}")
                        continue

                    if "❌" not in result:
                        logger.info(f"✅ 备用数据源{source.value}获取成功")
                        return result
                    else:
                        logger.warning(f"⚠️ 备用数据源{source.value}返回错误结果")

                except Exception as e:
                    logger.error(f"❌ 备用数据源{source.value}也失败: {e}")
                    continue
        
        return f"❌ 所有数据源都无法获取{symbol}的数据"
    
    def get_stock_info(self, symbol: str) -> Dict:
        """获取股票基本信息，支持降级机制"""
        logger.info(f"📊 [股票信息] 开始获取{symbol}基本信息...")

        # 首先尝试当前数据源
        try:
            if self.current_source == ChinaDataSource.TUSHARE:
                from .interface import get_china_stock_info_tushare
                info_str = get_china_stock_info_tushare(symbol)
                result = self._parse_stock_info_string(info_str, symbol)

                # 检查是否获取到有效信息
                if result.get('name') and result['name'] != f'股票{symbol}':
                    logger.info(f"✅ [股票信息] Tushare成功获取{symbol}信息")
                    return result
                else:
                    logger.warning(f"⚠️ [股票信息] Tushare返回无效信息，尝试降级...")
                    return self._try_fallback_stock_info(symbol)
            else:
                adapter = self.get_data_adapter()
                if adapter and hasattr(adapter, 'get_stock_info'):
                    result = adapter.get_stock_info(symbol)
                    if result.get('name') and result['name'] != f'股票{symbol}':
                        logger.info(f"✅ [股票信息] {self.current_source.value}成功获取{symbol}信息")
                        return result
                    else:
                        logger.warning(f"⚠️ [股票信息] {self.current_source.value}返回无效信息，尝试降级...")
                        return self._try_fallback_stock_info(symbol)
                else:
                    logger.warning(f"⚠️ [股票信息] {self.current_source.value}不支持股票信息获取，尝试降级...")
                    return self._try_fallback_stock_info(symbol)

        except Exception as e:
            logger.error(f"❌ [股票信息] {self.current_source.value}获取失败: {e}")
            return self._try_fallback_stock_info(symbol)

    def _try_fallback_stock_info(self, symbol: str) -> Dict:
        """尝试使用备用数据源获取股票基本信息"""
        logger.info(f"🔄 [股票信息] {self.current_source.value}失败，尝试备用数据源...")

        # 获取所有可用数据源
        available_sources = self.available_sources.copy()

        # 移除当前数据源
        if self.current_source.value in available_sources:
            available_sources.remove(self.current_source.value)

        # 尝试所有备用数据源
        for source_name in available_sources:
            try:
                source = ChinaDataSource(source_name)
                logger.info(f"🔄 [股票信息] 尝试备用数据源: {source_name}")

                # 根据数据源类型获取股票信息
                if source == ChinaDataSource.TUSHARE:
                    from .interface import get_china_stock_info_tushare
                    info_str = get_china_stock_info_tushare(symbol)
                    result = self._parse_stock_info_string(info_str, symbol)
                elif source == ChinaDataSource.AKSHARE:
                    result = self._get_akshare_stock_info(symbol)
                elif source == ChinaDataSource.BAOSTOCK:
                    result = self._get_baostock_stock_info(symbol)
                else:
                    # 尝试通用适配器
                    original_source = self.current_source
                    self.current_source = source
                    adapter = self.get_data_adapter()
                    self.current_source = original_source

                    if adapter and hasattr(adapter, 'get_stock_info'):
                        result = adapter.get_stock_info(symbol)
                    else:
                        logger.warning(f"⚠️ [股票信息] {source_name}不支持股票信息获取")
                        continue

                # 检查是否获取到有效信息
                if result.get('name') and result['name'] != f'股票{symbol}':
                    logger.info(f"✅ [股票信息] 备用数据源{source_name}成功获取{symbol}信息")
                    return result
                else:
                    logger.warning(f"⚠️ [股票信息] 备用数据源{source_name}返回无效信息")

            except Exception as e:
                logger.error(f"❌ [股票信息] 备用数据源{source_name}失败: {e}")
                continue

        # 所有数据源都失败，返回默认值
        logger.error(f"❌ [股票信息] 所有数据源都无法获取{symbol}的基本信息")
        return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'unknown'}

    def _get_akshare_stock_info(self, symbol: str) -> Dict:
        """使用AKShare获取股票基本信息"""
        try:
            import akshare as ak

            # 尝试获取个股信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)

            if stock_info is not None and not stock_info.empty:
                # 转换为字典格式
                info = {'symbol': symbol, 'source': 'akshare'}

                # 提取股票名称
                name_row = stock_info[stock_info['item'] == '股票简称']
                if not name_row.empty:
                    info['name'] = name_row['value'].iloc[0]
                else:
                    info['name'] = f'股票{symbol}'

                # 提取其他信息
                info['area'] = '未知'  # AKShare没有地区信息
                info['industry'] = '未知'  # 可以通过其他API获取
                info['market'] = '未知'  # 可以根据股票代码推断
                info['list_date'] = '未知'  # 可以通过其他API获取

                return info
            else:
                return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'akshare'}

        except Exception as e:
            logger.error(f"❌ [股票信息] AKShare获取失败: {e}")
            return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'akshare', 'error': str(e)}

    def _get_baostock_stock_info(self, symbol: str) -> Dict:
        """使用BaoStock获取股票基本信息"""
        try:
            import baostock as bs

            # 转换股票代码格式
            if symbol.startswith('6'):
                bs_code = f"sh.{symbol}"
            else:
                bs_code = f"sz.{symbol}"

            # 登录BaoStock
            lg = bs.login()
            if lg.error_code != '0':
                logger.error(f"❌ [股票信息] BaoStock登录失败: {lg.error_msg}")
                return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'baostock'}

            # 查询股票基本信息
            rs = bs.query_stock_basic(code=bs_code)
            if rs.error_code != '0':
                bs.logout()
                logger.error(f"❌ [股票信息] BaoStock查询失败: {rs.error_msg}")
                return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'baostock'}

            # 解析结果
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())

            # 登出
            bs.logout()

            if data_list:
                # BaoStock返回格式: [code, code_name, ipoDate, outDate, type, status]
                info = {'symbol': symbol, 'source': 'baostock'}
                info['name'] = data_list[0][1]  # code_name
                info['area'] = '未知'  # BaoStock没有地区信息
                info['industry'] = '未知'  # BaoStock没有行业信息
                info['market'] = '未知'  # 可以根据股票代码推断
                info['list_date'] = data_list[0][2]  # ipoDate

                return info
            else:
                return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'baostock'}

        except Exception as e:
            logger.error(f"❌ [股票信息] BaoStock获取失败: {e}")
            return {'symbol': symbol, 'name': f'股票{symbol}', 'source': 'baostock', 'error': str(e)}

    def _parse_stock_info_string(self, info_str: str, symbol: str) -> Dict:
        """解析股票信息字符串为字典"""
        try:
            info = {'symbol': symbol, 'source': self.current_source.value}
            lines = info_str.split('\n')
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    if '股票名称' in key:
                        info['name'] = value
                    elif '所属行业' in key:
                        info['industry'] = value
                    elif '所属地区' in key:
                        info['area'] = value
                    elif '上市市场' in key:
                        info['market'] = value
                    elif '上市日期' in key:
                        info['list_date'] = value
            
            return info
            
        except Exception as e:
            logger.error(f"⚠️ 解析股票信息失败: {e}")
            return {'symbol': symbol, 'name': f'股票{symbol}', 'source': self.current_source.value}


# 全局数据源管理器实例
_data_source_manager = None

def get_data_source_manager() -> DataSourceManager:
    """获取全局数据源管理器实例"""
    global _data_source_manager
    if _data_source_manager is None:
        _data_source_manager = DataSourceManager()
    return _data_source_manager


def get_china_stock_data_unified(symbol: str, start_date: str, end_date: str) -> str:
    """
    统一的中国股票数据获取接口
    自动使用配置的数据源，支持备用数据源

    Args:
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期

    Returns:
        str: 格式化的股票数据
    """
    from joestock.tradingagents.utils.logging_init import get_logger


    # 添加详细的股票代码追踪日志
    logger.info(f"🔍 [股票代码追踪] data_source_manager.get_china_stock_data_unified 接收到的股票代码: '{symbol}' (类型: {type(symbol)})")
    logger.info(f"🔍 [股票代码追踪] 股票代码长度: {len(str(symbol))}")
    logger.info(f"🔍 [股票代码追踪] 股票代码字符: {list(str(symbol))}")

    manager = get_data_source_manager()
    logger.info(f"🔍 [股票代码追踪] 调用 manager.get_stock_data，传入参数: symbol='{symbol}', start_date='{start_date}', end_date='{end_date}'")
    result = manager.get_stock_data(symbol, start_date, end_date)
    # 分析返回结果的详细信息
    if result:
        lines = result.split('\n')
        data_lines = [line for line in lines if '2025-' in line and symbol in line]
        logger.info(f"🔍 [股票代码追踪] 返回结果统计: 总行数={len(lines)}, 数据行数={len(data_lines)}, 结果长度={len(result)}字符")
        logger.info(f"🔍 [股票代码追踪] 返回结果前500字符: {result[:500]}")
        if len(data_lines) > 0:
            logger.info(f"🔍 [股票代码追踪] 数据行示例: 第1行='{data_lines[0][:100]}', 最后1行='{data_lines[-1][:100]}'")
    else:
        logger.info(f"🔍 [股票代码追踪] 返回结果: None")
    return result


def get_china_stock_info_unified(symbol: str) -> Dict:
    """
    统一的中国股票信息获取接口
    
    Args:
        symbol: 股票代码
        
    Returns:
        Dict: 股票基本信息
    """
    manager = get_data_source_manager()
    return manager.get_stock_info(symbol)


# 全局数据源管理器实例
_data_source_manager = None

def get_data_source_manager() -> DataSourceManager:
    """获取全局数据源管理器实例"""
    global _data_source_manager
    if _data_source_manager is None:
        _data_source_manager = DataSourceManager()
    return _data_source_manager
