#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动交易引擎
提供风险控制、订单管理、持仓管理等功能
"""

import logging
import json
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
import joestock.lib.database as mdb
import joestock.lib.torndb as torndb
from joestock.lib.database import MYSQL_CONN_TORNDB
import joestock.lib.trade_time as trade_time

__author__ = 'joe'
__date__ = '2024/12/20'


class RiskController:
    """风险控制器"""
    
    def __init__(self, config: Dict):
        """
        初始化风险控制器
        
        Args:
            config: 风险控制配置
        """
        self.config = config
        self.max_position_count = config.get('max_position_count', 10)
        self.max_single_position_ratio = Decimal(str(config.get('max_single_position_ratio', 20.0)))
        self.max_total_position_ratio = Decimal(str(config.get('max_total_position_ratio', 80.0)))
        self.min_trade_amount = Decimal(str(config.get('min_trade_amount', 1000.0)))
        self.max_trade_amount = Decimal(str(config.get('max_trade_amount', 100000.0)))
        self.stop_loss_ratio = Decimal(str(config.get('stop_loss_ratio', 5.0)))
        self.take_profit_ratio = Decimal(str(config.get('take_profit_ratio', 10.0)))
    
    def check_trade_time(self) -> bool:
        """检查是否在交易时间内"""
        now = datetime.now()
        if not trade_time.is_trade_date(now.date()):
            return False
        
        if not trade_time.is_tradetime(now):
            return False
        
        trade_start = self.config.get('trade_time_start', '09:30:00')
        trade_end = self.config.get('trade_time_end', '15:00:00')
        
        current_time = now.time()
        start_time = datetime.strptime(trade_start, '%H:%M:%S').time()
        end_time = datetime.strptime(trade_end, '%H:%M:%S').time()
        
        return start_time <= current_time <= end_time
    
    def check_buy_risk(self, user_id: Optional[int], code: str, price: Decimal, amount: int, 
                       balance: Decimal, positions: List[Dict]) -> Tuple[bool, str]:
        """
        检查买入风险
        
        Returns:
            (是否通过, 错误信息)
        """
        trade_amount = price * Decimal(amount)
        
        # 检查价格有效性
        if price <= 0:
            return False, f"价格 {price} 无效"
        
        # 检查数量有效性
        if amount <= 0 or amount % 100 != 0:
            return False, f"交易数量 {amount} 无效（必须是100的整数倍）"
        
        # 检查最小交易金额
        if trade_amount < self.min_trade_amount:
            return False, f"交易金额 {trade_amount} 小于最小交易金额 {self.min_trade_amount}"
        
        # 检查最大交易金额
        if trade_amount > self.max_trade_amount:
            return False, f"交易金额 {trade_amount} 超过最大交易金额 {self.max_trade_amount}"
        
        # 检查可用资金（预留5%缓冲）
        required_amount = trade_amount * Decimal('1.05')  # 考虑手续费等
        if required_amount > balance:
            return False, f"交易金额 {trade_amount} 超过可用资金 {balance}（考虑手续费后需要 {required_amount}）"
        
        # 检查是否已持有该股票
        existing_position = next((p for p in positions if p.get('code') == code), None)
        if existing_position:
            # 如果已持有，检查加仓后是否超过单股限制
            existing_value = Decimal(str(existing_position.get('market_value', 0)))
            total_assets = balance + sum(Decimal(str(p.get('market_value', 0))) for p in positions)
            if total_assets > 0:
                new_position_ratio = ((existing_value + trade_amount) / total_assets) * 100
                if new_position_ratio > self.max_single_position_ratio:
                    return False, f"加仓后单只股票仓位比例 {new_position_ratio:.2f}% 超过最大比例 {self.max_single_position_ratio}%"
        
        # 检查持仓数量
        if len(positions) >= self.max_position_count:
            return False, f"持仓数量 {len(positions)} 已达到最大持仓数量 {self.max_position_count}"
        
        # 检查单只股票仓位（新买入）
        if not existing_position:
            total_assets = balance + sum(Decimal(str(p.get('market_value', 0))) for p in positions)
            if total_assets > 0:
                position_ratio = (trade_amount / total_assets) * 100
                if position_ratio > self.max_single_position_ratio:
                    return False, f"单只股票仓位比例 {position_ratio:.2f}% 超过最大比例 {self.max_single_position_ratio}%"
        
        # 检查总仓位
        current_position_value = sum(Decimal(str(p.get('market_value', 0))) for p in positions)
        total_assets = balance + current_position_value
        if total_assets > 0:
            total_position_ratio = ((current_position_value + trade_amount) / total_assets) * 100
            if total_position_ratio > self.max_total_position_ratio:
                return False, f"总仓位比例 {total_position_ratio:.2f}% 超过最大比例 {self.max_total_position_ratio}%"
        
        return True, ""
    
    def check_sell_risk(self, user_id: Optional[int], code: str, amount: int, 
                       position: Optional[Dict]) -> Tuple[bool, str]:
        """
        检查卖出风险
        
        Returns:
            (是否通过, 错误信息)
        """
        if not position:
            return False, f"未找到股票 {code} 的持仓"
        
        available_amount = position.get('available_amount', 0)
        if amount > available_amount:
            return False, f"卖出数量 {amount} 超过可用数量 {available_amount}"
        
        return True, ""
    
    def calculate_stop_loss_price(self, cost_price: Decimal) -> Decimal:
        """计算止损价"""
        return cost_price * (1 - self.stop_loss_ratio / 100)
    
    def calculate_take_profit_price(self, cost_price: Decimal) -> Decimal:
        """计算止盈价"""
        return cost_price * (1 + self.take_profit_ratio / 100)


class OrderManager:
    """订单管理器"""
    
    def __init__(self, user_id: Optional[int] = None):
        self.user_id = user_id
    
    def get_failed_orders(self, limit: int = 10) -> List[Dict]:
        """获取失败的订单（用于重试）"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_orders 
                WHERE user_id = %s AND status = 'failed'
                AND created_at >= DATE_SUB(NOW(), INTERVAL 1 DAY)
                ORDER BY created_at DESC LIMIT %s
            """
            return db.query(sql, self.user_id, limit) or []
        finally:
            db.close()
    
    def create_order(self, config_id: int, code: str, name: str, trade_type: str,
                    price: Decimal, amount: int, strategy_name: str, reason: str,
                    order_type: str = 'limit') -> int:
        """创建订单"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                INSERT INTO auto_trade_orders 
                (user_id, config_id, code, name, trade_type, order_type, price, amount, 
                 status, strategy_name, reason)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            order_id = db.execute(sql,
                self.user_id, config_id, code, name, trade_type, order_type,
                float(price), amount, 'pending', strategy_name, reason
            )
            return order_id
        finally:
            db.close()
    
    def update_order(self, order_id: int, order_no: Optional[str] = None,
                    status: Optional[str] = None, amount_filled: Optional[int] = None,
                    price_filled: Optional[Decimal] = None, error_message: Optional[str] = None):
        """更新订单"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            updates = []
            params = []
            
            if order_no is not None:
                updates.append("order_no = %s")
                params.append(order_no)
            if status is not None:
                updates.append("status = %s")
                params.append(status)
            if amount_filled is not None:
                updates.append("amount_filled = %s")
                params.append(amount_filled)
            if price_filled is not None:
                updates.append("price_filled = %s")
                params.append(float(price_filled))
            if error_message is not None:
                updates.append("error_message = %s")
                params.append(error_message)
            
            if status == 'filled' or status == 'partial':
                updates.append("filled_at = NOW()")
            
            if updates:
                updates.append("updated_at = NOW()")
                params.append(order_id)
                sql = f"UPDATE auto_trade_orders SET {', '.join(updates)} WHERE id = %s"
                db.execute(sql, *params)
        finally:
            db.close()
    
    def get_orders(self, status: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """获取订单列表"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_orders 
                WHERE user_id = %s
            """
            params = [self.user_id]
            
            if status:
                sql += " AND status = %s"
                params.append(status)
            
            sql += " ORDER BY created_at DESC LIMIT %s"
            params.append(limit)
            
            return db.query(sql, *params) or []
        finally:
            db.close()
    
    def log_trade(self, log_type: str, message: str, order_id: Optional[int] = None,
                  code: Optional[str] = None, details: Optional[Dict] = None):
        """记录交易日志"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                INSERT INTO auto_trade_logs 
                (user_id, log_type, order_id, code, message, details)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            details_json = json.dumps(details, ensure_ascii=False) if details else None
            db.execute(sql, self.user_id, log_type, order_id, code, message, details_json)
        finally:
            db.close()


class PositionManager:
    """持仓管理器"""
    
    def __init__(self, user_id: Optional[int] = None):
        self.user_id = user_id
    
    def update_position(self, code: str, name: str, amount: int, price: Decimal,
                       trade_type: str, strategy_name: str):
        """更新持仓"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            # 获取当前持仓
            sql = "SELECT * FROM auto_trade_positions WHERE user_id = %s AND code = %s"
            position = db.get(sql, self.user_id, code)
            
            if trade_type == 'buy':
                if position:
                    # 更新持仓
                    total_amount = position['amount'] + amount
                    total_cost = position['cost_price'] * position['amount'] + price * amount
                    new_cost_price = total_cost / total_amount
                    
                    sql = """
                        UPDATE auto_trade_positions 
                        SET amount = %s, cost_price = %s, last_trade_date = %s,
                            strategy_name = %s, updated_at = NOW()
                        WHERE id = %s
                    """
                    db.execute(sql, total_amount, float(new_cost_price), date.today(),
                              strategy_name, position['id'])
                else:
                    # 新建持仓
                    sql = """
                        INSERT INTO auto_trade_positions 
                        (user_id, code, name, amount, cost_price, first_buy_date, 
                         last_trade_date, strategy_name)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    db.execute(sql, self.user_id, code, name, amount, float(price),
                              date.today(), date.today(), strategy_name)
            elif trade_type == 'sell':
                if position:
                    new_amount = position['amount'] - amount
                    if new_amount <= 0:
                        # 全部卖出，删除持仓
                        sql = "DELETE FROM auto_trade_positions WHERE id = %s"
                        db.execute(sql, position['id'])
                    else:
                        # 部分卖出，更新持仓
                        sql = """
                            UPDATE auto_trade_positions 
                            SET amount = %s, last_trade_date = %s, updated_at = NOW()
                            WHERE id = %s
                        """
                        db.execute(sql, new_amount, date.today(), position['id'])
                else:
                    # 无持仓，跳过
                    pass
        finally:
            db.close()
    
    def get_positions(self) -> List[Dict]:
        """获取持仓列表"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_positions 
                WHERE user_id = %s AND amount > 0
                ORDER BY created_at DESC
            """
            return db.query(sql, self.user_id) or []
        finally:
            db.close()
    
    def get_position(self, code: str) -> Optional[Dict]:
        """获取单只股票持仓"""
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_positions 
                WHERE user_id = %s AND code = %s
            """
            return db.get(sql, self.user_id, code)
        finally:
            db.close()


class AutoTradeEngine:
    """自动交易引擎"""
    
    def __init__(self, user, user_id: Optional[int] = None, config_id: Optional[int] = None):
        """
        初始化自动交易引擎
        
        Args:
            user: easytrader 用户对象
            user_id: 用户ID
            config_id: 交易配置ID（如果提供，优先使用；否则根据 user_id 加载）
        """
        self.user = user
        self.user_id = user_id
        self.config_id = config_id
        self.config = self._load_config(config_id, user_id)
        self.risk_controller = RiskController(self.config)
        self.order_manager = OrderManager(user_id)
        self.position_manager = PositionManager(user_id)
        self.logger = logging.getLogger(__name__)
    
    def _load_config(self, config_id: Optional[int] = None, user_id: Optional[int] = None) -> Dict:
        """
        加载交易配置
        
        Args:
            config_id: 配置ID（优先使用）
            user_id: 用户ID（如果 config_id 为 None，则根据 user_id 加载）
        """
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            if config_id:
                # 根据 config_id 加载
                sql = "SELECT * FROM auto_trade_config WHERE id = %s"
                config = db.get(sql, config_id)
            elif user_id:
                # 根据 user_id 加载启用的配置（优先加载用户配置，如果没有则加载系统默认配置）
                sql = """
                    SELECT * FROM auto_trade_config 
                    WHERE (user_id = %s OR user_id IS NULL) AND is_enabled = 1
                    ORDER BY user_id DESC, created_at DESC
                    LIMIT 1
                """
                config = db.get(sql, user_id)
            else:
                # 加载系统默认配置
                sql = """
                    SELECT * FROM auto_trade_config 
                    WHERE user_id IS NULL AND is_enabled = 1
                    ORDER BY created_at DESC
                    LIMIT 1
                """
                config = db.get(sql)
            
            if config:
                # 解析 JSON 配置
                config_json = json.loads(config.get('config_json', '{}'))
                config.update(config_json)
                
                # 解析客户端配置
                client_config_json = config.get('client_config_json')
                if client_config_json:
                    try:
                        client_config = json.loads(client_config_json)
                        config['client_config'] = client_config
                    except:
                        pass
                
                # 确保关键字段存在（从数据库字段直接获取）
                # 注意：数据库查询结果中已经包含这些字段，这里只是确保它们存在
                if 'strategy_type' not in config:
                    config['strategy_type'] = config.get('strategy_type', 'strategy')
                
                return config
        finally:
            db.close()
        
        # 返回默认配置
        return {
            'max_position_count': 10,
            'max_single_position_ratio': 20.0,
            'max_total_position_ratio': 80.0,
            'min_trade_amount': 1000.0,
            'max_trade_amount': 100000.0,
            'stop_loss_ratio': 5.0,
            'take_profit_ratio': 10.0,
            'trade_time_start': '09:30:00',
            'trade_time_end': '15:00:00'
        }
    
    def get_balance(self) -> Decimal:
        """获取可用资金"""
        try:
            balance_info = self.user.balance
            if balance_info and len(balance_info) > 0:
                return Decimal(str(balance_info[0].get('可用资金', 0)))
        except Exception as e:
            self.logger.error(f"获取资金余额失败: {e}")
        return Decimal(0)
    
    def get_positions_from_broker(self) -> List[Dict]:
        """从券商获取持仓"""
        try:
            positions = self.user.position
            result = []
            for pos in positions or []:
                result.append({
                    'code': pos.get('证券代码', ''),
                    'name': pos.get('证券名称', ''),
                    'amount': pos.get('当前持仓', 0),
                    'available_amount': pos.get('股份可用', 0),
                    'cost_price': pos.get('参考成本价', 0),
                    'current_price': pos.get('参考市价', 0),
                    'market_value': pos.get('参考市值', 0),
                    'profit_loss': pos.get('参考盈亏', 0),
                    'profit_loss_ratio': float(pos.get('盈亏比例(%)', '0%').replace('%', ''))
                })
            return result
        except Exception as e:
            self.logger.error(f"获取持仓失败: {e}")
            return []
    
    def execute_buy(self, code: str, name: str, price: Decimal, amount: int,
                   strategy_name: str, reason: str) -> Tuple[bool, str, Optional[int]]:
        """
        执行买入
        
        Returns:
            (是否成功, 消息, 订单ID)
        """
        try:
            # 检查交易时间
            if not self.risk_controller.check_trade_time():
                return False, "不在交易时间内", None
            
            # 获取资金和持仓
            balance = self.get_balance()
            positions = self.get_positions_from_broker()
            
            # 风险检查
            can_trade, error_msg = self.risk_controller.check_buy_risk(
                self.user_id, code, price, amount, balance, positions
            )
            if not can_trade:
                self.order_manager.log_trade('warning', f"买入风险检查失败: {error_msg}", code=code)
                return False, error_msg, None
            
            # 创建订单
            order_id = self.order_manager.create_order(
                self.config_id, code, name, 'buy', price, amount,
                strategy_name, reason
            )
            
            # 执行买入
            try:
                result = self.user.buy(code, price=float(price), amount=amount)
                order_no = result.get('entrust_no') if isinstance(result, dict) else None
                
                # 更新订单
                self.order_manager.update_order(order_id, order_no=order_no, status='pending')
                
                # 记录日志
                self.order_manager.log_trade('trade', 
                    f"买入订单创建成功: {code} {name}, 价格: {price}, 数量: {amount}",
                    order_id=order_id, code=code,
                    details={'order_no': order_no, 'result': result})
                
                return True, f"买入订单创建成功，订单号: {order_no}", order_id
                
            except Exception as e:
                error_msg = str(e)
                self.order_manager.update_order(order_id, status='failed', error_message=error_msg)
                self.order_manager.log_trade('error', f"买入失败: {error_msg}", 
                                            order_id=order_id, code=code)
                return False, f"买入失败: {error_msg}", order_id
                
        except Exception as e:
            self.logger.error(f"执行买入异常: {e}", exc_info=True)
            return False, f"执行买入异常: {str(e)}", None
    
    def execute_sell(self, code: str, name: str, price: Decimal, amount: int,
                    strategy_name: str, reason: str) -> Tuple[bool, str, Optional[int]]:
        """
        执行卖出
        
        Returns:
            (是否成功, 消息, 订单ID)
        """
        try:
            # 检查交易时间
            if not self.risk_controller.check_trade_time():
                return False, "不在交易时间内", None
            
            # 获取持仓
            positions = self.get_positions_from_broker()
            position = next((p for p in positions if p['code'] == code), None)
            
            # 风险检查
            can_trade, error_msg = self.risk_controller.check_sell_risk(
                self.user_id, code, amount, position
            )
            if not can_trade:
                self.order_manager.log_trade('warning', f"卖出风险检查失败: {error_msg}", code=code)
                return False, error_msg, None
            
            # 创建订单
            order_id = self.order_manager.create_order(
                self.config_id, code, name, 'sell', price, amount,
                strategy_name, reason
            )
            
            # 执行卖出
            try:
                result = self.user.sell(code, price=float(price), amount=amount)
                order_no = result.get('entrust_no') if isinstance(result, dict) else None
                
                # 更新订单
                self.order_manager.update_order(order_id, order_no=order_no, status='pending')
                
                # 记录日志
                self.order_manager.log_trade('trade',
                    f"卖出订单创建成功: {code} {name}, 价格: {price}, 数量: {amount}",
                    order_id=order_id, code=code,
                    details={'order_no': order_no, 'result': result})
                
                return True, f"卖出订单创建成功，订单号: {order_no}", order_id
                
            except Exception as e:
                error_msg = str(e)
                self.order_manager.update_order(order_id, status='failed', error_message=error_msg)
                self.order_manager.log_trade('error', f"卖出失败: {error_msg}",
                                            order_id=order_id, code=code)
                return False, f"卖出失败: {error_msg}", order_id
                
        except Exception as e:
            self.logger.error(f"执行卖出异常: {e}", exc_info=True)
            return False, f"执行卖出异常: {str(e)}", None
    
    def retry_failed_order(self, order_id: int) -> Tuple[bool, str]:
        """
        重试失败的订单
        
        Returns:
            (是否成功, 消息)
        """
        try:
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                sql = "SELECT * FROM auto_trade_orders WHERE id = %s AND user_id = %s"
                order = db.get(sql, order_id, self.user_id)
                if not order:
                    return False, "订单不存在"
                
                if order['status'] != 'failed':
                    return False, f"订单状态不是失败状态: {order['status']}"
                
                # 检查是否在交易时间内
                if not self.risk_controller.check_trade_time():
                    return False, "不在交易时间内"
                
                # 重新执行交易
                if order['trade_type'] == 'buy':
                    success, message, new_order_id = self.execute_buy(
                        order['code'], order['name'],
                        Decimal(str(order['price'])), order['amount'],
                        order.get('strategy_name', ''), f"重试: {order.get('reason', '')}"
                    )
                elif order['trade_type'] == 'sell':
                    success, message, new_order_id = self.execute_sell(
                        order['code'], order['name'],
                        Decimal(str(order['price'])), order['amount'],
                        order.get('strategy_name', ''), f"重试: {order.get('reason', '')}"
                    )
                else:
                    return False, f"未知的交易类型: {order['trade_type']}"
                
                if success:
                    # 标记原订单为重试成功
                    self.order_manager.update_order(order_id, error_message=f"已重试，新订单ID: {new_order_id}")
                    self.order_manager.log_trade('info', 
                        f"订单重试成功: 原订单 {order_id} -> 新订单 {new_order_id}",
                        order_id=order_id, code=order['code'])
                    return True, f"重试成功，新订单ID: {new_order_id}"
                else:
                    return False, f"重试失败: {message}"
                    
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"重试订单失败: {e}", exc_info=True)
            return False, f"重试订单异常: {str(e)}"
    
    def sync_orders(self):
        """同步订单状态（从券商查询订单状态）"""
        try:
            # 获取待处理的订单
            pending_orders = self.order_manager.get_orders(status='pending', limit=100)
            
            if not pending_orders:
                return
            
            # 从券商获取当日委托
            try:
                broker_entrusts = self.user.today_entrusts if hasattr(self.user, 'today_entrusts') else []
                broker_trades = self.user.today_trades if hasattr(self.user, 'today_trades') else []
            except Exception as e:
                self.logger.warning(f"获取券商订单失败: {e}")
                return
            
            # 建立订单号映射
            broker_order_map = {}
            for entrust in broker_entrusts or []:
                order_no = entrust.get('委托序号', '')
                if order_no:
                    broker_order_map[order_no] = entrust
            
            # 建立成交映射
            trade_map = {}
            for trade in broker_trades or []:
                order_no = trade.get('委托序号', '')
                if order_no:
                    if order_no not in trade_map:
                        trade_map[order_no] = []
                    trade_map[order_no].append(trade)
            
            # 更新订单状态
            for order in pending_orders:
                order_no = order.get('order_no')
                if not order_no:
                    continue
                
                if order_no in broker_order_map:
                    entrust = broker_order_map[order_no]
                    status_text = entrust.get('状态说明', '')
                    filled_amount = entrust.get('成交数量', 0) or 0
                    order_amount = entrust.get('委托数量', 0) or 0
                    
                    # 计算成交均价
                    avg_price = None
                    if order_no in trade_map and trade_map[order_no]:
                        trades = trade_map[order_no]
                        total_amount = sum(t.get('成交数量', 0) or 0 for t in trades)
                        total_value = sum((t.get('成交价格', 0) or 0) * (t.get('成交数量', 0) or 0) for t in trades)
                        if total_amount > 0:
                            avg_price = Decimal(str(total_value / total_amount))
                    
                    # 更新订单状态
                    if '已成' in status_text or '全部成交' in status_text:
                        if filled_amount >= order_amount:
                            self.order_manager.update_order(
                                order['id'], status='filled',
                                amount_filled=filled_amount,
                                price_filled=avg_price
                            )
                            # 更新持仓
                            if order['trade_type'] == 'buy':
                                self.position_manager.update_position(
                                    order['code'], order['name'], filled_amount,
                                    avg_price or Decimal(str(order['price'])),
                                    'buy', order.get('strategy_name', '')
                                )
                            elif order['trade_type'] == 'sell':
                                self.position_manager.update_position(
                                    order['code'], order['name'], filled_amount,
                                    Decimal(str(order['price'])), 'sell', order.get('strategy_name', '')
                                )
                        else:
                            self.order_manager.update_order(
                                order['id'], status='partial',
                                amount_filled=filled_amount,
                                price_filled=avg_price
                            )
                    elif '已撤' in status_text or '撤单' in status_text:
                        self.order_manager.update_order(order['id'], status='cancelled')
                    elif '废单' in status_text or '失败' in status_text:
                        self.order_manager.update_order(
                            order['id'], status='failed',
                            error_message=f"券商状态: {status_text}"
                        )
                else:
                    # 订单号不存在，可能是历史订单，标记为失败或取消
                    # 这里可以根据实际情况处理
                    pass
                    
        except Exception as e:
            self.logger.error(f"同步订单状态失败: {e}", exc_info=True)
    
    def update_position_prices(self):
        """更新持仓价格和盈亏"""
        try:
            positions = self.position_manager.get_positions()
            broker_positions = self.get_positions_from_broker()
            
            # 建立券商持仓映射
            broker_pos_map = {p['code']: p for p in broker_positions}
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                for pos in positions:
                    code = pos['code']
                    if code in broker_pos_map:
                        broker_pos = broker_pos_map[code]
                        current_price = Decimal(str(broker_pos.get('current_price', 0)))
                        cost_price = Decimal(str(pos['cost_price']))
                        amount = pos['amount']
                        
                        # 计算盈亏
                        profit_loss = (current_price - cost_price) * amount
                        profit_loss_ratio = ((current_price - cost_price) / cost_price * 100) if cost_price > 0 else Decimal(0)
                        
                        # 更新持仓价格和盈亏
                        sql = """
                            UPDATE auto_trade_positions 
                            SET current_price = %s, profit_loss = %s, 
                                profit_loss_ratio = %s, updated_at = NOW()
                            WHERE id = %s
                        """
                        db.execute(sql, float(current_price), float(profit_loss),
                                  float(profit_loss_ratio), pos['id'])
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"更新持仓价格失败: {e}", exc_info=True)
    
    def sync_positions(self):
        """同步持仓到数据库"""
        try:
            broker_positions = self.get_positions_from_broker()
            db_positions = self.position_manager.get_positions()
            
            # 更新数据库持仓
            for pos in broker_positions:
                if pos['amount'] > 0:
                    self.position_manager.update_position(
                        pos['code'], pos['name'], pos['amount'],
                        Decimal(str(pos['cost_price'])), 'buy', 'sync'
                    )
            
            # 删除已清仓的持仓
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                broker_codes = {p['code'] for p in broker_positions if p['amount'] > 0}
                for db_pos in db_positions:
                    if db_pos['code'] not in broker_codes:
                        sql = "DELETE FROM auto_trade_positions WHERE id = %s"
                        db.execute(sql, db_pos['id'])
            finally:
                db.close()
            
            # 更新持仓价格
            self.update_position_prices()
                    
        except Exception as e:
            self.logger.error(f"同步持仓失败: {e}", exc_info=True)
    
    def generate_daily_statistics(self, stat_date: Optional[date] = None):
        """生成每日交易统计"""
        if stat_date is None:
            stat_date = date.today()
        
        try:
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 检查是否已存在统计
                check_sql = """
                    SELECT id FROM auto_trade_statistics 
                    WHERE user_id = %s AND date = %s
                """
                existing = db.get(check_sql, self.user_id, stat_date)
                
                # 统计订单
                orders_sql = """
                    SELECT 
                        COUNT(*) as total_trades,
                        SUM(CASE WHEN trade_type = 'buy' THEN 1 ELSE 0 END) as buy_trades,
                        SUM(CASE WHEN trade_type = 'sell' THEN 1 ELSE 0 END) as sell_trades,
                        SUM(CASE WHEN status = 'filled' THEN 
                            CASE WHEN trade_type = 'buy' THEN price * amount_filled 
                                 ELSE -price * amount_filled END
                            ELSE 0 END) as total_amount,
                        SUM(CASE WHEN status = 'filled' AND trade_type = 'buy' THEN price * amount_filled ELSE 0 END) as buy_amount,
                        SUM(CASE WHEN status = 'filled' AND trade_type = 'sell' THEN price * amount_filled ELSE 0 END) as sell_amount
                    FROM auto_trade_orders
                    WHERE user_id = %s AND DATE(created_at) = %s
                """
                order_stats = db.get(orders_sql, self.user_id, stat_date)
                
                # 获取持仓统计
                positions_sql = """
                    SELECT 
                        COUNT(*) as position_count,
                        SUM(amount * current_price) as position_value
                    FROM auto_trade_positions
                    WHERE user_id = %s AND amount > 0
                """
                position_stats = db.get(positions_sql, self.user_id)
                
                # 获取资金信息
                balance = self.get_balance()
                position_value = Decimal(str(position_stats.get('position_value', 0) or 0))
                total_assets = balance + position_value
                
                # 计算盈亏（从持仓表）
                profit_loss_sql = """
                    SELECT SUM(profit_loss) as profit_loss
                    FROM auto_trade_positions
                    WHERE user_id = %s AND amount > 0
                """
                profit_loss_result = db.get(profit_loss_sql, self.user_id)
                profit_loss = Decimal(str(profit_loss_result.get('profit_loss', 0) or 0))
                profit_loss_ratio = (profit_loss / total_assets * 100) if total_assets > 0 else Decimal(0)
                
                stats_data = {
                    'user_id': self.user_id,
                    'date': stat_date,
                    'total_trades': order_stats.get('total_trades', 0) or 0,
                    'buy_trades': order_stats.get('buy_trades', 0) or 0,
                    'sell_trades': order_stats.get('sell_trades', 0) or 0,
                    'total_amount': float(order_stats.get('total_amount', 0) or 0),
                    'buy_amount': float(order_stats.get('buy_amount', 0) or 0),
                    'sell_amount': float(order_stats.get('sell_amount', 0) or 0),
                    'profit_loss': float(profit_loss),
                    'profit_loss_ratio': float(profit_loss_ratio),
                    'position_count': position_stats.get('position_count', 0) or 0,
                    'position_value': float(position_value),
                    'available_cash': float(balance),
                    'total_assets': float(total_assets)
                }
                
                if existing:
                    # 更新统计
                    update_sql = """
                        UPDATE auto_trade_statistics 
                        SET total_trades = %s, buy_trades = %s, sell_trades = %s,
                            total_amount = %s, buy_amount = %s, sell_amount = %s,
                            profit_loss = %s, profit_loss_ratio = %s,
                            position_count = %s, position_value = %s,
                            available_cash = %s, total_assets = %s,
                            updated_at = NOW()
                        WHERE id = %s
                    """
                    db.execute(update_sql,
                        stats_data['total_trades'], stats_data['buy_trades'],
                        stats_data['sell_trades'], stats_data['total_amount'],
                        stats_data['buy_amount'], stats_data['sell_amount'],
                        stats_data['profit_loss'], stats_data['profit_loss_ratio'],
                        stats_data['position_count'], stats_data['position_value'],
                        stats_data['available_cash'], stats_data['total_assets'],
                        existing['id']
                    )
                else:
                    # 插入统计
                    insert_sql = """
                        INSERT INTO auto_trade_statistics 
                        (user_id, date, total_trades, buy_trades, sell_trades,
                         total_amount, buy_amount, sell_amount, profit_loss,
                         profit_loss_ratio, position_count, position_value,
                         available_cash, total_assets)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    db.execute(insert_sql,
                        stats_data['user_id'], stats_data['date'],
                        stats_data['total_trades'], stats_data['buy_trades'],
                        stats_data['sell_trades'], stats_data['total_amount'],
                        stats_data['buy_amount'], stats_data['sell_amount'],
                        stats_data['profit_loss'], stats_data['profit_loss_ratio'],
                        stats_data['position_count'], stats_data['position_value'],
                        stats_data['available_cash'], stats_data['total_assets']
                    )
                
                self.logger.info(f"生成每日统计成功: {stat_date}")
                
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"生成每日统计失败: {e}", exc_info=True)

