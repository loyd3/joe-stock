#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import os
import sys
import datetime
import pandas as pd
import numpy as np

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入项目模块
from joestock.core.stockfetch import fetch_stock_hist
from joestock.core.indicator.calculate_indicator import get_indicators
import joestock.lib.database as mdb
import joestock.core.tablestructure as tbs

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('import_historical_data.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def get_stock_codes():
    """获取需要导入数据的股票代码列表"""
    # 这里可以从数据库或配置文件中获取股票代码列表
    # 暂时使用一些示例股票代码
    return [
        '002969',  # 嘉美包装
        '603709',  # 中源家居
        '600343',  # 航天动力
        '002791',  # 坚朗五金
        '603986',  # 兆易创新
        '600519',  # 贵州茅台
        '000858',  # 五粮液
        '000001',  # 平安银行
        '600036',  # 招商银行
        '000002',  # 万科A
    ]

def import_stock_data(code, days=365):
    """导入单只股票的历史数据和技术指标"""
    try:
        logger.info(f"开始导入股票 {code} 的历史数据...")
        
        # 获取当前日期
        end_date = datetime.datetime.now()
        # 计算开始日期
        start_date = end_date - datetime.timedelta(days=days)
        
        # 格式化为字符串
        end_date_str = end_date.strftime("%Y%m%d")
        start_date_str = start_date.strftime("%Y%m%d")
        
        # 获取历史数据
        logger.info(f"获取股票 {code} 从 {start_date_str} 到 {end_date_str} 的历史数据...")
        
        # 使用fetch_stock_hist获取历史数据
        # data_base是一个元组，包含日期和股票代码
        data_base = (end_date, code)
        stock_data = fetch_stock_hist(data_base, date_start=start_date_str, is_cache=False)
        
        if stock_data is None or stock_data.empty:
            logger.error(f"未能获取股票 {code} 的历史数据")
            return False
        
        logger.info(f"成功获取股票 {code} 的 {len(stock_data)} 条历史数据")
        
        # 计算技术指标
        logger.info(f"计算股票 {code} 的技术指标...")
        stock_data_with_indicators = get_indicators(stock_data)
        
        if stock_data_with_indicators is None or stock_data_with_indicators.empty:
            logger.error(f"未能计算股票 {code} 的技术指标")
            return False
        
        logger.info(f"成功计算股票 {code} 的技术指标")
        
        # 连接数据库
        db = mdb.DB()
        
        # 保存到数据库
        logger.info(f"将股票 {code} 的数据保存到数据库...")
        
        # 保存到cn_stock_spot表
        spot_table = tbs.TABLE_CN_STOCK_SPOT
        spot_columns = list(spot_table['columns'].keys())
        
        # 确保数据包含所有必要的列
        spot_data = stock_data_with_indicators[[col for col in spot_columns if col in stock_data_with_indicators.columns]]
        
        # 如果缺少必要的列，跳过
        if len(spot_data.columns) < len(spot_columns) - 5:  # 允许缺少一些非必要列
            logger.error(f"股票 {code} 的数据缺少太多必要列")
            return False
        
        # 插入或更新数据到cn_stock_spot表
        spot_rows = spot_data.to_dict('records')
        for row in spot_rows:
            # 确保日期格式正确
            if isinstance(row.get('date'), datetime.datetime):
                row['date'] = row['date'].strftime("%Y-%m-%d")
            elif isinstance(row.get('date'), pd.Timestamp):
                row['date'] = row['date'].strftime("%Y-%m-%d")
            
            # 使用upsert方式插入或更新数据
            mdb.upsert_data(db, spot_table['name'], row, ['code', 'date'])
        
        logger.info(f"成功保存股票 {code} 的 {len(spot_rows)} 条K线数据到cn_stock_spot表")
        
        # 保存到cn_stock_indicators表
        indicators_table = tbs.TABLE_CN_STOCK_INDICATORS
        indicators_columns = list(indicators_table['columns'].keys())
        
        # 确保数据包含所有必要的列
        indicators_data = stock_data_with_indicators[[col for col in indicators_columns if col in stock_data_with_indicators.columns]]
        
        # 如果缺少必要的列，跳过
        if len(indicators_data.columns) < len(indicators_columns) - 10:  # 允许缺少一些非必要列
            logger.error(f"股票 {code} 的技术指标数据缺少太多必要列")
            return False
        
        # 插入或更新数据到cn_stock_indicators表
        indicators_rows = indicators_data.to_dict('records')
        for row in indicators_rows:
            # 确保日期格式正确
            if isinstance(row.get('date'), datetime.datetime):
                row['date'] = row['date'].strftime("%Y-%m-%d")
            elif isinstance(row.get('date'), pd.Timestamp):
                row['date'] = row['date'].strftime("%Y-%m-%d")
            
            # 使用upsert方式插入或更新数据
            mdb.upsert_data(db, indicators_table['name'], row, ['code', 'date'])
        
        logger.info(f"成功保存股票 {code} 的 {len(indicators_rows)} 条技术指标数据到cn_stock_indicators表")
        
        logger.info(f"股票 {code} 的数据导入完成！")
        return True
        
    except Exception as e:
        logger.error(f"导入股票 {code} 的数据时发生错误: {str(e)}", exc_info=True)
        return False

def main():
    """主函数"""
    logger.info("开始导入历史数据和技术指标...")
    
    # 获取股票代码列表
    stock_codes = get_stock_codes()
    
    # 导入每只股票的数据
    success_count = 0
    fail_count = 0
    
    for code in stock_codes:
        if import_stock_data(code):
            success_count += 1
        else:
            fail_count += 1
        
        # 每导入一只股票休息一下，避免请求过于频繁
        import time
        time.sleep(2)
    
    logger.info(f"历史数据导入完成！成功导入 {success_count} 只股票，失败 {fail_count} 只股票")

if __name__ == "__main__":
    main()