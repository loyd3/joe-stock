#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""
策略选股数据作业（带 Supermemory 支持）
在原有策略选股基础上，添加 Supermemory 存储功能
"""

import logging
import concurrent.futures
import pandas as pd
import os.path
import sys

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
import joestock.lib.run_template as runt
import joestock.core.tablestructure as tbs
import joestock.lib.database as mdb
from joestock.core.singleton_stock import stock_hist_data
from joestock.core.stockfetch import fetch_stock_top_entity_data

__author__ = 'joe '
__date__ = '2023/3/10 '


def prepare(date, strategy):
    """准备策略数据（带 Supermemory 支持）"""
    try:
        stocks_data = stock_hist_data(date=date).get_data()
        if stocks_data is None:
            return
        table_name = strategy['name']
        strategy_func = strategy['func']
        results = run_check(strategy_func, table_name, stocks_data, date)
        if results is None:
            return

        # 删除老数据
        if mdb.checkTableIsExist(table_name):
            del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
            mdb.executeSql(del_sql)
            cols_type = None
        else:
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_STRATEGIES[0]['columns'])

        data = pd.DataFrame(results)
        columns = tuple(tbs.TABLE_CN_STOCK_FOREIGN_KEY['columns'])
        data.columns = columns
        _columns_backtest = tuple(tbs.TABLE_CN_STOCK_BACKTEST_DATA['columns'])
        data = pd.concat([data, pd.DataFrame(columns=_columns_backtest)])
        # 单例，时间段循环必须改时间
        date_str = date.strftime("%Y-%m-%d")
        if date.strftime("%Y-%m-%d") != data.iloc[0]['date']:
            data['date'] = date_str
        
        # 保存到数据库
        mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
        
        # 尝试保存到 Supermemory
        try:
            from joestock.lib.storage.supermemory_integration_helper import save_stock_data_with_supermemory
            from joestock.lib.storage.supermemory_config import SupermemoryConfig
            
            if SupermemoryConfig.should_save_strategy():
                # 按股票代码分组保存策略结果
                for _, row in data.iterrows():
                    code = row.get('code', '')
                    if code:
                        strategy_result = {
                            "strategy_name": table_name,
                            "date": date_str,
                            "signal": "买入",  # 策略选出的股票默认是买入信号
                            "confidence": 1.0,
                            "reason": f"符合 {table_name} 策略条件"
                        }
                        
                        # 保存策略结果到 Supermemory
                        save_stock_data_with_supermemory(
                            code=code,
                            data=strategy_result,
                            data_type="strategy",
                            strategy_name=table_name,
                            date=date_str
                        )
                
                logging.info(f"✅ 策略结果已保存到 Supermemory: {table_name}, {len(data)} 条")
        except Exception as sm_error:
            logging.debug(f"保存策略结果到 Supermemory 失败（非关键）: {sm_error}")

    except Exception as e:
        logging.error(f"strategy_data_daily_job.prepare处理异常：{strategy}策略{e}")


def run_check(strategy_fun, table_name, stocks, date, workers=40):
    """运行策略检查"""
    is_check_high_tight = False
    if strategy_fun.__name__ == 'check_high_tight':
        stock_tops = fetch_stock_top_entity_data(date)
        if stock_tops is not None:
            is_check_high_tight = True
    data = []
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            if is_check_high_tight:
                future_to_data = {executor.submit(strategy_fun, k, stocks[k], date=date, istop=(k[1] in stock_tops)): k for k in stocks}
            else:
                future_to_data = {executor.submit(strategy_fun, k, stocks[k], date=date): k for k in stocks}
            for future in concurrent.futures.as_completed(future_to_data):
                stock = future_to_data[future]
                try:
                    if future.result():
                        data.append(stock)
                except Exception as e:
                    logging.error(f"strategy_data_daily_job.run_check处理异常：{stock[1]}代码{e}策略{table_name}")
    except Exception as e:
        logging.error(f"strategy_data_daily_job.run_check处理异常：{e}策略{table_name}")
    if not data:
        return None
    else:
        return data


def main():
    """主函数"""
    # 使用方法传递
    with concurrent.futures.ThreadPoolExecutor() as executor:
        for strategy in tbs.TABLE_CN_STOCK_STRATEGIES:
            executor.submit(runt.run_with_args, prepare, strategy)


# main函数入口
if __name__ == '__main__':
    main()
