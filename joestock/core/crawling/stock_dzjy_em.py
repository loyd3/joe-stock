#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2022/5/16 15:31
Desc: 东方财富网-数据中心-大宗交易-市场统计
http://data.eastmoney.com/dzjy/dzjy_sctj.aspx
"""
import pandas as pd

from joestock.core.crawling.crawling_utils import EastMoneyAPI, CrawlingConfig

__author__ = 'joe '
__date__ = '2023/5/22 '


def stock_dzjy_sctj() -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-市场统计
    http://data.eastmoney.com/dzjy/dzjy_sctj.aspx
    :return: 市场统计表
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_sctj')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result'):
        return pd.DataFrame()
    total_page = int(data_json['result']["pages"])
    big_df = pd.DataFrame()
    for page in range(1, total_page+1):
        params.update({'pageNumber': str(page)})
        data_json = api.get_json(url, params)
        if data_json and data_json.get('result') and data_json['result'].get("data"):
            temp_df = pd.DataFrame(data_json['result']["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df['index'] = big_df['index'] + 1
    if columns:
        big_df.columns = columns
    
    # 使用配置中的日期和数值列进行转换
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col]).dt.date
    
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    return big_df


def stock_dzjy_mrmx(symbol: str = '基金', start_date: str = '20220104', end_date: str = '20220104') -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-每日明细
    http://data.eastmoney.com/dzjy/dzjy_mrmxa.aspx
    :param symbol: choice of {'A股', 'B股', '基金', '债券'}
    :type symbol: str
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :return: 每日明细
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_mrmx')
    symbol_map = func_config.get('symbol_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns_config = func_config.get('columns', {})
    
    params['filter'] = f"""(SECURITY_TYPE_WEB={symbol_map.get(symbol, '3')})(TRADE_DATE>='{'-'.join([start_date[:4], start_date[4:6], start_date[6:]])}')(TRADE_DATE<='{'-'.join([end_date[:4], end_date[4:6], end_date[6:]])}')"""
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result') or not data_json['result'].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json['result']["data"])
    temp_df.reset_index(inplace=True)
    temp_df['index'] = temp_df.index + 1
    columns = columns_config.get(symbol, columns_config.get('A股', []))
    if columns:
        temp_df.columns = columns
    
    # 根据symbol类型使用不同的配置
    if symbol == 'A股':
        selected_columns = columns_config.get('selected_columns_A', [])
        numeric_columns = columns_config.get('numeric_columns_A', [])
    else:
        selected_columns = columns_config.get('selected_columns_other', [])
        numeric_columns = columns_config.get('numeric_columns_other', [])
    
    date_columns = columns_config.get('date_columns', [])
    
    # 转换日期列
    for col in date_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_datetime(temp_df[col]).dt.date
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])
    
    return temp_df


def stock_dzjy_mrtj(start_date: str = '20220105', end_date: str = '20220105') -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-每日统计
    http://data.eastmoney.com/dzjy/dzjy_mrtj.aspx
    :param start_date: 开始日期
    :type start_date: str
    :param end_date: 结束日期
    :type end_date: str
    :return: 每日统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_mrtj')
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    
    params['filter'] = f"(TRADE_DATE>='{'-'.join([start_date[:4], start_date[4:6], start_date[6:]])}')(TRADE_DATE<='{'-'.join([end_date[:4], end_date[4:6], end_date[6:]])}')"
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result') or not data_json['result'].get("data"):
        return pd.DataFrame()
    temp_df = pd.DataFrame(data_json['result']["data"])
    temp_df.reset_index(inplace=True)
    temp_df['index'] = temp_df.index + 1
    if columns:
        temp_df.columns = columns
    
    # 使用配置中的列选择、日期和数值列
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    # 转换日期列
    for col in date_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_datetime(temp_df[col]).dt.date
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in temp_df.columns]
        temp_df = temp_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in temp_df.columns:
            temp_df[col] = pd.to_numeric(temp_df[col])
    
    return temp_df


def stock_dzjy_hygtj(symbol: str = '近三月') -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-活跃 A 股统计
    http://data.eastmoney.com/dzjy/dzjy_hygtj.aspx
    :param symbol: choice of {'近一月', '近三月', '近六月', '近一年'}
    :type symbol: str
    :return: 活跃 A 股统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_hygtj')
    period_map = func_config.get('period_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    
    params['filter'] = f'(DATE_TYPE_CODE={period_map.get(symbol, "3")})'
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result'):
        return pd.DataFrame()
    total_page = data_json['result']["pages"]
    big_df = pd.DataFrame()
    for page in range(1, int(total_page)+1):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get('result') and data_json['result'].get("data"):
            temp_df = pd.DataFrame(data_json['result']["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df['index'] = big_df.index + 1
    if columns:
        big_df.columns = columns
    
    # 使用配置中的列选择、日期和数值列
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    # 转换日期列
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col]).dt.date
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    return big_df


def stock_dzjy_hyyybtj(symbol: str = '近3日') -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-活跃营业部统计
    https://data.eastmoney.com/dzjy/dzjy_hyyybtj.html
    :param symbol: choice of {'当前交易日', '近3日', '近5日', '近10日', '近30日'}
    :type symbol: str
    :return: 活跃营业部统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_hyyybtj')
    period_map = func_config.get('period_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    
    params['filter'] = f'(N_DATE=-{period_map.get(symbol, "3")})'
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result'):
        return pd.DataFrame()
    total_page = data_json['result']["pages"]
    big_df = pd.DataFrame()
    for page in range(1, int(total_page)+1):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get('result') and data_json['result'].get("data"):
            temp_df = pd.DataFrame(data_json['result']["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    big_df.reset_index(inplace=True)
    big_df['index'] = big_df.index + 1
    if columns:
        big_df.columns = columns
    
    # 使用配置中的列选择、日期和数值列
    selected_columns = func_config.get('selected_columns', [])
    date_columns = func_config.get('date_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    # 转换日期列
    for col in date_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_datetime(big_df[col]).dt.date
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    return big_df


def stock_dzjy_yybph(symbol: str = '近三月') -> pd.DataFrame:
    """
    东方财富网-数据中心-大宗交易-营业部排行
    http://data.eastmoney.com/dzjy/dzjy_yybph.aspx
    :param symbol: choice of {'近一月', '近三月', '近六月', '近一年'}
    :type symbol: str
    :return: 营业部排行
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_dzjy_em.json')
    func_config = config.get_function_config('stock_dzjy_yybph')
    period_map = func_config.get('period_map', {})
    url = func_config.get('url', "https://datacenter-web.eastmoney.com/api/data/v1/get")
    params = func_config.get('params', {}).copy()
    columns = func_config.get('columns', [])
    
    params['filter'] = f'(N_DATE=-{period_map.get(symbol, "90")})'
    api = EastMoneyAPI('eastmoney.json')
    data_json = api.get_json(url, params)
    if not data_json or not data_json.get('result'):
        return pd.DataFrame()
    total_page = data_json['result']["pages"]
    big_df = pd.DataFrame()
    for page in range(1, int(total_page)+1):
        params.update({"pageNumber": page})
        data_json = api.get_json(url, params)
        if data_json and data_json.get('result') and data_json['result'].get("data"):
            temp_df = pd.DataFrame(data_json['result']["data"])
            big_df = pd.concat([big_df, temp_df], ignore_index=True)

    big_df.reset_index(inplace=True)
    big_df['index'] = big_df.index + 1
    if columns:
        big_df.columns = columns
    
    # 使用配置中的列选择和数值列
    selected_columns = func_config.get('selected_columns', [])
    numeric_columns = func_config.get('numeric_columns', [])
    
    # 选择列
    if selected_columns:
        available_columns = [col for col in selected_columns if col in big_df.columns]
        big_df = big_df[available_columns]
    
    # 转换数值列
    for col in numeric_columns:
        if col in big_df.columns:
            big_df[col] = pd.to_numeric(big_df[col])
    
    return big_df


if __name__ == "__main__":
    stock_dzjy_sctj_df = stock_dzjy_sctj()
    print(stock_dzjy_sctj_df)

    stock_dzjy_mrmx_df = stock_dzjy_mrmx(symbol='债券', start_date='20201204', end_date='20201204')
    print(stock_dzjy_mrmx_df)

    stock_dzjy_mrtj_df = stock_dzjy_mrtj(start_date='20201204', end_date='20201204')
    print(stock_dzjy_mrtj_df)

    stock_dzjy_hygtj_df = stock_dzjy_hygtj(symbol='近三月')
    print(stock_dzjy_hygtj_df)

    stock_dzjy_hyyybtj_df = stock_dzjy_hyyybtj(symbol='近3日')
    print(stock_dzjy_hyyybtj_df)

    stock_dzjy_yybph_df = stock_dzjy_yybph(symbol='近三月')
    print(stock_dzjy_yybph_df)
