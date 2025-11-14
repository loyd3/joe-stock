#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import tornado.escape
import joestock.core.stockfetch as stf
import joestock.core.kline.visualization as vis
import joestock.web.base as webBase

__author__ = 'myh '
__date__ = '2023/3/10 '


# 获得页面数据。
class GetDataIndicatorsHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        code = self.get_argument("code", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        output_format = self.get_argument("format", default=None, strip=False)
        comp_list = []
        status = "success"
        message = None
        try:
            if code.startswith(('1', '5')):
                stock = stf.fetch_etf_hist((date, code))
            else:
                stock = stf.fetch_stock_hist((date, code))
            if stock is None:
                status = "error"
                message = "未找到对应数据"
            else:
                pk = vis.get_plot_kline(code, stock, date, name)
                if pk is None:
                    status = "error"
                    message = "无法生成图形"
                else:
                    comp_list.append(pk)

        except Exception as e:
            logging.error(f"dataIndicatorsHandler.GetDataIndicatorsHandler处理异常：{e}")
            status = "error"
            message = str(e)

        if output_format == "json" or "application/json" in (self.request.headers.get("Accept", "") or ""):
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            if status == "success":
                self.write(tornado.escape.json_encode({
                    "status": "success",
                    "components": comp_list,
                    "code": code,
                    "date": date,
                    "name": name
                }))
            else:
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": message or "加载失败"
                }))
            return

        self.render("stock_indicators.html", comp_list=comp_list,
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
                sql = f"DELETE FROM `{table_name}` WHERE `code` = '{code}'"
            else:
                sql = f"INSERT INTO `{table_name}`(`datetime`, `code`) VALUE('{datetime.datetime.now()}','{code}')"
            self.db.query(sql)
        except Exception as e:
            err = {"error": str(e)}
            logging.info(err)
            self.write(err)
            return
        self.write("{\"data\":[{}]}")
