#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动交易管理 Handler
"""

import json
import logging
from tornado import gen
import tornado.escape
import joestock.web.base as webBase
from joestock.web.user_utils import get_user_id_from_session
import joestock.lib.torndb as torndb
from joestock.lib.database import MYSQL_CONN_TORNDB

__author__ = 'joe'
__date__ = '2024/12/20'


class AutoTradeConfigHandler(webBase.BaseHandler):
    """自动交易配置 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取交易配置"""
        try:
            user_id = get_user_id_from_session(self)
            config_id = self.get_argument('config_id', None)
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                if config_id:
                    # 获取单个配置
                    sql = "SELECT * FROM auto_trade_config WHERE id = %s"
                    config = db.get(sql, int(config_id))
                    if config and (config.get('user_id') == user_id or config.get('user_id') is None):
                        # 解析客户端配置
                        client_config_json = config.get('client_config_json')
                        if client_config_json:
                            try:
                                config['client_config'] = json.loads(client_config_json)
                            except:
                                config['client_config'] = {}
                        self.write(tornado.escape.json_encode({
                            'status': 'success',
                            'data': config
                        }))
                    else:
                        self.set_status(404)
                        self.write(tornado.escape.json_encode({
                            'status': 'error',
                            'message': '配置不存在或无权限访问'
                        }))
                else:
                    # 获取用户配置列表
                    sql = """
                        SELECT * FROM auto_trade_config 
                        WHERE user_id = %s OR user_id IS NULL
                        ORDER BY created_at DESC
                    """
                    configs = db.query(sql, user_id) or []
                    # 解析每个配置的客户端配置
                    for config in configs:
                        client_config_json = config.get('client_config_json')
                        if client_config_json:
                            try:
                                config['client_config'] = json.loads(client_config_json)
                            except:
                                config['client_config'] = {}
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'data': configs
                    }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeConfigHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))
    
    @gen.coroutine
    def post(self):
        """创建或更新交易配置"""
        try:
            user_id = get_user_id_from_session(self)
            data = json.loads(self.request.body.decode('utf-8'))
            
            config_id = data.get('id')
            strategy_name = data.get('strategy_name', '')
            strategy_type = data.get('strategy_type', 'strategy')
            is_enabled = data.get('is_enabled', 1)
            broker = data.get('broker', '')
            client_config = data.get('client_config', {})
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                if config_id:
                    # 更新配置
                    client_config_json = json.dumps(client_config, ensure_ascii=False) if client_config else None
                    sql = """
                        UPDATE auto_trade_config 
                        SET strategy_name = %s, strategy_type = %s, is_enabled = %s,
                            broker = %s, client_config_json = %s,
                            max_position_count = %s, max_single_position_ratio = %s,
                            max_total_position_ratio = %s, min_trade_amount = %s,
                            max_trade_amount = %s, stop_loss_ratio = %s,
                            take_profit_ratio = %s, trade_time_start = %s,
                            trade_time_end = %s, config_json = %s,
                            updated_at = NOW()
                        WHERE id = %s AND (user_id = %s OR user_id IS NULL)
                    """
                    config_json = json.dumps(data.get('config_json', {}), ensure_ascii=False)
                    db.execute(sql,
                        strategy_name, strategy_type, is_enabled,
                        broker, client_config_json,
                        data.get('max_position_count', 10),
                        data.get('max_single_position_ratio', 20.0),
                        data.get('max_total_position_ratio', 80.0),
                        data.get('min_trade_amount', 1000.0),
                        data.get('max_trade_amount', 100000.0),
                        data.get('stop_loss_ratio', 5.0),
                        data.get('take_profit_ratio', 10.0),
                        data.get('trade_time_start', '09:30:00'),
                        data.get('trade_time_end', '15:00:00'),
                        config_json, config_id, user_id
                    )
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'message': '配置更新成功'
                    }))
                else:
                    # 创建配置
                    client_config_json = json.dumps(client_config, ensure_ascii=False) if client_config else None
                    sql = """
                        INSERT INTO auto_trade_config 
                        (user_id, broker, client_config_json, strategy_name, strategy_type, is_enabled,
                         max_position_count, max_single_position_ratio,
                         max_total_position_ratio, min_trade_amount,
                         max_trade_amount, stop_loss_ratio, take_profit_ratio,
                         trade_time_start, trade_time_end, config_json)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    config_json = json.dumps(data.get('config_json', {}), ensure_ascii=False)
                    config_id = db.execute(sql,
                        user_id, broker, client_config_json,
                        strategy_name, strategy_type, is_enabled,
                        data.get('max_position_count', 10),
                        data.get('max_single_position_ratio', 20.0),
                        data.get('max_total_position_ratio', 80.0),
                        data.get('min_trade_amount', 1000.0),
                        data.get('max_trade_amount', 100000.0),
                        data.get('stop_loss_ratio', 5.0),
                        data.get('take_profit_ratio', 10.0),
                        data.get('trade_time_start', '09:30:00'),
                        data.get('trade_time_end', '15:00:00'),
                        config_json
                    )
                    self.write(tornado.escape.json_encode({
                        'status': 'success',
                        'message': '配置创建成功',
                        'data': {'id': config_id}
                    }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeConfigHandler.post处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))
    
    @gen.coroutine
    def delete(self):
        """删除交易配置"""
        try:
            user_id = get_user_id_from_session(self)
            config_id = self.get_argument('config_id')
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                sql = "DELETE FROM auto_trade_config WHERE id = %s AND user_id = %s"
                db.execute(sql, int(config_id), user_id)
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'message': '配置删除成功'
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeConfigHandler.delete处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class AutoTradeOrdersHandler(webBase.BaseHandler):
    """自动交易订单 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取订单列表"""
        try:
            user_id = get_user_id_from_session(self)
            status = self.get_argument('status', None)
            page = int(self.get_argument('page', 1))
            page_size = int(self.get_argument('page_size', 20))
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 获取总数
                count_sql = "SELECT COUNT(*) as total FROM auto_trade_orders WHERE user_id = %s"
                if status:
                    count_sql += " AND status = %s"
                    total = db.get(count_sql, user_id, status)['total']
                else:
                    total = db.get(count_sql, user_id)['total']
                
                # 获取订单列表
                sql = """
                    SELECT * FROM auto_trade_orders 
                    WHERE user_id = %s
                """
                params = [user_id]
                if status:
                    sql += " AND status = %s"
                    params.append(status)
                
                sql += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
                params.extend([page_size, (page - 1) * page_size])
                
                orders = db.query(sql, *params)
                
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': {
                        'orders': orders or [],
                        'total': total,
                        'page': page,
                        'page_size': page_size
                    }
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeOrdersHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))
    
    @gen.coroutine
    def post(self):
        """创建手动交易订单"""
        try:
            user_id = get_user_id_from_session(self)
            data = json.loads(self.request.body.decode('utf-8'))
            
            code = data.get('code', '').strip()
            name = data.get('name', '').strip()
            trade_type = data.get('trade_type', '').strip().lower()  # buy or sell
            price = float(data.get('price', 0))
            amount = int(data.get('amount', 0))
            reason = data.get('reason', '手动交易').strip()
            config_id = data.get('config_id', None)
            
            # 验证参数
            if not code or len(code) != 6:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '股票代码无效'
                }))
                return
            
            if trade_type not in ['buy', 'sell']:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '交易类型必须是 buy 或 sell'
                }))
                return
            
            if price <= 0:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '价格必须大于0'
                }))
                return
            
            if amount <= 0 or amount % 100 != 0:
                self.set_status(400)
                self.write(tornado.escape.json_encode({
                    'status': 'error',
                    'message': '数量必须大于0且为100的整数倍'
                }))
                return
            
            # 获取用户的交易配置（用于获取 config_id）
            if not config_id:
                db = torndb.Connection(**MYSQL_CONN_TORNDB)
                try:
                    config_sql = """
                        SELECT id FROM auto_trade_config 
                        WHERE user_id = %s AND is_enabled = 1
                        ORDER BY created_at DESC LIMIT 1
                    """
                    config = db.get(config_sql, user_id)
                    if config:
                        config_id = config.get('id')
                finally:
                    db.close()
            
            # 创建订单
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                sql = """
                    INSERT INTO auto_trade_orders 
                    (user_id, config_id, code, name, trade_type, order_type, price, amount, 
                     status, strategy_name, reason)
                    VALUES (%s, %s, %s, %s, %s, 'limit', %s, %s, 'pending', 'manual', %s)
                """
                order_id = db.execute(sql, user_id, config_id, code, name, trade_type, 
                                    price, amount, reason)
                
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'message': '手动交易订单创建成功',
                    'data': {'id': order_id}
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeOrdersHandler.post处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class AutoTradePositionsHandler(webBase.BaseHandler):
    """自动交易持仓 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取持仓列表"""
        try:
            user_id = get_user_id_from_session(self)
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                sql = """
                    SELECT * FROM auto_trade_positions 
                    WHERE user_id = %s AND amount > 0
                    ORDER BY created_at DESC
                """
                positions = db.query(sql, user_id)
                
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': positions or []
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradePositionsHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class AutoTradeStatisticsHandler(webBase.BaseHandler):
    """自动交易统计 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取交易统计"""
        try:
            user_id = get_user_id_from_session(self)
            start_date = self.get_argument('start_date', None)
            end_date = self.get_argument('end_date', None)
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 获取今日统计
                today = db.get("""
                    SELECT * FROM auto_trade_statistics 
                    WHERE user_id = %s AND date = CURDATE()
                """, user_id)
                
                # 获取历史统计
                sql = """
                    SELECT * FROM auto_trade_statistics 
                    WHERE user_id = %s
                """
                params = [user_id]
                if start_date:
                    sql += " AND date >= %s"
                    params.append(start_date)
                if end_date:
                    sql += " AND date <= %s"
                    params.append(end_date)
                
                sql += " ORDER BY date DESC LIMIT 30"
                history = db.query(sql, *params)
                
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': {
                        'today': today,
                        'history': history or []
                    }
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeStatisticsHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))


class AutoTradeLogsHandler(webBase.BaseHandler):
    """自动交易日志 Handler"""
    
    @gen.coroutine
    def get(self):
        """获取交易日志"""
        try:
            user_id = get_user_id_from_session(self)
            log_type = self.get_argument('log_type', None)
            page = int(self.get_argument('page', 1))
            page_size = int(self.get_argument('page_size', 50))
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 获取总数
                count_sql = "SELECT COUNT(*) as total FROM auto_trade_logs WHERE user_id = %s"
                if log_type:
                    count_sql += " AND log_type = %s"
                    total = db.get(count_sql, user_id, log_type)['total']
                else:
                    total = db.get(count_sql, user_id)['total']
                
                # 获取日志列表
                sql = """
                    SELECT * FROM auto_trade_logs 
                    WHERE user_id = %s
                """
                params = [user_id]
                if log_type:
                    sql += " AND log_type = %s"
                    params.append(log_type)
                
                sql += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
                params.extend([page_size, (page - 1) * page_size])
                
                logs = db.query(sql, *params)
                
                self.write(tornado.escape.json_encode({
                    'status': 'success',
                    'data': {
                        'logs': logs or [],
                        'total': total,
                        'page': page,
                        'page_size': page_size
                    }
                }))
            finally:
                db.close()
        except Exception as e:
            logging.error(f"AutoTradeLogsHandler.get处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.write(tornado.escape.json_encode({
                'status': 'error',
                'message': str(e)
            }))

