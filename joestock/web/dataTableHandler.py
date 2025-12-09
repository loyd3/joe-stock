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
        web_module_data = webBase.GetWebModuleData(name)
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
        web_module_data = webBase.GetWebModuleData(name)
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
            else:
                # 如果没有指定排序，默认按 date 字段倒序排序（最新时间在前）
                if 'date' in web_module_data.columns:
                    order_by_sql = " ORDER BY `date` DESC"

        # 查询数据库。
        limit_sql = ""
        if int(length_param) > 0:
            limit_sql = " LIMIT %s , %s " % (start_param, length_param)
        # 处理order_columns：如果包含子查询，需要正确拼接
        # order_columns可能包含类似: (SELECT ...) AS `cdatetime`
        # 注意：order_columns 中的表名引用需要使用主表的别名或完整表名
        select_columns = "*"
        if web_module_data.order_columns is not None and web_module_data.order_columns.strip():
            # 如果order_columns不为空，将其添加到SELECT子句
            # 格式应该是: ,(SELECT ...) AS `cdatetime`
            order_columns = web_module_data.order_columns.strip()
            # 确保以逗号开头
            if not order_columns.startswith(','):
                order_columns = ',' + order_columns
            
            # 如果 order_columns 包含子查询，需要确保表名引用正确
            # 在子查询中，如果引用了主表，需要使用主表的别名或完整表名
            # 例如：WHERE `code`=`cn_stock_spot`.`code` 需要改为 WHERE `code`=`t`.`code`
            table_alias = 't'
            # 替换子查询中的表名引用（如果存在）
            if f'`{web_module_data.table_name}`' in order_columns:
                order_columns = order_columns.replace(
                    f'`{web_module_data.table_name}`',
                    f'`{table_alias}`'
                )
            
            select_columns = f"*{order_columns}"
        # 使用表别名以便在子查询中引用
        # 注意：search_sql 中的列名在单表查询中不需要表别名，MySQL 可以自动识别
        sql = f"SELECT {select_columns} FROM `{web_module_data.table_name}` AS `t`{search_sql}{order_by_sql}{limit_sql}"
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
        # 强制使用 menu_id 参数（安全措施：不暴露表名）
        menu_id = self.get_argument("menu_id", default=None, strip=False)
        name = None
        
        if menu_id:
            # 通过菜单ID获取表名
            try:
                menu_item = self.db.get("SELECT table_name FROM system_menu WHERE id = %s", int(menu_id))
                if menu_item and menu_item.get('table_name'):
                    name = menu_item.get('table_name')
                else:
                    self.set_header('Content-Type', 'application/json;charset=UTF-8')
                    self.write(json.dumps({"status": "error", "message": f"未找到菜单ID {menu_id} 对应的数据表"}, ensure_ascii=False))
                    return
            except Exception as e:
                import logging
                logging.error(f"通过菜单ID获取表名失败: {e}")
                self.set_header('Content-Type', 'application/json;charset=UTF-8')
                self.write(json.dumps({"status": "error", "message": f"获取菜单信息失败: {str(e)}"}, ensure_ascii=False))
                return
        
        # 安全措施：不再直接接受 table_name 参数，必须使用 menu_id
        # 如果提供了 table_name，返回错误提示使用 menu_id
        table_name_param = self.get_argument("table_name", default=None, strip=False)
        if table_name_param:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "error", 
                "message": "为了安全，此接口不再接受 table_name 参数。请使用 menu_id 参数来获取数据。"
            }, ensure_ascii=False))
            return
        
        # 如果没有 menu_id，返回错误
        if not menu_id:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({
                "status": "error", 
                "message": "menu_id 参数不能为空。请使用菜单ID来获取数据，不要直接传递表名。"
            }, ensure_ascii=False))
            return
        
        if not name:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            self.write(json.dumps({"status": "error", "message": "无法获取数据表信息"}, ensure_ascii=False))
            return

        try:
            web_module_data = webBase.GetWebModuleData(name)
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
                    # 安全措施：不返回 tableName，避免暴露数据库表名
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

        # 处理order_columns：如果包含子查询，需要正确拼接
        # 注意：必须在处理 order_sql 之前处理 order_columns，因为 order_by 可能引用 order_columns 中定义的别名
        # order_columns可能包含类似: (SELECT ...) AS `cdatetime`
        # 注意：order_columns 中的表名引用需要使用主表的别名或完整表名
        select_columns = "*"
        if web_module_data.order_columns is not None and web_module_data.order_columns.strip():
            # 如果order_columns不为空，将其添加到SELECT子句
            # 格式应该是: ,(SELECT ...) AS `cdatetime`
            order_columns = web_module_data.order_columns.strip()
            # 确保以逗号开头
            if not order_columns.startswith(','):
                order_columns = ',' + order_columns
            
            # 如果 order_columns 包含子查询，需要确保表名引用正确
            # 在子查询中，如果引用了主表，需要使用主表的别名或完整表名
            # 例如：WHERE `code`=`cn_stock_spot`.`code` 需要改为 WHERE `code`=`t`.`code`
            # 为了简化，我们使用表别名 't' 作为主表别名
            table_alias = 't'
            # 替换子查询中的表名引用（如果存在）
            # 需要替换格式：`cn_stock_spot`.`code` -> `t`.`code`
            # 注意：order_columns 中可能包含 `table_name`.`column` 格式的引用
            table_name_with_backticks = f'`{web_module_data.table_name}`'
            # 使用正则表达式替换，确保能匹配 `table_name`.`column` 格式
            import re
            # 匹配模式：`table_name`.`column` 或 `table_name`. `column`（可能有空格）
            pattern = re.compile(re.escape(table_name_with_backticks) + r'\.')
            if pattern.search(order_columns):
                # 替换所有出现的主表名引用
                order_columns = pattern.sub(f'`{table_alias}`.', order_columns)
                # 临时调试
                try:
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"DEBUG: Replaced table name in order_columns. Table: {web_module_data.table_name}, Replaced: {order_columns[:100]}...")
                except:
                    pass
            
            select_columns = f"*{order_columns}"
        
        # 临时调试：检查 order_columns 是否被正确处理
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"DEBUG: order_columns value: {web_module_data.order_columns}")
            logger.warning(f"DEBUG: select_columns: {select_columns[:100]}")
        except:
            pass

        # 处理 ORDER BY 子句
        # 排序优先级：
        # 1. 用户手动指定的排序（sort_by 参数）- 最高优先级
        # 2. menu 配置的 order_by - 主要默认排序
        # 3. 默认按 date 字段倒序排序 - 回退逻辑
        order_sql = ""
        if sort_by and sort_by in web_module_data.columns:
            # 用户手动指定的排序，最高优先级
            direction = "DESC" if sort_dir and sort_dir.lower() == "desc" else "ASC"
            order_sql = f" ORDER BY `{sort_by}` {direction}"
        elif web_module_data.order_by:
            # 优先使用菜单配置的 order_by（主要默认排序逻辑）
            # order_by 可能包含计算列，如 `cdatetime` DESC
            # 清理 order_by 中的多余空格，确保格式正确
            order_by_cleaned = web_module_data.order_by.strip()
            order_sql = f" ORDER BY {order_by_cleaned}"
        else:
            # 如果没有 menu 配置的 order_by，使用回退逻辑：默认按 date 字段倒序排序（最新时间在前）
            if 'date' in web_module_data.columns:
                order_sql = " ORDER BY `date` DESC"
            else:
                # 如果没有 date 字段，尝试查找其他时间相关字段
                # 常见的时间字段名称
                time_fields = ['datetime', 'time', 'created_at', 'updated_at', 'timestamp']
                for field in time_fields:
                    if field in web_module_data.columns:
                        order_sql = f" ORDER BY `{field}` DESC"
                        break

        # 使用表别名以便在子查询中引用
        # 注意：where_sql 中的列名在单表查询中不需要表别名，MySQL 可以自动识别
        sql = f"SELECT {select_columns} FROM `{web_module_data.table_name}` AS `t`{where_sql}{order_sql} LIMIT {page_size} OFFSET {offset}"
        count_sql = f"SELECT COUNT(1) AS num FROM `{web_module_data.table_name}` AS `t`{where_sql}"

        # 临时调试：打印 SQL 以便排查问题
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"DEBUG SQL (first 200 chars): {sql[:200]}")
            logger.warning(f"DEBUG SQL (full): {sql}")
        except:
            pass

        try:
            stock_web_list = self.db.query(sql)
        except Exception as e:
            # 如果查询失败，打印完整的 SQL 以便调试
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"SQL Query failed. Full SQL: {sql}")
            logger.error(f"Error: {e}")
            raise
        stock_web_size = self.db.query(count_sql)

        result = {
            "status": "success",
            # 安全措施：不返回 tableName，避免暴露数据库表名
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
