#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""
生成模拟的股票历史数据和技术指标数据，用于测试前端K线图和技术指标显示
"""

import pandas as pd
import numpy as np
import random
import datetime
import logging
import joestock.lib.database as mdb
from sqlalchemy.exc import SQLAlchemyError

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 要生成数据的股票代码列表
STOCK_CODES = [
    "002969", "603709", "000703", "600343", "603195", "002888", "601777", "600031", "002451", "300128"
]

# 生成模拟数据的天数
DAYS = 10

def generate_mock_stock_data(stock_code, days=DAYS):
    """
    生成模拟的股票历史数据
    
    Args:
        stock_code (str): 股票代码
        days (int): 生成数据的天数
    
    Returns:
        pd.DataFrame: 模拟的股票历史数据
    """
    # 生成日期序列
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=days)
    dates = pd.date_range(start=start_date, end=end_date, freq='B')  # B表示工作日
    
    # 生成随机的开盘价、收盘价、最高价、最低价
    base_price = random.uniform(5, 50)  # 基础价格
    
    # 生成随机价格序列，带有一定的趋势
    price_changes = np.random.normal(0, 0.02, len(dates))  # 日涨跌幅，均值0，标准差2%
    prices = [base_price]
    for change in price_changes[1:]:
        prices.append(prices[-1] * (1 + change))
    
    # 生成开盘价、最高价、最低价，基于收盘价
    df = pd.DataFrame({
        'date': dates,
        'code': stock_code,
        'name': f"模拟股票{stock_code[-4:]}",
        'open_price': [p * (1 + random.uniform(-0.01, 0.01)) for p in prices],
        'high_price': [max(o, c) * (1 + random.uniform(0, 0.02)) for o, c in zip([p * (1 + random.uniform(-0.01, 0.01)) for p in prices], prices)],
        'low_price': [min(o, c) * (1 + random.uniform(-0.02, 0)) for o, c in zip([p * (1 + random.uniform(-0.01, 0.01)) for p in prices], prices)],
        'new_price': prices,  # 收盘价
        'pre_close_price': [prices[0]] + prices[:-1],  # 前收盘价
        'volume': np.random.randint(1000000, 100000000, len(dates)),  # 成交量（股）
        'deal_amount': [v * p * 100 for v, p in zip(np.random.randint(1000000, 100000000, len(dates)), prices)],  # 成交金额（元）
        'change_rate': [0] + [((prices[i] - prices[i-1]) / prices[i-1]) * 100 for i in range(1, len(prices))],  # 涨跌幅
        'ups_downs': [0] + [prices[i] - prices[i-1] for i in range(1, len(prices))],  # 涨跌额
        'amplitude': [(h - l) / l * 100 for h, l in zip(
            [max(o, c) * (1 + random.uniform(0, 0.02)) for o, c in zip([p * (1 + random.uniform(-0.01, 0.01)) for p in prices], prices)],
            [min(o, c) * (1 + random.uniform(-0.02, 0)) for o, c in zip([p * (1 + random.uniform(-0.01, 0.01)) for p in prices], prices)]
        )],  # 振幅
        'volume_ratio': np.random.uniform(0.5, 3, len(dates)),  # 量比
        'turnover_rate': np.random.uniform(0.5, 10, len(dates))  # 换手率
    })
    
    # 确保最高价 >= 开盘价和收盘价，最低价 <= 开盘价和收盘价
    df['high_price'] = df[['open_price', 'new_price', 'high_price']].max(axis=1)
    df['low_price'] = df[['open_price', 'new_price', 'low_price']].min(axis=1)
    
    # 格式化日期
    df['date'] = df['date'].dt.strftime('%Y-%m-%d')
    
    return df

def generate_mock_indicator_data(stock_code, stock_data):
    """
    生成模拟的技术指标数据
    
    Args:
        stock_code (str): 股票代码
        stock_data (pd.DataFrame): 股票历史数据
    
    Returns:
        pd.DataFrame: 模拟的技术指标数据
    """
    dates = stock_data['date']
    close_prices = stock_data['new_price']  # 使用new_price作为收盘价
    
    # 生成MACD指标
    macd = np.random.randn(len(dates)) * 2
    macds = np.random.randn(len(dates)) * 1
    macdh = macd - macds
    
    # 生成KDJ指标
    kdjk = np.random.uniform(20, 80, len(dates))
    kdjd = np.random.uniform(20, 80, len(dates))
    kdjj = 3 * kdjk - 2 * kdjd
    
    # 生成BOLL指标
    boll = close_prices
    boll_ub = boll * (1 + np.random.uniform(0.05, 0.15, len(dates)))
    boll_lb = boll * (1 - np.random.uniform(0.05, 0.15, len(dates)))
    
    # 生成RSI指标
    rsi = np.random.uniform(30, 70, len(dates))
    rsi_6 = np.random.uniform(20, 80, len(dates))
    rsi_12 = np.random.uniform(25, 75, len(dates))
    rsi_24 = np.random.uniform(30, 70, len(dates))
    
    # 生成其他指标
    trix = np.random.randn(len(dates)) * 1
    trix_20_sma = np.random.randn(len(dates)) * 0.5
    tema = np.random.randn(len(dates)) * 5
    
    # 创建指标DataFrame
    df = pd.DataFrame({
        'date': dates,
        'code': stock_code,
        'name': f"模拟股票{stock_code[-4:]}",
        'close': close_prices,
        'macd': macd,
        'macds': macds,
        'macdh': macdh,
        'kdjk': kdjk,
        'kdjd': kdjd,
        'kdjj': kdjj,
        'boll_ub': boll_ub,
        'boll': boll,
        'boll_lb': boll_lb,
        'rsi': rsi,
        'rsi_6': rsi_6,
        'rsi_12': rsi_12,
        'rsi_24': rsi_24,
        'trix': trix,
        'trix_20_sma': trix_20_sma,
        'tema': tema
    })
    
    return df

def insert_data_to_database(stock_data, indicator_data):
    """
    将数据插入到数据库中
    
    Args:
        stock_data (pd.DataFrame): 股票历史数据
        indicator_data (pd.DataFrame): 技术指标数据
    """
    try:
        import pymysql
        
        # 使用pymysql直接连接数据库
        conn = pymysql.connect(**mdb.MYSQL_CONN_DBAPI)
        cursor = conn.cursor()
        
        # 插入股票数据到cn_stock_spot表
        logger.info(f"插入股票数据到数据库: {len(stock_data)}条记录")
        for _, row in stock_data.iterrows():
            cursor.execute(
                "INSERT INTO cn_stock_spot (date, code, name, open_price, high_price, low_price, new_price, pre_close_price, volume, deal_amount, change_rate, ups_downs, amplitude, volume_ratio, turnoverrate) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE new_price = VALUES(new_price), open_price = VALUES(open_price), high_price = VALUES(high_price), low_price = VALUES(low_price), pre_close_price = VALUES(pre_close_price), volume = VALUES(volume), deal_amount = VALUES(deal_amount), change_rate = VALUES(change_rate), ups_downs = VALUES(ups_downs), amplitude = VALUES(amplitude), volume_ratio = VALUES(volume_ratio), turnoverrate = VALUES(turnoverrate)",
                (row['date'], row['code'], row['name'], row['open_price'], row['high_price'], row['low_price'], row['new_price'], row['pre_close_price'], row['volume'], row['deal_amount'], row['change_rate'], row['ups_downs'], row['amplitude'], row['volume_ratio'], row['turnover_rate'])
            )
        
        # 插入技术指标数据到cn_stock_indicators表
        logger.info(f"插入技术指标数据到数据库: {len(indicator_data)}条记录")
        for _, row in indicator_data.iterrows():
            cursor.execute(
                "INSERT INTO cn_stock_indicators (date, code, name, close, macd, macds, macdh, kdjk, kdjd, kdjj, boll_ub, boll, boll_lb, rsi, rsi_6, rsi_12, rsi_24, trix, trix_20_sma, tema) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE close = VALUES(close), macd = VALUES(macd), macds = VALUES(macds), macdh = VALUES(macdh), kdjk = VALUES(kdjk), kdjd = VALUES(kdjd), kdjj = VALUES(kdjj), boll_ub = VALUES(boll_ub), boll = VALUES(boll), boll_lb = VALUES(boll_lb), rsi = VALUES(rsi), rsi_6 = VALUES(rsi_6), rsi_12 = VALUES(rsi_12), rsi_24 = VALUES(rsi_24), trix = VALUES(trix), trix_20_sma = VALUES(trix_20_sma), tema = VALUES(tema)",
                (row['date'], row['code'], row['name'], row['close'], row['macd'], row['macds'], row['macdh'], row['kdjk'], row['kdjd'], row['kdjj'], row['boll_ub'], row['boll'], row['boll_lb'], row['rsi'], row['rsi_6'], row['rsi_12'], row['rsi_24'], row['trix'], row['trix_20_sma'], row['tema'])
            )
        
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("数据插入成功")
        return True
    except Exception as e:
        logger.error(f"数据插入失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """
    主函数
    """
    logger.info("开始生成模拟数据...")
    
    for stock_code in STOCK_CODES:
        logger.info(f"处理股票代码: {stock_code}")
        
        # 生成模拟股票数据
        stock_data = generate_mock_stock_data(stock_code)
        
        # 生成模拟技术指标数据
        indicator_data = generate_mock_indicator_data(stock_code, stock_data)
        
        # 插入数据到数据库
        insert_data_to_database(stock_data, indicator_data)
    
    logger.info("模拟数据生成完成")

if __name__ == "__main__":
    main()