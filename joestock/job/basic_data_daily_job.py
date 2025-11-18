#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import logging
import os.path
import sys
import pandas as pd

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
import joestock.lib.run_template as runt
import joestock.core.tablestructure as tbs
import joestock.lib.database as mdb
import joestock.core.stockfetch as stf
from joestock.core.singleton_stock import stock_data

__author__ = 'myh '
__date__ = '2023/3/10 '


# 股票实时行情数据。
def save_nph_stock_spot_data(date, before=True):
    if before:
        return
    # 股票列表
    try:
        logging.info(f"开始获取股票实时行情数据，日期: {date}")
        data = stock_data(date).get_data()
        if data is None or len(data.index) == 0:
            logging.warning(f"股票实时行情数据为空，日期: {date}")
            return

        table_name = tbs.TABLE_CN_STOCK_SPOT['name']
        logging.info(f"准备插入数据到表 {table_name}，共 {len(data)} 行")
        
        # 删除老数据。
        if mdb.checkTableIsExist(table_name):
            del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
            mdb.executeSql(del_sql)
            cols_type = None
        else:
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_SPOT['columns'])

        result = mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
        if result:
            logging.info(f"成功插入 {len(data)} 行数据到表 {table_name}")
        else:
            logging.error(f"插入数据到表 {table_name} 失败")
            raise Exception(f"插入数据到表 {table_name} 失败")
    except Exception as e:
        error_msg = f"basic_data_daily_job.save_stock_spot_data处理异常：{str(e)}"
        logging.error(error_msg, exc_info=True)
        raise


# 基金实时行情数据。
def save_nph_etf_spot_data(date, before=True):
    if before:
        return
    # 股票列表
    try:
        logging.info(f"开始获取基金实时行情数据，日期: {date}")
        data = stf.fetch_etfs(date)
        if data is None or len(data.index) == 0:
            logging.warning(f"基金实时行情数据为空，日期: {date}")
            return

        table_name = tbs.TABLE_CN_ETF_SPOT['name']
        logging.info(f"准备插入数据到表 {table_name}，共 {len(data)} 行")
        
        # 删除老数据。
        if mdb.checkTableIsExist(table_name):
            del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
            mdb.executeSql(del_sql)
            cols_type = None
        else:
            cols_type = tbs.get_field_types(tbs.TABLE_CN_ETF_SPOT['columns'])

        result = mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
        if result:
            logging.info(f"成功插入 {len(data)} 行数据到表 {table_name}")
        else:
            logging.error(f"插入数据到表 {table_name} 失败")
            raise Exception(f"插入数据到表 {table_name} 失败")
    except Exception as e:
        error_msg = f"basic_data_daily_job.save_nph_etf_spot_data处理异常：{str(e)}"
        logging.error(error_msg, exc_info=True)
        raise



def main():
    runt.run_with_args(save_nph_stock_spot_data)
    runt.run_with_args(save_nph_etf_spot_data)


# main函数入口
if __name__ == '__main__':
    main()
