#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import joestock.core.stockfetch as stf
import joestock.core.kline.visualization as vis
import joestock.web.base as webBase
from joestock.lib.torndb import Connection

__author__ = 'joe '
__date__ = '2023/3/10 '


# 获得页面数据。
class GetDataIndicatorsHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        code = self.get_argument("code", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        comp_list = []
        indicators_data = None
        
        try:
            # 首先尝试从数据库获取技术指标数据
            db = Connection(host='InStockDbService', database='instockdb', user='root', password='root')
            sql = 'SELECT * FROM cn_stock_indicators WHERE code = %s AND date = %s'
            data = db.query(sql, code, date)
            
            if data:
                indicators_data = data[0]
                logging.info(f"从数据库获取到技术指标数据: {code}")
        except Exception as db_e:
            logging.warning(f"数据库查询失败: {db_e}")
        
        try:
            # 尝试获取股票历史数据生成K线图
            if code.startswith(('1', '5')):
                stock = stf.fetch_etf_hist((date, code))
            else:
                stock = stf.fetch_stock_hist((date, code))
            
            if stock is not None:
                pk = vis.get_plot_kline(code, stock, date, name)
                if pk is not None:
                    comp_list.append(pk)
            else:
                logging.warning(f"无法获取股票历史数据: {code}")
                
        except Exception as e:
            logging.error(f"dataIndicatorsHandler.GetDataIndicatorsHandler处理异常：{e}")                                                                       

        self.render("stock_indicators.html", comp_list=comp_list, indicators_data=indicators_data,
                    leftMenu=webBase.GetLeftMenu(self.request.uri))


# 关注股票。
class SaveCollectHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        import datetime
        import joestock.core.tablestructure as tbs
        code = self.get_argument("code", default=None, strip=False)
        otype = self.get_argument("otype", default=None, strip=False)
        try:
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            if otype == '1':
                sql = f"DELETE FROM `{table_name}` WHERE `code` = %s"
                self.db.query(sql,code)
            else:
                sql = f"INSERT INTO `{table_name}`(`datetime`, `code`) VALUE(%s, %s)"                                                                           
                self.db.query(sql,datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),code)                                                                
        except Exception as e:
            err = {"error": str(e)}
        self.write("{\"data\":[{}]}")
