#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票数据整合 Handler
整合基本数据、技术指标、K线形态、策略数据
按选择的日期、市场，整合所有相关股票
"""

from abc import ABC
from tornado import gen
import tornado.escape
import logging
import json
from decimal import Decimal
import datetime

import joestock.web.base as webBase
import joestock.lib.database as mdb


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


class StockDataIntegrationHandler(webBase.BaseHandler):
    """股票数据整合 Handler"""
    
    def initialize(self):
        """初始化 handler"""
        logging.info(f"StockDataIntegrationHandler initialized for path: {self.request.path}")
    
    @gen.coroutine
    def post(self):
        """整合股票数据"""
        logging.info(f"StockDataIntegrationHandler.post called for path: {self.request.path}, method: {self.request.method}")
        try:
            data = tornado.escape.json_decode(self.request.body)
            data_sources = data.get('dataSources', [])
            filters = data.get('filters', {})
            
            result = {
                'stockCount': 0,
                'indicatorCount': 0,
                'basicData': [],
                'indicators': []
            }
            
            # 构建基础查询条件（按日期和市场）
            where_parts = []
            params = []
            
            # 日期条件（必须）
            if filters.get('date'):
                where_parts.append('date = %s')
                params.append(filters['date'])
            elif filters.get('dateStart') and filters.get('dateEnd'):
                where_parts.append('date BETWEEN %s AND %s')
                params.extend([filters['dateStart'], filters['dateEnd']])
            else:
                # 如果没有日期，使用最新日期
                latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
                latest_result = self.db.query(latest_date_sql)
                if latest_result and latest_result[0].get('max_date'):
                    where_parts.append('date = %s')
                    params.append(str(latest_result[0]['max_date']))
                else:
                    raise Exception('无法获取数据日期，请指定日期范围')
            
            # 市场类型过滤（通过股票代码前缀判断）
            if filters.get('marketType'):
                market_type = filters['marketType']
                if market_type == 'A股':
                    # A股：6开头（上海）或0/3开头（深圳）
                    where_parts.append('(code LIKE "6%%" OR code LIKE "0%%" OR code LIKE "3%%")')
                elif market_type == '港股':
                    # 港股：通常以数字开头，长度5位
                    where_parts.append('LENGTH(code) = 5')
                elif market_type == '美股':
                    # 美股：通常是字母代码
                    where_parts.append('code REGEXP "^[A-Z]+$"')
            
            # 可选的代码和名称过滤
            if filters.get('code'):
                where_parts.append('code = %s')
                params.append(filters['code'])
            
            if filters.get('name'):
                where_parts.append('name LIKE %s')
                params.append(f'%{filters["name"]}%')
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            # 整合基本数据（从 cn_stock_spot 表）
            if 'basic' in data_sources:
                basic_data = yield self._get_basic_data(where_clause, params)
                result['basicData'] = basic_data
                result['stockCount'] = len(basic_data)
            
            # 整合技术指标（从 cn_stock_indicators 表）
            if 'indicators' in data_sources:
                indicators = yield self._get_indicators(where_clause, params)
                result['indicators'] = indicators
                result['indicatorCount'] = len(indicators)
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': result
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockDataIntegrationHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _get_basic_data(self, where_clause, params):
        """获取基本数据 - 从 cn_stock_spot 表"""
        try:
            sql = """
                SELECT code, name, date, 
                       -- 价格数据
                       open_price as `open`, new_price as `close`, 
                       high_price as high, low_price as low, 
                       pre_close_price as pre_close,
                       -- 成交数据
                       volume, deal_amount as amount,
                       volume_ratio, turnoverrate,
                       -- 涨跌数据
                       change_rate, ups_downs, amplitude,
                       speed_increase, speed_increase_5,
                       speed_increase_60, speed_increase_all,
                       -- 估值指标
                       pe, pe9, dtsyl, pbnewmrq as pb,
                       -- 财务指标
                       basic_eps, bvps, 
                       per_capital_reserve, per_unassign_profit,
                       roe_weight, sale_gpr, debt_asset_ratio,
                       -- 营收数据
                       total_operate_income, toi_yoy_ratio,
                       parent_netprofit, netprofit_yoy_ratio,
                       report_date,
                       -- 股本数据
                       total_shares, free_shares,
                       total_market_cap, free_cap,
                       -- 其他
                       industry, listing_date
                FROM cn_stock_spot
                WHERE """ + where_clause + """
                ORDER BY date DESC, code
                LIMIT 5000
            """
            rows = self.db.query(sql, *params)
            return rows if rows else []
        except Exception as e:
            logging.error(f"获取基本数据失败：{e}", exc_info=True)
            return []
    
    @gen.coroutine
    def _get_indicators(self, where_clause, params):
        """获取技术指标数据 - 从 cn_stock_indicators 表"""
        try:
            sql = """
                SELECT code, name, date, close,
                       -- MACD 指标
                       macd, macds, macdh,
                       -- KDJ 指标
                       kdjk as kdj_k, kdjd as kdj_d, kdjj as kdj_j,
                       -- RSI 指标
                       rsi, rsi_6, rsi_12, rsi_24,
                       -- BOLL 布林带
                       boll, boll_ub, boll_lb,
                       -- 其他趋势指标
                       cci, cci_84,
                       cr, `cr-ma1` as cr_ma1, `cr-ma2` as cr_ma2, `cr-ma3` as cr_ma3,
                       wr_6, wr_10, wr_14,
                       vr, vr_6_sma as vr_ma,
                       -- TRIX 指标
                       trix, trix_20_sma as trma, tema,
                       -- ROC 指标
                       roc, rocma, rocema,
                       -- ADX 指标
                       pdi, mdi, dx, adx, adxr,
                       -- ATR 指标
                       tr, atr,
                       -- DMA 指标
                       dma, dma_10_sma as ama,
                       -- OBV 指标
                       obv,
                       -- SAR 指标
                       sar,
                       -- PSY 指标
                       psy, psyma,
                       -- AR/BR 指标
                       ar, br,
                       -- EMV 指标
                       emv, emva,
                       -- BIAS 指标
                       bias,
                       -- MFI 指标
                       mfi, mfisma,
                       -- VWMA 指标
                       vwma, mvwma,
                       -- PPO 指标
                       ppo, ppos, ppoh,
                       -- WT 指标
                       wt1, wt2,
                       -- SuperTrend 指标
                       supertrend_ub, supertrend, supertrend_lb,
                       -- DPO 指标
                       dpo, madpo,
                       -- VHF 指标
                       vhf,
                       -- RVI 指标
                       rvi, rvis,
                       -- Force 指标
                       fi, force_2, force_13,
                       -- ENE 指标
                       ene_ue, ene, ene_le,
                       -- Stochastic RSI
                       stochrsi_k, stochrsi_d
                FROM cn_stock_indicators
                WHERE """ + where_clause + """
                ORDER BY date DESC, code
                LIMIT 5000
            """
            rows = self.db.query(sql, *params)
            return rows if rows else []
        except Exception as e:
            logging.error(f"获取技术指标失败：{e}", exc_info=True)
            return []
    
    @gen.coroutine
    def _get_patterns(self, where_clause, params):
        """获取K线形态数据 - 从 cn_stock_pattern 表"""
        try:
            # K线形态表包含多个形态字段，选择所有字段
            sql = """
                SELECT code, name, date,
                       tow_crows, upside_gap_two_crows, three_black_crows,
                       identical_three_crows, three_line_strike, dark_cloud_cover,
                       evening_doji_star, doji_Star, hanging_man,
                       hikkake_pattern, modified_hikkake_pattern, in_neck_pattern,
                       on_neck_pattern, thrusting_pattern, shooting_star,
                       stalled_pattern, advance_block, high_wave_candle,
                       engulfing_pattern, abandoned_baby, closing_marubozu,
                       doji, up_down_gap, long_legged_doji,
                       rickshaw_man, marubozu, three_inside_up_down,
                       three_outside_up_down, three_stars_in_the_south, three_white_soldiers,
                       belt_hold, breakaway, concealing_baby_swallow,
                       counterattack, dragonfly_doji, evening_star,
                       gravestone_doji, hammer, harami_pattern,
                       harami_cross_pattern, homing_pigeon, inverted_hammer,
                       kicking, kicking_bull_bear, ladder_bottom,
                       long_line_candle, matching_low, mat_hold,
                       morning_doji_star, morning_star, piercing_pattern,
                       rising_falling_three, separating_lines, short_line_candle,
                       spinning_top, stick_sandwich, takuri,
                       tasuki_gap, tristar_pattern, unique_3_river,
                       upside_downside_gap
                FROM cn_stock_pattern
                WHERE """ + where_clause + """
                ORDER BY date DESC, code
                LIMIT 5000
            """
            rows = self.db.query(sql, *params)
            return rows if rows else []
        except Exception as e:
            logging.error(f"获取K线形态失败：{e}", exc_info=True)
            return []
    
    @gen.coroutine
    def _get_strategy_data(self, where_clause, params):
        """获取策略数据 - 从各个策略表"""
        try:
            strategy_tables = [
                'cn_stock_strategy_enter',
                'cn_stock_strategy_keep_increasing',
                'cn_stock_strategy_parking_apron',
                'cn_stock_strategy_backtrace_ma250',
                'cn_stock_strategy_breakthrough_platform',
                'cn_stock_strategy_low_backtrace_increase',
                'cn_stock_strategy_turtle_trade',
                'cn_stock_strategy_high_tight_flag',
                'cn_stock_strategy_climax_limitdown',
                'cn_stock_strategy_low_atr',
                'cn_stock_strategy_n_shape_low_buy'
            ]
            
            all_strategy_data = []
            
            for table_name in strategy_tables:
                try:
                    # 检查表是否存在
                    check_sql = f"SHOW TABLES LIKE '{table_name}'"
                    table_exists = self.db.query(check_sql)
                    
                    if table_exists:
                        sql = """
                            SELECT code, name, date, '""" + table_name + """' as strategy_name
                            FROM """ + table_name + """
                            WHERE """ + where_clause + """
                            ORDER BY date DESC, code
                            LIMIT 1000
                        """
                        rows = self.db.query(sql, *params)
                        if rows:
                            all_strategy_data.extend(rows)
                except Exception as e:
                    logging.warning(f"查询策略表 {table_name} 失败：{e}")
                    continue
            
            return all_strategy_data
        except Exception as e:
            logging.error(f"获取策略数据失败：{e}", exc_info=True)
            return []


class ExportIntegratedDataHandler(webBase.BaseHandler):
    """导出整合数据 Handler"""
    
    @gen.coroutine
    def post(self):
        """导出整合后的数据为JSON文件"""
        try:
            data = tornado.escape.json_decode(self.request.body)
            integrated_data = data.get('data', {})
            
            if not integrated_data:
                raise Exception('没有可导出的数据')
            
            # 生成文件名（包含日期时间）
            import datetime
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'stock_data_integrated_{timestamp}.json'
            
            # 将数据转换为JSON字符串
            json_str = json.dumps(integrated_data, cls=MyEncoder, ensure_ascii=False, indent=2)
            
            # 设置响应头，触发浏览器下载
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.set_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.set_header('Content-Length', str(len(json_str.encode('utf-8'))))
            
            # 写入JSON数据
            self.write(json_str)
            self.finish()
            
        except Exception as e:
            logging.error(f"ExportIntegratedDataHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))

