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
import joestock.lib.database as mdb

__author__ = 'joe '
__date__ = '2023/3/10 '


# 获得页面数据。
class GetDataIndicatorsHandler(webBase.BaseHandler, ABC):
    @gen.coroutine
    def get(self):
        code = self.get_argument("code", default=None, strip=False)
        date = self.get_argument("date", default=None, strip=False)
        name = self.get_argument("name", default=None, strip=False)
        source = self.get_argument("source", default="auto", strip=False)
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
            logging.info(f"开始获取股票数据: code={code}, date={date}, source={source}")

            # If caller requests precomputed indicators from DB, try to load historical indicator rows
            if source == 'db':
                # attempt to read joined cn_stock_spot + cn_stock_indicators historical rows
                try:
                    # 如果提供了日期，获取从该日期往前365天的数据；否则获取最新日期往前365天的数据
                    days = 365
                    # 明确指定需要的列，避免列名冲突（date, code, name 在两个表中都存在）
                    if date:
                        # 使用指定日期作为截止日期，往前获取7天数据
                        sql = f"""
                            SELECT s.date as date,
                                   s.code as code,
                                   s.name as name,
                                   s.open_price as open,
                                   s.high_price as high,
                                   s.low_price as low,
                                   s.new_price as close,
                                   s.volume as volume,
                                   s.deal_amount as amount,
                                   s.change_rate as p_change,
                                   -- 指标数据（排除重复的 date, code, name）
                                   i.close as i_close,
                                   i.macd, i.macds, i.macdh,
                                   i.kdjk, i.kdjd, i.kdjj,
                                   i.boll_ub, i.boll, i.boll_lb,
                                   i.trix, i.trix_20_sma, i.tema,
                                   i.cr, i.`cr-ma1`, i.`cr-ma2`, i.`cr-ma3`,
                                   i.rsi_6, i.rsi_12, i.rsi, i.rsi_24,
                                   i.vr, i.vr_6_sma,
                                   i.roc, i.rocma, i.rocema,
                                   i.pdi, i.mdi, i.dx, i.adx, i.adxr,
                                   i.wr_6, i.wr_10, i.wr_14,
                                   i.obv, i.atr, i.cci, i.cci_84,
                                   i.tr, i.dma, i.dma_10_sma,
                                   i.sar, i.psy, i.psyma,
                                   i.br, i.ar, i.emv, i.emva,
                                   i.bias, i.mfi, i.mfisma,
                                   i.vwma, i.mvwma,
                                   i.ppo, i.ppos, i.ppoh,
                                   i.wt1, i.wt2,
                                   i.supertrend_ub, i.supertrend, i.supertrend_lb,
                                   i.dpo, i.madpo,
                                   i.vhf, i.rvi, i.rvis,
                                   i.fi, i.force_2, i.force_13,
                                   i.ene_ue, i.ene, i.ene_le,
                                   i.stochrsi_k, i.stochrsi_d
                            FROM `cn_stock_spot` s
                            LEFT JOIN `cn_stock_indicators` i ON s.code = i.code AND s.date = i.date
                            WHERE s.code = %s AND s.date <= %s
                            ORDER BY s.date DESC
                            LIMIT %s
                        """
                        df = pd.read_sql(sql=sql, con=mdb.engine(), params=(code, date, days))
                    else:
                        # 如果没有指定日期，获取最新日期往前7天的数据
                        sql = f"""
                            SELECT s.date as date,
                                   s.code as code,
                                   s.name as name,
                                   s.open_price as open,
                                   s.high_price as high,
                                   s.low_price as low,
                                   s.new_price as close,
                                   s.volume as volume,
                                   s.deal_amount as amount,
                                   s.change_rate as p_change,
                                   -- 指标数据（排除重复的 date, code, name）
                                   i.close as i_close,
                                   i.macd, i.macds, i.macdh,
                                   i.kdjk, i.kdjd, i.kdjj,
                                   i.boll_ub, i.boll, i.boll_lb,
                                   i.trix, i.trix_20_sma, i.tema,
                                   i.cr, i.`cr-ma1`, i.`cr-ma2`, i.`cr-ma3`,
                                   i.rsi_6, i.rsi_12, i.rsi, i.rsi_24,
                                   i.vr, i.vr_6_sma,
                                   i.roc, i.rocma, i.rocema,
                                   i.pdi, i.mdi, i.dx, i.adx, i.adxr,
                                   i.wr_6, i.wr_10, i.wr_14,
                                   i.obv, i.atr, i.cci, i.cci_84,
                                   i.tr, i.dma, i.dma_10_sma,
                                   i.sar, i.psy, i.psyma,
                                   i.br, i.ar, i.emv, i.emva,
                                   i.bias, i.mfi, i.mfisma,
                                   i.vwma, i.mvwma,
                                   i.ppo, i.ppos, i.ppoh,
                                   i.wt1, i.wt2,
                                   i.supertrend_ub, i.supertrend, i.supertrend_lb,
                                   i.dpo, i.madpo,
                                   i.vhf, i.rvi, i.rvis,
                                   i.fi, i.force_2, i.force_13,
                                   i.ene_ue, i.ene, i.ene_le,
                                   i.stochrsi_k, i.stochrsi_d
                            FROM `cn_stock_spot` s
                            LEFT JOIN `cn_stock_indicators` i ON s.code = i.code AND s.date = i.date
                            WHERE s.code = %s
                            ORDER BY s.date DESC
                            LIMIT %s
                        """
                        df = pd.read_sql(sql=sql, con=mdb.engine(), params=(code, days))
                    if df is None or df.empty:
                        logging.warning(f"从数据库查询返回空结果: code={code}")
                        stock = None
                    else:
                        # sort ascending by date to match visualization expectations
                        df = df.sort_values(by='date', ascending=True).reset_index(drop=True)
                        stock = df
                        logging.info(f"从数据库读取预计算指标历史数据成功: code={code}, rows={len(df)}, columns={list(df.columns)}")
                except Exception as e:
                    logging.error(f"从数据库读取预计算指标失败: {e}", exc_info=True)
                    stock = None
            else:
                logging.info(f"开始从历史数据或外部源计算指标: code={code}, date={date}")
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
                # If we loaded historical precomputed indicator rows from DB, transform to visualization format
                if source == 'db' and isinstance(stock, pd.DataFrame):
                    try:
                        df = stock.copy()
                        # helper to ensure numeric lists
                        def to_list_safe(col):
                            if col not in df.columns:
                                return []
                            ser = df[col].fillna(0)
                            return [float(v) if (v is not None and not pd.isna(v)) else 0.0 for v in ser.tolist()]

                        indicator_data = {
                            'code': str(code),
                            'name': str(name) if name else (str(df['name'].iloc[-1]) if 'name' in df.columns and len(df) > 0 else ''),
                            'date': str(date) if date else (str(df['date'].iloc[-1]) if 'date' in df.columns and len(df) > 0 else ''),
                            'dates': [str(d) for d in df['date'].tolist()] if 'date' in df.columns else [],
                            'kline': {
                                'open': to_list_safe('open'),
                                'high': to_list_safe('high'),
                                'low': to_list_safe('low'),
                                'close': to_list_safe('close'),
                                'volume': to_list_safe('volume'),
                                'amount': to_list_safe('amount'),
                                'p_change': to_list_safe('p_change') if 'p_change' in df.columns else to_list_safe('change_rate')
                            },
                            'ma': {
                                'ma10': to_list_safe('ma10'),
                                'ma20': to_list_safe('ma20'),
                                'ma50': to_list_safe('ma50'),
                                'ma200': to_list_safe('ma200')
                            },
                            'volume_ma': {
                                'vol_5': to_list_safe('vol_5'),
                                'vol_10': to_list_safe('vol_10')
                            },
                            'indicators': []
                        }

                        # populate indicators according to iwd.indicators_dic if available
                        try:
                            import joestock.core.kline.indicator_web_dic as iwd
                            for conf in iwd.indicators_dic:
                                indicator_data_map = {}
                                for field in conf.get('dic', []):
                                    if field in df.columns:
                                        indicator_data_map[field] = to_list_safe(field)
                                if indicator_data_map:
                                    indicator_data['indicators'].append({
                                        'title': str(conf.get('title')),
                                        'desc': str(conf.get('desc')),
                                        'fields': [str(f) for f in conf.get('dic', [])],
                                        'data': indicator_data_map
                                    })
                        except Exception:
                            # if indicator dictionary unavailable, skip building indicators list
                            logging.debug('无法加载 indicator_web_dic，略过指标分组构建')

                        logging.info(f"从数据库构建指标可视化数据: code={code}, 点数={len(indicator_data.get('dates', []))}")
                        # 将构建好的指标数据添加到 comp_list
                        comp_list.append(indicator_data)
                    except Exception as e:
                        logging.error(f"从数据库构建指标数据失败: {e}", exc_info=True)
                        status = 'error'
                        message = '从数据库读取指标数据失败'
                        indicator_data = None
                else:
                    # 获取指标数据（在线程池中执行）
                    logging.info(f"开始获取指标数据: code={code}, 数据行数={len(stock.index) if hasattr(stock, 'index') else 'N/A'}")
                    indicator_data = yield IOLoop.current().run_in_executor(
                        GetDataIndicatorsHandler._executor,
                        vis.get_indicator_data,
                        code, stock, date, name
                    )
                
                # 详细记录数据获取结果（仅当不是从数据库构建时检查，因为从数据库构建的数据已经添加到 comp_list）
                if source != 'db':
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
        from joestock.web.user_utils import get_user_id_from_session
        
        code = self.get_argument("code", default=None, strip=False)
        otype = self.get_argument("otype", default=None, strip=False)
        
        if not code:
            self.write({"status": "error", "message": "股票代码不能为空"})
            return
        
        try:
            user_id = get_user_id_from_session(self)
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            
            if otype == '1':
                # 删除收藏
                if user_id:
                    # 已登录用户：删除指定用户的收藏
                    sql = f"DELETE FROM `{table_name}` WHERE `code` = %s AND `user_id` = %s"
                    self.db.execute(sql, code, user_id)
                else:
                    # 未登录用户：删除没有 user_id 的记录（向后兼容）
                    sql = f"DELETE FROM `{table_name}` WHERE `code` = %s AND `user_id` IS NULL"
                    self.db.execute(sql, code)
            else:
                # 添加收藏
                if user_id:
                    # 已登录用户：检查是否已存在该用户的收藏
                    check_sql = f"SELECT code FROM `{table_name}` WHERE `code` = %s AND `user_id` = %s"
                    existing = self.db.query(check_sql, code, user_id)
                    # 确保 existing 是一个列表，避免 None 导致的判断错误
                    if existing is None:
                        existing = []
                    if not existing:
                        sql = f"INSERT INTO `{table_name}`(`datetime`, `code`, `user_id`) VALUES(%s, %s, %s)"
                        self.db.execute(sql, datetime.datetime.now(), code, user_id)
                else:
                    # 未登录用户：检查是否已存在（没有 user_id 的记录）
                    check_sql = f"SELECT code FROM `{table_name}` WHERE `code` = %s AND `user_id` IS NULL"
                    existing = self.db.query(check_sql, code)
                    # 确保 existing 是一个列表，避免 None 导致的判断错误
                    if existing is None:
                        existing = []
                    if not existing:
                        sql = f"INSERT INTO `{table_name}`(`datetime`, `code`) VALUES(%s, %s)"
                        self.db.execute(sql, datetime.datetime.now(), code)
            
            self.write({"status": "success", "data": {}})
        except Exception as e:
            err = {"status": "error", "message": str(e)}
            logging.error(f"收藏操作失败: {e}", exc_info=True)
            self.write(err)


# 获取收藏列表
class GetFavoritesHandler(webBase.BaseHandler, ABC):
    def get(self):
        import joestock.core.tablestructure as tbs
        import json
        from joestock.web.user_utils import get_user_id_from_session
        
        try:
            self.set_header('Content-Type', 'application/json;charset=UTF-8')
            user_id = get_user_id_from_session(self)
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            
            # 获取收藏列表，关联股票基础信息
            # 使用子查询获取每个股票的最新数据
            if user_id:
                # 已登录用户：只获取该用户的收藏
                sql = f"""SELECT a.code, a.datetime as collect_time,
                         s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
                         FROM `{table_name}` a
                         LEFT JOIN (
                             SELECT code, name, date, new_price, change_rate, volume, deal_amount
                             FROM `cn_stock_spot` s1
                             WHERE s1.date = (
                                 SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                             )
                         ) s ON a.code = s.code
                         WHERE a.user_id = %s
                         ORDER BY a.datetime DESC"""
                favorites = self.db.query(sql, user_id)
            else:
                # 未登录用户：只获取没有 user_id 的记录（向后兼容）
                sql = f"""SELECT a.code, a.datetime as collect_time,
                         s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
                         FROM `{table_name}` a
                         LEFT JOIN (
                             SELECT code, name, date, new_price, change_rate, volume, deal_amount
                             FROM `cn_stock_spot` s1
                             WHERE s1.date = (
                                 SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                             )
                         ) s ON a.code = s.code
                         WHERE a.user_id IS NULL
                         ORDER BY a.datetime DESC"""
                favorites = self.db.query(sql)
            
            # 确保 favorites 是一个列表，避免 None 导致的迭代错误
            if favorites is None:
                favorites = []
            
            # 获取每个股票的AI分析信息（最新的）
            result = []
            for fav in favorites:
                code = fav.get('code')
                if not code:
                    continue
                
                # 获取最新的AI分析结果
                analysis_sql = """SELECT decision_action, decision_confidence, decision_reasoning, 
                                 date, created_at
                                 FROM cn_stock_ai_analysis 
                                 WHERE code = %s 
                                 ORDER BY created_at DESC LIMIT 1"""
                analysis = self.db.query(analysis_sql, code)
                
                # 确保 analysis 是一个列表，避免 None 导致的迭代错误
                if analysis is None:
                    analysis = []
                
                stock_info = {
                    'code': code,
                    'name': fav.get('name', ''),
                    'collect_time': fav.get('collect_time', ''),
                    'latest_date': fav.get('date', ''),
                    'new_price': float(fav.get('new_price', 0)) if fav.get('new_price') else 0,
                    'change_rate': float(fav.get('change_rate', 0)) if fav.get('change_rate') else 0,
                    'volume': int(fav.get('volume', 0)) if fav.get('volume') else 0,
                    'deal_amount': int(fav.get('deal_amount', 0)) if fav.get('deal_amount') else 0,
                    'has_analysis': False,
                    'analysis': None
                }
                
                if analysis and len(analysis) > 0:
                    analysis_data = analysis[0]
                    stock_info['has_analysis'] = True
                    stock_info['analysis'] = {
                        'action': analysis_data.get('decision_action', ''),
                        'confidence': float(analysis_data.get('decision_confidence', 0)) if analysis_data.get('decision_confidence') else 0,
                        'reasoning': analysis_data.get('decision_reasoning', ''),
                        'date': analysis_data.get('date', ''),
                        'created_at': analysis_data.get('created_at', '')
                    }
                
                result.append(stock_info)
            
            response = {
                "status": "success",
                "data": result,
                "total": len(result)
            }
            self.write(json.dumps(response, ensure_ascii=False, default=str))
        except Exception as e:
            logging.error(f"获取收藏列表失败: {e}", exc_info=True)
            error_response = {
                "status": "error",
                "message": f"获取收藏列表失败: {str(e)}",
                "data": []
            }
            self.write(json.dumps(error_response, ensure_ascii=False))
