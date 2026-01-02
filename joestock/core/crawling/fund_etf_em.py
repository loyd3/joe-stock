#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2023/1/4 12:18
Desc: 东方财富-ETF 行情
https://quote.eastmoney.com/sh513500.html
"""
from functools import lru_cache
import pandas as pd
import logging

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

logger = logging.getLogger(__name__)

__author__ = 'joe '
__date__ = '2023/5/22 '


def fund_etf_spot_em() -> pd.DataFrame:
    """
    东方财富-ETF 实时行情
    https://quote.eastmoney.com/center/gridlist.html#fund_etf
    :return: ETF 实时行情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('fund_etf_em.json')
    func_config = config.get_function_config('fund_etf_spot_em')
    url = func_config.get('url', "http://88.push2.eastmoney.com/api/qt/clist/get")
    params = func_config.get('params', {}).copy()
    column_rename = func_config.get('column_rename', {})
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("data") or not data_json["data"].get("diff"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["data"]["diff"])
    
    if column_rename:
        temp_df.rename(columns=column_rename, inplace=True)
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col], errors="coerce")
    
    return temp_df


@lru_cache()
def _fund_etf_code_id_map_em() -> dict:
    """
    东方财富-ETF 代码和市场标识映射
    https://quote.eastmoney.com/center/gridlist.html#fund_etf
    :return: ETF 代码和市场标识映射
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('fund_etf_em.json')
    func_config = config.get_function_config('_fund_etf_code_id_map_em')
    url = func_config.get('url', "http://88.push2.eastmoney.com/api/qt/clist/get")
    params = func_config.get('params', {}).copy()
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("data") or not data_json["data"].get("diff"):
        return {}
    temp_df = pd.DataFrame(data_json["data"]["diff"])
    temp_dict = dict(zip(temp_df["f12"], temp_df["f13"]))
    return temp_dict

def fund_etf_hist_em(
    symbol: str = "159707",
    period: str = "daily",
    start_date: str = "19700101",
    end_date: str = "20500101",
    adjust: str = "",
) -> pd.DataFrame:
    """
    东方财富-ETF 行情
    https://quote.eastmoney.com/sz159707.html
    :param symbol: ETF 代码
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
    config = CrawlingConfig('fund_etf_em.json')
    func_config = config.get_function_config('fund_etf_hist_em')
    url = func_config.get('url', "http://push2his.eastmoney.com/api/qt/stock/kline/get")
    params = func_config.get('params', {}).copy()
    adjust_dict = func_config.get('adjust_dict', {"qfq": "1", "hfq": "2", "": "0"})
    period_dict = func_config.get('period_dict', {"daily": "101", "weekly": "102", "monthly": "103"})
    columns = func_config.get('columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    code_id_dict = _fund_etf_code_id_map_em()
    # 获取市场ID，如果code_id_dict中没有，则使用默认值0（ETF通常在深圳市场）
    if symbol in code_id_dict:
        market_id = code_id_dict[symbol]
    else:
        logger.warning(f"ETF代码 {symbol} 不在代码映射表中，使用默认市场ID 0")
        market_id = 0
    
    params["klt"] = period_dict.get(period, "101")
    params["fqt"] = adjust_dict.get(adjust, "0")
    params["secid"] = f"{market_id}.{symbol}"
    params["beg"] = start_date
    params["end"] = end_date
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("data") or not data_json["data"].get("klines"):
        return pd.DataFrame()
    temp_df = pd.DataFrame([item.split(",") for item in data_json["data"]["klines"]])
    
    if columns:
        temp_df.columns = columns
    
    temp_df.index = pd.to_datetime(temp_df["日期"])
    temp_df.reset_index(inplace=True, drop=True)

    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])
    
    return temp_df


def fund_etf_hist_min_em(
    symbol: str = "159707",
    start_date: str = "1979-09-01 09:32:00",
    end_date: str = "2222-01-01 09:32:00",
    period: str = "5",
    adjust: str = "",
) -> pd.DataFrame:
    """
    东方财富-ETF 行情
    https://quote.eastmoney.com/sz159707.html
    :param symbol: ETF 代码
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
    config = CrawlingConfig('fund_etf_em.json')
    func_config = config.get_function_config('fund_etf_hist_min_em')
    adjust_map = func_config.get('adjust_map', {"": "0", "qfq": "1", "hfq": "2"})
    period_1_config = func_config.get('period_1', {})
    period_other_config = func_config.get('period_other', {})
    
    code_id_dict = _fund_etf_code_id_map_em()
    # 获取市场ID，如果code_id_dict中没有，则使用默认值0（ETF通常在深圳市场）
    if symbol in code_id_dict:
        market_id = code_id_dict[symbol]
    else:
        logger.warning(f"ETF代码 {symbol} 不在代码映射表中，使用默认市场ID 0")
        market_id = 0
    
    if period == "1":
        url = period_1_config.get('url', "https://push2his.eastmoney.com/api/qt/stock/trends2/get")
        params = period_1_config.get('params', {}).copy()
        columns = period_1_config.get('columns', [])
        numeric_columns = period_1_config.get('numeric_columns', [])
        params["secid"] = f"{market_id}.{symbol}"
        api = EastMoneyAPI('eastmoney.json')
        data_json = api.get_json(url, params)
        if not data_json or not data_json.get("data") or not data_json["data"].get("trends"):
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
        selected_columns = period_other_config.get('selected_columns', [])
        numeric_columns = period_other_config.get('numeric_columns', [])
        
        params["klt"] = period
        params["fqt"] = adjust_map.get(adjust, "0")
        params["secid"] = f"{market_id}.{symbol}"
        api = EastMoneyAPI('eastmoney.json')
        data_json = api.get_json(url, params)
        if not data_json or not data_json.get("data") or not data_json["data"].get("klines"):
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
        
        if selected_columns:
            available_columns = [col for col in selected_columns if col in temp_df.columns]
            temp_df = temp_df[available_columns]
        
        return temp_df


if __name__ == "__main__":
    fund_etf_spot_em_df = fund_etf_spot_em()
    print(fund_etf_spot_em_df)

    fund_etf_hist_hfq_em_df = fund_etf_hist_em(
        symbol="513500",
        period="daily",
        start_date="20000101",
        end_date="20230201",
        adjust="hfq",
    )
    print(fund_etf_hist_hfq_em_df)

    fund_etf_hist_qfq_em_df = fund_etf_hist_em(
        symbol="513500",
        period="daily",
        start_date="20000101",
        end_date="20230201",
        adjust="qfq",
    )
    print(fund_etf_hist_qfq_em_df)

    fund_etf_hist_em_df = fund_etf_hist_em(
        symbol="513500",
        period="daily",
        start_date="20000101",
        end_date="20230201",
        adjust="",
    )
    print(fund_etf_hist_em_df)

    fund_etf_hist_min_em_df = fund_etf_hist_min_em(
        symbol="513500",
        period="5",
        adjust="hfq",
        start_date="2023-01-01 09:32:00",
        end_date="2023-01-04 14:40:00",
    )
    print(fund_etf_hist_min_em_df)
