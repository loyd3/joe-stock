#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2022/6/19 15:26
Desc: 东方财富网-行情首页-沪深京 A 股
"""
import requests
import pandas as pd
from functools import lru_cache
import time
import logging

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
    logger = logging.getLogger(__name__)
    url = "http://82.push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": "1",
        "pz": "10",  # 只请求少量数据用于测试
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:0 t:6",
        "fields": "f12,f14",
        "_": str(int(time.time() * 1000)),
    }
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://quote.eastmoney.com/",
        "Accept": "application/json, text/plain, */*",
    }
    
    # 检查是否配置了代理
    proxies = None
    import os
    proxy_url = os.environ.get('EASTMONEY_PROXY') or os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
    if proxy_url:
        logger.info(f"使用代理: {proxy_url}")
        proxies = {
            'http': proxy_url,
            'https': proxy_url,
        }
    
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10, proxies=proxies)
        status_code = r.status_code
        
        if status_code == 200:
            try:
                data_json = r.json()
                if data_json.get("data") and data_json["data"].get("diff"):
                    return {
                        'status': 'ok',
                        'message': 'API连接正常',
                        'suggestions': []
                    }
                else:
                    return {
                        'status': 'error',
                        'message': 'API返回数据为空',
                        'suggestions': ['检查API参数是否正确', '稍后重试']
                    }
            except ValueError:
                return {
                    'status': 'error',
                    'message': 'API返回非JSON格式数据',
                    'suggestions': ['可能API接口变更', '检查网络连接']
                }
        elif status_code == 403:
            return {
                'status': 'blocked',
                'message': 'HTTP 403: 访问被拒绝，可能IP被封禁',
                'suggestions': [
                    '等待30-60分钟后重试',
                    '更换网络环境或使用代理',
                    '检查是否触发了反爬虫机制',
                    '尝试使用浏览器访问 https://quote.eastmoney.com/ 确认是否正常'
                ]
            }
        elif status_code == 429:
            return {
                'status': 'blocked',
                'message': 'HTTP 429: 请求频率过高，被限流',
                'suggestions': [
                    '等待10-30分钟后重试',
                    '降低请求频率',
                    '增加请求间隔时间'
                ]
            }
        else:
            return {
                'status': 'error',
                'message': f'HTTP {status_code}: 未知错误',
                'suggestions': ['检查网络连接', '稍后重试']
            }
            
    except requests.exceptions.ConnectionError as e:
        error_msg = str(e)
        if "RemoteDisconnected" in error_msg or "Connection aborted" in error_msg:
            return {
                'status': 'blocked',
                'message': '连接被服务器主动关闭，可能IP被封禁或限流',
                'suggestions': [
                    '等待30-60分钟后重试',
                    '更换网络环境或使用代理',
                    '检查防火墙设置',
                    '尝试使用浏览器访问 https://quote.eastmoney.com/ 确认是否正常'
                ]
            }
        else:
            return {
                'status': 'error',
                'message': f'网络连接错误: {error_msg}',
                'suggestions': ['检查网络连接', '检查防火墙设置', '稍后重试']
            }
    except requests.exceptions.Timeout:
        return {
            'status': 'error',
            'message': '请求超时',
            'suggestions': ['检查网络连接', '稍后重试', '增加超时时间']
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'未知错误: {str(e)}',
            'suggestions': ['检查日志', '稍后重试']
        }


def stock_zh_a_spot_em() -> pd.DataFrame:
    """
    东方财富网-沪深京 A 股-实时行情
    https://quote.eastmoney.com/center/gridlist.html#hs_a_board
    :return: 实时行情
    :rtype: pandas.DataFrame
    """
    import time
    import logging
    logger = logging.getLogger(__name__)
    
    url = "http://82.push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": "1",
        "pz": "50000",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
        "fields": "f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f14,f15,f16,f17,f18,f20,f21,f22,f23,f24,f25,f26,f37,f38,f39,f40,f41,f45,f46,f48,f49,f57,f61,f100,f112,f113,f114,f115,f221",
        "_": "1623833739532",
    }
    
    # 添加请求头，模拟浏览器访问
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://quote.eastmoney.com/",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Connection": "keep-alive",
    }
    
    # 检查是否配置了代理
    proxies = None
    import os
    proxy_url = os.environ.get('EASTMONEY_PROXY') or os.environ.get('HTTP_PROXY') or os.environ.get('HTTPS_PROXY')
    if proxy_url:
        logger.info(f"使用代理: {proxy_url}")
        proxies = {
            'http': proxy_url,
            'https': proxy_url,
        }
    
    # 优化重试机制 - 快速失败，避免长时间阻塞
    max_retries = 2  # 减少到2次，快速失败
    retry_delay = 2  # 减少到2秒基础延迟
    consecutive_failures = 0
    max_consecutive_failures = 2  # 最多连续失败2次就放弃
    
    # 在首次请求前添加短暂延迟，避免立即请求
    time.sleep(0.5)
    
    for attempt in range(max_retries):
        try:
            # 使用较短的超时时间，快速失败
            r = requests.get(url, params=params, headers=headers, timeout=10, proxies=proxies)
            
            # 检查HTTP状态码
            status_code = r.status_code
            if status_code == 403:
                logger.error("❌ HTTP 403: 可能IP被封禁或被限制访问，立即返回空数据")
                return pd.DataFrame()
            elif status_code == 429:
                logger.warning(f"⚠️ HTTP 429: 请求频率过高")
                if attempt < max_retries - 1:
                    wait_time = retry_delay  # 固定短等待时间
                    logger.warning(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                    continue
                else:
                    logger.warning("HTTP 429: 已达到最大重试次数，返回空数据")
                    return pd.DataFrame()
            
            r.raise_for_status()  # 检查其他HTTP错误
            
            data_json = r.json()
            if not data_json.get("data") or not data_json["data"].get("diff"):
                logger.warning("东方财富API返回数据为空")
                return pd.DataFrame()
            
            temp_df = pd.DataFrame(data_json["data"]["diff"])
            logger.info(f"✅ 成功获取东方财富数据，共 {len(temp_df)} 条记录")
            break  # 成功获取数据，退出重试循环
            
        except requests.exceptions.ConnectionError as e:
            error_msg = str(e)
            consecutive_failures += 1
            
            if "RemoteDisconnected" in error_msg or "Connection aborted" in error_msg:
                # 快速失败：连续失败2次就放弃，不再长时间等待
                if consecutive_failures >= max_consecutive_failures:
                    logger.error("❌ 连续连接被关闭，可能IP被封禁，立即返回空数据（避免阻塞）")
                    logger.error("   建议：等待30-60分钟后重试，或更换网络环境/使用代理")
                    return pd.DataFrame()
                else:
                    # 只重试一次，使用短等待时间
                    if attempt < max_retries - 1:
                        wait_time = retry_delay  # 固定短等待时间，不递增
                        logger.warning(f"⚠️ 连接被服务器关闭，{wait_time}秒后重试 (尝试 {attempt + 1}/{max_retries}): {e}")
                        logger.warning(f"   连续失败次数: {consecutive_failures}/{max_consecutive_failures}")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"❌ 连接失败，已重试 {max_retries} 次，返回空数据")
                        return pd.DataFrame()
            else:
                logger.error(f"网络连接错误: {e}，立即返回空数据")
                return pd.DataFrame()
                
        except requests.exceptions.Timeout as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay  # 固定短等待时间
                logger.warning(f"请求超时，{wait_time}秒后重试 (尝试 {attempt + 1}/{max_retries}): {e}")
                time.sleep(wait_time)
                continue
            else:
                logger.error(f"请求超时，已重试 {max_retries} 次，返回空数据: {e}")
                return pd.DataFrame()
                
        except requests.exceptions.RequestException as e:
            logger.error(f"请求异常: {e}，立即返回空数据")
            return pd.DataFrame()
            
        except (KeyError, ValueError) as e:
            logger.error(f"数据解析错误: {e}，立即返回空数据")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"未知错误: {e}，立即返回空数据", exc_info=True)
            return pd.DataFrame()
    else:
        # 所有重试都失败了
        logger.error(f"获取股票数据失败，已重试 {max_retries} 次，返回空数据")
        return pd.DataFrame()
    temp_df.columns = [
        "最新价",
        "涨跌幅",
        "涨跌额",
        "成交量",
        "成交额",
        "振幅",
        "换手率",
        "市盈率动",
        "量比",
        "5分钟涨跌",
        "代码",
        "名称",
        "最高",
        "最低",
        "今开",
        "昨收",
        "总市值",
        "流通市值",
        "涨速",
        "市净率",
        "60日涨跌幅",
        "年初至今涨跌幅",
        "上市时间",
        "加权净资产收益率",
        "总股本",
        "已流通股份",
        "营业收入",
        "营业收入同比增长",
        "归属净利润",
        "归属净利润同比增长",
        "每股未分配利润",
        "毛利率",
        "资产负债率",
        "每股公积金",
        "所处行业",
        "每股收益",
        "每股净资产",
        "市盈率静",
        "市盈率TTM",
        "报告期"
    ]
    temp_df = temp_df[
        [
            "代码",
            "名称",
            "最新价",
            "涨跌幅",
            "涨跌额",
            "成交量",
            "成交额",
            "振幅",
            "换手率",
            "量比",
            "今开",
            "最高",
            "最低",
            "昨收",
            "涨速",
            "5分钟涨跌",
            "60日涨跌幅",
            "年初至今涨跌幅",
            "市盈率动",
            "市盈率TTM",
            "市盈率静",
            "市净率",
            "每股收益",
            "每股净资产",
            "每股公积金",
            "每股未分配利润",
            "加权净资产收益率",
            "毛利率",
            "资产负债率",
            "营业收入",
            "营业收入同比增长",
            "归属净利润",
            "归属净利润同比增长",
            "报告期",
            "总股本",
            "已流通股份",
            "总市值",
            "流通市值",
            "所处行业",
            "上市时间"
        ]
    ]
    temp_df["最新价"] = pd.to_numeric(temp_df["最新价"], errors="coerce")
    temp_df["涨跌幅"] = pd.to_numeric(temp_df["涨跌幅"], errors="coerce")
    temp_df["涨跌额"] = pd.to_numeric(temp_df["涨跌额"], errors="coerce")
    temp_df["成交量"] = pd.to_numeric(temp_df["成交量"], errors="coerce")
    temp_df["成交额"] = pd.to_numeric(temp_df["成交额"], errors="coerce")
    temp_df["振幅"] = pd.to_numeric(temp_df["振幅"], errors="coerce")
    temp_df["量比"] = pd.to_numeric(temp_df["量比"], errors="coerce")
    temp_df["换手率"] = pd.to_numeric(temp_df["换手率"], errors="coerce")
    temp_df["最高"] = pd.to_numeric(temp_df["最高"], errors="coerce")
    temp_df["最低"] = pd.to_numeric(temp_df["最低"], errors="coerce")
    temp_df["今开"] = pd.to_numeric(temp_df["今开"], errors="coerce")
    temp_df["昨收"] = pd.to_numeric(temp_df["昨收"], errors="coerce")
    temp_df["涨速"] = pd.to_numeric(temp_df["涨速"], errors="coerce")
    temp_df["5分钟涨跌"] = pd.to_numeric(temp_df["5分钟涨跌"], errors="coerce")
    temp_df["60日涨跌幅"] = pd.to_numeric(temp_df["60日涨跌幅"], errors="coerce")
    temp_df["年初至今涨跌幅"] = pd.to_numeric(temp_df["年初至今涨跌幅"], errors="coerce")
    temp_df["市盈率动"] = pd.to_numeric(temp_df["市盈率动"], errors="coerce")
    temp_df["市盈率TTM"] = pd.to_numeric(temp_df["市盈率TTM"], errors="coerce")
    temp_df["市盈率静"] = pd.to_numeric(temp_df["市盈率静"], errors="coerce")
    temp_df["市净率"] = pd.to_numeric(temp_df["市净率"], errors="coerce")
    temp_df["每股收益"] = pd.to_numeric(temp_df["每股收益"], errors="coerce")
    temp_df["每股净资产"] = pd.to_numeric(temp_df["每股净资产"], errors="coerce")
    temp_df["每股公积金"] = pd.to_numeric(temp_df["每股公积金"], errors="coerce")
    temp_df["每股未分配利润"] = pd.to_numeric(temp_df["每股未分配利润"], errors="coerce")
    temp_df["加权净资产收益率"] = pd.to_numeric(temp_df["加权净资产收益率"], errors="coerce")
    temp_df["毛利率"] = pd.to_numeric(temp_df["毛利率"], errors="coerce")
    temp_df["资产负债率"] = pd.to_numeric(temp_df["资产负债率"], errors="coerce")
    temp_df["营业收入"] = pd.to_numeric(temp_df["营业收入"], errors="coerce")
    temp_df["营业收入同比增长"] = pd.to_numeric(temp_df["营业收入同比增长"], errors="coerce")
    temp_df["归属净利润"] = pd.to_numeric(temp_df["归属净利润"], errors="coerce")
    temp_df["归属净利润同比增长"] = pd.to_numeric(temp_df["归属净利润同比增长"], errors="coerce")
    temp_df["报告期"] = pd.to_datetime(temp_df["报告期"], format='%Y%m%d', errors="coerce")
    temp_df["总股本"] = pd.to_numeric(temp_df["总股本"], errors="coerce")
    temp_df["已流通股份"] = pd.to_numeric(temp_df["已流通股份"], errors="coerce")
    temp_df["总市值"] = pd.to_numeric(temp_df["总市值"], errors="coerce")
    temp_df["流通市值"] = pd.to_numeric(temp_df["流通市值"], errors="coerce")
    temp_df["上市时间"] = pd.to_datetime(temp_df["上市时间"], format='%Y%m%d', errors="coerce")

    return temp_df


@lru_cache()
def code_id_map_em() -> dict:
    """
    东方财富-股票和市场代码（优化版：快速失败，避免阻塞）
    http://quote.eastmoney.com/center/gridlist.html#hs_a_board
    :return: 股票和市场代码
    :rtype: dict
    """
    code_id_dict = {}
    url = "http://80.push2.eastmoney.com/api/qt/clist/get"
    
    # 获取上海市场代码
    params = {
        "pn": "1",
        "pz": "50000",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:1 t:2,m:1 t:23",
        "fields": "f12",
        "_": "1623833739532",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data_json = r.json()
        if data_json.get("data") and data_json["data"].get("diff"):
            temp_df = pd.DataFrame(data_json["data"]["diff"])
            temp_df["market_id"] = 1
            temp_df.columns = ["sh_code", "sh_id"]
            code_id_dict = dict(zip(temp_df["sh_code"], temp_df["sh_id"]))
    except Exception as e:
        logger.warning(f"获取上海市场代码失败（快速失败）: {e}")
    
    # 获取深圳市场代码
    params = {
        "pn": "1",
        "pz": "50000",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:0 t:6,m:0 t:80",
        "fields": "f12",
        "_": "1623833739532",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data_json = r.json()
        if data_json.get("data") and data_json["data"].get("diff"):
            temp_df_sz = pd.DataFrame(data_json["data"]["diff"])
            temp_df_sz["sz_id"] = 0
            code_id_dict.update(dict(zip(temp_df_sz["f12"], temp_df_sz["sz_id"])))
    except Exception as e:
        logger.warning(f"获取深圳市场代码失败（快速失败）: {e}")
    
    # 获取北京市场代码
    params = {
        "pn": "1",
        "pz": "50000",
        "po": "1",
        "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:0 t:81 s:2048",
        "fields": "f12",
        "_": "1623833739532",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data_json = r.json()
        if data_json.get("data") and data_json["data"].get("diff"):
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
    code_id_dict = code_id_map_em()
    adjust_dict = {"qfq": "1", "hfq": "2", "": "0"}
    period_dict = {"daily": "101", "weekly": "102", "monthly": "103"}
    url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116",
        "ut": "7eea3edcaed734bea9cbfc24409ed989",
        "klt": period_dict[period],
        "fqt": adjust_dict[adjust],
        "secid": f"{code_id_dict[symbol]}.{symbol}",
        "beg": start_date,
        "end": end_date,
        "_": "1623766962675",
    }
    
    # 添加超时和快速失败机制
    try:
        r = requests.get(url, params=params, timeout=10)  # 10秒超时
        r.raise_for_status()
        data_json = r.json()
        if not (data_json.get("data") and data_json["data"].get("klines")):
            return pd.DataFrame()
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
        logger.error(f"获取历史数据失败（快速失败）: {e}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"获取历史数据失败: {e}")
        return pd.DataFrame()
    temp_df = pd.DataFrame(
        [item.split(",") for item in data_json["data"]["klines"]]
    )
    temp_df.columns = [
        "日期",
        "开盘",
        "收盘",
        "最高",
        "最低",
        "成交量",
        "成交额",
        "振幅",
        "涨跌幅",
        "涨跌额",
        "换手率",
    ]
    temp_df.index = pd.to_datetime(temp_df["日期"])
    temp_df.reset_index(inplace=True, drop=True)

    temp_df["开盘"] = pd.to_numeric(temp_df["开盘"])
    temp_df["收盘"] = pd.to_numeric(temp_df["收盘"])
    temp_df["最高"] = pd.to_numeric(temp_df["最高"])
    temp_df["最低"] = pd.to_numeric(temp_df["最低"])
    temp_df["成交量"] = pd.to_numeric(temp_df["成交量"])
    temp_df["成交额"] = pd.to_numeric(temp_df["成交额"])
    temp_df["振幅"] = pd.to_numeric(temp_df["振幅"])
    temp_df["涨跌幅"] = pd.to_numeric(temp_df["涨跌幅"])
    temp_df["涨跌额"] = pd.to_numeric(temp_df["涨跌额"])
    temp_df["换手率"] = pd.to_numeric(temp_df["换手率"])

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
    code_id_dict = code_id_map_em()
    adjust_map = {
        "": "0",
        "qfq": "1",
        "hfq": "2",
    }
    if period == "1":
        url = "https://push2his.eastmoney.com/api/qt/stock/trends2/get"
        params = {
            "fields1": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "ndays": "5",
            "iscr": "0",
            "secid": f"{code_id_dict[symbol]}.{symbol}",
            "_": "1623766962675",
        }
        try:
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            data_json = r.json()
            if not (data_json.get("data") and data_json["data"].get("trends")):
                return pd.DataFrame()
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            logger.error(f"获取分时数据失败（快速失败）: {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"获取分时数据失败: {e}")
            return pd.DataFrame()
        
        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["trends"]]
        )
        temp_df.columns = [
            "时间",
            "开盘",
            "收盘",
            "最高",
            "最低",
            "成交量",
            "成交额",
            "最新价",
        ]
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        temp_df["开盘"] = pd.to_numeric(temp_df["开盘"])
        temp_df["收盘"] = pd.to_numeric(temp_df["收盘"])
        temp_df["最高"] = pd.to_numeric(temp_df["最高"])
        temp_df["最低"] = pd.to_numeric(temp_df["最低"])
        temp_df["成交量"] = pd.to_numeric(temp_df["成交量"])
        temp_df["成交额"] = pd.to_numeric(temp_df["成交额"])
        temp_df["最新价"] = pd.to_numeric(temp_df["最新价"])
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        return temp_df
    else:
        url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "ut": "7eea3edcaed734bea9cbfc24409ed989",
            "klt": period,
            "fqt": adjust_map[adjust],
            "secid": f"{code_id_dict[symbol]}.{symbol}",
            "beg": "0",
            "end": "20500000",
            "_": "1630930917857",
        }
        try:
            r = requests.get(url, params=params, timeout=10)
            r.raise_for_status()
            data_json = r.json()
            if not (data_json.get("data") and data_json["data"].get("klines")):
                return pd.DataFrame()
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            logger.error(f"获取分时K线数据失败（快速失败）: {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"获取分时K线数据失败: {e}")
            return pd.DataFrame()
        
        temp_df = pd.DataFrame(
            [item.split(",") for item in data_json["data"]["klines"]]
        )
        temp_df.columns = [
            "时间",
            "开盘",
            "收盘",
            "最高",
            "最低",
            "成交量",
            "成交额",
            "振幅",
            "涨跌幅",
            "涨跌额",
            "换手率",
        ]
        temp_df.index = pd.to_datetime(temp_df["时间"])
        temp_df = temp_df[start_date:end_date]
        temp_df.reset_index(drop=True, inplace=True)
        temp_df["开盘"] = pd.to_numeric(temp_df["开盘"])
        temp_df["收盘"] = pd.to_numeric(temp_df["收盘"])
        temp_df["最高"] = pd.to_numeric(temp_df["最高"])
        temp_df["最低"] = pd.to_numeric(temp_df["最低"])
        temp_df["成交量"] = pd.to_numeric(temp_df["成交量"])
        temp_df["成交额"] = pd.to_numeric(temp_df["成交额"])
        temp_df["振幅"] = pd.to_numeric(temp_df["振幅"])
        temp_df["涨跌幅"] = pd.to_numeric(temp_df["涨跌幅"])
        temp_df["涨跌额"] = pd.to_numeric(temp_df["涨跌额"])
        temp_df["换手率"] = pd.to_numeric(temp_df["换手率"])
        temp_df["时间"] = pd.to_datetime(temp_df["时间"]).astype(str)
        temp_df = temp_df[
            [
                "时间",
                "开盘",
                "收盘",
                "最高",
                "最低",
                "涨跌幅",
                "涨跌额",
                "成交量",
                "成交额",
                "振幅",
                "换手率",
            ]
        ]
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
    url = "https://push2.eastmoney.com/api/qt/stock/trends2/get"
    params = {
        "fields1": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58",
        "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        "ndays": "1",
        "iscr": "1",
        "iscca": "0",
        "secid": f"{code_id_dict[symbol]}.{symbol}",
        "_": "1623766962675",
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data_json = r.json()
        if not (data_json.get("data") and data_json["data"].get("trends")):
            return pd.DataFrame()
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
        logger.error(f"获取盘前分时数据失败（快速失败）: {e}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"获取盘前分时数据失败: {e}")
        return pd.DataFrame()
    
    temp_df = pd.DataFrame(
        [item.split(",") for item in data_json["data"]["trends"]]
    )
    temp_df.columns = [
        "时间",
        "开盘",
        "收盘",
        "最高",
        "最低",
        "成交量",
        "成交额",
        "最新价",
    ]
    temp_df.index = pd.to_datetime(temp_df["时间"])
    date_format = temp_df.index[0].date().isoformat()
    temp_df = temp_df[
        date_format + " " + start_time : date_format + " " + end_time
    ]
    temp_df.reset_index(drop=True, inplace=True)
    temp_df["开盘"] = pd.to_numeric(temp_df["开盘"])
    temp_df["收盘"] = pd.to_numeric(temp_df["收盘"])
    temp_df["最高"] = pd.to_numeric(temp_df["最高"])
    temp_df["最低"] = pd.to_numeric(temp_df["最低"])
    temp_df["成交量"] = pd.to_numeric(temp_df["成交量"])
    temp_df["成交额"] = pd.to_numeric(temp_df["成交额"])
    temp_df["最新价"] = pd.to_numeric(temp_df["最新价"])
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

