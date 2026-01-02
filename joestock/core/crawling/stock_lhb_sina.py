#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2022/11/19 12:00
Desc: 新浪财经-龙虎榜
https://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/lhb/index.phtml
"""
import pandas as pd
import logging
from bs4 import BeautifulSoup
from tqdm import tqdm

from joestock.core.crawling.crawling_utils import SinaAPI, CrawlingConfig

logger = logging.getLogger(__name__)

__author__ = 'joe '
__date__ = '2023/5/22 '

def stock_lhb_detail_daily_sina(
    trade_date: str = "20200730", symbol: str = "当日无价格涨跌幅限制的A股，出现异常波动停牌的股票"
) -> pd.DataFrame:
    """
    龙虎榜-每日详情
    http://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/lhb/index.phtml
    :param trade_date: 交易日, e.g., trade_date="20200729"
    :type trade_date: str
    :param symbol: 指定标题
    :type symbol: str
    :return: 龙虎榜-每日详情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_sina.json')
    func_config = config.get_function_config('stock_lhb_detail_daily_sina')
    url = func_config.get('url', "http://vip.stock.finance.sina.com.cn/q/go.php/vInvestConsult/kind/lhb/index.phtml")
    columns = func_config.get('columns', [])
    
    api = SinaAPI('sina.json')
    trade_date = "-".join([trade_date[:4], trade_date[4:6], trade_date[6:]])
    params = {"tradedate": trade_date}
    text = api.get_text(url, params)
    if not text:
        return pd.DataFrame() if symbol != "返回当前交易日所有可查询的指标" else []
    soup = BeautifulSoup(text, "lxml")
    table_name_list = [
        item.get_text().strip()
        for item in soup.find_all(
            "span", attrs={"style": "font-weight:bold;font-size:14px;"}
        )
        if item.get_text().strip() != ""
    ]
    if symbol == "返回当前交易日所有可查询的指标":
        return table_name_list
    else:
        try:
            position_num = table_name_list.index(symbol)
        except ValueError:
            logger.error(f"未找到指标: {symbol}，可用指标: {table_name_list}")
            return pd.DataFrame()
        
        try:
            # 先清理HTML，移除可能导致解析错误的元素
            soup_clean = BeautifulSoup(text, "html.parser")
            # 移除script和style标签
            for script in soup_clean(["script", "style"]):
                script.decompose()
            # 清理后的HTML
            cleaned_html = str(soup_clean)
            
            # 尝试使用不同的解析器
            tables = None
            for flavor in ['lxml', 'html5lib', 'bs4']:
                try:
                    tables = pd.read_html(cleaned_html, flavor=flavor, header=1)
                    logger.debug(f"成功使用 {flavor} 解析器解析HTML")
                    break
                except Exception as e:
                    logger.debug(f"使用 {flavor} 解析器失败: {e}")
                    continue
            
            if tables is None:
                logger.error("所有HTML解析器都失败了")
                return pd.DataFrame()
            
            if not tables or len(tables) <= position_num:
                logger.warning(f"无法解析表格，找到 {len(tables) if tables else 0} 个表格，需要索引 {position_num}")
                return pd.DataFrame()
            
            if len(table_name_list) == position_num + 1:
                # 最后一个表格，需要合并多个表格
                if len(tables) >= position_num + 3:
                    temp_df_1 = tables[position_num].iloc[0:, :]
                    temp_df_2 = tables[position_num + 1].iloc[0:, :]
                    temp_df_3 = tables[position_num + 2].iloc[0:, :]
                    temp_df = pd.concat([temp_df_1, temp_df_2, temp_df_3], ignore_index=True)
                else:
                    logger.warning(f"表格数量不足，无法合并多个表格")
                    return pd.DataFrame()
            else:
                temp_df = tables[position_num].iloc[0:, :]
            
            # 检查必要的列是否存在
            if temp_df.empty:
                logger.warning("解析的表格为空")
                return pd.DataFrame()
            
            # 处理股票代码列
            if "股票代码" in temp_df.columns:
                temp_df["股票代码"] = temp_df["股票代码"].astype(str).str.zfill(6)
            elif len(temp_df.columns) > 1:
                # 如果列名不对，尝试根据位置判断
                if len(temp_df) > 0:
                    # 检查第一行是否是列名
                    first_row = temp_df.iloc[0]
                    if isinstance(first_row.iloc[0], str) and "股票代码" in str(first_row.iloc[0]):
                        temp_df.columns = temp_df.iloc[0]
                        temp_df = temp_df.iloc[1:].reset_index(drop=True)
                if "股票代码" in temp_df.columns:
                    temp_df["股票代码"] = temp_df["股票代码"].astype(str).str.zfill(6)
            
            # 删除"查看详情"列（如果存在）
            if "查看详情" in temp_df.columns:
                del temp_df["查看详情"]
            
            # 设置列名
            if columns and len(temp_df.columns) >= len(columns):
                temp_df.columns = columns
            elif len(temp_df.columns) >= 7:
                temp_df.columns = ["序号", "股票代码", "股票名称", "收盘价", "对应值", "成交量", "成交额"]
            else:
                logger.warning(f"表格列数不符合预期: {len(temp_df.columns)}，列名: {list(temp_df.columns)}")
            
            return temp_df
        except Exception as e:
            logger.error(f"解析HTML表格失败: {e}", exc_info=True)
            return pd.DataFrame()


def _find_last_page(url: str = None, recent_day: str = "60"):
    api = SinaAPI('sina.json')
    url = "http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/ggtj/index.phtml"
    params = {
        "last": recent_day,
        "p": "1",
    }
    text = api.get_text(url, params)
    if not text:
        return 1
    soup = BeautifulSoup(text, "lxml")
    try:
        previous_page = int(soup.find_all(attrs={"class": "page"})[-2].text)
    except:
        previous_page = 1
    if previous_page != 1:
        while True:
            params = {
                "last": recent_day,
                "p": previous_page,
            }
            text = api.get_text(url, params)
            if not text:
                break
            soup = BeautifulSoup(text, "lxml")
            last_page = int(soup.find_all(attrs={"class": "page"})[-2].text)
            if last_page != previous_page:
                previous_page = last_page
                continue
            else:
                break
    return previous_page


def stock_lhb_ggtj_sina(recent_day: str = "30") -> pd.DataFrame:
    """
    龙虎榜-个股上榜统计
    http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/ggtj/index.phtml
    :param recent_day: choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}
    :type recent_day: str
    :return: 龙虎榜-每日详情
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_sina.json')
    func_config = config.get_function_config('stock_lhb_ggtj_sina')
    url = func_config.get('url', "http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/ggtj/index.phtml")
    columns = func_config.get('columns', [])
    
    api = SinaAPI('sina.json')
    last_page_num = _find_last_page(url, recent_day)
    big_df = pd.DataFrame()
    for page in tqdm(range(1, last_page_num + 1), leave=False):
        params = {
            "last": recent_day,
            "p": page,
        }
        text = api.get_text(url, params)
        if text:
            temp_df = pd.read_html(text)[0].iloc[0:, :]
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    
    # 先设置列名（如果有配置）
    if columns and len(big_df.columns) >= len(columns):
        big_df.columns = columns
    
    # 然后处理股票代码列（如果存在）
    if "股票代码" in big_df.columns:
        big_df["股票代码"] = big_df["股票代码"].astype(str).str.zfill(6)
    
    return big_df


def stock_lhb_yytj_sina(recent_day: str = "5") -> pd.DataFrame:
    """
    龙虎榜-营业部上榜统计
    http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/yytj/index.phtml
    :param recent_day: choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}
    :type recent_day: str
    :return: 龙虎榜-营业部上榜统计
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_sina.json')
    func_config = config.get_function_config('stock_lhb_yytj_sina')
    url = func_config.get('url', "http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/yytj/index.phtml")
    columns = func_config.get('columns', [])
    
    api = SinaAPI('sina.json')
    last_page_num = _find_last_page(url, recent_day)
    big_df = pd.DataFrame()
    for page in tqdm(range(1, last_page_num + 1), leave=False):
        params = {
            "last": "5",
            "p": page,
        }
        text = api.get_text(url, params)
        if text:
            temp_df = pd.read_html(text)[0].iloc[0:, :]
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    
    if columns:
        big_df.columns = columns
    
    # 转换数值列（如果存在）
    if '上榜次数' in big_df.columns:
        big_df['上榜次数'] = pd.to_numeric(big_df['上榜次数'], errors="coerce")
    if '买入席位数' in big_df.columns:
        big_df['买入席位数'] = pd.to_numeric(big_df['买入席位数'], errors="coerce")
    if '卖出席位数' in big_df.columns:
        big_df['卖出席位数'] = pd.to_numeric(big_df['卖出席位数'], errors="coerce")
    
    return big_df


def stock_lhb_jgzz_sina(recent_day: str = "5") -> pd.DataFrame:
    """
    龙虎榜-机构席位追踪
    http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgzz/index.phtml
    :param recent_day: choice of {"5": 最近 5 天; "10": 最近 10 天; "30": 最近 30 天; "60": 最近 60 天;}
    :type recent_day: str
    :return: 龙虎榜-机构席位追踪
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_sina.json')
    func_config = config.get_function_config('stock_lhb_jgzz_sina')
    url = func_config.get('url', "http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgzz/index.phtml")
    columns = func_config.get('columns', [])
    
    api = SinaAPI('sina.json')
    last_page_num = _find_last_page(url, recent_day)
    big_df = pd.DataFrame()
    for page in tqdm(range(1, last_page_num + 1), leave=False):
        params = {
            "last": recent_day,
            "p": page,
        }
        text = api.get_text(url, params)
        if text:
            temp_df = pd.read_html(text)[0].iloc[0:, :]
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    # 先设置列名（如果有配置）
    if columns and len(big_df.columns) >= len(columns):
        big_df.columns = columns
    
    # 然后处理股票代码列（如果存在）
    if "股票代码" in big_df.columns:
        big_df["股票代码"] = big_df["股票代码"].astype(str).str.zfill(6)
    
    # 删除不需要的列
    if "当前价" in big_df.columns:
        del big_df["当前价"]
    if "涨跌幅" in big_df.columns:
        del big_df["涨跌幅"]
    
    # 转换数值列（如果存在）
    if '买入次数' in big_df.columns:
        big_df['买入次数'] = pd.to_numeric(big_df['买入次数'], errors="coerce")
    if '卖出次数' in big_df.columns:
        big_df['卖出次数'] = pd.to_numeric(big_df['卖出次数'], errors="coerce")
    
    return big_df


def stock_lhb_jgmx_sina() -> pd.DataFrame:
    """
    龙虎榜-机构席位成交明细
    http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgmx/index.phtml
    :return: 龙虎榜-机构席位成交明细
    :rtype: pandas.DataFrame
    """
    config = CrawlingConfig('stock_lhb_sina.json')
    func_config = config.get_function_config('stock_lhb_jgmx_sina')
    url = func_config.get('url', "http://vip.stock.finance.sina.com.cn/q/go.php/vLHBData/kind/jgmx/index.phtml")
    
    api = SinaAPI('sina.json')
    params = {
        "p": "1",
    }
    text = api.get_text(url, params)
    if not text:
        return pd.DataFrame()
    soup = BeautifulSoup(text, "lxml")
    try:
        last_page_num = int(soup.find_all(attrs={"class": "page"})[-2].text)
    except:
        last_page_num = 1
    big_df = pd.DataFrame()
    for page in tqdm(range(1, last_page_num + 1), leave=False):
        params = {
            "p": page,
        }
        text = api.get_text(url, params)
        if text:
            temp_df = pd.read_html(text)[0].iloc[0:, :]
            big_df = pd.concat([big_df, temp_df], ignore_index=True)
    
    # 处理股票代码列（如果存在）
    if "股票代码" in big_df.columns:
        big_df["股票代码"] = big_df["股票代码"].astype(str).str.zfill(6)
    
    return big_df


if __name__ == "__main__":
    indicator_name_list = stock_lhb_detail_daily_sina(
        trade_date="20221118", symbol="返回当前交易日所有可查询的指标"
    )
    print(indicator_name_list)

    stock_lhb_detail_daily_sina_df = stock_lhb_detail_daily_sina(
        trade_date="20221118", symbol="换手率达20%的证券"
    )
    print(stock_lhb_detail_daily_sina_df)

    stock_lhb_ggtj_sina_df = stock_lhb_ggtj_sina(recent_day="60")
    print(stock_lhb_ggtj_sina_df)

    stock_lhb_yytj_sina_df = stock_lhb_yytj_sina(recent_day="60")
    print(stock_lhb_yytj_sina_df)

    stock_lhb_jgzz_sina_df = stock_lhb_jgzz_sina(recent_day="30")
    print(stock_lhb_jgzz_sina_df)

    stock_lhb_jgmx_sina_df = stock_lhb_jgmx_sina()
    print(stock_lhb_jgmx_sina_df)
