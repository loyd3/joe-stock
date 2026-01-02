#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2023/5/16 15:30
Desc: 东方财富网-数据中心-资金流向
https://data.eastmoney.com/zjlx/detail.html
"""
import json
import time
from functools import lru_cache

import pandas as pd

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

__author__ = 'joe '
__date__ = '2023/6/12 '


def stock_individual_fund_flow_rank(indicator: str = "5日") -> pd.DataFrame:
    """
    东方财富网-数据中心-资金流向-排名
    https://data.eastmoney.com/zjlx/detail.html
    :param indicator: choice of {"今日", "3日", "5日", "10日"}
    :type indicator: str
    :return: 指定 indicator 资金流向排行
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_fund_em.json')
    func_config = config.get_function_config('stock_individual_fund_flow_rank')
    indicator_map = func_config.get('indicator_map', {})
    url = func_config.get('url', "http://push2.eastmoney.com/api/qt/clist/get")
    params = func_config.get('params', {}).copy()
    
    if indicator not in indicator_map:
        return pd.DataFrame()
    
    indicator_config = indicator_map[indicator]
    params["fid"] = indicator_config["fid"]
    params["fields"] = indicator_config["fields"]
    columns = indicator_config.get("columns", [])
    selected_columns = indicator_config.get("selected_columns", [])
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("data") or not data_json["data"].get("diff"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["data"]["diff"])
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    return temp_df


def stock_sector_fund_flow_rank(
    indicator: str = "10日", sector_type: str = "行业资金流"
) -> pd.DataFrame:
    """
    东方财富网-数据中心-资金流向-板块资金流-排名
    https://data.eastmoney.com/bkzj/hy.html
    :param indicator: choice of {"今日", "5日", "10日"}
    :type indicator: str
    :param sector_type: choice of {"行业资金流", "概念资金流", "地域资金流"}
    :type sector_type: str
    :return: 指定参数的资金流排名数据
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_fund_em.json')
    func_config = config.get_function_config('stock_sector_fund_flow_rank')
    sector_type_map = func_config.get('sector_type_map', {})
    indicator_map = func_config.get('indicator_map', {})
    url = func_config.get('url', "http://push2.eastmoney.com/api/qt/clist/get")
    params = func_config.get('params', {}).copy()
    
    if indicator not in indicator_map or sector_type not in sector_type_map:
        return pd.DataFrame()
    
    indicator_config = indicator_map[indicator]
    params["fid0"] = indicator_config["fid0"]
    params["stat"] = indicator_config["stat"]
    params["fields"] = indicator_config["fields"]
    params["fs"] = f"m:90 t:{sector_type_map[sector_type]}"
    params["_"] = int(time.time() * 1000)
    
    columns = indicator_config.get("columns", [])
    selected_columns = indicator_config.get("selected_columns", [])
    api = EastMoneyAPI('eastmoney.json')
    response = api.request(url, params)
    if not response:
        return pd.DataFrame()
    text_data = response.text
    json_data = json.loads(text_data[text_data.find("{") : -2])
    if not json_data.get("data") or not json_data["data"].get("diff"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(json_data["data"]["diff"])
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    return temp_df


if __name__ == "__main__":
    stock_individual_fund_flow_rank_df = stock_individual_fund_flow_rank(indicator="今日")
    print(stock_individual_fund_flow_rank_df)

    stock_individual_fund_flow_rank_df = stock_individual_fund_flow_rank(indicator="3日")
    print(stock_individual_fund_flow_rank_df)

    stock_individual_fund_flow_rank_df = stock_individual_fund_flow_rank(indicator="5日")
    print(stock_individual_fund_flow_rank_df)

    stock_individual_fund_flow_rank_df = stock_individual_fund_flow_rank(
        indicator="10日"
    )
    print(stock_individual_fund_flow_rank_df)

    stock_sector_fund_flow_rank_df = stock_sector_fund_flow_rank(
        indicator="5日", sector_type="概念资金流"
    )
    print(stock_sector_fund_flow_rank_df)

    stock_sector_fund_flow_rank_df = stock_sector_fund_flow_rank(
        indicator="今日", sector_type="行业资金流"
    )
    print(stock_sector_fund_flow_rank_df)