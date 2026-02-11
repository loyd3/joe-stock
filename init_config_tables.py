#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
初始化配置表
"""

import logging
import sys

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 添加项目根目录到Python路径
sys.path.insert(0, '/Users/loyd/Desktop/projects/joe-stock')

try:
    from joestock.lib.database import executeSql, checkTableIsExist
    logging.info("成功导入数据库模块")
except Exception as e:
    logging.error(f"导入数据库模块失败: {e}")
    sys.exit(1)

# 创建配置表
def create_config_tables():
    """
    创建配置表
    """
    logging.info("创建配置表...")
    
    # 读取SQL文件
    sql_file = '/Users/loyd/Desktop/projects/joe-stock/database/config_tables.sql'
    
    try:
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 执行SQL语句
        for sql_statement in sql_content.split(';'):
            sql_statement = sql_statement.strip()
            if sql_statement:
                result = executeSql(sql_statement)
                if result:
                    logging.info(f"执行SQL成功: {sql_statement[:100]}...")
                else:
                    logging.warning(f"执行SQL失败: {sql_statement[:100]}...")
        
        logging.info("配置表创建完成")
        return True
    except Exception as e:
        logging.error(f"创建配置表失败: {e}")
        return False

# 插入默认数据
def insert_default_data():
    """
    插入默认数据
    """
    logging.info("插入默认数据...")
    
    # 插入表结构定义
    tables = [
        ('cn_stock_attention', '我的关注'),
        ('cn_etf_spot', '每日ETF数据'),
        ('cn_stock_spot', '每日股票数据'),
        ('cn_stock_spot_buy', '基本面选股'),
        ('cn_stock_fund_flow', '股票资金流向'),
        ('cn_stock_fund_flow_industry', '行业资金流向'),
        ('cn_stock_fund_flow_concept', '概念资金流向'),
        ('cn_stock_bonus', '股票分红配送'),
        ('cn_stock_top', '股票龙虎榜'),
        ('cn_stock_blocktrade', '股票大宗交易'),
        ('cn_stock_foreign_key', '股票外键'),
        ('cn_stock_backtest_data', '股票回归测试数据'),
        ('cn_stock_indicators', '股票指标数据'),
        ('cn_stock_indicators_buy', '股票指标买入'),
        ('cn_stock_indicators_sell', '股票指标卖出'),
        ('ai_config', 'AI分析配置'),
        ('cn_stock_ai_analysis', 'AI股票分析结果'),
        ('chat_conversation', '聊天对话'),
        ('chat_message', '聊天消息')
    ]
    
    for table_name, table_cn in tables:
        try:
            sql = "INSERT IGNORE INTO config_table_def (table_name, table_cn, is_active) VALUES (%s, %s, TRUE)"
            result = executeSql(sql, (table_name, table_cn))
            if result:
                logging.info(f"插入表结构: {table_name} - {table_cn}")
        except Exception as e:
            logging.error(f"插入表结构 {table_name} 失败: {e}")
    
    # 插入策略定义
    strategies = [
        ('cn_stock_strategy_enter', '放量上涨', 'joestock.core.strategy.enter.check_volume'),
        ('cn_stock_strategy_keep_increasing', '均线多头', 'joestock.core.strategy.keep_increasing.check'),
        ('cn_stock_strategy_parking_apron', '停机坪', 'joestock.core.strategy.parking_apron.check'),
        ('cn_stock_strategy_backtrace_ma250', '回踩年线', 'joestock.core.strategy.backtrace_ma250.check'),
        ('cn_stock_strategy_breakthrough_platform', '突破平台', 'joestock.core.strategy.breakthrough_platform.check'),
        ('cn_stock_strategy_low_backtrace_increase', '无大幅回撤', 'joestock.core.strategy.low_backtrace_increase.check'),
        ('cn_stock_strategy_turtle_trade', '海龟交易法则', 'joestock.core.strategy.turtle_trade.check_enter'),
        ('cn_stock_strategy_high_tight_flag', '高而窄的旗形', 'joestock.core.strategy.high_tight_flag.check_high_tight'),
        ('cn_stock_strategy_climax_limitdown', '放量跌停', 'joestock.core.strategy.climax_limitdown.check'),
        ('cn_stock_strategy_low_atr', '低ATR成长', 'joestock.core.strategy.low_atr.check_low_increase'),
        ('cn_stock_strategy_n_shape_low_buy', 'N型低吸模式', 'joestock.core.strategy.n_shape_low_buy.check')
    ]
    
    for strategy_name, strategy_cn, func_path in strategies:
        try:
            sql = "INSERT IGNORE INTO config_strategy_def (strategy_name, strategy_cn, func_path, is_active) VALUES (%s, %s, %s, TRUE)"
            result = executeSql(sql, (strategy_name, strategy_cn, func_path))
            if result:
                logging.info(f"插入策略: {strategy_name} - {strategy_cn}")
        except Exception as e:
            logging.error(f"插入策略 {strategy_name} 失败: {e}")
    
    # 插入K线形态定义
    kline_patterns = [
        ('tow_crows', '两只乌鸦', 'CDL2CROWS'),
        ('upside_gap_two_crows', '向上跳空的两只乌鸦', 'CDLUPSIDEGAP2CROWS'),
        ('three_black_crows', '三只乌鸦', 'CDL3BLACKCROWS'),
        ('identical_three_crows', '三胞胎乌鸦', 'CDLIDENTICAL3CROWS'),
        ('three_line_strike', '三线打击', 'CDL3LINESTRIKE'),
        ('dark_cloud_cover', '乌云压顶', 'CDLDARKCLOUDCOVER'),
        ('evening_doji_star', '十字暮星', 'CDLEVENINGDOJISTAR'),
        ('doji_Star', '十字星', 'CDLDOJISTAR'),
        ('hanging_man', '上吊线', 'CDLHANGINGMAN'),
        ('hikkake_pattern', '陷阱', 'CDLHIKKAKE')
    ]
    
    for pattern_name, pattern_cn, func_name in kline_patterns:
        try:
            sql = "INSERT IGNORE INTO config_kline_pattern_def (pattern_name, pattern_cn, func_name, is_active) VALUES (%s, %s, %s, TRUE)"
            result = executeSql(sql, (pattern_name, pattern_cn, func_name))
            if result:
                logging.info(f"插入K线形态: {pattern_name} - {pattern_cn}")
        except Exception as e:
            logging.error(f"插入K线形态 {pattern_name} 失败: {e}")
    
    # 插入字段定义
    fields = [
        # cn_stock_attention 表字段
        ('cn_stock_attention', 'datetime', '时间', 'DATETIME', 0, True),
        ('cn_stock_attention', 'code', '代码', 'NVARCHAR', 6, True),
        # cn_etf_spot 表字段
        ('cn_etf_spot', 'date', '日期', 'DATE', 0, True),
        ('cn_etf_spot', 'code', '代码', 'NVARCHAR', 6, True),
        ('cn_etf_spot', 'name', '名称', 'NVARCHAR', 20, True),
        ('cn_etf_spot', 'new_price', '最新价', 'FLOAT', 0, True),
        ('cn_etf_spot', 'change_rate', '涨跌幅', 'FLOAT', 0, True),
        # cn_stock_spot 表字段
        ('cn_stock_spot', 'date', '日期', 'DATE', 0, True),
        ('cn_stock_spot', 'code', '代码', 'NVARCHAR', 6, True),
        ('cn_stock_spot', 'name', '名称', 'NVARCHAR', 20, True),
        ('cn_stock_spot', 'new_price', '最新价', 'FLOAT', 0, True),
        ('cn_stock_spot', 'change_rate', '涨跌幅', 'FLOAT', 0, True),
        # 其他表字段可以根据需要添加
    ]
    
    for table_name, field_name, field_cn, field_type, field_size, is_required in fields:
        try:
            sql = "INSERT IGNORE INTO config_field_def (table_name, field_name, field_cn, field_type, field_size, is_required) VALUES (%s, %s, %s, %s, %s, %s)"
            result = executeSql(sql, (table_name, field_name, field_cn, field_type, field_size, is_required))
            if result:
                logging.info(f"插入字段: {table_name}.{field_name} - {field_cn}")
        except Exception as e:
            logging.error(f"插入字段 {table_name}.{field_name} 失败: {e}")
    
    logging.info("默认数据插入完成")

if __name__ == '__main__':
    logging.info("开始初始化配置表...")
    
    # 创建配置表
    if create_config_tables():
        # 插入默认数据
        insert_default_data()
    
    logging.info("初始化完成")
