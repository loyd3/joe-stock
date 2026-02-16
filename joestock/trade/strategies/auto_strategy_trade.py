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

__author__ = 'joe'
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
        """执行交易策略（根据 strategy_type 执行不同逻辑）"""
        # 如果没有交易引擎，跳过
        if not self.trade_engines and (not hasattr(self, 'trade_engine') or not self.trade_engine):
            self.log.warn("交易引擎未初始化，跳过交易")
            return
        
        try:
            # 获取今日日期
            today = dt.date.today()
            
            # 为每个用户执行交易
            engines_to_use = self.trade_engines if self.trade_engines else {None: self.trade_engine}
            
            for user_id, trade_engine in engines_to_use.items():
                if not trade_engine:
                    continue
                
                user_info = f"用户 {user_id}" if user_id else "默认用户"
                
                # 获取用户的交易配置，确定策略类型
                config = trade_engine.config
                strategy_type = config.get('strategy_type', 'strategy')
                
                self.log.info(f"开始为 {user_info} 执行交易策略，类型: {strategy_type}")
                
                # 根据策略类型执行不同的逻辑
                if strategy_type == 'strategy':
                    self._execute_strategy_trade(user_id, trade_engine, today, user_info)
                elif strategy_type == 'ai':
                    self._execute_ai_trade(user_id, trade_engine, today, user_info)
                elif strategy_type == 'manual':
                    self._execute_manual_trade(user_id, trade_engine, today, user_info)
                else:
                    self.log.warn(f"未知的策略类型: {strategy_type}，跳过执行")
                    continue
                
                # 通用操作：同步订单状态、检查持仓、同步持仓、生成统计
                trade_engine.sync_orders()
                self._check_positions_for_sell(trade_engine)
                trade_engine.sync_positions()
                trade_engine.generate_daily_statistics()
            
        except Exception as e:
            self.log.error(f"策略执行异常: {e}", exc_info=True)
    
    def _execute_strategy_trade(self, user_id, trade_engine, today, user_info):
        """执行策略选股交易"""
        try:
            # 从策略选股结果中获取今日买入股票
            buy_stocks = self._get_today_strategy_stocks(today)
            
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
        except Exception as e:
            self.log.error(f"策略选股交易执行异常: {e}", exc_info=True)
    
    def _execute_ai_trade(self, user_id, trade_engine, today, user_info):
        """执行 AI 分析驱动的交易"""
        try:
            # 从 AI 分析表中获取今日的分析结果
            ai_stocks = self._get_today_ai_analysis_stocks(today)
            
            if not ai_stocks:
                self.log.info(f"[{user_info}] 今日无 AI 分析结果，跳过交易")
                return
            
            self.log.info(f"[{user_info}] 获取到 {len(ai_stocks)} 只 AI 分析股票")
            
            # 执行买入和卖出
            buy_count = 0
            sell_count = 0
            
            for stock in ai_stocks:
                code = stock['code']
                name = stock.get('name', '')
                action = stock.get('decision_action', '').strip()
                confidence = float(stock.get('decision_confidence', 0) or 0)
                target_price_str = stock.get('decision_target_price', '')
                reasoning = stock.get('decision_reasoning', '')
                
                # 只处理置信度 >= 0.6 的分析结果
                if confidence < 0.6:
                    self.log.info(f"[{user_info}] AI 分析 {code} {name} 置信度 {confidence:.2f} 过低，跳过")
                    continue
                
                # 解析目标价格
                target_price = self._parse_target_price(target_price_str, code)
                if target_price <= 0:
                    self.log.warn(f"[{user_info}] AI 分析 {code} {name} 目标价格无效: {target_price_str}")
                    continue
                
                if action == '买入':
                    # 计算买入数量（100股为单位）
                    amount = int(self.buy_amount_per_stock / float(target_price) / 100) * 100
                    if amount < 100:
                        self.log.warn(f"[{user_info}] AI 分析 {code} {name} 买入金额不足，跳过")
                        continue
                    
                    success, message, order_id = trade_engine.execute_buy(
                        code, name, target_price, amount, 'AI分析', 
                        f"AI分析建议买入，置信度: {confidence:.2f}, 理由: {reasoning[:100]}"
                    )
                    
                    if success:
                        buy_count += 1
                        self.log.info(f"[{user_info}] AI买入成功: {code} {name}, {message}")
                    else:
                        self.log.warn(f"[{user_info}] AI买入失败: {code} {name}, {message}")
                
                elif action == '卖出':
                    # 获取当前持仓
                    positions = trade_engine.get_positions_from_broker()
                    position = next((p for p in positions if p['code'] == code), None)
                    
                    if not position or position['available_amount'] <= 0:
                        self.log.info(f"[{user_info}] AI 分析建议卖出 {code} {name}，但无持仓，跳过")
                        continue
                    
                    # 卖出全部持仓
                    amount = position['available_amount']
                    current_price = Decimal(str(position.get('current_price', target_price)))
                    
                    success, message, order_id = trade_engine.execute_sell(
                        code, name, current_price, amount, 'AI分析',
                        f"AI分析建议卖出，置信度: {confidence:.2f}, 理由: {reasoning[:100]}"
                    )
                    
                    if success:
                        sell_count += 1
                        self.log.info(f"[{user_info}] AI卖出成功: {code} {name}, {message}")
                    else:
                        self.log.warn(f"[{user_info}] AI卖出失败: {code} {name}, {message}")
                
                elif action == '持有':
                    self.log.info(f"[{user_info}] AI 分析建议持有 {code} {name}，不执行交易")
                    continue
                else:
                    self.log.warn(f"[{user_info}] AI 分析 {code} {name} 未知操作: {action}")
                    continue
            
            self.log.info(f"[{user_info}] AI 交易完成，买入: {buy_count} 只，卖出: {sell_count} 只")
            
        except Exception as e:
            self.log.error(f"AI 交易执行异常: {e}", exc_info=True)
    
    def _execute_manual_trade(self, user_id, trade_engine, today, user_info):
        """执行手动交易（从订单表读取待执行的手动订单）"""
        try:
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 获取今日待执行的手动交易订单（status='pending' 且 strategy_name='manual'）
                sql = """
                    SELECT * FROM auto_trade_orders 
                    WHERE user_id = %s AND strategy_name = 'manual' 
                    AND status = 'pending' AND DATE(created_at) = %s
                    ORDER BY created_at ASC
                """
                orders = db.query(sql, user_id, today.strftime('%Y-%m-%d')) or []
                
                if not orders:
                    self.log.info(f"[{user_info}] 今日无待执行的手动交易订单")
                    return
                
                self.log.info(f"[{user_info}] 获取到 {len(orders)} 个待执行的手动交易订单")
                
                executed_count = 0
                for order in orders:
                    code = order['code']
                    name = order.get('name', '')
                    trade_type = order['trade_type']
                    price = Decimal(str(order['price']))
                    amount = order['amount']
                    order_id = order['id']
                    reason = order.get('reason', '手动交易')
                    
                    try:
                        if trade_type == 'buy':
                            success, message, new_order_id = trade_engine.execute_buy(
                                code, name, price, amount, 'manual', reason
                            )
                        elif trade_type == 'sell':
                            success, message, new_order_id = trade_engine.execute_sell(
                                code, name, price, amount, 'manual', reason
                            )
                        else:
                            self.log.warn(f"[{user_info}] 订单 {order_id} 未知交易类型: {trade_type}")
                            continue
                        
                        if success:
                            executed_count += 1
                            # 更新原订单状态为已执行
                            update_sql = """
                                UPDATE auto_trade_orders 
                                SET status = 'filled', updated_at = NOW()
                                WHERE id = %s
                            """
                            db.execute(update_sql, order_id)
                            self.log.info(f"[{user_info}] 手动交易订单 {order_id} 执行成功: {code} {name}, {message}")
                        else:
                            self.log.warn(f"[{user_info}] 手动交易订单 {order_id} 执行失败: {code} {name}, {message}")
                    except Exception as e:
                        self.log.error(f"[{user_info}] 执行手动交易订单 {order_id} 异常: {e}", exc_info=True)
                        # 标记订单为失败
                        update_sql = """
                            UPDATE auto_trade_orders 
                            SET status = 'failed', error_message = %s, updated_at = NOW()
                            WHERE id = %s
                        """
                        db.execute(update_sql, str(e), order_id)
                
                self.log.info(f"[{user_info}] 手动交易完成，执行: {executed_count}/{len(orders)} 个订单")
            finally:
                db.close()
                
        except Exception as e:
            self.log.error(f"手动交易执行异常: {e}", exc_info=True)
    
    def _get_today_ai_analysis_stocks(self, date: dt.date) -> list:
        """获取今日 AI 分析结果"""
        stocks = []
        
        try:
            date_str = date.strftime('%Y-%m-%d')
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                sql = """
                    SELECT code, name, decision_action, decision_confidence, 
                           decision_target_price, decision_reasoning
                    FROM cn_stock_ai_analysis
                    WHERE date = %s 
                    AND decision_action IN ('买入', '卖出', '持有')
                    ORDER BY decision_confidence DESC
                """
                results = db.query(sql, date_str)
            finally:
                db.close()
            
            for row in results or []:
                stocks.append({
                    'code': row['code'],
                    'name': row.get('name', ''),
                    'decision_action': row.get('decision_action', ''),
                    'decision_confidence': row.get('decision_confidence', 0),
                    'decision_target_price': row.get('decision_target_price', ''),
                    'decision_reasoning': row.get('decision_reasoning', '')
                })
            
            self.log.info(f"获取到 {len(stocks)} 只 AI 分析股票")
            return stocks
            
        except Exception as e:
            self.log.error(f"获取 AI 分析结果失败: {e}", exc_info=True)
            return []
    
    def _parse_target_price(self, price_str: str, code: str) -> Decimal:
        """解析目标价格字符串"""
        if not price_str:
            return Decimal(0)
        
        try:
            # 移除货币符号和空格
            price_str = price_str.strip().replace('¥', '').replace('$', '').replace('￥', '').replace(',', '')
            
            # 处理价格区间（如 "10.5-11.2"）
            if '-' in price_str:
                parts = price_str.split('-')
                if len(parts) == 2:
                    # 取平均值
                    price1 = float(parts[0].strip())
                    price2 = float(parts[1].strip())
                    return Decimal(str((price1 + price2) / 2))
            
            # 直接解析数字
            return Decimal(str(float(price_str)))
        except Exception as e:
            self.log.warn(f"解析目标价格失败: {price_str}, 错误: {e}")
            return Decimal(0)
    
    def _get_today_strategy_stocks(self, date: dt.date) -> list:
        """获取今日策略选股结果"""
        stocks = []
        
        try:
            # 从各个策略表中获取选股结果
            strategy_tables = [
                ('cn_stock_spot_buy', '基本面选股'),
                ('cn_stock_strategy_leading_dragon', '龙头战法'),
                ('cn_stock_strategy_leading_dragon_potential', '龙头预警'),
                ('cn_stock_strategy_momentum_three_line', '动量三线'),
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
    
    def _check_momentum_sell_signal(self, code: str, data: pd.DataFrame) -> tuple:
        """
        检查动量三线卖出信号

        Args:
            code: 股票代码
            data: 股票历史数据

        Returns:
            (sell_step, reason): 卖出步骤（0=不卖，1=预警，2=减仓，3=清仓）和原因
        """
        try:
            if data is None or data.empty or len(data) < 40:
                return 0, ""

            # 计算均线
            import talib as tl
            data = data.copy()
            data.loc[:, 'ma7'] = tl.MA(data['close'].values, timeperiod=7)
            data.loc[:, 'ma13'] = tl.MA(data['close'].values, timeperiod=13)
            data.loc[:, 'ma40'] = tl.MA(data['close'].values, timeperiod=40)

            # 通道中线（黑线）
            data.loc[:, 'ma_mid_channel'] = (data['ma13'] + data['ma40']) / 2

            last_close = data.iloc[-1]['close']
            prev_close = data.iloc[-2]['close']
            curr_ma7 = data.iloc[-1]['ma7']
            prev_ma7 = data.iloc[-2]['ma7']
            curr_ma13 = data.iloc[-1]['ma13']
            prev_ma13 = data.iloc[-2]['ma13']
            curr_ma_mid = data.iloc[-1]['ma_mid_channel']
            prev_ma_mid = data.iloc[-2]['ma_mid_channel']

            # 第三步：跌破通道中线（最严重，清仓）
            if prev_close >= prev_ma_mid and last_close < curr_ma_mid:
                return 3, f"动量三线清仓信号：跌破通道中线 ({last_close:.2f} < {curr_ma_mid:.2f})"

            # 第二步：跌破13日均线（减仓）
            if prev_close >= prev_ma13 and last_close < curr_ma13:
                return 2, f"动量三线减仓信号：跌破13日均线 ({last_close:.2f} < {curr_ma13:.2f})"

            # 第一步：7日线死叉13日线（预警）
            if prev_ma7 >= prev_ma13 and curr_ma7 < curr_ma13:
                # 同时要求13日线向上（预防性卖出）
                if curr_ma13 > prev_ma13:
                    return 1, f"动量三线预警信号：7日线死叉13日线"

            return 0, ""

        except Exception as e:
            self.log.error(f"检查动量三线卖出信号失败: {e}", exc_info=True)
            return 0, ""

    def _check_positions_for_sell(self, trade_engine=None):
        """检查持仓，执行止盈止损和动量三线卖出"""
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

                # 优先检查动量三线卖出信号
                try:
                    # 获取股票历史数据
                    from joestock.core.singleton_stock import stock_hist_data
                    today = dt.date.today()
                    stocks_data = stock_hist_data(date=today).get_data()

                    if stocks_data and (today, code) in stocks_data:
                        stock_data = stocks_data[(today, code)]
                        sell_step, sell_reason = self._check_momentum_sell_signal(code, stock_data)

                        if sell_step > 0:
                            # 根据卖出步骤决定卖出数量
                            if sell_step == 1:
                                # 预警：卖出1/3仓位
                                sell_amount = int(amount / 3 / 100) * 100
                                if sell_amount < 100:
                                    sell_amount = 0
                            elif sell_step == 2:
                                # 减仓：卖出1/2仓位
                                sell_amount = int(amount / 2 / 100) * 100
                                if sell_amount < 100:
                                    sell_amount = amount  # 如果不足100股，全部卖出
                            else:  # sell_step == 3
                                # 清仓：全部卖出
                                sell_amount = amount

                            if sell_amount > 0:
                                success, message, order_id = trade_engine.execute_sell(
                                    code, name, current_price, sell_amount, 'momentum_three_line', sell_reason
                                )
                                if success:
                                    self.log.info(f"动量三线卖出: {code} {name}, {message}")
                                else:
                                    self.log.warn(f"动量三线卖出失败: {code} {name}, {message}")
                                continue  # 已经执行卖出，跳过后续检查
                except Exception as e:
                    self.log.error(f"检查动量三线信号失败 {code}: {e}")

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

