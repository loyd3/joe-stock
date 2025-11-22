#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基于策略选股的自动交易策略
从数据库读取策略选股结果，自动执行买入和卖出
"""

import os.path
import datetime as dt
from dateutil import tz
from decimal import Decimal
import logging
import joestock.lib.database as mdb
import joestock.lib.torndb as torndb
from joestock.lib.database import MYSQL_CONN_TORNDB
from joestock.trade.robot.infrastructure.default_handler import DefaultLogHandler
from joestock.trade.robot.infrastructure.strategy_template import StrategyTemplate
from joestock.trade.auto_trade_engine import AutoTradeEngine
from joestock.trade.trade_config_manager import TradeConfigManager

__author__ = 'myh'
__date__ = '2024/12/20'


class Strategy(StrategyTemplate):
    name = 'auto_strategy_trade'
    
    def init(self):
        """初始化策略"""
        # 注册时钟事件：每天9:35执行（开盘后5分钟）
        clock_type = self.name
        moment = dt.time(9, 35, 0, tzinfo=tz.tzlocal())
        self.clock_engine.register_moment(clock_type, moment)
        
        # 注册收盘前检查：14:55执行
        self.close_check_moment = dt.time(14, 55, 0, tzinfo=tz.tzlocal())
        self.clock_engine.register_moment('close_check', self.close_check_moment)
        
        # 注册间隔事件：每5分钟检查一次持仓
        self.clock_engine.register_interval(5, trading=True)
        
        # 初始化配置管理器
        self.config_manager = TradeConfigManager()
        
        # 初始化交易引擎（支持多用户）
        self.trade_engines = {}  # {user_id: AutoTradeEngine}
        
        # 如果提供了 user 对象（向后兼容），使用旧的初始化方式
        if self.user:
            # 尝试从数据库加载所有启用的配置
            configs = self.config_manager.get_all_enabled_configs()
            if configs:
                # 为每个配置创建交易引擎
                for config in configs:
                    user_id = config.get('user_id')
                    if user_id:
                        trader = self.config_manager.init_trader(config)
                        if trader:
                            trade_engine = AutoTradeEngine(trader, user_id=user_id)
                            self.trade_engines[user_id] = trade_engine
                            self.log.info(f"为用户 {user_id} 初始化交易引擎成功")
            else:
                # 如果没有配置，使用旧的默认方式（向后兼容）
                self.trade_engine = AutoTradeEngine(self.user, user_id=None, config_id=None)
                self.log.warn("未找到数据库配置，使用默认配置（向后兼容模式）")
        
        # 策略配置
        self.strategy_names = []  # 要执行的策略列表，空列表表示执行所有策略
        self.max_buy_per_day = 5  # 每天最大买入数量
        self.buy_amount_per_stock = 10000  # 每只股票买入金额（元）
        self.sell_profit_ratio = 0.10  # 止盈比例（10%）
        self.sell_loss_ratio = -0.05  # 止损比例（-5%）
        
        self.log.info(f"自动策略交易策略初始化完成，策略列表: {self.strategy_names or '全部'}, 已加载 {len(self.trade_engines)} 个用户配置")
    
    def strategy(self):
        """执行策略选股交易"""
        # 如果没有交易引擎，跳过
        if not self.trade_engines and not hasattr(self, 'trade_engine') or not self.trade_engine:
            self.log.warn("交易引擎未初始化，跳过交易")
            return
        
        try:
            # 获取今日日期
            today = dt.date.today()
            
            # 1. 从策略选股结果中获取今日买入股票
            buy_stocks = self._get_today_strategy_stocks(today)
            
            # 2. 为每个用户执行交易
            engines_to_use = self.trade_engines if self.trade_engines else {None: self.trade_engine}
            
            for user_id, trade_engine in engines_to_use.items():
                if not trade_engine:
                    continue
                
                user_info = f"用户 {user_id}" if user_id else "默认用户"
                self.log.info(f"开始为 {user_info} 执行交易策略")
                
                # 执行买入
                buy_count = 0
                for stock in buy_stocks[:self.max_buy_per_day]:
                    if buy_count >= self.max_buy_per_day:
                        break
                    
                    code = stock['code']
                    name = stock.get('name', '')
                    price = Decimal(str(stock.get('new_price', 0)))
                    
                    if price <= 0:
                        self.log.warn(f"股票 {code} 价格无效，跳过")
                        continue
                    
                    # 计算买入数量（100股为单位）
                    amount = int(self.buy_amount_per_stock / float(price) / 100) * 100
                    if amount < 100:
                        self.log.warn(f"股票 {code} 买入金额不足，跳过")
                        continue
                    
                    # 执行买入
                    strategy_name = ','.join(stock.get('strategies', []))
                    reason = f"策略选股: {strategy_name}"
                    
                    success, message, order_id = trade_engine.execute_buy(
                        code, name, price, amount, strategy_name, reason
                    )
                    
                    if success:
                        buy_count += 1
                        self.log.info(f"[{user_info}] 买入成功: {code} {name}, {message}")
                    else:
                        self.log.warn(f"[{user_info}] 买入失败: {code} {name}, {message}")
                
                # 3. 同步订单状态
                trade_engine.sync_orders()
                
                # 4. 检查持仓，执行止盈止损
                self._check_positions_for_sell(trade_engine)
                
                # 5. 同步持仓到数据库
                trade_engine.sync_positions()
                
                # 6. 生成每日统计
                trade_engine.generate_daily_statistics()
            
        except Exception as e:
            self.log.error(f"策略执行异常: {e}", exc_info=True)
    
    def _get_today_strategy_stocks(self, date: dt.date) -> list:
        """获取今日策略选股结果"""
        stocks = []
        
        try:
            # 从各个策略表中获取选股结果
            strategy_tables = [
                ('cn_stock_spot_buy', '基本面选股'),
                ('cn_stock_strategy_enter', '放量上涨'),
                ('cn_stock_strategy_keep_increasing', '均线多头'),
                ('cn_stock_strategy_parking_apron', '停机坪'),
                ('cn_stock_strategy_backtrace_ma250', '回踩年线'),
                ('cn_stock_strategy_breakthrough_platform', '突破平台'),
                ('cn_stock_strategy_low_backtrace_increase', '无大幅回撤'),
                ('cn_stock_strategy_turtle_trade', '海龟交易法则'),
                ('cn_stock_strategy_high_tight_flag', '高而窄的旗形'),
                ('cn_stock_strategy_climax_limitdown', '放量跌停'),
                ('cn_stock_strategy_low_atr', '低ATR成长'),
                ('cn_stock_strategy_n_shape_low_buy', 'N型低吸模式'),
            ]
            
            date_str = date.strftime('%Y-%m-%d')
            
            for table_name, strategy_name in strategy_tables:
                # 如果指定了策略列表，只执行指定的策略
                if self.strategy_names and strategy_name not in self.strategy_names:
                    continue
                
                try:
                    db = torndb.Connection(**MYSQL_CONN_TORNDB)
                    try:
                        sql = f"""
                            SELECT code, name, new_price, change_rate
                            FROM {table_name}
                            WHERE date = %s
                        """
                        results = db.query(sql, date_str)
                    finally:
                        db.close()
                    
                    for row in results or []:
                        code = row['code']
                        # 检查是否已存在
                        existing = next((s for s in stocks if s['code'] == code), None)
                        if existing:
                            existing['strategies'].append(strategy_name)
                        else:
                            stocks.append({
                                'code': code,
                                'name': row.get('name', ''),
                                'new_price': row.get('new_price', 0),
                                'change_rate': row.get('change_rate', 0),
                                'strategies': [strategy_name]
                            })
                except Exception as e:
                    self.log.warn(f"查询策略表 {table_name} 失败: {e}")
                    continue
            
            self.log.info(f"获取到 {len(stocks)} 只策略选股股票")
            return stocks
            
        except Exception as e:
            self.log.error(f"获取策略选股结果失败: {e}", exc_info=True)
            return []
    
    def _check_positions_for_sell(self, trade_engine=None):
        """检查持仓，执行止盈止损"""
        # 如果没有指定交易引擎，使用默认的
        if trade_engine is None:
            trade_engine = self.trade_engine if hasattr(self, 'trade_engine') else None
        
        if not trade_engine:
            return
        
        try:
            # 获取持仓
            positions = trade_engine.get_positions_from_broker()
            
            for pos in positions:
                code = pos['code']
                name = pos['name']
                cost_price = Decimal(str(pos['cost_price']))
                current_price = Decimal(str(pos['current_price']))
                amount = pos['available_amount']
                profit_loss_ratio = Decimal(str(pos['profit_loss_ratio']))
                
                if amount <= 0:
                    continue
                
                # 检查止盈
                if profit_loss_ratio >= self.sell_profit_ratio * 100:
                    reason = f"止盈卖出，盈利比例: {profit_loss_ratio:.2f}%"
                    success, message, order_id = trade_engine.execute_sell(
                        code, name, current_price, amount, 'auto_profit', reason
                    )
                    if success:
                        self.log.info(f"止盈卖出: {code} {name}, {message}")
                    else:
                        self.log.warn(f"止盈卖出失败: {code} {name}, {message}")
                
                # 检查止损
                elif profit_loss_ratio <= self.sell_loss_ratio * 100:
                    reason = f"止损卖出，亏损比例: {profit_loss_ratio:.2f}%"
                    success, message, order_id = trade_engine.execute_sell(
                        code, name, current_price, amount, 'auto_loss', reason
                    )
                    if success:
                        self.log.info(f"止损卖出: {code} {name}, {message}")
                    else:
                        self.log.warn(f"止损卖出失败: {code} {name}, {message}")
                        
        except Exception as e:
            self.log.error(f"检查持仓失败: {e}", exc_info=True)
    
    def clock(self, event):
        """时钟事件处理"""
        if event.data.clock_event == self.name:
            # 每日策略执行
            self.strategy()
        elif event.data.clock_event == 'close_check':
            # 收盘前检查
            engines_to_use = self.trade_engines if self.trade_engines else {None: getattr(self, 'trade_engine', None)}
            for user_id, trade_engine in engines_to_use.items():
                if trade_engine:
                    trade_engine.sync_orders()  # 同步订单状态
                    self._check_positions_for_sell(trade_engine)
                    trade_engine.sync_positions()
                    trade_engine.generate_daily_statistics()  # 生成当日统计
        elif event.data.clock_event == 5:
            # 每5分钟检查持仓
            if event.data.trading_state:
                engines_to_use = self.trade_engines if self.trade_engines else {None: getattr(self, 'trade_engine', None)}
                for user_id, trade_engine in engines_to_use.items():
                    if trade_engine:
                        trade_engine.sync_orders()  # 定期同步订单状态
                        trade_engine.update_position_prices()  # 更新持仓价格
                        self._check_positions_for_sell(trade_engine)
    
    def log_handler(self):
        """自定义日志处理器"""
        cpath_current = os.path.dirname(os.path.dirname(__file__))
        cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
        log_filepath = os.path.join(cpath, 'log', f'{self.name}.log')
        return DefaultLogHandler(self.name, log_type='file', filepath=log_filepath)
    
    def shutdown(self):
        """关闭策略"""
        self.log.info("自动策略交易策略关闭")

