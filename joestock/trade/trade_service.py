#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os.path
import sys
import json
import pathlib
# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
need_data = os.path.join(cpath_current, 'config', 'trade_client.json')
log_filepath = os.path.join(cpath_current, 'log', 'stock_trade.log')
from joestock.trade.robot.engine.main_engine import MainEngine
from joestock.trade.robot.infrastructure.default_handler import DefaultLogHandler

__author__ = 'joe '
__date__ = '2023/4/10 '


def validate_trade_config(broker, config_path):
    """
    验证交易配置
    
    Args:
        broker: 券商客户端类型
        config_path: 配置文件路径
        
    Returns:
        (是否有效, 错误信息)
    """
    # 支持的 broker 类型
    supported_brokers = [
        'htzq_client',  # 海通客户端
        'ht_client',     # 华泰客户端
        'gj_client',     # 国金客户端
        'universal_client',  # 通用同花顺客户端
        'ths',          # 其他券商专用同花顺客户端
        'xq',           # 雪球
        'gf_client',    # 广发客户端（可能是 ths 的别名）
        'eastmoney',    # 东方财富客户端
        'dfcf',         # 东方财富（别名）
    ]
    
    if broker not in supported_brokers:
        return False, f"不支持的 broker 类型: {broker}，支持的类型: {', '.join(supported_brokers)}"
    
    config_file = pathlib.Path(config_path)
    if not config_file.exists():
        return False, f"交易配置文件不存在: {config_path}"
    
    # 读取配置
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        return False, f"配置文件格式错误: {e}"
    except Exception as e:
        return False, f"读取配置文件失败: {e}"
    
    # 根据 broker 类型验证配置字段
    if broker == 'ths' or broker == 'gf_client':
        # 同花顺客户端需要 exe_path
        if 'exe_path' not in config:
            return False, "ths/gf_client 类型需要 exe_path 配置"
    elif broker == 'eastmoney' or broker == 'dfcf':
        # 东方财富客户端需要 user, password
        # 注意：东方财富可能支持多种方式，优先使用 user/password
        if 'user' not in config or 'password' not in config:
            # 如果没有 user/password，检查是否有 exe_path（同花顺方式）
            if 'exe_path' not in config:
                return False, "eastmoney/dfcf 类型需要 user 和 password 配置，或 exe_path 配置（同花顺方式）"
    elif broker == 'ht_client':
        # 华泰客户端需要 user, password, comm_password
        required_fields = ['user', 'password', 'comm_password']
        for field in required_fields:
            if field not in config:
                return False, f"ht_client 类型需要 {field} 配置"
    elif broker == 'xq':
        # 雪球需要 cookies, portfolio_code, portfolio_market
        required_fields = ['cookies', 'portfolio_code', 'portfolio_market']
        for field in required_fields:
            if field not in config:
                return False, f"xq 类型需要 {field} 配置"
    else:
        # 其他客户端（银河、国金等）需要 user, password
        required_fields = ['user', 'password']
        for field in required_fields:
            if field not in config:
                return False, f"{broker} 类型需要 {field} 配置"
    
    return True, "配置验证通过"


def main():
    # 从环境变量读取 broker 类型，默认为 gf_client
    broker = os.environ.get('TRADE_BROKER', 'gf_client')
    
    # 验证配置
    is_valid, message = validate_trade_config(broker, need_data)
    if not is_valid:
        print(f"⚠️  交易配置验证失败: {message}")
        print(f"   配置文件路径: {need_data}")
        print(f"   broker 类型: {broker}")
        print("\n提示：")
        print("1. 检查 broker 类型是否正确（支持的类型见 usage.md）")
        print("2. 检查配置文件格式是否符合要求")
        print("3. 如果是 ths/gf_client，需要先手动登录客户端")
        print("\n继续运行（可能无法正常交易）...")
    else:
        print(f"✅ 交易配置验证通过: {message}")
        print(f"   broker 类型: {broker}")
    
    log_handler = DefaultLogHandler(name='交易服务', log_type='file', filepath=log_filepath)
    m = MainEngine(broker, need_data, log_handler)
    m.is_watch_strategy = True  # 策略文件出现改动时,自动重载,不建议在生产环境下使用
    m.load_strategy()
    m.start()


# main函数入口
if __name__ == '__main__':
    main()
