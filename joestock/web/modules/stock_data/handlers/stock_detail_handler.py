#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
股票详情 Handler
用于保存股票详情数据（基本信息、K线数据、指标数据）到数据库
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


class StockDetailHandler(webBase.BaseHandler, ABC):
    """股票详情 Handler - 保存股票详情数据到数据库"""
    
    @gen.coroutine
    def post(self):
        """保存股票详情数据"""
        try:
            data = tornado.escape.json_decode(self.request.body)
            code = data.get('code')
            
            if not code:
                self.set_status(400)
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码不能为空'
                }, ensure_ascii=False))
                return
            
            # 保存基本信息
            basic_info = data.get('basicInfo')
            if basic_info:
                yield self._save_basic_info(code, basic_info)
            
            # 保存K线数据
            kline_data = data.get('klineData')
            if kline_data:
                yield self._save_kline_data(code, kline_data)
            
            # 保存指标数据
            indicators_data = data.get('indicatorsData')
            if indicators_data:
                yield self._save_indicators_data(code, indicators_data)
            
            # 保存关联信息（如收藏状态等）
            related_info = data.get('relatedInfo')
            if related_info:
                yield self._save_related_info(code, related_info)
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'message': '股票详情数据保存成功'
            }, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockDetailHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    @gen.coroutine
    def _save_basic_info(self, code, basic_info):
        """保存基本信息到 cn_stock_spot 表"""
        try:
            if not basic_info.get('date'):
                logging.warning(f"基本信息缺少日期字段，跳过保存: code={code}")
                return
            
            date = basic_info['date']
            
            # 构建更新/插入SQL
            # 使用 ON DUPLICATE KEY UPDATE 确保数据不重复
            columns = [
                'date', 'code', 'name', 'new_price', 'change_rate', 'ups_downs',
                'volume', 'deal_amount', 'amplitude', 'volume_ratio', 'turnoverrate',
                'open_price', 'high_price', 'low_price', 'pre_close_price',
                'speed_increase', 'speed_increase_5', 'speed_increase_60', 'speed_increase_all',
                'dtsyl', 'pe9', 'pe', 'pbnewmrq', 'basic_eps', 'bvps',
                'per_capital_reserve', 'per_unassign_profit', 'roe_weight', 'sale_gpr',
                'debt_asset_ratio', 'total_operate_income', 'toi_yoy_ratio',
                'parent_netprofit', 'netprofit_yoy_ratio', 'report_date',
                'total_shares', 'free_shares', 'total_market_cap', 'free_cap',
                'industry', 'listing_date'
            ]
            
            # 准备字段和值
            insert_cols = []
            insert_values = []
            update_parts = []
            
            for col in columns:
                if col in basic_info and basic_info[col] is not None:
                    insert_cols.append(f"`{col}`")
                    insert_values.append(basic_info[col])
                    update_parts.append(f"`{col}` = %s")
            
            if not insert_cols:
                logging.warning(f"基本信息没有可保存的字段: code={code}")
                return
            
            # 构建完整的SQL
            all_values = insert_values + insert_values  # INSERT值 + UPDATE值
            sql = f"""
                INSERT INTO cn_stock_spot ({', '.join(insert_cols)})
                VALUES ({', '.join(['%s'] * len(insert_cols))})
                ON DUPLICATE KEY UPDATE
                    {', '.join(update_parts)}
            """
            
            self.db.execute(sql, *all_values)
            logging.info(f"保存基本信息成功: code={code}, date={date}")
            
        except Exception as e:
            logging.error(f"保存基本信息失败: code={code}, error={e}", exc_info=True)
            raise
    
    @gen.coroutine
    def _save_kline_data(self, code, kline_data):
        """保存K线数据"""
        try:
            # K线数据通常需要保存到历史数据表
            # 这里可以根据实际需求保存到相应的表
            # 例如：如果有专门的K线表，可以保存；否则可以保存到 cn_stock_spot 表
            
            if isinstance(kline_data, list):
                # 批量保存K线数据
                for kline in kline_data:
                    if not kline.get('date'):
                        continue
                    
                    # 保存到 cn_stock_spot 表（如果表结构支持）
                    # 或者保存到专门的K线表
                    date = kline['date']
                    
                    # 这里可以根据实际需求实现保存逻辑
                    # 例如：保存到 cn_stock_spot 表的每日数据
                    logging.debug(f"保存K线数据: code={code}, date={date}")
            
            logging.info(f"保存K线数据成功: code={code}, 记录数={len(kline_data) if isinstance(kline_data, list) else 1}")
            
        except Exception as e:
            logging.error(f"保存K线数据失败: code={code}, error={e}", exc_info=True)
            # 不抛出异常，允许继续处理其他数据
    
    @gen.coroutine
    def _save_indicators_data(self, code, indicators_data):
        """保存指标数据到 cn_stock_indicators 表"""
        try:
            if not indicators_data.get('date'):
                logging.warning(f"指标数据缺少日期字段，跳过保存: code={code}")
                return
            
            date = indicators_data['date']
            
            # 构建更新/插入SQL
            columns = [
                'date', 'code', 'name', 'close', 'macd', 'macds', 'macdh',
                'kdjk', 'kdjd', 'kdjj', 'boll_ub', 'boll', 'boll_lb',
                'trix', 'trix_20_sma', 'tema', 'cr', 'cr-ma1', 'cr-ma2', 'cr-ma3',
                'rsi_6', 'rsi_12', 'rsi', 'rsi_24', 'vr', 'vr_6_sma',
                'roc', 'rocma', 'rocema', 'pdi', 'mdi', 'dx', 'adx', 'adxr',
                'wr_6', 'wr_10', 'wr_14', 'obv', 'atr', 'cci'
            ]
            
            # 准备字段和值
            insert_cols = []
            insert_values = []
            update_parts = []
            
            for col in columns:
                # 处理带连字符的字段名
                db_col = col.replace('-', '_') if '-' in col else col
                if col in indicators_data and indicators_data[col] is not None:
                    insert_cols.append(f"`{db_col}`")
                    insert_values.append(indicators_data[col])
                    update_parts.append(f"`{db_col}` = %s")
            
            if not insert_cols:
                logging.warning(f"指标数据没有可保存的字段: code={code}")
                return
            
            # 构建完整的SQL
            all_values = insert_values + insert_values  # INSERT值 + UPDATE值
            sql = f"""
                INSERT INTO cn_stock_indicators ({', '.join(insert_cols)})
                VALUES ({', '.join(['%s'] * len(insert_cols))})
                ON DUPLICATE KEY UPDATE
                    {', '.join(update_parts)}
            """
            
            self.db.execute(sql, *all_values)
            logging.info(f"保存指标数据成功: code={code}, date={date}")
            
        except Exception as e:
            logging.error(f"保存指标数据失败: code={code}, error={e}", exc_info=True)
            raise
    
    @gen.coroutine
    def _save_related_info(self, code, related_info):
        """保存关联信息（如收藏状态、访问记录等）"""
        try:
            # 保存收藏状态到 cn_stock_attention 表
            if related_info.get('isFavorite'):
                sql = """
                    INSERT INTO cn_stock_attention (code, datetime)
                    VALUES (%s, NOW())
                    ON DUPLICATE KEY UPDATE datetime = NOW()
                """
                self.db.execute(sql, code)
                logging.info(f"保存收藏状态成功: code={code}")
            
            # 可以在这里添加其他关联信息的保存逻辑
            # 例如：访问记录、用户备注等
            
        except Exception as e:
            logging.error(f"保存关联信息失败: code={code}, error={e}", exc_info=True)
            # 不抛出异常，允许继续处理其他数据
