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
        
        # 参数验证
        if not code:
            status = "error"
            message = "代码参数不能为空"
            if output_format == "json" or "application/json" in (self.request.headers.get("Accept", "") or ""):
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(tornado.escape.json_encode({
                    "status": "error",
                    "message": message
                }))
                return
            self.render("stock_indicators.html", comp_list=[],
                        leftMenu=webBase.GetLeftMenu(self.request.uri))
            return
        
        try:
            # 设置较长的超时时间，因为数据获取和图形生成可能需要较长时间
            logging.info(f"开始处理指标请求: code={code}, date={date}, name={name}")
            
            # 使用线程池执行耗时操作，避免阻塞事件循环
            from concurrent.futures import ThreadPoolExecutor
            from tornado.ioloop import IOLoop
            
            # 如果没有 executor，创建一个
            if not hasattr(GetDataIndicatorsHandler, '_executor'):
                GetDataIndicatorsHandler._executor = ThreadPoolExecutor(max_workers=4)
            
            # 获取股票数据（在线程池中执行）
            if code.startswith(('1', '5')):
                stock = yield IOLoop.current().run_in_executor(
                    GetDataIndicatorsHandler._executor,
                    stf.fetch_etf_hist,
                    (date, code)
                )
            else:
                stock = yield IOLoop.current().run_in_executor(
                    GetDataIndicatorsHandler._executor,
                    stf.fetch_stock_hist,
                    (date, code)
                )
            
            if stock is None:
                status = "error"
                message = "未找到对应数据"
            else:
                # 生成图形（在线程池中执行）
                logging.info(f"开始生成图形: code={code}")
                pk = yield IOLoop.current().run_in_executor(
                    GetDataIndicatorsHandler._executor,
                    vis.get_plot_kline,
                    code, stock, date, name
                )
                if pk is None:
                    status = "error"
                    message = "无法生成图形"
                else:
                    comp_list.append(pk)
                    logging.info(f"图形生成成功: code={code}")

        except Exception as e:
            logging.error(f"dataIndicatorsHandler.GetDataIndicatorsHandler处理异常：{e}", exc_info=True)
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
