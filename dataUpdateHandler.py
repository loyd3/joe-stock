#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import subprocess
import joestock.web.base as webBase

__author__ = 'myh '
__date__ = '2023/3/10 '


# 手动触发数据更新
class ManualDataUpdateHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        update_type = self.get_argument("type", default="basic", strip=False)
        result = {"status": "success", "message": ""}
        
        try:
            if update_type == "basic":
                # 基础数据更新
                cmd = ["python3", "/data/joestock/joestock/job/basic_data_daily_job.py"]
                result["message"] = "基础数据更新已启动"
            elif update_type == "indicators":
                # 技术指标更新
                cmd = ["python3", "/data/joestock/joestock/job/indicators_data_daily_job.py"]
                result["message"] = "技术指标更新已启动"
            elif update_type == "strategy":
                # 策略数据更新
                cmd = ["python3", "/data/joestock/joestock/job/strategy_data_daily_job.py"]
                result["message"] = "策略数据更新已启动"
            elif update_type == "all":
                # 全部数据更新
                cmd = ["python3", "/data/joestock/joestock/job/execute_daily_job.py"]
                result["message"] = "全部数据更新已启动"
            else:
                result["status"] = "error"
                result["message"] = "无效的更新类型"
                self.write(result)
                return
            
            # 在后台执行更新任务
            subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            logging.info(f"手动触发数据更新: {update_type}")
            
        except Exception as e:
            result["status"] = "error"
            result["message"] = f"更新失败: {str(e)}"
            logging.error(f"手动数据更新失败: {e}")
        
        self.write(result)


# 数据更新状态查询
class DataUpdateStatusHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        try:
            # 查询数据库表的数据量
            from joestock.lib.torndb import Connection
            db = Connection(host='InStockDbService', database='instockdb', user='root', password='root')
            
            status = {}
            
            # 检查各表的数据量
            tables = [
                'cn_stock_spot',
                'cn_stock_indicators', 
                'cn_stock_pattern',
                'cn_stock_strategy_enter'
            ]
            
            for table in tables:
                try:
                    count_sql = f"SELECT COUNT(*) as count FROM {table}"
                    result = db.query(count_sql)
                    status[table] = result[0]['count'] if result else 0
                except:
                    status[table] = 0
            
            # 获取最新数据日期
            try:
                date_sql = "SELECT MAX(date) as latest_date FROM cn_stock_spot"
                result = db.query(date_sql)
                status['latest_date'] = result[0]['latest_date'] if result else None
            except:
                status['latest_date'] = None
                
            self.write(status)
            
        except Exception as e:
            self.write({"error": str(e)})
