#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import json
from abc import ABC
from decimal import Decimal
from tornado import gen
# import logging
import datetime
import tornado.escape
import joestock.lib.version as version
import joestock.lib.trade_time as trd
import joestock.core.singleton_stock_web_module_data as sswmd
import joestock.web.base as webBase
import joestock.core.stockfetch as stf

__author__ = 'joe '
__date__ = '2023/3/10 '


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(obj, Decimal):
            # 将 Decimal 转换为 float，保留精度
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


# 获得页面数据。
class GetStockHtmlHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        name = self.get_argument("table_name", default=None, strip=False)
        web_module_data = sswmd.stock_web_module_data().get_data(name)
        run_date, run_date_nph = trd.get_trade_date_last()
        if web_module_data.is_realtime:
            date_now_str = run_date_nph.strftime("%Y-%m-%d")
        else:
            date_now_str = run_date.strftime("%Y-%m-%d")

        left_menu = webBase.GetLeftMenu(self.request.uri)
        self.render("stock_web.html", web_module_data=web_module_data, date_now=date_now_str,
                    stockVersion=version.__version__,
                    leftMenu=left_menu)


# 获得股票数据内容。
class GetStockDataHandler(webBase.BaseHandler, ABC):
    def get(self):
        # 获得分页参数。
        start_param = self.get_argument("start", default=0, strip=False)
        length_param = self.get_argument("length", default=10, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        web_module_data = sswmd.stock_web_module_data().get_data(name)
        # https://datatables.net/manual/server-side
        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        order_by_column = []
        order_by_dir = []
        # 支持多排序。使用shift+鼠标左键。
        for item, val in self.request.arguments.items():
            if str(item).startswith("order[") and str(item).endswith("[column]"):
                order_by_column.append(int(val[0]))
            if str(item).startswith("order[") and str(item).endswith("[dir]"):
                order_by_dir.append(val[0].decode("utf-8"))  # bytes转换字符串

        search_by_column = []
        search_by_data = []

        # 返回search字段。
        for item, val in self.request.arguments.items():
            if str(item).startswith("columns[") and str(item).endswith("[search][value]"):
                str_idx = item.replace("columns[", "").replace("][search][value]", "")
                int_idx = int(str_idx)
                # 找到字符串
                str_val = val[0].decode("utf-8")
                if str_val != "":  # 字符串。
                    search_by_column.append(web_module_data.columns[int_idx])
                    search_by_data.append(val[0].decode("utf-8"))  # bytes转换字符串

        # 打印日志。
        search_sql = ""
        search_idx = 0
        isHasDate = False
        for item in search_by_column:
            val = search_by_data[search_idx]
            # 查询sql
            if search_idx == 0:
                if item == 'date':
                    search_sql = f" WHERE `{item}` = '{val}'"
                    isHasDate = True
                else:
                    search_sql = f" WHERE `{item}` like '%%{val}%%'"
            else:
                if item == 'date':
                    search_sql = f"{search_sql} AND `{item}` == '{val}'"
                    isHasDate = True
                else:
                    search_sql = f"{search_sql} AND `{item}` like '%%{val}%%'"
            search_idx = search_idx + 1

        # 如果没有在搜索条件中指定日期，且没有传入date参数，则默认使用最后一个交易日
        if not isHasDate:
            if date is not None:
                # 使用传入的日期
                if search_idx == 0:
                    search_sql = f" WHERE `date` = '{date}'"
                else:
                    search_sql = f"{search_sql} AND `date` = '{date}'"
            else:
                # 默认使用最后一个交易日
                run_date, run_date_nph = trd.get_trade_date_last()
                # 根据是否实时数据决定使用哪个日期
                if web_module_data.is_realtime:
                    default_date = run_date_nph.strftime("%Y-%m-%d")
                else:
                    default_date = run_date.strftime("%Y-%m-%d")
                
                if search_idx == 0:
                    search_sql = f" WHERE `date` = '{default_date}'"
                else:
                    search_sql = f"{search_sql} AND `date` = '{default_date}'"

        order_by_sql = ""
        # 增加排序。
        if len(order_by_column) != 0 and len(order_by_dir) != 0:
            order_by_sql = " ORDER BY "
            idx = 0
            for key in order_by_column:
                # 找到排序字段和dir。
                col_tmp = web_module_data.columns[key]
                dir_tmp = order_by_dir[idx]
                if idx != 0:
                    order_by_sql = f"{order_by_sql} ,`{col_tmp}` {dir_tmp}"
                else:
                    order_by_sql = f"{order_by_sql} `{col_tmp}` {dir_tmp}"
                idx += 1

        if order_by_sql == "":
            if web_module_data.order_by is not None:
                order_by_sql = f" ORDER BY {web_module_data.order_by}"

        # 查询数据库。
        limit_sql = ""
        if int(length_param) > 0:
            limit_sql = " LIMIT %s , %s " % (start_param, length_param)
        order_columns = ""
        if web_module_data.order_columns is not None:
            order_columns = f",{web_module_data.order_columns}"
        sql = f"SELECT *{order_columns} FROM `{web_module_data.table_name}`{search_sql}{order_by_sql}{limit_sql}"
        count_sql = f"SELECT count(1) as num FROM `{web_module_data.table_name}`{search_sql}"

        stock_web_list = self.db.query(sql)
        stock_web_size = self.db.query(count_sql)

        obj = {
            "recordsTotal": stock_web_size[0]["num"],
            "recordsFiltered": stock_web_size[0]["num"],
            "data": stock_web_list
        }
        self.write(json.dumps(obj, cls=MyEncoder))


class GetStockDataSimpleHandler(webBase.BaseHandler, ABC):
    def get(self):
        source = self.get_argument("source", default=None, strip=False)
        name = self.get_argument("table_name", default=None, strip=False)
        if name is None:
            name = self.get_argument("name", default=None, strip=False)
        if name is None:
            self.write(json.dumps({"status": "error", "message": "table_name 参数不能为空"}))
            return

        try:
            web_module_data = sswmd.stock_web_module_data().get_data(name)
        except KeyError:
            self.write(json.dumps({"status": "error", "message": f"未找到表 {name}"}))
            return

        # 如果请求的是实时行情来源（如东方财富/Tushare），优先从数据源获取
        if web_module_data.table_name == 'cn_stock_spot' and source == 'live':
            try:
                code = self.get_argument('code', default=None, strip=False)
                if not code:
                    self.write(json.dumps({"status": "error", "message": "参数 code 不能为空（source=live 时）"}))
                    return
                # fetch_stocks 返回 pandas.DataFrame
                df = stf.fetch_stocks(date=None)
                if df is None or df.empty:
                    self.write(json.dumps({"status": "error", "message": "未能获取实时行情数据"}))
                    return
                # 支持 code 精确匹配
                rows = df[df['code'] == code]
                if rows.empty:
                    # 也尝试用 symbol 字段匹配
                    if 'symbol' in df.columns:
                        rows = df[df['symbol'] == code]
                if rows.empty:
                    self.write(json.dumps({"status": "error", "message": f"未找到代码 {code} 的实时行情"}))
                    return
                # 取最后一行
                row = rows.iloc[-1].to_dict()
                result = {
                    "status": "success",
                    "tableName": web_module_data.table_name,
                    "displayName": web_module_data.name,
                    "columns": list(web_module_data.columns),
                    "columnNames": list(web_module_data.column_names),
                    "data": [row],
                    "total": 1,
                    "page": 1,
                    "pageSize": 1
                }
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps(result, cls=MyEncoder))
                return
            except Exception as e:
                self.write(json.dumps({"status": "error", "message": f"获取实时行情失败: {e}"}))
                return

        page = int(self.get_argument("page", default="1", strip=False) or 1)
        if page < 1:
            page = 1
        page_size = int(self.get_argument("page_size", default="50", strip=False) or 50)
        if page_size < 1:
            page_size = 1
        if page_size > 500:
            page_size = 500
        offset = (page - 1) * page_size

        date_filter = self.get_argument("date", default=None, strip=False)
        date_start = self.get_argument("date_start", default=None, strip=False)
        date_end = self.get_argument("date_end", default=None, strip=False)
        keyword = self.get_argument("keyword", default=None, strip=False)
        sort_by = self.get_argument("sort_by", default=None, strip=False)
        sort_dir = self.get_argument("sort_dir", default="desc", strip=False)

        where_clauses = []
        # 优先使用日期范围，如果没有则使用单个日期
        if date_start and date_end:
            safe_date_start = date_start.replace("'", "''")
            safe_date_end = date_end.replace("'", "''")
            where_clauses.append(f"`date` >= '{safe_date_start}' AND `date` <= '{safe_date_end}'")
        elif date_filter:
            safe_date = date_filter.replace("'", "''")
            where_clauses.append(f"`date` = '{safe_date}'")
        elif date_start:
            safe_date_start = date_start.replace("'", "''")
            where_clauses.append(f"`date` >= '{safe_date_start}'")
        elif date_end:
            safe_date_end = date_end.replace("'", "''")
            where_clauses.append(f"`date` <= '{safe_date_end}'")

        if keyword:
            safe_keyword = keyword.replace("'", "''")
            like_parts = []
            # 检查是否有特定字段搜索（如 code:xxx 或 name:xxx）
            keyword_parts = safe_keyword.split()
            specific_searches = {}
            general_keywords = []
            
            for part in keyword_parts:
                if ':' in part:
                    field, value = part.split(':', 1)
                    if field.lower() in ['code', 'name']:
                        if field.lower() not in specific_searches:
                            specific_searches[field.lower()] = []
                        specific_searches[field.lower()].append(value)
                    else:
                        general_keywords.append(part)
                else:
                    general_keywords.append(part)
            
            # 处理特定字段搜索
            for field, values in specific_searches.items():
                if field in web_module_data.columns:
                    field_likes = []
                    for val in values:
                        field_likes.append(f"`{field}` LIKE '%%{val}%%'")
                    if field_likes:
                        where_clauses.append("(" + " OR ".join(field_likes) + ")")
            
            # 处理通用关键词搜索
            if general_keywords:
                for kw in general_keywords:
                    kw_likes = []
                    for column in web_module_data.columns:
                        kw_likes.append(f"`{column}` LIKE '%%{kw}%%'")
                    if kw_likes:
                        like_parts.append("(" + " OR ".join(kw_likes) + ")")
            
            if like_parts:
                where_clauses.append("(" + " AND ".join(like_parts) + ")")

        where_sql = ""
        if where_clauses:
            where_sql = " WHERE " + " AND ".join(where_clauses)

        order_sql = ""
        if sort_by and sort_by in web_module_data.columns:
            direction = "DESC" if sort_dir and sort_dir.lower() == "desc" else "ASC"
            order_sql = f" ORDER BY `{sort_by}` {direction}"
        elif web_module_data.order_by:
            order_sql = f" ORDER BY {web_module_data.order_by}"
        else:
            # 如果没有指定排序，默认按 date 字段倒序排序（最新时间在前）
            if 'date' in web_module_data.columns:
                order_sql = " ORDER BY `date` DESC"

        order_columns = ""
        if web_module_data.order_columns is not None:
            order_columns = f",{web_module_data.order_columns}"

        sql = f"SELECT *{order_columns} FROM `{web_module_data.table_name}`{where_sql}{order_sql} LIMIT {page_size} OFFSET {offset}"
        count_sql = f"SELECT COUNT(1) AS num FROM `{web_module_data.table_name}`{where_sql}"

        stock_web_list = self.db.query(sql)
        stock_web_size = self.db.query(count_sql)

        result = {
            "status": "success",
            "tableName": web_module_data.table_name,
            "displayName": web_module_data.name,
            "columns": list(web_module_data.columns),
            "columnNames": list(web_module_data.column_names),
            "data": stock_web_list,
            "total": stock_web_size[0]["num"] if stock_web_size else 0,
            "page": page,
            "pageSize": page_size
        }

        self.set_header('Content-Type', 'application/json;charset=UTF-8')
        self.write(json.dumps(result, cls=MyEncoder))
