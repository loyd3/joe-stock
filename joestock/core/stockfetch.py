#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
核心数据获取模块 (Data Fetcher)

功能：
封装了股票市场数据的获取逻辑，屏蔽底层数据源（爬虫、API、数据库、文件缓存）的差异。
提供统一的接口供上层业务调用，支持数据清洗、标准化和多级缓存/降级策略。

主要功能点：
1. 股票实时/基本行情：`fetch_stocks` (支持多源自动降级), `fetch_etfs`
2. 股票历史K线数据：`fetch_stock_hist` (支持本地pickle缓存), `stock_hist_cache`
3. 资金流向与榜单：`fetch_stocks_fund_flow`, `fetch_stock_top_data` (龙虎榜), `fetch_stock_blocktrade_data` (大宗交易)
4. 基础数据：`fetch_stocks_trade_date` (交易日历), `fetch_stocks_bonus` (分红配送)
5. 辅助工具：`is_a_stock` (判断A股), `is_not_st` (过滤ST)

项目中主要被以下模块调用：
- `joestock.core.singleton_trade_date`: 初始化交易日历单例
- `joestock.core.data_fetcher.data_fetcher_service`: 历史数据获取服务的底层实现
- `joestock.job.*`: 各类定时数据抓取任务
"""

import logging
import os.path
import datetime
import numpy as np
import pandas as pd
import talib as tl
import joestock.core.tablestructure as tbs
import joestock.lib.trade_time as trd
import joestock.core.crawling.trade_date_hist as tdh
import joestock.core.crawling.fund_etf_em as fee
import joestock.core.crawling.stock_lhb_em as sle
import joestock.core.crawling.stock_lhb_sina as sls
import joestock.core.crawling.stock_dzjy_em as sde
import joestock.core.crawling.stock_hist_em as she
import joestock.core.crawling.stock_fund_em as sff
import joestock.core.crawling.stock_fhps_em as sfe


__author__ = 'joe '
__date__ = '2023/3/10 '

# 设置基础目录，每次加载使用。
cpath_current = os.path.dirname(os.path.dirname(__file__))
stock_hist_cache_path = os.path.join(cpath_current, 'cache', 'hist')
if not os.path.exists(stock_hist_cache_path):
    os.makedirs(stock_hist_cache_path)  # 创建多个文件夹结构。


# 600 601 603 605开头的股票是上证A股
# 600开头的股票是上证A股，属于大盘股，其中6006开头的股票是最早上市的股票，
# 6016开头的股票为大盘蓝筹股；900开头的股票是上证B股；
# 688开头的是上证科创板股票；
# 000开头的股票是深证A股，001、002开头的股票也都属于深证A股，
# 其中002开头的股票是深证A股中小企业股票；
# 200开头的股票是深证B股；
# 300、301开头的股票是创业板股票；400开头的股票是三板市场股票。
# 430、83、87开头的股票是北证A股
def is_a_stock(code):
    # 上证A股  # 深证A股
    return code.startswith(('600', '601', '603', '605', '000', '001', '002', '003', '300', '301'))


# 过滤掉 st 股票。
def is_not_st(name):
    return not name.startswith(('*ST', 'ST'))


# 过滤价格，如果没有基本上是退市了。
def is_open(price):
    return not np.isnan(price)


def is_open_with_line(price):
    return price != '-'


def _get_stocks_from_database(date):
    """
    从数据库读取缓存的股票数据（降级方案）
    
    Args:
        date: 日期对象或字符串
        
    Returns:
        DataFrame: 股票数据，如果失败则返回None
    """
    try:
        import joestock.lib.database as mdb
        
        # 转换日期格式
        if date is None:
            date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        elif isinstance(date, datetime.datetime):
            date_str = date.strftime("%Y-%m-%d")
        elif isinstance(date, datetime.date):
            date_str = date.strftime("%Y-%m-%d")
        else:
            date_str = str(date)
        
        table_name = tbs.TABLE_CN_STOCK_SPOT['name']
        
        # 检查表是否存在
        if not mdb.checkTableIsExist(table_name):
            logging.warning(f"数据库表 {table_name} 不存在")
            return None
        
        # 使用 torndb 方式查询
        db = mdb.DB()
        
        # 查询指定日期的数据
        sql = f"""
            SELECT * FROM `{table_name}` 
            WHERE `date` = %s
            ORDER BY `code`
        """
        result = db.query(sql, date_str)
        
        if result and len(result) > 0:
            # 转换为DataFrame（torndb返回的是字典列表）
            df = pd.DataFrame(result)
            if len(df) > 0:
                logging.info(f"✅ 从数据库读取到 {len(df)} 条股票数据（日期: {date_str}）")
                return df
        
        # 如果没有指定日期的数据，尝试获取最近的数据
        sql = f"""
            SELECT * FROM `{table_name}` 
            WHERE `date` = (SELECT MAX(`date`) FROM `{table_name}`)
            ORDER BY `code`
        """
        result = db.query(sql)
        if result and len(result) > 0:
            df = pd.DataFrame(result)
            latest_date = df['date'].iloc[0] if 'date' in df.columns else 'unknown'
            logging.info(f"✅ 从数据库读取到 {len(df)} 条股票数据（最近日期: {latest_date}）")
            return df
        
        logging.warning(f"⚠️ 数据库中没有找到股票数据（日期: {date_str}）")
        return None
        
    except Exception as e:
        logging.error(f"❌ 从数据库读取股票数据失败: {e}", exc_info=True)
        return None


# 读取股票交易日历数据
def fetch_stocks_trade_date():
    try:
        data = tdh.tool_trade_date_hist_sina()
        if data is None or len(data.index) == 0:
            return None
        data_date = set(data['trade_date'].values.tolist())
        return data_date
    except Exception as e:
        logging.error(f"stockfetch.fetch_stocks_trade_date处理异常：{e}")
    return None


# 读取当天股票数据
def fetch_etfs(date):
    try:
        data = fee.fund_etf_spot_em()
        if data is None or len(data.index) == 0:
            return None
        if date is None:
            data.insert(0, 'date', datetime.datetime.now().strftime("%Y-%m-%d"))
        else:
            data.insert(0, 'date', date.strftime("%Y-%m-%d"))
        data.columns = list(tbs.TABLE_CN_ETF_SPOT['columns'])
        data = data.loc[data['new_price'].apply(is_open)]
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_etfs处理异常：{e}")
    return None


# 读取当天股票数据
def fetch_stocks(date):
    """
    从多个数据源获取股票实时行情数据，自动降级
    
    Args:
        date: 日期对象，如果为None则使用今天
        
    Returns:
        DataFrame: 标准化的股票数据
    """
    try:
        # 使用多数据源获取器
        from joestock.core.crawling.stock_spot_multi_source import get_multi_source_fetcher
        
        fetcher = get_multi_source_fetcher()
        data = fetcher.fetch_stock_spot_data(date)
        
        if data is None or len(data.index) == 0:
            logging.warning("stockfetch.fetch_stocks: 所有数据源都失败，无法获取股票数据")
            return None
        
        # 确保日期字段
        if date is None:
            date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        elif isinstance(date, datetime.datetime):
            date_str = date.strftime("%Y-%m-%d")
        elif isinstance(date, datetime.date):
            date_str = date.strftime("%Y-%m-%d")
        else:
            date_str = str(date)
        
        if 'date' not in data.columns:
            data.insert(0, 'date', date_str)
        
        # 确保列名匹配数据库表结构
        # 如果数据已经是标准格式，直接使用
        if 'code' in data.columns and 'name' in data.columns:
            # 过滤股票（只保留A股）
            data = data.loc[data['code'].apply(is_a_stock)]
            # 过滤有效价格
            if 'new_price' in data.columns:
                data = data.loc[data['new_price'].apply(is_open)]
            elif 'close' in data.columns:
                data = data.loc[data['close'].apply(is_open)]
            
            # 确保列名与数据库表结构匹配
            expected_columns = list(tbs.TABLE_CN_STOCK_SPOT['columns'].keys())
            
            # 创建列名映射（将标准字段名映射到数据库字段名）
            # 注意：多数据源管理器已经将数据标准化，字段名应该已经匹配
            # 但为了兼容性，我们只保留数据库表中存在的列
            available_columns = [col for col in expected_columns if col in data.columns]
            
            # 如果缺少必要字段，尝试从其他字段映射
            if 'new_price' not in available_columns and 'close' in data.columns:
                data['new_price'] = data['close']
                available_columns.append('new_price')
            
            if available_columns:
                # 确保包含必要字段
                required_fields = ['date', 'code', 'name']
                for field in required_fields:
                    if field not in available_columns and field in data.columns:
                        available_columns.append(field)
                
                data = data[available_columns]
            
            # 确保列顺序与数据库表结构一致
            final_columns = [col for col in expected_columns if col in data.columns]
            if final_columns:
                data = data[final_columns]
            
            logging.info(f"stockfetch.fetch_stocks: 成功获取 {len(data)} 条股票数据")
            return data
        else:
            logging.error("stockfetch.fetch_stocks: 数据格式不正确，缺少必要字段")
            return None
            
    except Exception as e:
        error_msg = str(e)
        logging.error(f"stockfetch.fetch_stocks处理异常：{e}", exc_info=True)
        
        # 最后的降级方案：尝试从数据库读取
        try:
            logging.info("🔄 尝试从数据库读取缓存的股票数据（最后降级方案）...")
            cached_data = _get_stocks_from_database(date)
            if cached_data is not None and len(cached_data) > 0:
                logging.info(f"✅ 从数据库获取到 {len(cached_data)} 条缓存数据")
                return cached_data
        except Exception as db_e:
            logging.error(f"数据库降级方案也失败: {db_e}")
        
        return None


# 读取股票资金流向
def fetch_stocks_fund_flow(index):
    try:
        cn_flow = tbs.CN_STOCK_FUND_FLOW[index]
        data = sff.stock_individual_fund_flow_rank(indicator=cn_flow['cn'])
        if data is None or len(data.index) == 0:
            return None
        data.columns = list(cn_flow['columns'])
        data = data.loc[data['code'].apply(is_a_stock)].loc[data['new_price'].apply(is_open_with_line)]
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_stocks_fund_flow处理异常：{e}")
    return None


# 读取板块资金流向
def fetch_stocks_sector_fund_flow(index_sector, index_indicator):
    try:
        cn_flow = tbs.CN_STOCK_SECTOR_FUND_FLOW[1][index_indicator]
        data = sff.stock_sector_fund_flow_rank(indicator=cn_flow['cn'], sector_type=tbs.CN_STOCK_SECTOR_FUND_FLOW[0][index_sector])
        if data is None or len(data.index) == 0:
            return None
        data.columns = list(cn_flow['columns'])
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_stocks_sector_fund_flow处理异常：{e}")
    return None


# 读取股票分红配送
def fetch_stocks_bonus(date):
    try:
        data = sfe.stock_fhps_em(date=trd.get_bonus_report_date())
        if data is None or len(data.index) == 0:
            return None
        if date is None:
            data.insert(0, 'date', datetime.datetime.now().strftime("%Y-%m-%d"))
        else:
            data.insert(0, 'date', date.strftime("%Y-%m-%d"))
        data.columns = list(tbs.TABLE_CN_STOCK_BONUS['columns'])
        data = data.loc[data['code'].apply(is_a_stock)]
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_stocks_bonus处理异常：{e}")
    return None


# 股票近三月上龙虎榜且必须有2次以上机构参与的
def fetch_stock_top_entity_data(date):
    run_date = date + datetime.timedelta(days=-90)
    start_date = run_date.strftime("%Y%m%d")
    end_date = date.strftime("%Y%m%d")
    code_name = '代码'
    entity_amount_name = '买方机构数'
    try:
        data = sle.stock_lhb_jgmmtj_em(start_date, end_date)
        if data is None or len(data.index) == 0:
            return None

        # 机构买入次数大于1计算方法，首先：每次要有买方机构数(>0),然后：这段时间买方机构数求和大于1
        mask = (data[entity_amount_name] > 0)  # 首先：每次要有买方机构数(>0)
        data = data.loc[mask]

        if len(data.index) == 0:
            return None

        grouped = data.groupby(by=data[code_name])
        data_series = grouped[entity_amount_name].sum()
        data_code = set(data_series[data_series > 1].index.values)  # 然后：这段时间买方机构数求和大于1

        if not data_code:
            return None

        return data_code
    except Exception as e:
        logging.error(f"stockfetch.fetch_stock_top_entity_data处理异常：{e}")
    return None


# 描述: 获取新浪财经-龙虎榜-个股上榜统计
def fetch_stock_top_data(date):
    try:
        data = sls.stock_lhb_ggtj_sina(recent_day="5")
        if data is None or len(data.index) == 0:
            return None
        _columns = list(tbs.TABLE_CN_STOCK_TOP['columns'])
        _columns.pop(0)
        data.columns = _columns
        data = data.loc[data['code'].apply(is_a_stock)]
        data.drop_duplicates('code', keep='last', inplace=True)
        if date is None:
            data.insert(0, 'date', datetime.datetime.now().strftime("%Y-%m-%d"))
        else:
            data.insert(0, 'date', date.strftime("%Y-%m-%d"))
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_stock_top_data处理异常：{e}")
    return None


# 描述: 获取东方财富网-数据中心-大宗交易-每日统计
def fetch_stock_blocktrade_data(date):
    date_str = date.strftime("%Y%m%d")
    try:
        data = sde.stock_dzjy_mrtj(start_date=date_str, end_date=date_str)
        if data is None or len(data.index) == 0:
            return None

        columns = list(tbs.TABLE_CN_STOCK_BLOCKTRADE['columns'])
        columns.insert(0, 'index')
        data.columns = columns
        data = data.loc[data['code'].apply(is_a_stock)]
        data.drop('index', axis=1, inplace=True)
        return data
    except TypeError:
        logging.error("处理异常：目前还没有大宗交易数据，请17:00点后再获取！")
        return None
    except Exception as e:
        logging.error(f"stockfetch.fetch_stock_blocktrade_data处理异常：{e}")
    return None


# 读取股票历史数据
def fetch_etf_hist(data_base, date_start=None, date_end=None, adjust='qfq'):
    date = data_base[0]
    code = data_base[1]

    if date_start is None:
        date_start, is_cache = trd.get_trade_hist_interval(date)  # 提高运行效率，只运行一次
    try:
        if date_end is not None:
            data = fee.fund_etf_hist_em(symbol=code, period="daily", start_date=date_start, end_date=date_end,
                                        adjust=adjust)
        else:
            data = fee.fund_etf_hist_em(symbol=code, period="daily", start_date=date_start, adjust=adjust)

        if data is None or len(data.index) == 0:
            return None
        data.columns = tuple(tbs.CN_STOCK_HIST_DATA['columns'])
        data = data.sort_index()  # 将数据按照日期排序下。
        if data is not None:
            data.loc[:, 'p_change'] = tl.ROC(data['close'].values, 1)
            data['p_change'].values[np.isnan(data['p_change'].values)] = 0.0
            data["volume"] = data['volume'].values.astype('double') * 100  # 成交量单位从手变成股。
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_etf_hist处理异常：{e}")
    return None


# 读取股票历史数据
def fetch_stock_hist(data_base, date_start=None, is_cache=True, period='daily'):
    date = data_base[0]
    code = data_base[1]

    if date_start is None:
        date_start, is_cache = trd.get_trade_hist_interval(date)  # 提高运行效率，只运行一次
        # date_end = date_end.strftime("%Y%m%d")
    try:
        data = stock_hist_cache(code, date_start, None, is_cache, 'qfq', period=period)
        if data is not None:
            data.loc[:, 'p_change'] = tl.ROC(data['close'].values, 1)
            data['p_change'].values[np.isnan(data['p_change'].values)] = 0.0
            data["volume"] = data['volume'].values.astype('double') * 100  # 成交量单位从手变成股。
        return data
    except Exception as e:
        logging.error(f"stockfetch.fetch_stock_hist处理异常：{e}")
    return None


# 增加读取股票缓存方法。加快处理速度。多线程解决效率
def stock_hist_cache(code, date_start, date_end=None, is_cache=True, adjust='', period='daily'):
    # 增加周期文件夹，区分日线和分钟线
    period_dir = "daily" if period == "daily" else f"min_{period}"
    cache_dir = os.path.join(stock_hist_cache_path, period_dir, date_start[0:6], date_start)
    # 如果没有文件夹创建一个。月文件夹和日文件夹。方便删除。
    try:
        if not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
    except Exception:
        pass
    cache_file = os.path.join(cache_dir, "%s%s_%s.gzip.pickle" % (code, adjust, period))
    # 如果缓存存在就直接返回缓存数据。压缩方式。
    try:
        if os.path.isfile(cache_file):
            return pd.read_pickle(cache_file, compression="gzip")
        else:
            if date_end is not None:
                stock = she.stock_zh_a_hist(symbol=code, period=period, start_date=date_start, end_date=date_end,
                                            adjust=adjust)
            else:
                stock = she.stock_zh_a_hist(symbol=code, period=period, start_date=date_start, adjust=adjust)

            if stock is None or len(stock.index) == 0:
                return None
            
            # 分钟线和日线的列名映射可能不同，统一映射
            if period == 'daily':
                stock.columns = tuple(tbs.CN_STOCK_HIST_DATA['columns'])
            else:
                # 分钟线数据列名处理（akshare 分钟线列名通常为：时间, 开盘, 收盘, 最高, 最低, 成交量, 成交额, 振幅, 涨跌幅, 涨跌额, 换手率）
                col_map = {
                    '时间': 'date', '开盘': 'open', '收盘': 'close', '最高': 'high', '最低': 'low',
                    '成交量': 'volume', '成交额': 'amount', '振幅': 'amplitude', '涨跌幅': 'p_change',
                    '涨跌额': 'price_change', '换手率': 'turnover'
                }
                stock = stock.rename(columns=col_map)
                # 确保必要的列存在
                required_cols = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount']
                for col in required_cols:
                    if col not in stock.columns:
                        logging.warning(f"分钟线数据缺少列: {col}")

            stock = stock.sort_index()  # 将数据按照日期排序下。
            try:
                if is_cache:
                    stock.to_pickle(cache_file, compression="gzip")
            except Exception:
                pass
            # time.sleep(1)
            return stock
    except Exception as e:
        logging.error(f"stockfetch.stock_hist_cache处理异常：{code}代码{e}")
    return None
