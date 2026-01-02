#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2023/4/7 15:22
Desc: 东方财富网-数据中心-年报季报-分红送配
https://data.eastmoney.com/yjfp/
"""
import pandas as pd
from tqdm import tqdm

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

__author__ = 'joe '
__date__ = '2023/6/27 '

def stock_fhps_em(date: str = "20210630") -> pd.DataFrame:
    """
    东方财富网-数据中心-年报季报-分红送配
    https://data.eastmoney.com/yjfp/
    :param date: 分红送配报告期
    :type date: str
    :return: 分红送配
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_fhps_em.json')
    func_config = config.get_function_config('stock_fhps_em')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    date_columns = func_config.get('date_columns', [])
    
    params["filter"] = f"""(REPORT_DATE='{"-".join([date[:4], date[4:6], date[6:]])}')"""

    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    total_pages = int(data_json["result"]["pages"])
    big_df = pd.DataFrame()
    for page in tqdm(range(1, total_pages + 1), leave=False):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)

    if columns:
        big_df.columns = columns
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    # 转换日期列
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col], errors="coerce").dt.date
    
    return big_df


if __name__ == "__main__":
    stock_fhps_em_df = stock_fhps_em(date="20221231")
    print(stock_fhps_em_df)
