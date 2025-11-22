#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
自动交易可行性测试脚本
用于验证自动交易系统的各个组件是否正常工作
"""

import sys
import os
import datetime as dt
from decimal import Decimal

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import joestock.lib.torndb as torndb
from joestock.lib.database import MYSQL_CONN_TORNDB


class AutoTradeFeasibilityTest:
    """自动交易可行性测试"""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.success = []
    
    def log_error(self, message):
        """记录错误"""
        self.errors.append(message)
        print(f"❌ 错误: {message}")
    
    def log_warning(self, message):
        """记录警告"""
        self.warnings.append(message)
        print(f"⚠️  警告: {message}")
    
    def log_success(self, message):
        """记录成功"""
        self.success.append(message)
        print(f"✅ 成功: {message}")
    
    def test_database_tables(self):
        """测试数据库表结构"""
        print("\n=== 测试数据库表结构 ===")
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            # 检查 auto_trade_config 表
            try:
                sql = "SELECT COUNT(*) as cnt FROM auto_trade_config LIMIT 1"
                result = db.get(sql)
                self.log_success("auto_trade_config 表存在")
                
                # 检查是否有 strategy_type 字段
                sql = "SHOW COLUMNS FROM auto_trade_config LIKE 'strategy_type'"
                result = db.get(sql)
                if result:
                    self.log_success("auto_trade_config 表包含 strategy_type 字段")
                else:
                    self.log_error("auto_trade_config 表缺少 strategy_type 字段")
            except Exception as e:
                self.log_error(f"auto_trade_config 表不存在或无法访问: {e}")
            
            # 检查 auto_trade_orders 表
            try:
                sql = "SELECT COUNT(*) as cnt FROM auto_trade_orders LIMIT 1"
                result = db.get(sql)
                self.log_success("auto_trade_orders 表存在")
            except Exception as e:
                self.log_error(f"auto_trade_orders 表不存在或无法访问: {e}")
            
            # 检查 cn_stock_ai_analysis 表
            try:
                sql = "SELECT COUNT(*) as cnt FROM cn_stock_ai_analysis LIMIT 1"
                result = db.get(sql)
                self.log_success("cn_stock_ai_analysis 表存在")
                
                # 检查关键字段
                required_fields = ['code', 'date', 'decision_action', 'decision_confidence', 
                                 'decision_target_price', 'decision_reasoning']
                for field in required_fields:
                    sql = f"SHOW COLUMNS FROM cn_stock_ai_analysis LIKE '{field}'"
                    result = db.get(sql)
                    if result:
                        self.log_success(f"cn_stock_ai_analysis 表包含 {field} 字段")
                    else:
                        self.log_error(f"cn_stock_ai_analysis 表缺少 {field} 字段")
            except Exception as e:
                self.log_error(f"cn_stock_ai_analysis 表不存在或无法访问: {e}")
            
        finally:
            db.close()
    
    def test_config_loading(self):
        """测试配置加载"""
        print("\n=== 测试配置加载 ===")
        try:
            from joestock.trade.trade_config_manager import TradeConfigManager
            
            config_manager = TradeConfigManager()
            configs = config_manager.get_all_enabled_configs()
            
            if configs:
                self.log_success(f"成功加载 {len(configs)} 个启用的配置")
                
                for config in configs:
                    user_id = config.get('user_id')
                    strategy_type = config.get('strategy_type', 'strategy')
                    broker = config.get('broker')
                    
                    if strategy_type in ['strategy', 'ai', 'manual']:
                        self.log_success(f"用户 {user_id} 配置策略类型: {strategy_type}, 券商: {broker}")
                    else:
                        self.log_warning(f"用户 {user_id} 配置策略类型无效: {strategy_type}")
            else:
                self.log_warning("没有找到启用的配置")
        except Exception as e:
            self.log_error(f"配置加载失败: {e}")
    
    def test_strategy_data(self):
        """测试策略选股数据"""
        print("\n=== 测试策略选股数据 ===")
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            today = dt.date.today()
            date_str = today.strftime('%Y-%m-%d')
            
            strategy_tables = [
                'cn_stock_spot_buy',
                'cn_stock_strategy_enter',
                'cn_stock_strategy_keep_increasing',
            ]
            
            total_stocks = 0
            for table_name in strategy_tables:
                try:
                    sql = f"SELECT COUNT(*) as cnt FROM {table_name} WHERE date = %s"
                    result = db.get(sql, date_str)
                    count = result.get('cnt', 0) if result else 0
                    if count > 0:
                        self.log_success(f"{table_name} 表今日有 {count} 条数据")
                        total_stocks += count
                    else:
                        self.log_warning(f"{table_name} 表今日无数据")
                except Exception as e:
                    self.log_warning(f"无法查询 {table_name} 表: {e}")
            
            if total_stocks > 0:
                self.log_success(f"策略选股数据总计: {total_stocks} 条")
            else:
                self.log_warning("今日无策略选股数据")
        finally:
            db.close()
    
    def test_ai_analysis_data(self):
        """测试 AI 分析数据"""
        print("\n=== 测试 AI 分析数据 ===")
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            today = dt.date.today()
            date_str = today.strftime('%Y-%m-%d')
            
            sql = """
                SELECT COUNT(*) as cnt FROM cn_stock_ai_analysis 
                WHERE date = %s AND decision_action IN ('买入', '卖出', '持有')
            """
            result = db.get(sql, date_str)
            count = result.get('cnt', 0) if result else 0
            
            if count > 0:
                self.log_success(f"今日有 {count} 条 AI 分析结果")
                
                # 检查置信度分布
                sql = """
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN decision_confidence >= 0.6 THEN 1 ELSE 0 END) as high_confidence
                    FROM cn_stock_ai_analysis 
                    WHERE date = %s AND decision_action IN ('买入', '卖出', '持有')
                """
                result = db.get(sql, date_str)
                if result:
                    total = result.get('total', 0)
                    high_conf = result.get('high_confidence', 0)
                    self.log_success(f"高置信度(>=0.6)分析结果: {high_conf}/{total}")
            else:
                self.log_warning("今日无 AI 分析结果")
        finally:
            db.close()
    
    def test_manual_orders(self):
        """测试手动交易订单"""
        print("\n=== 测试手动交易订单 ===")
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            today = dt.date.today()
            date_str = today.strftime('%Y-%m-%d')
            
            sql = """
                SELECT COUNT(*) as cnt FROM auto_trade_orders 
                WHERE strategy_name = 'manual' AND status = 'pending' 
                AND DATE(created_at) = %s
            """
            result = db.get(sql, date_str)
            count = result.get('cnt', 0) if result else 0
            
            if count > 0:
                self.log_success(f"今日有 {count} 个待执行的手动交易订单")
            else:
                self.log_warning("今日无待执行的手动交易订单")
        finally:
            db.close()
    
    def test_code_imports(self):
        """测试代码导入"""
        print("\n=== 测试代码导入 ===")
        try:
            from joestock.trade.auto_trade_engine import AutoTradeEngine
            self.log_success("AutoTradeEngine 导入成功")
        except Exception as e:
            self.log_error(f"AutoTradeEngine 导入失败: {e}")
        
        try:
            from joestock.trade.trade_config_manager import TradeConfigManager
            self.log_success("TradeConfigManager 导入成功")
        except Exception as e:
            self.log_error(f"TradeConfigManager 导入失败: {e}")
        
        try:
            from joestock.trade.strategies.auto_strategy_trade import Strategy
            self.log_success("Strategy 导入成功")
        except Exception as e:
            self.log_error(f"Strategy 导入失败: {e}")
    
    def test_price_parsing(self):
        """测试价格解析逻辑"""
        print("\n=== 测试价格解析逻辑 ===")
        try:
            from joestock.trade.strategies.auto_strategy_trade import Strategy
            from joestock.trade.robot.infrastructure.strategy_template import StrategyTemplate
            
            # 创建一个测试实例
            class TestStrategy(StrategyTemplate):
                name = 'test'
            
            strategy = Strategy()
            strategy.log = type('Log', (), {'info': lambda x, *args: None, 
                                           'warn': lambda x, *args: None,
                                           'error': lambda x, *args: None})()
            
            # 测试各种价格格式
            test_cases = [
                ("10.5", Decimal("10.5")),
                ("¥10.5", Decimal("10.5")),
                ("$10.5", Decimal("10.5")),
                ("10.5-11.2", Decimal("10.85")),  # 平均值
                ("1,234.56", Decimal("1234.56")),
            ]
            
            for price_str, expected in test_cases:
                result = strategy._parse_target_price(price_str, "000001")
                if abs(result - expected) < Decimal("0.01"):
                    self.log_success(f"价格解析 '{price_str}' -> {result}")
                else:
                    self.log_error(f"价格解析失败 '{price_str}': 期望 {expected}, 得到 {result}")
        except Exception as e:
            self.log_error(f"价格解析测试失败: {e}")
    
    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 60)
        print("自动交易可行性测试")
        print("=" * 60)
        
        self.test_code_imports()
        self.test_database_tables()
        self.test_config_loading()
        self.test_strategy_data()
        self.test_ai_analysis_data()
        self.test_manual_orders()
        self.test_price_parsing()
        
        # 输出总结
        print("\n" + "=" * 60)
        print("测试总结")
        print("=" * 60)
        print(f"✅ 成功: {len(self.success)}")
        print(f"⚠️  警告: {len(self.warnings)}")
        print(f"❌ 错误: {len(self.errors)}")
        
        if self.errors:
            print("\n错误列表:")
            for error in self.errors:
                print(f"  - {error}")
        
        if self.warnings:
            print("\n警告列表:")
            for warning in self.warnings:
                print(f"  - {warning}")
        
        return len(self.errors) == 0


if __name__ == '__main__':
    test = AutoTradeFeasibilityTest()
    success = test.run_all_tests()
    sys.exit(0 if success else 1)

