#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import time
import datetime
import concurrent.futures
import logging
import os.path
import sys

# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
log_path = os.path.join(cpath_current, 'log')
if not os.path.exists(log_path):
    os.makedirs(log_path)
logging.basicConfig(format='%(asctime)s %(message)s', filename=os.path.join(log_path, 'stock_execute_job.log'))
logging.getLogger().setLevel(logging.INFO)
import init_job as bj
import basic_data_daily_job as hdj
import basic_data_other_daily_job as hdtj
import indicators_data_daily_job as gdj
import strategy_data_daily_job as sdj
import backtest_data_daily_job as bdj
import klinepattern_data_daily_job as kdj

__author__ = 'myh '
__date__ = '2023/3/10 '


def main():
    start = time.time()
    _start = datetime.datetime.now()
    logging.info("######## 任务执行时间: %s #######" % _start.strftime("%Y-%m-%d %H:%M:%S.%f"))
    
    errors = []
    
    try:
        # 第1步创建数据库
        logging.info("开始执行：第1步 - 创建数据库")
        bj.main()
        logging.info("完成：第1步 - 创建数据库")
    except Exception as e:
        error_msg = f"第1步创建数据库失败: {str(e)}"
        logging.error(error_msg, exc_info=True)
        errors.append(error_msg)
    
    try:
        # 第2.1步创建股票基础数据表
        logging.info("开始执行：第2步 - 股票基础数据")
        hdj.main()
        logging.info("完成：第2步 - 股票基础数据")
    except Exception as e:
        error_msg = f"第2步股票基础数据失败: {str(e)}"
        logging.error(error_msg, exc_info=True)
        errors.append(error_msg)
    
    # 并发执行的任务
    concurrent_tasks = [
        ("第3.1步 - 股票其它基础数据", hdtj.main),
        ("第3.2步 - 股票指标数据", gdj.main),
        ("第4步 - 股票k线形态", kdj.main),
        ("第5步 - 股票策略数据", sdj.main),
    ]
    
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {}
        for task_name, task_func in concurrent_tasks:
            logging.info(f"开始执行：{task_name}")
            future = executor.submit(task_func)
            futures[future] = task_name
        
        # 等待所有并发任务完成
        for future in concurrent.futures.as_completed(futures):
            task_name = futures[future]
            try:
                future.result()
                logging.info(f"完成：{task_name}")
            except Exception as e:
                error_msg = f"{task_name}失败: {str(e)}"
                logging.error(error_msg, exc_info=True)
                errors.append(error_msg)
    
    try:
        # 第6步创建股票回测
        logging.info("开始执行：第6步 - 股票回测")
        bdj.main()
        logging.info("完成：第6步 - 股票回测")
    except Exception as e:
        error_msg = f"第6步股票回测失败: {str(e)}"
        logging.error(error_msg, exc_info=True)
        errors.append(error_msg)
    
    elapsed_time = time.time() - start
    if errors:
        logging.error(f"######## 任务执行完成（有错误）, 使用时间: {elapsed_time:.2f} 秒 #######")
        logging.error(f"错误列表: {errors}")
        # 抛出异常，让调用者知道有错误
        raise Exception(f"任务执行完成，但有 {len(errors)} 个步骤失败: {'; '.join(errors)}")
    else:
        logging.info(f"######## 完成任务, 使用时间: {elapsed_time:.2f} 秒 #######")


# main函数入口
if __name__ == '__main__':
    main()
