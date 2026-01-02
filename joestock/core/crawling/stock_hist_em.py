#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2022/6/19 15:26
Desc: 东方财富网-行情首页-沪深京 A 股
"""
import pandas as pd
from functools import lru_cache
import time
import logging

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

logger = logging.getLogger(__name__)

__author__ = 'joe '
__date__ = '2023/5/22 '


def check_eastmoney_api_status() -> dict:
    """
    检测东方财富网API连接状态，判断是否IP被封禁
    
    Returns:
        dict: {
            'status': 'ok' | 'blocked' | 'error',
            'message': str,
            'suggestions': list
        }
    """
    api = EastMoneyAPI('eastmoney.json')
    return api.check_api_status()


def stock_zh_a_spot_em() -> pd.DataFrame:
    """
    东方财富网-沪深京 A 股-实时行情
    https://quote.eastmoney.com/center/gridlist.html#hs_a_board
    :return: 实时行情
    :rtype: pandas.DataFrame
    """
    import time
    
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('stock_zh_a_spot_em')
    url = func_config.get('url', "http://82.push2.eastmoney.com/api/qt/clist/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    params["_"] = str(int(time.time() * 1000))
    
    api = EastMoneyAPI('eastmoney.json')
    
    # 在首次请求前添加短暂延迟，避免立即请求
    time.sleep(0.5)
    
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("data") or not data_json["data"].get("diff"):
                logger.warning("东方财富API返回数据为空")
                return pd.DataFrame()
            
            temp_df = pd.DataFrame(data_json["data"]["diff"])
            logger.info(f"✅ 成功获取东方财富数据，共 {len(temp_df)} 条记录")
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col], errors="coerce")
    
    # 日期列处理
    date_columns_config = func_config.get('date_columns', {})
    for col_name, col_config in date_columns_config.items():
        if col_name in temp_df.columns:
            date_format = col_config.get('format', '%Y%m%d')
            temp_df[col_name] = pd.to_datetime(temp_df[col_name], format=date_format, errors="coerce")

    return temp_df


def _get_market_id_by_code(symbol: str) -> int:
    """
    根据股票代码自动判断市场ID
    
    Args:
        symbol: 股票代码（6位数字）
        
    Returns:
        市场ID: 1=上海, 0=深圳, 0=北京
    """
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('_get_market_id_by_code')
    market_prefixes = func_config.get('market_prefixes', {})
    default_market_id = func_config.get('default_market_id', 0)
    
    if not symbol or len(symbol) < 3:
        return default_market_id
    
    prefix = symbol[:3]
    shanghai_prefixes = market_prefixes.get('shanghai', ['600', '601', '603', '605', '688'])
    shenzhen_prefixes = market_prefixes.get('shenzhen', ['000', '001', '002', '003', '300'])
    beijing_prefixes = market_prefixes.get('beijing', ['430'])
    beijing_pattern = market_prefixes.get('beijing_pattern', '83')
    
    # 上海市场
    if prefix in shanghai_prefixes:
        return 1
    # 深圳市场
    elif prefix in shenzhen_prefixes:
        return 0
    # 北京市场：430、830-839
    elif prefix in beijing_prefixes or (prefix.startswith(beijing_pattern) and len(prefix) == 3):
        return 0  # 北京市场也用0
    else:
        # 默认尝试深圳
        return default_market_id


@lru_cache()
def code_id_map_em() -> dict:
    """
    东方财富-股票和市场代码（优化版：快速失败，避免阻塞）
    http://quote.eastmoney.com/center/gridlist.html#hs_a_board
    :return: 股票和市场代码
    :rtype: dict
    """
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('code_id_map_em')
    url = func_config.get('url', "http://80.push2.eastmoney.com/api/qt/clist/get")
    params_sh = func_config.get('params_sh', {}).copy()
    params_sz = func_config.get('params_sz', {}).copy()
    params_bj = func_config.get('params_bj', {}).copy()
    
    code_id_dict = {}
    api = EastMoneyAPI('eastmoney.json')
    
    # 获取上海市场代码
    try:
        data_json = api.get_json(url, params_sh)
        if data_json and data_json.get("data") and data_json["data"].get("diff"):
            temp_df = pd.DataFrame(data_json["data"]["diff"])
            temp_df["market_id"] = 1
            temp_df.columns = ["sh_code", "sh_id"]
            code_id_dict = dict(zip(temp_df["sh_code"], temp_df["sh_id"]))
    except Exception as e:
        logger.warning(f"获取上海市场代码失败（快速失败）: {e}")
    
    # 获取深圳市场代码
    try:
        data_json = api.get_json(url, params_sz)
        if data_json and data_json.get("data") and data_json["data"].get("diff"):
            temp_df_sz = pd.DataFrame(data_json["data"]["diff"])
            temp_df_sz["sz_id"] = 0
            code_id_dict.update(dict(zip(temp_df_sz["f12"], temp_df_sz["sz_id"])))
    except Exception as e:
        logger.warning(f"获取深圳市场代码失败（快速失败）: {e}")
    
    # 获取北京市场代码
    try:
        data_json = api.get_json(url, params_bj)
        if data_json and data_json.get("data") and data_json["data"].get("diff"):
            temp_df_sz = pd.DataFrame(data_json["data"]["diff"])
            temp_df_sz["bj_id"] = 0
            code_id_dict.update(dict(zip(temp_df_sz["f12"], temp_df_sz["bj_id"])))
    except Exception as e:
        logger.warning(f"获取北京市场代码失败（快速失败）: {e}")
    
    return code_id_dict


def stock_zh_a_hist(
    symbol: str = "000001",
    period: str = "daily",
    start_date: str = "19700101",
    end_date: str = "20500101",
    adjust: str = "",
) -> pd.DataFrame:
    """
    东方财富网-行情首页-沪深京 A 股-每日行情
    https://quote.eastmoney.com/concept/sh603777.html?from=classic
    :param symbol: 股票代码
    :type symbol: str
    :param period: choice of {'daily', 'weekly', 'monthly'}
    :type period: str
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :param adjust: choice of {"qfq": "前复权", "hfq": "后复权", "": "不复权"}
    :type adjust: str
    :return: 每日行情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('stock_zh_a_hist')
    url = func_config.get('url', "http://push2his.eastmoney.com/api/qt/stock/kline/get")
    params = func_config.get('params', {}).copy()
    adjust_dict = func_config.get('adjust_dict', {"qfq": "1", "hfq": "2", "": "0"})
    period_dict = func_config.get('period_dict', {"daily": "101", "weekly": "102", "monthly": "103"})
    columns = func_config.get('columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    code_id_dict = code_id_map_em()
    # 获取市场ID，如果code_id_dict中没有，则根据代码自动判断
    if symbol in code_id_dict:
        market_id = code_id_dict[symbol]
    else:
        logger.warning(f"股票代码 {symbol} 不在代码映射表中，尝试根据代码自动判断市场")
        market_id = _get_market_id_by_code(symbol)
        logger.info(f"自动判断 {symbol} 的市场ID为: {market_id}")
    
    params["klt"] = period_dict.get(period, "101")
    params["fqt"] = adjust_dict.get(adjust, "0")
    params["secid"] = f"{market_id}.{symbol}"
    params["beg"] = start_date
    params["end"] = end_date
    
    # 添加超时和快速失败机制
    api = EastMoneyAPI('eastmoney.json')
    try:
        data_json = api.get_json(url, params)
        if not data_json or not data_json.get("data") or not data_json["data"].get("klines"):
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"获取历史数据失败: {e}")
        return pd.DataFrame()
    temp_df = pd.DataFrame(
        [item.split(",") for item in data_json["data"]["klines"]]
    )
    
    if columns:
        temp_df.columns = columns
    
    temp_df.index = pd.to_datetime(temp_df["日期"])
    temp_df.reset_index(inplace=True, drop=True)

    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])

    return temp_df


def stock_zh_a_hist_min_em(
    symbol: str = "000001",
    start_date: str = "1979-09-01 09:32:00",
    end_date: str = "2222-01-01 09:32:00",
    period: str = "5",
    adjust: str = "",
) -> pd.DataFrame:
    """
    东方财富网-行情首页-沪深京 A 股-每日分时行情
    https://quote.eastmoney.com/concept/sh603777.html?from=classic
    :param symbol: 股票代码
    :type symbol: str
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :param period: choice of {'1', '5', '15', '30', '60'}
    :type period: str
    :param adjust: choice of {'', 'qfq', 'hfq'}
    :type adjust: str
    :return: 每日分时行情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('stock_zh_a_hist_min_em')
    adjust_map = func_config.get('adjust_map', {"": "0", "qfq": "1", "hfq": "2"})
    period_1_config = func_config.get('period_1', {})
    period_other_config = func_config.get('period_other', {})
    
    code_id_dict = code_id_map_em()
    # 获取市场ID，如果code_id_dict中没有，则根据代码自动判断
    if symbol in code_id_dict:
        market_id = code_id_dict[symbol]
    else:
        logger.warning(f"股票代码 {symbol} 不在代码映射表中，尝试根据代码自动判断市场")
        market_id = _get_market_id_by_code(symbol)
        logger.info(f"自动判断 {symbol} 的市场ID为: {market_id}")
    
    if period == "1":
        url = period_1_config.get('url', "https://push2his.eastmoney.com/api/qt/stock/trends2/get")
        params = period_1_config.get('params', {}).copy()
        columns = period_1_config.get('columns', [])
        numeric_columns = period_1_config.get('numeric_columns', [])
        params["secid"] = f"{market_id}.{symbol}"
        api = EastMoneyAPI('eastmoney.json')
        try:
            data_json = api.get_json(url, params)
            if not data_json or not data_json.get("data") or not data_json["data"].get("trends"):
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"获取分时数据失败: {e}")
            return pd.DataFrame()
        
        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["trends"]]
        )
        
        if columns:
            temp_df.columns = columns
        
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        
        for col in numeric_columns:
            if col in temp_df.columns:
                temp_df[col] = pd.to_numeric(temp_df[col])
        
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        return temp_df
    else:
        url = period_other_config.get('url', "http://push2his.eastmoney.com/api/qt/stock/kline/get")
        params = period_other_config.get('params', {}).copy()
        columns = period_other_config.get('columns', [])
        numeric_columns = period_other_config.get('numeric_columns', [])
        
        params["klt"] = period
        params["fqt"] = adjust_map.get(adjust, "0")
        params["secid"] = f"{market_id}.{symbol}"
        api = EastMoneyAPI('eastmoney.json')
        try:
            data_json = api.get_json(url, params)
            if not data_json or not data_json.get("data") or not data_json["data"].get("klines"):
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"获取分时K线数据失败: {e}")
            return pd.DataFrame()
        
        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["klines"]]
        )
        
        if columns:
            temp_df.columns = columns
        
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        
        for col in numeric_columns:
            if col in temp_df.columns:
                temp_df[col] = pd.to_numeric(temp_df[col])
        
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        
        selected_columns = period_other_config.get('selected_columns', [])
        if selected_columns:
            available_columns = [col for col in selected_columns if col in temp_df.columns]
            temp_df = temp_df[available_columns]
        
        return temp_df


def stock_zh_a_hist_pre_min_em(
    symbol: str = "000001",
    start_time: str = "09:00:00",
    end_time: str = "15:50:00",
) -> pd.DataFrame:
    """
    东方财富网-行情首页-沪深京 A 股-每日分时行情包含盘前数据
    http://quote.eastmoney.com/concept/sh603777.html?from=classic
    :param symbol: 股票代码
    :type symbol: str
    :param start_time: 开始时间
    :type start_time: str
    :param end_time: 结束时间
    :type end_time: str
    :return: 每日分时行情包含盘前数据
    :rtype: pandas.DataFrame
    """
    code_id_dict = code_id_map_em()
    # 获取市场ID，如果code_id_dict中没有，则根据代码自动判断
    if symbol in code_id_dict:
        market_id = code_id_dict[symbol]
    else:
        logger.warning(f"股票代码 {symbol} 不在代码映射表中，尝试根据代码自动判断市场")
        market_id = _get_market_id_by_code(symbol)
        logger.info(f"自动判断 {symbol} 的市场ID为: {market_id}")
    
    config = CrawlingConfig('stock_hist_em.json')
    func_config = config.get_function_config('stock_zh_a_hist_pre_min_em')
    url = func_config.get('url', "https://push2.eastmoney.com/api/qt/stock/trends2/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    params["secid"] = f"{market_id}.{symbol}"
    api = EastMoneyAPI('eastmoney.json')
    try:
        data_json = api.get_json(url, params)
        if not data_json or not data_json.get("data") or not data_json["data"].get("trends"):
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"获取盘前分时数据失败: {e}")
        return pd.DataFrame()
    
    temp_df = pd.DataFrame(
        [item.split(",") for item in data_json["data"]["trends"]]
    )
    
    if columns:
        temp_df.columns = columns
    
    temp_df.index = pd.to_datetime(temp_df["时间"])
    date_format = temp_df.index[0].date().isoformat()
    temp_df = temp_df[
        date_format + " " + start_time : date_format + " " + end_time
    ]
    temp_df.reset_index(drop=True, inplace=True)
    
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])
    
    temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
    return temp_df


if __name__ == "__main__":
    stock_zh_a_spot_em_df = stock_zh_a_spot_em()
    print(stock_zh_a_spot_em_df)

    code_id_map_em_df = code_id_map_em()
    print(code_id_map_em_df)

    stock_zh_a_hist_df = stock_zh_a_hist(
        symbol="430090",
        period="daily",
        start_date="20220516",
        end_date="20220722",
        adjust="hfq",
    )
    print(stock_zh_a_hist_df)

    stock_zh_a_hist_min_em_df = stock_zh_a_hist_min_em(symbol="833454", period="1")
    print(stock_zh_a_hist_min_em_df)

    stock_zh_a_hist_pre_min_em_df = stock_zh_a_hist_pre_min_em(symbol="833454")
    print(stock_zh_a_hist_pre_min_em_df)

    stock_zh_a_spot_em_df = stock_zh_a_spot_em()
    print(stock_zh_a_spot_em_df)

    stock_zh_a_hist_min_em_df = stock_zh_a_hist_min_em(
        symbol="000001", period='1'
    )
    print(stock_zh_a_hist_min_em_df)

    stock_zh_a_hist_df = stock_zh_a_hist(
        symbol="833454",
        period="daily",
        start_date="20170301",
        end_date="20211115",
        adjust="hfq",
    )
    print(stock_zh_a_hist_df)

