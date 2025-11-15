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
import tornado.web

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


# 自定义静态文件处理器，确保正确的 MIME 类型
class CustomStaticFileHandler(tornado.web.StaticFileHandler):
    def initialize(self, path, default_filename=None):
        """初始化静态文件处理器"""
        super().initialize(path, default_filename)
        logging.error(f"CustomStaticFileHandler initialized: path={path}, default_filename={default_filename}")
    
    def get_content_type(self):
        """重写 get_content_type 方法以确保 JavaScript 文件使用正确的 MIME 类型"""
        # 获取文件路径
        path = self.absolute_path or self.path
        if path:
            if path.endswith('.js') or path.endswith('.mjs'):
                return 'application/javascript; charset=utf-8'
            elif path.endswith('.css'):
                return 'text/css; charset=utf-8'
        # 调用父类方法获取默认 MIME 类型
        return super().get_content_type()
    
    @gen.coroutine
    def get(self, path, include_body=True):
        """重写 get 方法以确保文件不存在时返回正确的错误响应"""
        # 清理路径，移除可能的查询参数和片段
        clean_path = path.split('?')[0].split('#')[0]
        
        # 获取绝对路径
        abs_path = self.get_absolute_path(self.root, clean_path)
        
        # 检查文件是否存在
        file_exists = abs_path and os.path.exists(abs_path) and os.path.isfile(abs_path)
        
        # 记录所有请求用于调试（特别是 dashboard.js）
        if 'dashboard' in clean_path.lower():
            logging.error(f"Dashboard file request: request_path={self.request.path}, handler_path={path}, clean_path={clean_path}, abs_path={abs_path}, root={self.root}, exists={file_exists}")
        else:
            logging.error(f"Static file request: request_path={self.request.path}, handler_path={path}, clean_path={clean_path}, abs_path={abs_path}, root={self.root}, exists={file_exists}")
        
        if not file_exists:
            # 文件不存在，返回 404，但使用正确的 MIME 类型
            self.set_status(404)
            # 根据请求的文件类型设置正确的 Content-Type
            if clean_path.endswith('.js') or clean_path.endswith('.mjs'):
                self.set_header('Content-Type', 'application/javascript; charset=utf-8')
                self.write('// 404: File not found')
            elif clean_path.endswith('.css'):
                self.set_header('Content-Type', 'text/css; charset=utf-8')
                self.write('/* 404: File not found */')
            else:
                self.set_header('Content-Type', 'text/plain; charset=utf-8')
                self.write('404: File not found')
            self.finish()
            return
        
        # 文件存在，确保设置正确的 MIME 类型
        if clean_path.endswith('.js') or clean_path.endswith('.mjs'):
            self.set_header('Content-Type', 'application/javascript; charset=utf-8')
        elif clean_path.endswith('.css'):
            self.set_header('Content-Type', 'text/css; charset=utf-8')
        
        # 调用父类方法
        yield super().get(clean_path, include_body)


class Application(tornado.web.Application):
    def __init__(self):
        static_path = os.path.join(os.path.dirname(__file__), "static")
        dist_assets_path = os.path.join(static_path, "dist", "assets")
        # 打印路径用于调试
        logging.error(f"Static paths configured: dist_assets_path={dist_assets_path}, static_path={static_path}")
        logging.error(f"Dist assets path exists: {os.path.exists(dist_assets_path)}")
        if os.path.exists(dist_assets_path):
            logging.error(f"Files in dist_assets_path: {os.listdir(dist_assets_path)[:10]}")
        
        handlers = [
            # Vite 编译后的资源文件 - 必须放在最前面
            # 处理 /joestock/assets/ 路径（Vite base: '/joestock/'）
            (r"/joestock/assets/(.*)", CustomStaticFileHandler, {
                "path": dist_assets_path,
                "default_filename": "index.html"
            }),
            # 静态文件处理 - 确保正确设置 MIME 类型
            (r"/static/(.*)", CustomStaticFileHandler, {
                "path": static_path,
                "default_filename": "index.html"
            }),
            # 设置路由
            (r"/", HomeHandler),
            (r"/joestock/", HomeHandler),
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
            # 菜单数据 API
            (r"/joestock/api/menu", MenuHandler),
            # SPA 前端路由通配 - 必须放在最后，处理所有前端路由
            (r"/joestock/.*", HomeHandler),
        ]
        settings = dict(  # 配置
            template_path=os.path.join(os.path.dirname(__file__), "templates"),
            static_path=static_path,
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
        # 记录所有到达 HomeHandler 的请求
        path = self.request.path
        logging.error(f"HomeHandler called: path={path}, method={self.request.method}")
        
        # 检查是否是静态资源请求或 API 请求，如果是则返回 404（使用正确的 MIME 类型）
        if path.startswith('/static/') or path.startswith('/joestock/api/') or path.startswith('/joestock/assets/'):
            # 记录被 HomeHandler 拦截的静态资源请求
            logging.error(f"HomeHandler intercepted static resource: path={path}")
            self.set_status(404)
            # 如果是 JavaScript 文件请求，返回正确的 MIME 类型
            if path.endswith('.js') or path.endswith('.mjs'):
                self.set_header('Content-Type', 'application/javascript; charset=utf-8')
                self.write('// 404: File not found')
            elif path.endswith('.css'):
                self.set_header('Content-Type', 'text/css; charset=utf-8')
                self.write('/* 404: File not found */')
            else:
                self.set_header('Content-Type', 'text/plain; charset=utf-8')
                self.write('404: File not found')
            self.finish()
            return
        
        left_menu = webBase.GetLeftMenu(self.request.uri)
        self.render("index.html",
                    stockVersion=version.__version__,
                    leftMenu=left_menu)


# 菜单数据 API handler
class MenuHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        """提供菜单数据的 API 端点"""
        try:
            left_menu = webBase.GetLeftMenu(self.request.uri)
            left_menu_json = webBase.SerializeLeftMenu(left_menu)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'success',
                'data': left_menu_json
            }))
        except Exception as e:
            logging.error(f"MenuHandler处理异常：{e}")
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e),
                'data': []
            }))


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
