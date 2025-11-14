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
import instock.lib.torndb as torndb
import instock.lib.database as mdb
import instock.lib.version as version
import instock.web.dataTableHandler as dataTableHandler
import instock.web.dataIndicatorsHandler as dataIndicatorsHandler
import instock.web.dataManagementHandler as dataManagementHandler
import instock.web.base as webBase

__author__ = 'myh '
__date__ = '2023/3/10 '


class Application(tornado.web.Application):
    def __init__(self):
        handlers = [
            # 设置路由
            (r"/", HomeHandler),
            (r"/instock/", HomeHandler),
            # 功能介绍页面
            (r"/instock/introduction", IntroductionHandler),
            # 使用datatable 展示报表数据模块。
            (r"/instock/api_data", dataTableHandler.GetStockDataHandler),
            (r"/instock/api/data/simple", dataTableHandler.GetStockDataSimpleHandler),
            (r"/instock/data", dataTableHandler.GetStockHtmlHandler),
            # 获得股票指标数据。
            (r"/instock/data/indicators", dataIndicatorsHandler.GetDataIndicatorsHandler),
            # 加入关注
            (r"/instock/control/attention", dataIndicatorsHandler.SaveCollectHandler),
            # 数据管理
            (r"/instock/data/management", dataManagementHandler.DataManagementHandler),
            (r"/instock/api/database/info", dataManagementHandler.GetDatabaseInfoHandler),
            (r"/instock/api/table/data", dataManagementHandler.GetTableDataHandler),
            (r"/instock/api/task/execute", dataManagementHandler.ExecuteTaskHandler),
            (r"/instock/api/task/status", dataManagementHandler.GetTaskStatusHandler),
            (r"/instock/api/data/latest", dataManagementHandler.GetLatestDataDateHandler),
            (r"/instock/api/data/export", dataManagementHandler.ExportDataHandler),
            (r"/instock/api/data/statistics", dataManagementHandler.GetStatisticsHandler),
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
