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
import threading
import subprocess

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
import joestock.web.aiAnalysisHandler as aiAnalysisHandler
import joestock.web.aiConfigHandler as aiConfigHandler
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
            # 文件不存在，抛出 404 错误，让 Tornado 处理
            raise tornado.web.HTTPError(404)
        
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
        
        # 文档路径
        docs_path = os.path.join(cpath, "docs")
        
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
            # 文档文件处理
            (r"/docs/(.*)", DocsHandler, {
                "path": docs_path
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
            (r"/joestock/api/favorites", dataIndicatorsHandler.GetFavoritesHandler),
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
            # AI 分析 API
            (r"/joestock/api/ai/analysis", aiAnalysisHandler.AIAnalysisHandler),
            (r"/joestock/api/ai/save", aiAnalysisHandler.SaveAIAnalysisHandler),
            (r"/joestock/api/ai/status", aiAnalysisHandler.GetAIAnalysisStatusHandler),
            # AI 配置管理
            (r"/joestock/ai/config", aiConfigHandler.AIConfigHandler),
            (r"/joestock/api/ai/config/list", aiConfigHandler.GetAIConfigListHandler),
            (r"/joestock/api/ai/config", aiConfigHandler.GetAIConfigHandler),
            (r"/joestock/api/ai/config/save", aiConfigHandler.SaveAIConfigHandler),
            (r"/joestock/api/ai/config/delete", aiConfigHandler.DeleteAIConfigHandler),
            (r"/joestock/api/ai/config/categories", aiConfigHandler.GetAIConfigCategoriesHandler),
            (r"/joestock/api/ai/config/by-category", aiConfigHandler.GetAIConfigByCategoryHandler),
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
        
        # 检查是否是静态资源请求或 API 请求，如果是则抛出 404 错误
        # 这些请求应该被其他 handler 处理，如果到达这里说明路由配置有问题
        if path.startswith('/static/') or path.startswith('/joestock/api/') or path.startswith('/joestock/assets/'):
            # 记录被 HomeHandler 拦截的静态资源请求
            logging.error(f"HomeHandler intercepted static resource: path={path}")
            # 抛出 404 错误，让 Tornado 的标准错误处理机制处理
            raise tornado.web.HTTPError(404)
        
        left_menu = webBase.GetLeftMenu(self.request.uri)
        self.render("index.html",
                    stockVersion=version.__version__,
                    leftMenu=left_menu)


# 文档处理器
class DocsHandler(tornado.web.StaticFileHandler):
    """处理文档文件的请求，支持 markdown 文件"""
    
    def initialize(self, path, default_filename=None):
        """初始化文档处理器"""
        super().initialize(path, default_filename)
        self.docs_path = path
        logging.error(f"DocsHandler initialized: path={path}")
    
    def get_content_type(self):
        """根据文件扩展名返回正确的 MIME 类型"""
        path = self.absolute_path or self.path
        if path:
            if path.endswith('.md') or path.endswith('.markdown'):
                return 'text/markdown; charset=utf-8'
            elif path.endswith('.html') or path.endswith('.htm'):
                return 'text/html; charset=utf-8'
            elif path.endswith('.txt'):
                return 'text/plain; charset=utf-8'
        return super().get_content_type()
    
    @gen.coroutine
    def get(self, path, include_body=True):
        """处理文档文件请求"""
        # 清理路径
        clean_path = path.split('?')[0].split('#')[0]
        
        # 安全检查：防止路径遍历攻击
        if '..' in clean_path:
            logging.error(f"Path traversal attempt detected: {clean_path}")
            raise tornado.web.HTTPError(403, "Forbidden")
        
        # 获取绝对路径
        abs_path = self.get_absolute_path(self.docs_path, clean_path)
        
        # 检查文件是否存在
        if not abs_path or not os.path.exists(abs_path) or not os.path.isfile(abs_path):
            logging.error(f"Document not found: {clean_path}, abs_path={abs_path}")
            raise tornado.web.HTTPError(404, "Document not found")
        
        # 确保文件在文档目录内（防止路径遍历）
        try:
            abs_path = os.path.abspath(abs_path)
            docs_abs = os.path.abspath(self.docs_path)
            # 规范化路径，确保比较准确
            abs_path_norm = os.path.normpath(abs_path)
            docs_abs_norm = os.path.normpath(docs_abs)
            if not abs_path_norm.startswith(docs_abs_norm):
                logging.error(f"Path outside docs directory: {abs_path_norm}, docs_dir={docs_abs_norm}")
                raise tornado.web.HTTPError(403, "Forbidden")
        except Exception as e:
            logging.error(f"Path validation error: {e}")
            raise tornado.web.HTTPError(403, "Forbidden")
        
        # 设置正确的 MIME 类型
        if clean_path.endswith('.md') or clean_path.endswith('.markdown'):
            self.set_header('Content-Type', 'text/markdown; charset=utf-8')
        elif clean_path.endswith('.html') or clean_path.endswith('.htm'):
            self.set_header('Content-Type', 'text/html; charset=utf-8')
        elif clean_path.endswith('.txt'):
            self.set_header('Content-Type', 'text/plain; charset=utf-8')
        
        # 调用父类方法
        yield super().get(clean_path, include_body)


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


def _start_data_fetch_job():
    """在后台线程中启动数据获取任务"""
    try:
        # 延迟5秒后执行，确保服务完全启动
        import time
        time.sleep(5)
        
        script_path = os.path.join(cpath, "joestock", "job", "execute_daily_job.py")
        logging.info(f"项目启动：开始执行数据获取任务: {script_path}")
        
        # 在后台执行任务，不阻塞主线程
        process = subprocess.Popen(
            [sys.executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=os.path.join(cpath, "joestock", "job"),
            text=True,
            encoding='utf-8',
            errors='replace'  # 遇到无法解码的字符时替换为占位符，避免崩溃
        )
        
        # 不等待进程完成，让它后台运行
        logging.info(f"数据获取任务已在后台启动，进程ID: {process.pid}")
    except Exception as e:
        logging.error(f"启动数据获取任务失败: {e}", exc_info=True)


def main():
    # tornado.options.parse_command_line()
    tornado.options.options.logging = None

    http_server = tornado.httpserver.HTTPServer(Application())
    port = 9988
    http_server.listen(port)

    print(f"服务已启动，web地址 : http://localhost:{port}/")
    logging.error(f"服务已启动，web地址 : http://localhost:{port}/")
    
    # 在后台线程中启动数据获取任务
    data_fetch_thread = threading.Thread(target=_start_data_fetch_job, daemon=True)
    data_fetch_thread.start()
    logging.info("数据获取任务线程已启动")

    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
