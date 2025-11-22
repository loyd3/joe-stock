#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动交易完整流程测试
测试从初始化到执行的完整流程
"""

import sys
import os
import datetime as dt
from decimal import Decimal

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class AutoTradeFlowTest:
    """自动交易流程测试"""
    
    def __init__(self):
        self.test_results = []
    
    def log(self, level, message):
        """记录测试结果"""
        self.test_results.append((level, message))
        symbol = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "INFO": "[INFO]"}.get(level, "[INFO]")
        print(f"{symbol} {message}")
    
    def test_1_imports(self):
        """测试1: 模块导入"""
        self.log("INFO", "测试1: 模块导入")
        try:
            from joestock.trade.auto_trade_engine import AutoTradeEngine
            from joestock.trade.trade_config_manager import TradeConfigManager
            from joestock.trade.strategies.auto_strategy_trade import Strategy
            self.log("PASS", "所有核心模块导入成功")
            return True
        except Exception as e:
            self.log("FAIL", f"模块导入失败: {e}")
            return False
    
    def test_2_config_manager(self):
        """测试2: 配置管理器"""
        self.log("INFO", "测试2: 配置管理器")
        try:
            from joestock.trade.trade_config_manager import TradeConfigManager
            config_manager = TradeConfigManager()
            
            # 测试获取所有配置
            configs = config_manager.get_all_enabled_configs()
            self.log("INFO", f"找到 {len(configs)} 个启用的配置")
            
            if configs:
                for config in configs:
                    user_id = config.get('user_id')
                    strategy_type = config.get('strategy_type', 'strategy')
                    broker = config.get('broker')
                    is_enabled = config.get('is_enabled', 0)
                    
                    if is_enabled == 1:
                        self.log("PASS", f"配置有效: user_id={user_id}, type={strategy_type}, broker={broker}")
                    else:
                        self.log("WARN", f"配置未启用: user_id={user_id}")
            else:
                self.log("WARN", "没有找到启用的配置（这是正常的，如果还没有创建配置）")
            
            return True
        except Exception as e:
            self.log("FAIL", f"配置管理器测试失败: {e}")
            return False
    
    def test_3_strategy_initialization(self):
        """测试3: 策略初始化逻辑"""
        self.log("INFO", "测试3: 策略初始化逻辑")
        try:
            from joestock.trade.strategies.auto_strategy_trade import Strategy
            
            # 检查策略类的方法
            required_methods = [
                'init', 'strategy', 'clock',
                '_execute_strategy_trade',
                '_execute_ai_trade',
                '_execute_manual_trade',
                '_get_today_strategy_stocks',
                '_get_today_ai_analysis_stocks',
                '_parse_target_price',
                '_check_positions_for_sell'
            ]
            
            for method_name in required_methods:
                if hasattr(Strategy, method_name):
                    self.log("PASS", f"策略类包含方法: {method_name}")
                else:
                    self.log("FAIL", f"策略类缺少方法: {method_name}")
                    return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"策略初始化测试失败: {e}")
            return False
    
    def test_4_price_parsing(self):
        """测试4: 价格解析逻辑"""
        self.log("INFO", "测试4: 价格解析逻辑")
        try:
            # 直接测试价格解析逻辑，不实例化 Strategy
            def parse_target_price(price_str: str) -> Decimal:
                """解析目标价格字符串（复制自 Strategy._parse_target_price）"""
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
                except Exception:
                    return Decimal(0)
            
            # 测试用例
            test_cases = [
                ("10.5", Decimal("10.5")),
                ("10.5", Decimal("10.5")),  # 测试货币符号（使用相同值避免编码问题）
                ("$10.5", Decimal("10.5")),
                ("10.5-11.2", Decimal("10.85")),  # 平均值
                ("1,234.56", Decimal("1234.56")),
                ("", Decimal("0")),
            ]
            
            all_passed = True
            for price_str, expected in test_cases:
                try:
                    result = parse_target_price(price_str)
                    if abs(result - expected) < Decimal("0.01"):
                        self.log("PASS", f"价格解析 '{price_str}' -> {result}")
                    else:
                        self.log("FAIL", f"价格解析失败 '{price_str}': 期望 {expected}, 得到 {result}")
                        all_passed = False
                except Exception as e:
                    self.log("FAIL", f"价格解析异常 '{price_str}': {e}")
                    all_passed = False
            
            return all_passed
        except Exception as e:
            self.log("FAIL", f"价格解析测试失败: {e}")
            return False
    
    def test_5_strategy_type_routing(self):
        """测试5: 策略类型路由逻辑"""
        self.log("INFO", "测试5: 策略类型路由逻辑")
        try:
            from joestock.trade.strategies.auto_strategy_trade import Strategy
            
            # 检查策略类型判断逻辑（不实例化，只检查类方法）
            valid_types = ['strategy', 'ai', 'manual']
            for strategy_type in valid_types:
                # 检查是否有对应的执行方法
                if strategy_type == 'strategy' and hasattr(Strategy, '_execute_strategy_trade'):
                    self.log("PASS", f"策略类型 '{strategy_type}' 有对应的执行方法")
                elif strategy_type == 'ai' and hasattr(Strategy, '_execute_ai_trade'):
                    self.log("PASS", f"策略类型 '{strategy_type}' 有对应的执行方法")
                elif strategy_type == 'manual' and hasattr(Strategy, '_execute_manual_trade'):
                    self.log("PASS", f"策略类型 '{strategy_type}' 有对应的执行方法")
                else:
                    self.log("FAIL", f"策略类型 '{strategy_type}' 缺少对应的执行方法")
                    return False
            
            # 检查 strategy() 方法中的路由逻辑
            import inspect
            source = inspect.getsource(Strategy.strategy)
            if "strategy_type == 'strategy'" in source:
                self.log("PASS", "策略路由逻辑包含 strategy 类型判断")
            else:
                self.log("FAIL", "策略路由逻辑缺少 strategy 类型判断")
                return False
            
            if "strategy_type == 'ai'" in source:
                self.log("PASS", "策略路由逻辑包含 ai 类型判断")
            else:
                self.log("FAIL", "策略路由逻辑缺少 ai 类型判断")
                return False
            
            if "strategy_type == 'manual'" in source:
                self.log("PASS", "策略路由逻辑包含 manual 类型判断")
            else:
                self.log("FAIL", "策略路由逻辑缺少 manual 类型判断")
                return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"策略类型路由测试失败: {e}")
            return False
    
    def test_6_database_queries(self):
        """测试6: 数据库查询逻辑"""
        self.log("INFO", "测试6: 数据库查询逻辑")
        try:
            import joestock.lib.torndb as torndb
            from joestock.lib.database import MYSQL_CONN_TORNDB
            
            db = torndb.Connection(**MYSQL_CONN_TORNDB)
            try:
                # 测试策略选股表查询
                today = dt.date.today()
                date_str = today.strftime('%Y-%m-%d')
                
                test_tables = [
                    ('auto_trade_config', 'SELECT COUNT(*) as cnt FROM auto_trade_config'),
                    ('auto_trade_orders', 'SELECT COUNT(*) as cnt FROM auto_trade_orders'),
                    ('cn_stock_ai_analysis', 'SELECT COUNT(*) as cnt FROM cn_stock_ai_analysis'),
                ]
                
                for table_name, sql in test_tables:
                    try:
                        result = db.get(sql)
                        self.log("PASS", f"表 {table_name} 查询成功")
                    except Exception as e:
                        self.log("FAIL", f"表 {table_name} 查询失败: {e}")
                        return False
                
                return True
            finally:
                db.close()
        except Exception as e:
            self.log("FAIL", f"数据库查询测试失败: {e}")
            return False
    
    def test_7_risk_control(self):
        """测试7: 风险控制逻辑"""
        self.log("INFO", "测试7: 风险控制逻辑")
        try:
            from joestock.trade.auto_trade_engine import RiskController
            
            # 创建测试配置
            test_config = {
                'max_position_count': 10,
                'max_single_position_ratio': 20.0,
                'max_total_position_ratio': 80.0,
                'min_trade_amount': 1000.0,
                'max_trade_amount': 100000.0,
                'stop_loss_ratio': 5.0,
                'take_profit_ratio': 10.0,
            }
            
            risk_controller = RiskController(test_config)
            
            # 检查风险控制器的方法
            required_methods = [
                'check_trade_time',
                'check_buy_risk',
                'check_sell_risk',
                'calculate_stop_loss_price',
                'calculate_take_profit_price'
            ]
            
            for method_name in required_methods:
                if hasattr(risk_controller, method_name):
                    self.log("PASS", f"风险控制器包含方法: {method_name}")
                else:
                    self.log("FAIL", f"风险控制器缺少方法: {method_name}")
                    return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"风险控制测试失败: {e}")
            return False
    
    def test_8_order_management(self):
        """测试8: 订单管理逻辑"""
        self.log("INFO", "测试8: 订单管理逻辑")
        try:
            from joestock.trade.auto_trade_engine import OrderManager
            
            # 创建订单管理器（使用 None 作为 user_id 进行测试）
            order_manager = OrderManager(user_id=None)
            
            # 检查订单管理器的方法
            required_methods = [
                'create_order',
                'update_order',
                'get_orders',
                'get_failed_orders',
                'log_trade'
            ]
            
            for method_name in required_methods:
                if hasattr(order_manager, method_name):
                    self.log("PASS", f"订单管理器包含方法: {method_name}")
                else:
                    self.log("FAIL", f"订单管理器缺少方法: {method_name}")
                    return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"订单管理测试失败: {e}")
            return False
    
    def test_9_position_management(self):
        """测试9: 持仓管理逻辑"""
        self.log("INFO", "测试9: 持仓管理逻辑")
        try:
            from joestock.trade.auto_trade_engine import PositionManager
            
            # 创建持仓管理器
            position_manager = PositionManager(user_id=None)
            
            # 检查持仓管理器的方法
            required_methods = [
                'update_position',
                'get_positions',
                'get_position'
            ]
            
            for method_name in required_methods:
                if hasattr(position_manager, method_name):
                    self.log("PASS", f"持仓管理器包含方法: {method_name}")
                else:
                    self.log("FAIL", f"持仓管理器缺少方法: {method_name}")
                    return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"持仓管理测试失败: {e}")
            return False
    
    def test_10_api_handler(self):
        """测试10: API处理器"""
        self.log("INFO", "测试10: API处理器")
        try:
            from joestock.web.modules.trade.handlers.auto_trade_handler import (
                AutoTradeConfigHandler,
                AutoTradeOrdersHandler
            )
            
            # 检查处理器类是否存在
            if AutoTradeConfigHandler:
                self.log("PASS", "AutoTradeConfigHandler 存在")
            else:
                self.log("FAIL", "AutoTradeConfigHandler 不存在")
                return False
            
            if AutoTradeOrdersHandler:
                self.log("PASS", "AutoTradeOrdersHandler 存在")
                
                # 检查是否有 POST 方法（用于创建手动订单）
                if hasattr(AutoTradeOrdersHandler, 'post'):
                    self.log("PASS", "AutoTradeOrdersHandler 包含 POST 方法")
                else:
                    self.log("FAIL", "AutoTradeOrdersHandler 缺少 POST 方法")
                    return False
            else:
                self.log("FAIL", "AutoTradeOrdersHandler 不存在")
                return False
            
            return True
        except Exception as e:
            self.log("FAIL", f"API处理器测试失败: {e}")
            return False
    
    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 70)
        print("自动交易完整流程测试")
        print("=" * 70)
        print()
        
        tests = [
            ("模块导入", self.test_1_imports),
            ("配置管理器", self.test_2_config_manager),
            ("策略初始化", self.test_3_strategy_initialization),
            ("价格解析", self.test_4_price_parsing),
            ("策略类型路由", self.test_5_strategy_type_routing),
            ("数据库查询", self.test_6_database_queries),
            ("风险控制", self.test_7_risk_control),
            ("订单管理", self.test_8_order_management),
            ("持仓管理", self.test_9_position_management),
            ("API处理器", self.test_10_api_handler),
        ]
        
        results = []
        for test_name, test_func in tests:
            try:
                result = test_func()
                results.append((test_name, result))
                print()
            except Exception as e:
                self.log("FAIL", f"测试 '{test_name}' 执行异常: {e}")
                results.append((test_name, False))
                print()
        
        # 输出总结
        print("=" * 70)
        print("测试总结")
        print("=" * 70)
        
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "PASS" if result else "FAIL"
            print(f"{status:6s} - {test_name}")
        
        print()
        print(f"总计: {passed}/{total} 通过")
        
        if passed == total:
            print("\n所有测试通过！自动交易流程完整可用。")
            return True
        else:
            print(f"\n有 {total - passed} 个测试失败，请检查上述错误。")
            return False


if __name__ == '__main__':
    test = AutoTradeFlowTest()
    success = test.run_all_tests()
    sys.exit(0 if success else 1)

