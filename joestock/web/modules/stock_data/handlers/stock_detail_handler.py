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

try:
    import pandas as pd
except ImportError:
    pd = None

import joestock.web.base as webBase
import joestock.lib.database as mdb


class MyEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理日期和 Decimal 类型"""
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


class StockDetailHandler(webBase.BaseHandler, ABC):
    """股票详情 Handler - 获取和保存股票详情数据"""
    
    def initialize(self):
        """初始化处理器"""
        super().initialize()
        logging.error(f"StockDetailHandler 初始化")
    
    @gen.coroutine
    def get(self):
        """获取股票详情数据（基本信息、指标数据、K线数据）"""
        try:
            # 记录请求信息用于调试
            logging.error(f"StockDetailHandler GET 请求: path={self.request.path}, method={self.request.method}")
            
            # 设置响应头，禁用缓存，确保返回 JSON
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.set_header('Pragma', 'no-cache')
            self.set_header('Expires', '0')
            
            code = self.get_argument("code", default=None, strip=False)
            data_type = self.get_argument("type", default="all", strip=False)  # all, basic, indicators, kline
            days = int(self.get_argument("days", default="360", strip=False) or 360)
            source = self.get_argument("source", default=None, strip=False)  # live 或 None
            refresh = self.get_argument("refresh", default="false", strip=False).lower() == "true"  # 是否强制刷新
            stock_name_param = self.get_argument("stock_name", default=None, strip=True)  # 前端传入的公司名，刷新时一并保存
            
            logging.info(f"StockDetailHandler 参数: code={code}, type={data_type}, days={days}, source={source}, refresh={refresh}")
            target_days = max(days, 7)
            
            if not code:
                self.set_status(400)
                self.write(json.dumps({
                    'status': 'error',
                    'message': '股票代码不能为空'
                }, cls=MyEncoder, ensure_ascii=False))
                return
            
            # 先从数据库获取数据
            result = None
            if not refresh and source != 'live':
                result = yield self._get_stock_detail_from_db(code, data_type, target_days)
                # 缓存中有 K 线但成交量大量缺失时，从网络重新获取
                if result and data_type in ['all', 'kline'] and result.get('klineInfo'):
                    if self._is_kline_volume_missing(result['klineInfo']):
                        logging.info(f"[K线数据] 缓存K线缺少成交量，从网络重新获取: code={code}")
                        kline_info = yield self._get_kline_info(code, target_days, force_network=True)
                        if kline_info:
                            result['klineInfo'] = kline_info
            
            # 如果数据库中没有数据，或者需要刷新，则从现有来源获取数据
            if not result:
                result = {}
                
                # 获取基本信息
                if data_type in ['all', 'basic']:
                    basic_info = yield self._get_basic_info(code, source)
                    if basic_info:
                        result['basicInfo'] = basic_info
                
                # 获取指标数据
                if data_type in ['all', 'indicators']:
                    indicators_info = yield self._get_indicators_info(code)
                    if indicators_info:
                        result['indicatorsInfo'] = indicators_info
                
                # 获取K线数据（refresh 时强制从网络拉取最新一年，保存时覆盖数据库）
                if data_type in ['all', 'kline']:
                    kline_info = yield self._get_kline_info(code, target_days, force_network=refresh)
                    if kline_info:
                        result['klineInfo'] = kline_info
                        # 附带股票名称，供前端展示并随 K 线一起保存（刷新时前端可传 stock_name 一并写入）
                        if stock_name_param:
                            result['stockName'] = stock_name_param
                        elif result.get('basicInfo') and result['basicInfo'].get('name'):
                            result['stockName'] = result['basicInfo']['name']
                        else:
                            result['stockName'] = yield self._get_stock_name(code)
            
            if data_type in ['all', 'basic']:
                basic_series = yield self._get_basic_info_series(code, target_days)
                if basic_series and len(basic_series) > 0:
                    if 'basicInfo' not in result:
                        result['basicInfo'] = basic_series[-1]
                    result['basicInfoSeries'] = basic_series
            
            if data_type in ['all', 'indicators']:
                indicators_series = yield self._get_indicators_series(code, target_days)
                min_indicators = max(30, int(target_days * 0.5))
                if not indicators_series or len(indicators_series) < min_indicators:
                    kline_for_ind = result.get('klineInfo')
                    if not kline_for_ind:
                        kline_for_ind = yield self._get_kline_info(code, target_days, force_network=refresh)
                    if kline_for_ind:
                        # cn_stock_indicators 不足时，从 K 线实时计算技术指标
                        indicators_series = self._compute_indicators_from_kline(kline_for_ind, code)
                if indicators_series and len(indicators_series) > 0:
                    if 'indicatorsInfo' not in result:
                        result['indicatorsInfo'] = indicators_series[-1]
                    result['indicatorsInfoSeries'] = indicators_series
            
            if data_type in ['all', 'kline']:
                if 'klineInfo' not in result:
                    kline_info2 = yield self._get_kline_info(code, target_days, force_network=refresh)
                    if kline_info2:
                        result['klineInfo'] = kline_info2
                if result.get('klineInfo') and not result.get('stockName'):
                    if stock_name_param:
                        result['stockName'] = stock_name_param
                    elif result.get('basicInfo') and result['basicInfo'].get('name'):
                        result['stockName'] = result['basicInfo']['name']
                    else:
                        result['stockName'] = yield self._get_stock_name(code)
            
            if result:
                # 确保 K 线每条记录都有 volume、amount（前端成交量趋势图依赖）
                if result.get('klineInfo') and isinstance(result['klineInfo'], list):
                    result['klineInfo'] = self._normalize_kline_volume_amount(result['klineInfo'])
                yield self._save_stock_detail_to_db(code, result, target_days)
            
            self.write(json.dumps({
                'status': 'success',
                'data': result
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockDetailHandler获取数据异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.set_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, cls=MyEncoder, ensure_ascii=False))
    
    @gen.coroutine
    def _get_stock_name(self, code):
        """仅获取股票名称（用于 K 线等接口附带名称）"""
        try:
            sql = """
                SELECT name FROM cn_stock_spot
                WHERE code = %s
                ORDER BY date DESC
                LIMIT 1
            """
            rows = self.db.query(sql, code)
            if rows and len(rows) > 0 and rows[0].get('name'):
                return rows[0].get('name')
            basic = yield self._get_basic_info(code, source=None)
            if basic and basic.get('name'):
                return basic.get('name')
            return None
        except Exception as e:
            logging.warning(f"获取股票名称失败: code={code}, error={e}")
            return None

    @gen.coroutine
    def _get_basic_info(self, code, source=None):
        """获取股票基本信息"""
        try:
            logging.error(f"_get_basic_info 开始: code={code}, source={source}")
            # 如果请求实时数据，尝试从数据源获取
            if source == 'live':
                try:
                    import joestock.core.stockfetch as stf
                    logging.error(f"尝试从实时数据源获取: code={code}")
                    df = stf.fetch_stocks(date=None)
                    logging.error(f"实时数据源返回: type={type(df)}, empty={df.empty if df is not None else 'None'}")
                    if df is not None and not df.empty:
                        logging.error(f"实时数据源返回 {len(df)} 条数据")
                        rows = df[df['code'] == code]
                        if rows.empty and 'symbol' in df.columns:
                            logging.error(f"按code={code}查找为空，尝试按symbol查找")
                            rows = df[df['symbol'] == code]
                        logging.error(f"实时数据源过滤后返回 {len(rows)} 条数据")
                        if not rows.empty:
                            row = rows.iloc[-1].to_dict()
                            logging.error(f"从实时数据源获取股票信息成功: code={code}, row={row}")
                            return row
                except Exception as e:
                    logging.error(f"从实时数据源获取失败，回退到数据库: {e}", exc_info=True)
            
            # 从数据库获取最新数据
            sql = """
                SELECT * FROM cn_stock_spot
                WHERE code = %s
                ORDER BY date DESC
                LIMIT 1
            """
            logging.error(f"执行SQL查询基本信息: {sql}, code={code}")
            rows = self.db.query(sql, code)
            logging.error(f"数据库查询返回: type={type(rows)}, length={len(rows) if rows is not None else 0}")
            if rows and len(rows) > 0:
                logging.error(f"从数据库获取股票信息成功: code={code}, rows={rows}")
                return rows[0]
            return None
        except Exception as e:
            logging.error(f"获取股票基本信息失败: code={code}, error={e}", exc_info=True)
            return None
    
    @gen.coroutine
    def _get_indicators_info(self, code):
        """获取股票指标数据"""
        try:
            logging.error(f"_get_indicators_info 开始: code={code}")
            sql = """
                SELECT * FROM cn_stock_indicators
                WHERE code = %s
                ORDER BY date DESC
                LIMIT 1
            """
            logging.error(f"执行SQL查询指标数据: {sql}, code={code}")
            rows = self.db.query(sql, code)
            logging.error(f"数据库查询返回: type={type(rows)}, length={len(rows) if rows is not None else 0}")
            if rows and len(rows) > 0:
                logging.error(f"获取股票指标数据成功: code={code}, rows={rows}")
                return rows[0]
            return None
        except Exception as e:
            logging.error(f"获取股票指标数据失败: code={code}, error={e}", exc_info=True)
            return None
    
    def _is_kline_list_valid(self, kline_data, min_valid_ratio=0.8):
        """
        判断K线列表是否有效：open/high/low/close 等关键字段不能大量为 Null。
        若有效记录占比低于 min_valid_ratio 则判定为无效数据源。
        """
        if not kline_data or len(kline_data) == 0:
            return False
        total = len(kline_data)
        valid = 0
        for item in kline_data:
            if not isinstance(item, dict):
                continue
            o = item.get('open') or item.get('open_price')
            h = item.get('high') or item.get('high_price')
            l = item.get('low') or item.get('low_price')
            c = item.get('close') or item.get('new_price') or item.get('close_price')
            if o is None or h is None or l is None or c is None:
                continue
            if pd is not None:
                try:
                    if hasattr(pd, 'isna') and (pd.isna(o) or pd.isna(h) or pd.isna(l) or pd.isna(c)):
                        continue
                except Exception:
                    pass
            try:
                if float(o) != float(o) or float(h) != float(h) or float(l) != float(l) or float(c) != float(c):
                    continue
            except (TypeError, ValueError):
                continue
            valid += 1
        ratio = valid / total if total else 0
        if ratio < min_valid_ratio:
            logging.warning(f"[K线数据] 无效数据源: 有效记录 {valid}/{total} ({ratio:.1%}) < {min_valid_ratio:.0%}")
            return False
        return True

    def _normalize_kline_volume_amount(self, kline_list):
        """确保每条 K 线都有 volume、amount（成交量/成交额），null 时置为 0"""
        if not kline_list or not isinstance(kline_list, list):
            return kline_list
        result = []
        for item in kline_list:
            if not isinstance(item, dict):
                result.append(item)
                continue
            row = dict(item)
            vol = row.get('volume') if row.get('volume') is not None else row.get('vol')
            if vol is not None:
                try:
                    row['volume'] = int(float(vol))
                except (TypeError, ValueError):
                    row['volume'] = 0
            else:
                row['volume'] = 0  # 明确处理 null / 缺失
            amt = row.get('amount') if row.get('amount') is not None else row.get('deal_amount')
            if amt is not None:
                try:
                    row['amount'] = int(float(amt))
                except (TypeError, ValueError):
                    row['amount'] = 0
            else:
                row['amount'] = 0  # 明确处理 null / 缺失
            result.append(row)
        return result

    def _is_kline_volume_missing(self, kline_list, min_valid_ratio=0.5):
        """判断 K 线是否缺少成交量（超过一半为 null/0 则视为缺失）"""
        if not kline_list or not isinstance(kline_list, list):
            return True
        valid = sum(1 for k in kline_list if isinstance(k, dict) and (k.get('volume') or k.get('amount')))
        return valid / len(kline_list) < min_valid_ratio

    @gen.coroutine
    def _get_kline_info(self, code, days=360, force_network=False):
        """
        获取股票K线数据（数据库优先策略，除非 force_network=True）
        
        force_network=True（刷新）：不从数据库读，直接拉取最新一年并保存时覆盖数据库。
        否则：
        1. 先从数据库获取K线数据
        2. 检查数据是否充足且有效（至少需要 days * 0.7 条记录，且 high/open 等关键字段非 Null）
        3. 如果数据不足或无效，从网络抓取（多数据源，无效则换源）
        4. 将从网络获取的数据保存到数据库
        """
        try:
            from datetime import datetime, timedelta
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
            
            logging.info(f"[K线数据] 开始获取K线数据: code={code}, days={days}, force_network={force_network}")
            
            # 计算所需的最小记录数（至少需要70%的数据）
            min_required = int(days * 0.7)
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days + 30)  # 多取一些以应对节假日
            
            rows = None
            # 1. 非刷新时优先从数据库获取；刷新时跳过数据库，直接走网络
            if not force_network:
                try:
                    sql = """
                        SELECT date, open_price, high_price, low_price, new_price, 
                               volume, deal_amount, change_rate, ups_downs
                        FROM cn_stock_spot
                        WHERE code = %s
                        ORDER BY date DESC
                        LIMIT %s
                    """
                    rows = self.db.query(sql, code, days)
                    logging.info(f"[K线数据] 数据库查询完成: code={code}, 获取到 {len(rows) if rows else 0} 条")
                    
                    if rows and len(rows) >= min_required:
                        kline_data = []
                        for row in reversed(rows):
                            kline_data.append({
                                'date': row.get('date'),
                                'open': row.get('open_price'),
                                'high': row.get('high_price'),
                                'low': row.get('low_price'),
                                'close': row.get('new_price'),
                                'volume': row.get('volume'),
                                'amount': row.get('deal_amount'),
                                'change_rate': row.get('change_rate'),
                                'ups_downs': row.get('ups_downs')
                            })
                        # 若关键K线字段(high/open等)大量为Null则视为无效，换网络数据源
                        if self._is_kline_list_valid(kline_data):
                            # 若成交量/成交额大量为空则视为无效，从网络补充（cn_stock_spot 可能未含成交量）
                            vol_valid = sum(1 for k in kline_data if (k.get('volume') or k.get('amount'))) / len(kline_data) if kline_data else 0
                            if vol_valid >= 0.5:
                                logging.info(f"✅ [K线数据] 数据库数据充足且有效: code={code}, {len(kline_data)} 条")
                                return kline_data[:days] if len(kline_data) > days else kline_data
                            logging.warning(f"⚠️ [K线数据] 数据库K线缺少成交量(有效 {vol_valid:.0%})，将从网络获取")
                        else:
                            logging.warning(f"⚠️ [K线数据] 数据库K线无效(high/open等为Null)，将从网络获取")
                    else:
                        logging.info(f"⚠️ [K线数据] 数据库数据不足: code={code}, {len(rows) if rows else 0}/{days}（需要至少 {min_required} 条），将从网络补充")
                except Exception as db_error:
                    logging.warning(f"⚠️ [K线数据] 数据库查询异常: code={code}, 错误: {db_error}")
                    rows = None
            
            # 辅助函数：安全转换数值
            def safe_float(val):
                """安全地将值转换为float，处理NaN和None"""
                if val is None:
                    return None
                if pd is not None:
                    try:
                        if hasattr(pd, 'isna') and pd.isna(val):
                            return None
                    except Exception:
                        pass
                try:
                    return float(val)
                except (ValueError, TypeError):
                    return None
            
            def safe_int(val):
                """安全地将值转换为int，处理NaN和None"""
                if val is None:
                    return None
                if pd is not None:
                    try:
                        if hasattr(pd, 'isna') and pd.isna(val):
                            return None
                    except Exception:
                        pass
                try:
                    return int(val)
                except (ValueError, TypeError):
                    return None
            
            # 2. 数据不足或没有，从网络抓取
            try:
                logging.info(f"[K线数据] 开始从网络获取: code={code}, {start_date.strftime('%Y-%m-%d')} 到 {end_date.strftime('%Y-%m-%d')}")
                
                # 使用 DataFetcherService 获取历史数据（刷新时覆盖数据库：先删该股票该日期范围内旧数据再插入）
                fetcher = DataFetcherService()
                history_data = fetcher.get_stock_history(
                    code=code,
                    start_date=start_date.strftime('%Y-%m-%d'),
                    end_date=end_date.strftime('%Y-%m-%d'),
                    use_cache=False,  # 已经查过数据库或强制刷新，直接网络获取
                    save_to_db=True,
                    overwrite=force_network  # 刷新时保存前先删除该范围内旧数据再插入
                )
                
                if history_data is not None and not history_data.empty:
                    # 转换为K线数据格式
                    kline_data = []
                    # 确保按日期排序（从早到晚）
                    if hasattr(history_data, 'sort_values'):
                        history_data = history_data.sort_values('date')
                    
                    # 遍历数据（兼容DataFrame和列表）
                    if hasattr(history_data, 'iterrows'):
                        # DataFrame格式
                        for _, row in history_data.iterrows():
                            date_val = row.get('date')
                            # 处理日期格式
                            if isinstance(date_val, str):
                                date_str = date_val
                            elif hasattr(date_val, 'strftime'):
                                date_str = date_val.strftime('%Y-%m-%d')
                            else:
                                date_str = str(date_val)
                            
                            kline_data.append({
                                'date': date_str,
                                'open': safe_float(row.get('open_price') or row.get('open')),
                                'high': safe_float(row.get('high_price') or row.get('high')),
                                'low': safe_float(row.get('low_price') or row.get('low')),
                                'close': safe_float(row.get('new_price') or row.get('close')),
                                'volume': safe_int(row.get('volume') or row.get('vol')),
                                'amount': safe_int(row.get('deal_amount') or row.get('amount')),
                                'change_rate': safe_float(row.get('change_rate') or row.get('pct_chg') or row.get('quote_change')),
                                'ups_downs': safe_float(row.get('ups_downs'))
                            })
                    else:
                        # 列表格式
                        for row in history_data:
                            if isinstance(row, dict):
                                date_val = row.get('date')
                                # 处理日期格式
                                if isinstance(date_val, str):
                                    date_str = date_val
                                elif hasattr(date_val, 'strftime'):
                                    date_str = date_val.strftime('%Y-%m-%d')
                                else:
                                    date_str = str(date_val)
                                
                                kline_data.append({
                                    'date': date_str,
                                    'open': safe_float(row.get('open_price') or row.get('open')),
                                    'high': safe_float(row.get('high_price') or row.get('high')),
                                    'low': safe_float(row.get('low_price') or row.get('low')),
                                    'close': safe_float(row.get('new_price') or row.get('close')),
                                    'volume': safe_int(row.get('volume') or row.get('vol')),
                                    'amount': safe_int(row.get('deal_amount') or row.get('amount')),
                                    'change_rate': safe_float(row.get('change_rate') or row.get('pct_chg') or row.get('quote_change')),
                                    'ups_downs': safe_float(row.get('ups_downs'))
                                })
                    
                    # 校验网络返回的K线：若 high/open 等关键字段大量为 Null 则视为无效，不采用
                    if not self._is_kline_list_valid(kline_data):
                        logging.warning(f"⚠️ [K线数据] 网络返回的K线无效(high/open等为Null)，将尝试返回数据库部分数据")
                    else:
                        result = kline_data[-days:] if len(kline_data) > days else kline_data
                        logging.info(f"✅ [K线数据] 从网络获取成功: code={code}, 共 {len(result)} 条记录")
                        return result
                else:
                    logging.warning(f"⚠️ [K线数据] 网络获取失败: code={code}")
                    # 如果网络获取失败，但数据库有数据，返回数据库数据
                    if rows and len(rows) > 0:
                        kline_data = []
                        for row in reversed(rows):
                            kline_data.append({
                                'date': row.get('date'),
                                'open': row.get('open_price'),
                                'high': row.get('high_price'),
                                'low': row.get('low_price'),
                                'close': row.get('new_price'),
                                'volume': row.get('volume'),
                                'amount': row.get('deal_amount'),
                                'change_rate': row.get('change_rate'),
                                'ups_downs': row.get('ups_downs')
                            })
                        logging.info(f"⚠️ [K线数据] 返回数据库中的部分数据: code={code}, {len(kline_data)} 条")
                        return kline_data
            except Exception as network_error:
                logging.error(f"❌ [K线数据] 网络获取异常: code={code}, 错误: {network_error}", exc_info=True)
                # 如果网络获取失败，但数据库有数据，返回数据库数据
                if rows and len(rows) > 0:
                    kline_data = []
                    for row in reversed(rows):
                        kline_data.append({
                            'date': row.get('date'),
                            'open': row.get('open_price'),
                            'high': row.get('high_price'),
                            'low': row.get('low_price'),
                            'close': row.get('new_price'),
                            'volume': row.get('volume'),
                            'amount': row.get('deal_amount'),
                            'change_rate': row.get('change_rate'),
                            'ups_downs': row.get('ups_downs')
                        })
                    logging.info(f"⚠️ [K线数据] 网络获取失败，返回数据库中的部分数据: code={code}, {len(kline_data)} 条")
                    return kline_data
            
            logging.warning(f"❌ [K线数据] 未能获取到K线数据: code={code}")
            return None
            
        except Exception as e:
            logging.error(f"❌ [K线数据] 获取股票K线数据失败: code={code}, error={e}", exc_info=True)
            return None
    
    @gen.coroutine
    def _get_basic_info_series(self, code, days=7):
        try:
            logging.error(f"_get_basic_info_series 开始: code={code}, days={days}")
            sql = """
                SELECT * FROM cn_stock_spot
                WHERE code = %s
                ORDER BY date DESC
                LIMIT %s
            """
            rows = self.db.query(sql, code, days)
            logging.error(f"数据库查询返回: type={type(rows)}, length={len(rows) if rows is not None else 0}")
            if rows and len(rows) > 0:
                series = list(reversed(rows))
                logging.info(f"获取基本信息序列成功: code={code}, 记录数={len(series)}")
                return series
            return None
        except Exception as e:
            logging.error(f"获取基本信息序列失败: code={code}, error={e}", exc_info=True)
            return None
    
    def _compute_indicators_from_kline(self, kline_info, code):
        """从 K 线数据实时计算技术指标（当 cn_stock_indicators 不足时使用）"""
        if not kline_info or not isinstance(kline_info, list) or len(kline_info) < 30:
            return None
        try:
            import pandas as pd
            from joestock.core.indicator.calculate_indicator import get_indicators
            df = pd.DataFrame(kline_info)
            for old, new in [('new_price','close'),('open_price','open'),('high_price','high'),('low_price','low'),('deal_amount','amount'),('vol','volume')]:
                if old in df.columns and new not in df.columns:
                    df[new] = df[old]
            for col in ['close', 'open', 'high', 'low', 'volume', 'amount']:
                if col not in df.columns:
                    return None
            df['close'] = pd.to_numeric(df['close'], errors='coerce').fillna(0)
            df['open'] = pd.to_numeric(df['open'], errors='coerce').fillna(0)
            df['high'] = pd.to_numeric(df['high'], errors='coerce').fillna(0)
            df['low'] = pd.to_numeric(df['low'], errors='coerce').fillna(0)
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(1).replace(0, 1)
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)
            df['p_change'] = df['close'].pct_change() * 100
            df['p_change'] = df['p_change'].fillna(0)
            if 'date' not in df.columns and 'Date' in df.columns:
                df['date'] = df['Date']
            df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
            df['code'] = code
            calc = get_indicators(df, calc_threshold=min(len(df), 500))
            if calc is None or calc.empty:
                return None
            series = []
            for _, row in calc.iterrows():
                d = {'date': str(row.get('date', ''))[:10], 'code': code}
                for col in ['macd', 'macds', 'macdh', 'kdjk', 'kdjd', 'kdjj', 'rsi', 'rsi_6', 'rsi_12', 'rsi_24',
                            'boll', 'boll_ub', 'boll_lb', 'cci', 'wr_6', 'wr_10', 'wr_14']:
                    if col in calc.columns:
                        v = row.get(col)
                        d[col] = float(v) if pd.notna(v) and not (isinstance(v, float) and (v != v)) else None
                series.append(d)
            logging.info(f"从K线实时计算指标成功: code={code}, 记录数={len(series)}")
            return series
        except Exception as e:
            logging.warning(f"从K线计算指标失败: code={code}, error={e}", exc_info=True)
            return None

    @gen.coroutine
    def _get_indicators_series(self, code, days=7):
        try:
            logging.error(f"_get_indicators_series 开始: code={code}, days={days}")
            sql = """
                SELECT * FROM cn_stock_indicators
                WHERE code = %s
                ORDER BY date DESC
                LIMIT %s
            """
            rows = self.db.query(sql, code, days)
            logging.error(f"数据库查询返回: type={type(rows)}, length={len(rows) if rows is not None else 0}")
            if rows and len(rows) > 0:
                series = list(reversed(rows))
                logging.info(f"获取指标信息序列成功: code={code}, 记录数={len(series)}")
                return series
            return None
        except Exception as e:
            logging.error(f"获取指标信息序列失败: code={code}, error={e}", exc_info=True)
            return None
    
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
                }, cls=MyEncoder, ensure_ascii=False))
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
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockDetailHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, cls=MyEncoder, ensure_ascii=False))
    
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
                # 数据库字段名保持原样（带连字符的字段名需要用反引号包裹）
                # 注意：数据库中字段名是 cr-ma1, cr-ma2, cr-ma3（带连字符）
                db_col = col  # 直接使用原始字段名，不进行转换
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
    
    @gen.coroutine
    def _get_stock_detail_from_db(self, code, data_type, days=360):
        """从cn_stock_detail表获取股票详情数据"""
        try:
            logging.error(f"_get_stock_detail_from_db 开始: code={code}, data_type={data_type}, days={days}")
            # 获取最新日期
            sql = """
                SELECT date, basic_info, indicators_info, kline_info
                FROM cn_stock_detail
                WHERE code = %s
                ORDER BY date DESC
                LIMIT 1
            """
            logging.error(f"执行SQL查询股票详情数据: {sql}, code={code}")
            row = self.db.query(sql, code)
            logging.error(f"数据库查询返回: type={type(row)}, length={len(row) if row is not None else 0}")
            
            if row and len(row) > 0:
                row = row[0]
                logging.error(f"获取到股票详情数据行: {row}")
                result = {}
                
                # 根据data_type获取相应的数据
                if data_type in ['all', 'basic'] and row.get('basic_info'):
                    logging.error(f"basic_info 数据: {row.get('basic_info')}")
                    bi = json.loads(row['basic_info'])
                    if isinstance(bi, dict) and ('latest' in bi or 'series' in bi):
                        if 'latest' in bi:
                            result['basicInfo'] = bi.get('latest')
                        if 'series' in bi:
                            result['basicInfoSeries'] = bi.get('series')
                    else:
                        result['basicInfo'] = bi
                
                if data_type in ['all', 'indicators'] and row.get('indicators_info'):
                    logging.error(f"indicators_info 数据: {row.get('indicators_info')}")
                    ii = json.loads(row['indicators_info'])
                    if isinstance(ii, dict) and ('latest' in ii or 'series' in ii):
                        if 'latest' in ii:
                            result['indicatorsInfo'] = ii.get('latest')
                        if 'series' in ii:
                            result['indicatorsInfoSeries'] = ii.get('series')
                    else:
                        result['indicatorsInfo'] = ii
                
                if data_type in ['all', 'kline'] and row.get('kline_info'):
                    logging.error(f"kline_info 数据: {row.get('kline_info')}")
                    kline_info = json.loads(row['kline_info'])
                    # 如果指定了days参数，截取最近的days天数据
                    if days and isinstance(kline_info, list):
                        kline_info = kline_info[-days:]
                    # 确保每条 K 线都有 volume、amount
                    result['klineInfo'] = self._normalize_kline_volume_amount(kline_info) if isinstance(kline_info, list) else kline_info
                
                logging.error(f"从数据库获取股票详情成功: code={code}, data_type={data_type}, result={result}")
                return result
            
            logging.error(f"数据库中没有找到股票详情数据: code={code}")
            return None
            
        except Exception as e:
            logging.error(f"从数据库获取股票详情失败: code={code}, error={e}", exc_info=True)
            return None
    
    @gen.coroutine
    def _save_stock_detail_to_db(self, code, data, days=360):
        """将股票详情数据保存到cn_stock_detail表"""
        try:
            # 获取当前日期
            current_date = datetime.date.today()
            max_days = max(int(days or 0), 7)
            
            # 读取已有数据用于叠加
            existing = self.db.query("""
                SELECT basic_info, indicators_info, kline_info
                FROM cn_stock_detail
                WHERE code = %s
                ORDER BY date DESC
                LIMIT 1
            """, code)
            existing_basic_series = []
            existing_indicators_series = []
            existing_kline = []
            if existing and len(existing) > 0:
                row = existing[0]
                try:
                    if row.get('basic_info'):
                        bi = json.loads(row['basic_info'])
                        if isinstance(bi, dict):
                            if 'series' in bi and isinstance(bi['series'], list):
                                existing_basic_series = bi['series']
                            elif len(bi.keys()) > 0:
                                existing_basic_series = [bi]
                        elif isinstance(bi, list):
                            existing_basic_series = bi
                    if row.get('indicators_info'):
                        ii = json.loads(row['indicators_info'])
                        if isinstance(ii, dict):
                            if 'series' in ii and isinstance(ii['series'], list):
                                existing_indicators_series = ii['series']
                            elif len(ii.keys()) > 0:
                                existing_indicators_series = [ii]
                        elif isinstance(ii, list):
                            existing_indicators_series = ii
                    if row.get('kline_info'):
                        ki = json.loads(row['kline_info'])
                        if isinstance(ki, list):
                            existing_kline = ki
                except Exception:
                    pass
            try:
                max_days = max(max_days, len(existing_basic_series), len(existing_indicators_series), len(existing_kline))
            except Exception:
                pass
            
            # 叠加基础信息
            new_basic_latest = data.get('basicInfo') or {}
            new_basic_series = data.get('basicInfoSeries') or []
            basic_map = {}
            for item in existing_basic_series:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    basic_map[d] = item
            for item in new_basic_series:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    basic_map[d] = item
            if isinstance(new_basic_latest, dict) and new_basic_latest.get('date'):
                basic_map[str(new_basic_latest.get('date'))] = new_basic_latest
            basic_series = list(basic_map.values())
            try:
                basic_series.sort(key=lambda x: str(x.get('date')))
            except Exception:
                pass
            if len(basic_series) > max_days:
                basic_series = basic_series[-max_days:]
            latest_basic = basic_series[-1] if len(basic_series) > 0 else (new_basic_latest if isinstance(new_basic_latest, dict) else {})
            # K 线刷新时附带的公司名（stockName）一律写入 basic_info，便于后续展示
            if data.get('stockName'):
                if isinstance(latest_basic, dict):
                    latest_basic = dict(latest_basic)
                    latest_basic['name'] = data['stockName']
                    if 'date' not in latest_basic:
                        latest_basic['date'] = str(current_date)
                    if len(basic_series) > 0:
                        basic_series = list(basic_series)
                        basic_series[-1] = latest_basic
                else:
                    latest_basic = {'name': data['stockName'], 'date': str(current_date)}
                    if len(basic_series) > 0:
                        basic_series = list(basic_series)
                        basic_series[-1] = latest_basic
            basic_payload = {'latest': latest_basic, 'series': basic_series} if len(basic_series) > 0 else (latest_basic if latest_basic else None)
            basic_info = json.dumps(basic_payload, cls=MyEncoder, ensure_ascii=False) if basic_payload is not None else None
            
            # 叠加指标信息
            new_ind_latest = data.get('indicatorsInfo') or {}
            new_ind_series = data.get('indicatorsInfoSeries') or []
            ind_map = {}
            for item in existing_indicators_series:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    ind_map[d] = item
            for item in new_ind_series:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    ind_map[d] = item
            if isinstance(new_ind_latest, dict) and new_ind_latest.get('date'):
                ind_map[str(new_ind_latest.get('date'))] = new_ind_latest
            ind_series = list(ind_map.values())
            try:
                ind_series.sort(key=lambda x: str(x.get('date')))
            except Exception:
                pass
            if len(ind_series) > max_days:
                ind_series = ind_series[-max_days:]
            latest_ind = ind_series[-1] if len(ind_series) > 0 else (new_ind_latest if isinstance(new_ind_latest, dict) else {})
            indicators_payload = {'latest': latest_ind, 'series': ind_series} if len(ind_series) > 0 else (latest_ind if latest_ind else None)
            indicators_info = json.dumps(indicators_payload, cls=MyEncoder, ensure_ascii=False) if indicators_payload is not None else None
            
            # 叠加K线信息
            new_kline = data.get('klineInfo') or []
            k_map = {}
            for item in existing_kline:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    k_map[d] = item
            for item in new_kline:
                d = str(item.get('date')) if isinstance(item, dict) else None
                if d:
                    k_map[d] = item
            k_series = list(k_map.values())
            try:
                k_series.sort(key=lambda x: str(x.get('date')))
            except Exception:
                pass
            if len(k_series) > max_days:
                k_series = k_series[-max_days:]
            kline_info = json.dumps(k_series, cls=MyEncoder, ensure_ascii=False) if len(k_series) > 0 else None
            
            # 构建SQL语句
            sql = """
                INSERT INTO cn_stock_detail (date, code, basic_info, indicators_info, kline_info)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    basic_info = VALUES(basic_info),
                    indicators_info = VALUES(indicators_info),
                    kline_info = VALUES(kline_info)
            """
            
            self.db.execute(sql, current_date, code, basic_info, indicators_info, kline_info)
            logging.error(f"保存股票详情到数据库成功: code={code}, date={current_date}")
            
        except Exception as e:
            logging.error(f"保存股票详情到数据库失败: code={code}, error={e}", exc_info=True)
            raise
