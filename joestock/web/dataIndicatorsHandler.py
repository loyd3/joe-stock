#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from abc import ABC
from tornado import gen
import logging
import json
import tornado.escape
import joestock.core.stockfetch as stf
import joestock.core.kline.visualization as vis
import joestock.web.base as webBase
import pandas as pd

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
            logging.info(f"开始获取股票数据: code={code}, date={date}, 类型={'ETF' if code.startswith(('1', '5')) else '股票'}")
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
            
            # 详细记录数据获取结果
            if stock is None:
                logging.warning(f"数据获取返回 None: code={code}, date={date}")
            elif hasattr(stock, 'empty') and stock.empty:
                logging.warning(f"数据获取返回空 DataFrame: code={code}, date={date}")
            else:
                logging.info(f"数据获取成功: code={code}, 数据行数={len(stock.index) if hasattr(stock, 'index') else 'N/A'}, 列数={len(stock.columns) if hasattr(stock, 'columns') else 'N/A'}")
                if hasattr(stock, 'columns'):
                    logging.debug(f"数据列名: {list(stock.columns)}")
                if hasattr(stock, 'index') and len(stock.index) > 0:
                    logging.debug(f"数据日期范围: 最早={stock.index[0] if hasattr(stock, 'index') else 'N/A'}, 最晚={stock.index[-1] if hasattr(stock, 'index') else 'N/A'}")
            
            if stock is None or (hasattr(stock, 'empty') and stock.empty):
                status = "error"
                message = f"未找到股票代码 {code} 的数据"
                if date:
                    message += f"（日期：{date}）"
                message += "，请检查代码是否正确或尝试其他日期"
                logging.warning(f"未找到数据: code={code}, date={date}")
            else:
                # 获取指标数据（在线程池中执行）
                logging.info(f"开始获取指标数据: code={code}, 数据行数={len(stock.index) if hasattr(stock, 'index') else 'N/A'}")
                indicator_data = yield IOLoop.current().run_in_executor(
                    GetDataIndicatorsHandler._executor,
                    vis.get_indicator_data,
                    code, stock, date, name
                )
                
                # 详细记录数据获取结果
                if indicator_data is None:
                    logging.warning(f"get_indicator_data 返回 None: code={code}")
                    status = "error"
                    message = "数据获取成功，但无法生成指标数据，请稍后重试"
                elif not isinstance(indicator_data, dict):
                    logging.error(f"get_indicator_data 返回的数据类型错误: {type(indicator_data)}, 期望 dict")
                    status = "error"
                    message = "数据生成失败：返回数据格式错误"
                elif 'kline' not in indicator_data or 'dates' not in indicator_data:
                    logging.error(f"get_indicator_data 返回的数据缺少必要字段: {indicator_data.keys() if isinstance(indicator_data, dict) else 'N/A'}")
                    status = "error"
                    message = "数据生成失败：返回数据缺少必要字段"
                else:
                    comp_list.append(indicator_data)
                    logging.info(f"指标数据生成成功: code={code}, 数据点数量={len(indicator_data.get('dates', []))}, 指标数量={len(indicator_data.get('indicators', []))}")

        except Exception as e:
            logging.error(f"dataIndicatorsHandler.GetDataIndicatorsHandler处理异常：{e}", exc_info=True)
            status = "error"
            message = f"处理请求时发生错误：{str(e)}"
            # 如果是常见错误，提供更友好的提示
            error_str = str(e).lower()
            if 'timeout' in error_str or 'timed out' in error_str:
                message = "请求超时，请稍后重试"
            elif 'connection' in error_str or 'network' in error_str:
                message = "网络连接错误，请检查网络连接"
            elif 'not found' in error_str or '不存在' in error_str:
                message = f"未找到股票代码 {code} 的数据，请检查代码是否正确"

        if output_format == "json" or "application/json" in (self.request.headers.get("Accept", "") or ""):
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            if status == "success":
                # 记录返回的数据结构信息
                logging.info(f"返回成功响应: code={code}, data数量={len(comp_list)}")
                if comp_list:
                    for i, data in enumerate(comp_list):
                        logging.debug(f"Data {i}: 数据点数量={len(data.get('dates', []))}, 指标数量={len(data.get('indicators', []))}")
                
                response_data = {
                    "status": "success",
                    "data": comp_list[0] if comp_list else None,
                    "code": code,
                    "date": date,
                    "name": name
                }
                try:
                    json_response = json.dumps(response_data, ensure_ascii=False, default=str)
                    logging.debug(f"JSON响应长度: {len(json_response)}")
                    self.write(json_response)
                except Exception as e:
                    logging.error(f"JSON序列化失败: {e}", exc_info=True)
                    self.write(json.dumps({
                        "status": "error",
                        "message": f"数据序列化失败: {str(e)}"
                    }, ensure_ascii=False))
            else:
                logging.warning(f"返回错误响应: code={code}, message={message}")
                self.write(json.dumps({
                    "status": "error",
                    "message": message or "加载失败"
                }, ensure_ascii=False))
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
