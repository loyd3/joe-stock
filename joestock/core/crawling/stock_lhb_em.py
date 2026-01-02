# -*- coding:utf-8 -*-
# !/usr/bin/env python
"""
Date: 2022/3/15 17:32
Desc: 东方财富网-数据中心-龙虎榜单
https://data.eastmoney.com/stock/tradedetail.html
"""
import pandas as pd
from tqdm import tqdm

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

__author__ = 'joe '
__date__ = '2023/5/22 '


def stock_lhb_detail_em(
    start_date: str = "20230403", end_date: str = "20230417"
) -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-龙虎榜详情
    https://data.eastmoney.com/stock/tradedetail.html
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :return: 龙虎榜详情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_detail_em')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    column_rename = func_config.get('column_rename', {})
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    start_date = "-".join([start_date[:4], start_date[4:6], start_date[6:]])
    end_date = "-".join([end_date[:4], end_date[4:6], end_date[6:]])
    params["filter"] = f"(TRADE_DATE<='{end_date}')(TRADE_DATE>='{start_date}')"
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    
    total_page_num = data_json["result"]["pages"]
    big_df = pd.DataFrame()
    for page in range(1, total_page_num + 1):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df["index"] = big_df.index + 1
    
    if column_rename:
        big_df.rename(columns=column_rename, inplace=True)
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col]).dt.date
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    
    return big_df


def stock_lhb_stock_statistic_em(symbol: str = "近一月") -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-个股上榜统计
    https://data.eastmoney.com/stock/tradedetail.html
    :param symbol: choice of {"近一月", "近三月", "近六月", "近一年"}
    :type symbol: str
    :return: 个股上榜统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_stock_statistic_em')
    symbol_map = func_config.get('symbol_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    
    params["filter"] = f'(STATISTICS_CYCLE="{symbol_map.get(symbol, "01")}")'
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result") or not data_json["result"].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["result"]["data"])
    temp_df.reset_index(inplace=True)
    temp_df["index"] = temp_df.index + 1
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in date_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_datetime(temp_df[col]).dt.date
    
    return temp_df


def stock_lhb_jgmmtj_em(
    start_date: str = "20220906", end_date: str = "20220906"
) -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-机构买卖每日统计
    https://data.eastmoney.com/stock/jgmmtj.html
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :return: 机构买卖每日统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_jgmmtj_em')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    start_date = "-".join([start_date[:4], start_date[4:6], start_date[6:]])
    end_date = "-".join([end_date[:4], end_date[4:6], end_date[6:]])
    params["filter"] = f"(TRADE_DATE>='{start_date}')(TRADE_DATE<='{end_date}')"
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result") or not data_json["result"].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["result"]["data"])
    temp_df.reset_index(inplace=True)
    temp_df["index"] = temp_df.index + 1
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in date_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_datetime(temp_df[col]).dt.date
    
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col], errors="coerce")

    return temp_df


def stock_lhb_jgstatistic_em(symbol: str = "近一月") -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-机构席位追踪
    https://data.eastmoney.com/stock/jgstatistic.html
    :param symbol: choice of {"近一月", "近三月", "近六月", "近一年"}
    :type symbol: str
    :return: 机构席位追踪
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_jgstatistic_em')
    symbol_map = func_config.get('symbol_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    column_rename = func_config.get('column_rename', {})
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    params["filter"] = f'(STATISTICSCYCLE="{symbol_map.get(symbol, "01")}")'
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    total_page = data_json["result"]["pages"]
    big_df = pd.DataFrame()
    for page in tqdm(range(1, total_page + 1), leave=False):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df["index"] = big_df.index + 1
    
    if column_rename:
        big_df.rename(columns=column_rename, inplace=True)
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    
    return big_df


def stock_lhb_hyyyb_em(
    start_date: str = "20220324", end_date: str = "20220324"
) -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-每日活跃营业部
    https://data.eastmoney.com/stock/jgmmtj.html
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :return: 每日活跃营业部
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_hyyyb_em')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    start_date = "-".join([start_date[:4], start_date[4:6], start_date[6:]])
    end_date = "-".join([end_date[:4], end_date[4:6], end_date[6:]])
    params["filter"] = f"(ONLIST_DATE>='{start_date}')(ONLIST_DATE<='{end_date}')"
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    total_page = data_json["result"]["pages"]

    big_df = pd.DataFrame()
    for page in tqdm(range(1, total_page + 1), leave=False):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df["index"] = big_df.index + 1
    
    if columns:
        big_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col]).dt.date
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    return big_df


def stock_lhb_yybph_em(symbol: str = "近一月") -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-营业部排行
    https://data.eastmoney.com/stock/yybph.html
    :param symbol: choice of {"近一月", "近三月", "近六月", "近一年"}
    :type symbol: str
    :return: 营业部排行
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_yybph_em')
    symbol_map = func_config.get('symbol_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    column_rename = func_config.get('column_rename', {})
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    params["filter"] = f'(STATISTICSCYCLE="{symbol_map.get(symbol, "01")}")'
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    total_page = data_json["result"]["pages"]
    big_df = pd.DataFrame()
    for page in tqdm(range(1, total_page + 1), leave=False):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df["index"] = big_df.index + 1
    
    if column_rename:
        big_df.rename(columns=column_rename, inplace=True)
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    
    return big_df


def stock_lhb_traderstatistic_em(symbol: str = "近一月") -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-营业部统计
    https://data.eastmoney.com/stock/traderstatistic.html
    :param symbol: choice of {"近一月", "近三月", "近六月", "近一年"}
    :type symbol: str
    :return: 营业部统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_traderstatistic_em')
    symbol_map = func_config.get('symbol_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    column_rename = func_config.get('column_rename', {})
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    params["filter"] = f'(STATISTICSCYCLE="{symbol_map.get(symbol, "01")}")'
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result"):
        return pd.DataFrame()
    total_page = data_json["result"]["pages"]
    big_df = pd.DataFrame()
    for page in tqdm(range(1, total_page + 1), leave=False):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get("result") and data_json["result"].get("data"):
            temp_df = pd.DataFrame(data_json["result"]["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df["index"] = big_df.index + 1
    
    if column_rename:
        big_df.rename(columns=column_rename, inplace=True)
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    
    return big_df


def stock_lhb_stock_detail_date_em(symbol: str = "600077") -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-个股龙虎榜详情-日期
    https://data.eastmoney.com/stock/tradedetail.html
    :param symbol: 股票代码
    :type symbol: str
    :return: 个股龙虎榜详情-日期
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_stock_detail_date_em')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    
    params["filter"] = f'(SECURITY_CODE="{symbol}")'
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result") or not data_json["result"].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["result"]["data"])
    temp_df.reset_index(inplace=True)
    temp_df["index"] = temp_df.index + 1
    
    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in date_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_datetime(temp_df[col]).dt.date
    
    return temp_df


def stock_lhb_stock_detail_em(
    symbol: str = "000788", date: str = "20220315", flag: str = "卖出"
) -> pd.DataFrame:
    """
    东方财富网-数据中心-龙虎榜单-个股龙虎榜详情
    https://data.eastmoney.com/stock/lhb/600077.html
    :param symbol: 股票代码
    :type symbol: str
    :param date: 查询日期; 需要通过 ak.stock_lhb_stock_detail_date_em(symbol="600077") 接口获取相应股票的有龙虎榜详情数据的日期
    :type date: str
    :param flag: choice of {"买入", "卖出"}
    :type flag: str
    :return: 个股龙虎榜详情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_em.json')
    func_config = config.get_function_config('stock_lhb_stock_detail_em')
    flag_map = func_config.get('flag_map', {})
    report_map = func_config.get('report_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    
    if flag not in flag_map or flag not in report_map:
        return pd.DataFrame()
    
    params["reportName"] = report_map[flag]
    params["sortColumns"] = flag_map[flag]
    params["filter"] = f"""(TRADE_DATE='{'-'.join([date[:4], date[4:6], date[6:]])}')(SECURITY_CODE="{symbol}")"""
    
    # 根据flag选择不同的列配置
    if flag == "买入":
        columns_config = func_config.get('columns_buy', {})
    else:
        columns_config = func_config.get('columns_sell', {})
    
    columns = columns_config.get('columns', [])
    selected_columns = columns_config.get('selected_columns', [])
    numeric_columns = columns_config.get('numeric_columns', [])
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get("result") or not data_json["result"].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json["result"]["data"])
    temp_df.reset_index(inplace=True)
    temp_df["index"] = temp_df.index + 1

    if columns:
        temp_df.columns = columns
    
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])
    
        temp_df.sort_values("类型", inplace=True)
        temp_df.reset_index(inplace=True, drop=True)
    temp_df["序号"] = range(1, len(temp_df) + 1)
    
    return temp_df


if __name__ == "__main__":
    stock_lhb_detail_em_df = stock_lhb_detail_em(
        start_date="20230403", end_date="20230417"
    )
    print(stock_lhb_detail_em_df)

    stock_lhb_stock_statistic_em_df = stock_lhb_stock_statistic_em(symbol="近一月")
    print(stock_lhb_stock_statistic_em_df)

    stock_lhb_stock_statistic_em_df = stock_lhb_stock_statistic_em(symbol="近三月")
    print(stock_lhb_stock_statistic_em_df)

    stock_lhb_stock_statistic_em_df = stock_lhb_stock_statistic_em(symbol="近六月")
    print(stock_lhb_stock_statistic_em_df)

    stock_lhb_stock_statistic_em_df = stock_lhb_stock_statistic_em(symbol="近一年")
    print(stock_lhb_stock_statistic_em_df)

    stock_lhb_jgmmtj_em_df = stock_lhb_jgmmtj_em(
        start_date="20220904", end_date="20220906"
    )
    print(stock_lhb_jgmmtj_em_df)

    stock_lhb_jgstatistic_em_df = stock_lhb_jgstatistic_em(symbol="近一月")
    print(stock_lhb_jgstatistic_em_df)

    stock_lhb_hyyyb_em_df = stock_lhb_hyyyb_em(
        start_date="20220324", end_date="20220324"
    )
    print(stock_lhb_hyyyb_em_df)

    stock_lhb_yybph_em_df = stock_lhb_yybph_em(symbol="近一月")
    print(stock_lhb_yybph_em_df)

    stock_lhb_traderstatistic_em_df = stock_lhb_traderstatistic_em(symbol="近一月")
    print(stock_lhb_traderstatistic_em_df)

    stock_lhb_stock_detail_date_em_df = stock_lhb_stock_detail_date_em(symbol="002901")
    print(stock_lhb_stock_detail_date_em_df)

    stock_lhb_stock_detail_em_df = stock_lhb_stock_detail_em(
        symbol="002901", date="20221012", flag="买入"
    )
    print(stock_lhb_stock_detail_em_df)

    stock_lhb_stock_detail_em_df = stock_lhb_stock_detail_em(
        symbol="600016", date="20220324", flag="买入"
    )
    print(stock_lhb_stock_detail_em_df)
