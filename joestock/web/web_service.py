#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import logging
import os.path
import sys
from abc import ABC
import tornado.escape
from tornado import gen
import tornado.httpserver
import tornado.ioloop
import tornado.options

# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
log_path = os.path.join(cpath_current, 'log')
if not os.path.exists(log_path):
    os.makedirs(log_path)
logging.basicConfig(format='%(asctime)s %(message)s', filename=os.path.join(log_path, 'stock_web.log'))
logging.getLogger().setLevel(logging.ERROR)
import joestock.lib.torndb as torndb
import joestock.lib.database as mdb
import joestock.lib.version as version
import joestock.web.dataTableHandler as dataTableHandler
import joestock.web.dataIndicatorsHandler as dataIndicatorsHandler
import joestock.web.dataManagementHandler as dataManagementHandler
import joestock.web.base as webBase

__author__ = 'myh '
__date__ = '2023/3/10 '


class Application(tornado.web.Application):
    def __init__(self):
        handlers = [
            # 设置路由
            (r"/", HomeHandler),
            (r"/joestock/", HomeHandler),
            # 功能介绍页面
            (r"/joestock/introduction", IntroductionHandler),
            # 使用datatable 展示报表数据模块。
            (r"/joestock/api_data", dataTableHandler.GetStockDataHandler),
            (r"/joestock/api/data/simple", dataTableHandler.GetStockDataSimpleHandler),
            (r"/joestock/data", dataTableHandler.GetStockHtmlHandler),
            # 获得股票指标数据。
            (r"/joestock/data/indicators", dataIndicatorsHandler.GetDataIndicatorsHandler),
            # 加入关注
            (r"/joestock/control/attention", dataIndicatorsHandler.SaveCollectHandler),
            # 数据管理
            (r"/joestock/data/management", dataManagementHandler.DataManagementHandler),
            (r"/joestock/api/database/info", dataManagementHandler.GetDatabaseInfoHandler),
            (r"/joestock/api/table/data", dataManagementHandler.GetTableDataHandler),
            (r"/joestock/api/task/execute", dataManagementHandler.ExecuteTaskHandler),
            (r"/joestock/api/task/status", dataManagementHandler.GetTaskStatusHandler),
            (r"/joestock/api/data/latest", dataManagementHandler.GetLatestDataDateHandler),
            (r"/joestock/api/data/export", dataManagementHandler.ExportDataHandler),
            (r"/joestock/api/data/statistics", dataManagementHandler.GetStatisticsHandler),
        ]
        settings = dict(  # 配置
            template_path=os.path.join(os.path.dirname(__file__), "templates"),
            static_path=os.path.join(os.path.dirname(__file__), "static"),
            xsrf_cookies=False,  # True,
            # cookie加密
            cookie_secret="027bb1b670eddf0392cdda8709268a17b58b7",
            debug=True,
        )
        super(Application, self).__init__(handlers, **settings)
        # Have one global connection to the blog DB across all handlers
        self.db = torndb.Connection(**mdb.MYSQL_CONN_TORNDB)


# 首页handler。
class HomeHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        left_menu = webBase.GetLeftMenu(self.request.uri)
        left_menu_json = webBase.SerializeLeftMenu(left_menu)
        left_menu_json_str = tornado.escape.json_encode(left_menu_json).replace("'", "\\'")
        self.render("index.html",
                    stockVersion=version.__version__,
                    leftMenu=left_menu,
                    leftMenuJson=left_menu_json_str)


# 介绍页面handler。
class IntroductionHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        left_menu = webBase.GetLeftMenu(self.request.uri)
        left_menu_json = webBase.SerializeLeftMenu(left_menu)
        left_menu_json_str = tornado.escape.json_encode(left_menu_json).replace("'", "\\'")
        self.render("introduction.html",
                    stockVersion=version.__version__,
                    leftMenu=left_menu,
                    leftMenuJson=left_menu_json_str)


def main():
    # tornado.options.parse_command_line()
    tornado.options.options.logging = None

    http_server = tornado.httpserver.HTTPServer(Application())
    port = 9988
    http_server.listen(port)

    print(f"服务已启动，web地址 : http://localhost:{port}/")
    logging.error(f"服务已启动，web地址 : http://localhost:{port}/")

    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
