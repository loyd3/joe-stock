#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
菜单层级迁移脚本
将前端显示的菜单全部导入数据库，建立三级层级结构：
1级：主页面（如：股票数据、股票策略等）
2级：次页面（如：股票基本数据、股票指标数据等）
3级：Tab分页（如：每日股票数据、股票资金流向等）
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from joestock.lib import database as db
except Exception as e:
    print(f"无法导入数据库模块: {e}")
    sys.exit(1)

def migrate_menu_hierarchy():
    """迁移菜单层级结构"""
    if db is None:
        print('数据库模块不可用')
        return
    
    # 检查表是否存在
    if not db.checkTableIsExist('system_menu'):
        print('system_menu 表不存在，请先运行 migrations/0001_create_system_menu.sql')
        return
    
    try:
        print("开始菜单层级迁移...")
        
        # 定义菜单结构
        menu_structure = {
            # 第一级：主页面
            'level1': [
                {'name': '股票数据', 'icon': 'fa fa-database', 'spa_path': '/stock-data', 'order': 1},
                {'name': '股票策略', 'icon': 'fa fa-check-square-o', 'spa_path': '/stock-data/strategy', 'order': 2},
                {'name': 'AI分析', 'icon': 'fa fa-magic', 'spa_path': '/ai-analysis', 'order': 3},
                {'name': '热点一览', 'icon': 'fa fa-fire', 'spa_path': '/hotspot', 'order': 4},
                {'name': '系统管理', 'icon': 'fa fa-cogs', 'spa_path': '/system', 'order': 5},
                {'name': '用户中心', 'icon': 'fa fa-user', 'spa_path': '/user', 'order': 6},
                {'name': '自动交易', 'icon': 'fa fa-line-chart', 'spa_path': '/trade', 'order': 7},
            ],
            # 第二级：次页面
            'level2': {
                '股票数据': [
                    {'name': '股票基本数据', 'icon': 'fa fa-book', 'spa_path': '/stock-data/basic', 'order': 1},
                    {'name': '股票指标数据', 'icon': 'fa fa-list', 'spa_path': '/stock-data/indicator', 'order': 2},
                    {'name': '股票K线形态', 'icon': 'fa fa-tag', 'spa_path': '/stock-data/kline', 'order': 3},
                    {'name': '股票策略数据', 'icon': 'fa fa-check-square-o', 'spa_path': '/stock-data/strategy', 'order': 4},
                    {'name': '智能选股', 'icon': 'fa fa-magic', 'spa_path': '/stock-data/smart-selection', 'order': 5},
                    {'name': '推荐记录', 'icon': 'fa fa-history', 'spa_path': '/stock-data/recommendation-history', 'order': 6},
                ],
                '股票策略': [
                    {'name': '股票策略数据', 'icon': 'fa fa-check-square-o', 'spa_path': '/stock-data/strategy', 'order': 1},
                ],
                'AI分析': [
                    {'name': 'AI 智能分析', 'icon': 'fa fa-magic', 'url': '/joestock/ai-analysis', 'spa_path': '/ai-analysis', 'order': 1},
                    {'name': '市场趋势分析', 'icon': 'fa fa-line-chart', 'url': '/joestock/ai-analysis/market-trend', 'spa_path': '/ai-analysis/market-trend', 'order': 2},
                    {'name': '策略筛选分析', 'icon': 'fa fa-filter', 'url': '/joestock/ai-analysis/strategy-screening', 'spa_path': '/ai-analysis/strategy-screening', 'order': 3},
                    {'name': 'AI 分析记录', 'icon': 'fa fa-list', 'url': '/joestock/ai-analysis/stock-list', 'spa_path': '/ai-analysis/stock-list', 'order': 4},
                    {'name': 'AI 配置管理', 'icon': 'fa fa-cog', 'url': '/joestock/ai-config', 'spa_path': '/ai-config', 'order': 5},
                ],
                '系统管理': [
                    {'name': '菜单管理', 'icon': 'fa fa-cog', 'url': '/joestock/system/menu', 'spa_path': '/system/menu', 'order': 1},
                    {'name': '系统日志', 'icon': 'fa fa-file-text', 'url': '/joestock/system/logs', 'spa_path': '/system/logs', 'order': 2},
                ],
                '用户中心': [
                    {'name': '个人资料', 'icon': 'fa fa-user', 'url': '/joestock/user/account-settings', 'spa_path': '/user/account-settings', 'order': 1},
                    {'name': '我的收藏', 'icon': 'fa fa-star', 'url': '/joestock/favorites', 'spa_path': '/favorites', 'order': 2},
                ],
            },
            # 第三级：Tab分页
            'level3': {
                '股票基本数据': [
                    {'name': '每日股票数据', 'icon': 'fa fa-line-chart', 'table_name': 'cn_stock_spot', 'url': '/joestock/data?table_name=cn_stock_spot', 'spa_path': '/joestock/data?table_name=cn_stock_spot', 'order': 0, 'is_realtime': 1, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_spot`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票资金流向', 'icon': 'fa fa-money', 'table_name': 'cn_stock_fund_flow', 'url': '/joestock/data?table_name=cn_stock_fund_flow', 'spa_path': '/joestock/data?table_name=cn_stock_fund_flow', 'order': 1, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_fund_flow`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票分红配送', 'icon': 'fa fa-gift', 'table_name': 'cn_stock_bonus', 'url': '/joestock/data?table_name=cn_stock_bonus', 'spa_path': '/joestock/data?table_name=cn_stock_bonus', 'order': 2, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_bonus`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票龙虎榜', 'icon': 'fa fa-trophy', 'table_name': 'cn_stock_top', 'url': '/joestock/data?table_name=cn_stock_top', 'spa_path': '/joestock/data?table_name=cn_stock_top', 'order': 3, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_top`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票大宗交易', 'icon': 'fa fa-exchange', 'table_name': 'cn_stock_blocktrade', 'url': '/joestock/data?table_name=cn_stock_blocktrade', 'spa_path': '/joestock/data?table_name=cn_stock_blocktrade', 'order': 4, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_blocktrade`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '行业资金流向', 'icon': 'fa fa-industry', 'table_name': 'cn_stock_fund_flow_industry', 'url': '/joestock/data?table_name=cn_stock_fund_flow_industry', 'spa_path': '/joestock/data?table_name=cn_stock_fund_flow_industry', 'order': 5, 'is_realtime': 0, 'order_columns': None, 'order_by': ' `fund_amount` DESC'},
                    {'name': '概念资金流向', 'icon': 'fa fa-lightbulb-o', 'table_name': 'cn_stock_fund_flow_concept', 'url': '/joestock/data?table_name=cn_stock_fund_flow_concept', 'spa_path': '/joestock/data?table_name=cn_stock_fund_flow_concept', 'order': 6, 'is_realtime': 0, 'order_columns': None, 'order_by': ' `fund_amount` DESC'},
                    {'name': '每日ETF数据', 'icon': 'fa fa-bar-chart', 'table_name': 'cn_etf_spot', 'url': '/joestock/data?table_name=cn_etf_spot', 'spa_path': '/joestock/data?table_name=cn_etf_spot', 'order': 7, 'is_realtime': 1, 'order_columns': None, 'order_by': ' `change_rate` DESC'},
                ],
                '股票指标数据': [
                    {'name': '股票指标数据', 'icon': 'fa fa-database', 'table_name': 'cn_stock_indicators', 'url': '/joestock/data?table_name=cn_stock_indicators', 'spa_path': '/joestock/data?table_name=cn_stock_indicators', 'order': 0, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_indicators`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票指标买入', 'icon': 'fa fa-arrow-up', 'table_name': 'cn_stock_indicators_buy', 'url': '/joestock/data?table_name=cn_stock_indicators_buy', 'spa_path': '/joestock/data?table_name=cn_stock_indicators_buy', 'order': 1, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_indicators_buy`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '股票指标卖出', 'icon': 'fa fa-arrow-down', 'table_name': 'cn_stock_indicators_sell', 'url': '/joestock/data?table_name=cn_stock_indicators_sell', 'spa_path': '/joestock/data?table_name=cn_stock_indicators_sell', 'order': 2, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_indicators_sell`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                ],
                '股票K线形态': [
                    {'name': 'K线形态数据', 'icon': 'fa fa-bar-chart', 'table_name': 'cn_stock_pattern', 'url': '/joestock/data?table_name=cn_stock_pattern', 'spa_path': '/joestock/data?table_name=cn_stock_pattern', 'order': 0, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_pattern`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                ],
                '股票策略数据': [
                    {'name': '基本面选股', 'icon': 'fa fa-check-circle', 'table_name': 'cn_stock_spot_buy', 'url': '/joestock/data?table_name=cn_stock_spot_buy', 'spa_path': '/joestock/data?table_name=cn_stock_spot_buy', 'order': 0, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_spot_buy`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '放量上涨', 'icon': 'fa fa-arrow-up', 'table_name': 'cn_stock_strategy_enter', 'url': '/joestock/data?table_name=cn_stock_strategy_enter', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_enter', 'order': 1, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_enter`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '均线多头', 'icon': 'fa fa-line-chart', 'table_name': 'cn_stock_strategy_keep_increasing', 'url': '/joestock/data?table_name=cn_stock_strategy_keep_increasing', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_keep_increasing', 'order': 2, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_keep_increasing`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '停机坪', 'icon': 'fa fa-pause-circle', 'table_name': 'cn_stock_strategy_parking_apron', 'url': '/joestock/data?table_name=cn_stock_strategy_parking_apron', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_parking_apron', 'order': 3, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_parking_apron`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '回踩年线', 'icon': 'fa fa-undo', 'table_name': 'cn_stock_strategy_backtrace_ma250', 'url': '/joestock/data?table_name=cn_stock_strategy_backtrace_ma250', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_backtrace_ma250', 'order': 4, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_backtrace_ma250`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '突破平台', 'icon': 'fa fa-rocket', 'table_name': 'cn_stock_strategy_breakthrough_platform', 'url': '/joestock/data?table_name=cn_stock_strategy_breakthrough_platform', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_breakthrough_platform', 'order': 5, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_breakthrough_platform`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '无大幅回撤', 'icon': 'fa fa-shield', 'table_name': 'cn_stock_strategy_low_backtrace_increase', 'url': '/joestock/data?table_name=cn_stock_strategy_low_backtrace_increase', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_low_backtrace_increase', 'order': 6, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_low_backtrace_increase`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '海龟交易法则', 'icon': 'fa fa-turtle', 'table_name': 'cn_stock_strategy_turtle_trade', 'url': '/joestock/data?table_name=cn_stock_strategy_turtle_trade', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_turtle_trade', 'order': 7, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_turtle_trade`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '高而窄的旗形', 'icon': 'fa fa-flag', 'table_name': 'cn_stock_strategy_high_tight_flag', 'url': '/joestock/data?table_name=cn_stock_strategy_high_tight_flag', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_high_tight_flag', 'order': 8, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_high_tight_flag`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '放量跌停', 'icon': 'fa fa-arrow-down', 'table_name': 'cn_stock_strategy_climax_limitdown', 'url': '/joestock/data?table_name=cn_stock_strategy_climax_limitdown', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_climax_limitdown', 'order': 9, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_climax_limitdown`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': '低ATR成长', 'icon': 'fa fa-tachometer', 'table_name': 'cn_stock_strategy_low_atr', 'url': '/joestock/data?table_name=cn_stock_strategy_low_atr', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_low_atr', 'order': 10, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_low_atr`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                    {'name': 'N型低吸模式', 'icon': 'fa fa-sitemap', 'table_name': 'cn_stock_strategy_n_shape_low_buy', 'url': '/joestock/data?table_name=cn_stock_strategy_n_shape_low_buy', 'spa_path': '/joestock/data?table_name=cn_stock_strategy_n_shape_low_buy', 'order': 11, 'is_realtime': 0, 'order_columns': '(SELECT `datetime` FROM `cn_stock_attention` WHERE `code`=`cn_stock_strategy_n_shape_low_buy`.`code`) AS `cdatetime`', 'order_by': ' `cdatetime` DESC'},
                ],
            }
        }
        
        # 存储插入的菜单ID，用于建立父子关系
        level1_ids = {}
        level2_ids = {}
        
        # 插入第一级菜单
        print("\n=== 插入第一级菜单（主页面）===")
        for item in menu_structure['level1']:
            # 检查是否已存在
            existing = db.executeSqlFetch(
                "SELECT id FROM system_menu WHERE name = %s AND parent_id IS NULL AND type = '主页面'",
                (item['name'],)
            )
            if existing and len(existing) > 0:
                level1_ids[item['name']] = existing[0][0]  # executeSqlFetch返回元组列表
                print(f"  ✓ 已存在: {item['name']} (ID: {level1_ids[item['name']]})")
            else:
                sql = """INSERT INTO system_menu 
                       (type, name, url, icon, spa_path, `order`, parent_id, is_enabled, is_realtime)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                params = ('主页面', item['name'], None, item['icon'], item['spa_path'], 
                         item['order'], None, 1, 0)
                if db.executeSql(sql, params):
                    # 获取刚插入的ID
                    result = db.executeSqlFetch(
                        "SELECT id FROM system_menu WHERE name = %s AND parent_id IS NULL AND type = '主页面' ORDER BY id DESC LIMIT 1",
                        (item['name'],)
                    )
                    if result and len(result) > 0:
                        level1_ids[item['name']] = result[0][0]
                        print(f"  + 插入: {item['name']} (ID: {level1_ids[item['name']]})")
                    else:
                        print(f"  ✗ 插入失败: {item['name']}")
                else:
                    print(f"  ✗ 插入失败: {item['name']}")
        
        # 插入第二级菜单
        print("\n=== 插入第二级菜单（次页面）===")
        for parent_name, children in menu_structure['level2'].items():
            if parent_name not in level1_ids:
                print(f"  ⚠ 警告: 找不到父菜单 '{parent_name}'，跳过其子菜单")
                continue
            
            parent_id = level1_ids[parent_name]
            for item in children:
                # 检查是否已存在
                existing = db.executeSqlFetch(
                    "SELECT id FROM system_menu WHERE name = %s AND parent_id = %s",
                    (item['name'], parent_id)
                )
                if existing and len(existing) > 0:
                    level2_ids[item['name']] = existing[0][0]
                    print(f"  ✓ 已存在: {item['name']} (ID: {level2_ids[item['name']]})")
                else:
                    sql = """INSERT INTO system_menu 
                           (type, name, url, icon, spa_path, `order`, parent_id, is_enabled, is_realtime)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                    params = (parent_name, item['name'], item.get('url'), item['icon'], 
                             item['spa_path'], item['order'], parent_id, 1, 0)
                    if db.executeSql(sql, params):
                        result = db.executeSqlFetch(
                            "SELECT id FROM system_menu WHERE name = %s AND parent_id = %s ORDER BY id DESC LIMIT 1",
                            (item['name'], parent_id)
                        )
                        if result and len(result) > 0:
                            level2_ids[item['name']] = result[0][0]
                            print(f"  + 插入: {item['name']} (ID: {level2_ids[item['name']]})")
                        else:
                            print(f"  ✗ 插入失败: {item['name']}")
                    else:
                        print(f"  ✗ 插入失败: {item['name']}")
        
        # 插入第三级菜单（Tab分页）
        print("\n=== 插入第三级菜单（Tab分页）===")
        for parent_name, children in menu_structure['level3'].items():
            if parent_name not in level2_ids:
                print(f"  ⚠ 警告: 找不到父菜单 '{parent_name}'，跳过其子菜单")
                continue
            
            parent_id = level2_ids[parent_name]
            for item in children:
                # 检查是否已存在
                existing = db.executeSqlFetch(
                    "SELECT id FROM system_menu WHERE name = %s AND parent_id = %s",
                    (item['name'], parent_id)
                )
                if existing and len(existing) > 0:
                    print(f"  ✓ 已存在: {item['name']} (ID: {existing[0][0]})")
                else:
                    sql = """INSERT INTO system_menu 
                           (type, name, url, icon, table_name, spa_path, `order`, parent_id, 
                            is_enabled, is_realtime, order_columns, order_by)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                    params = (parent_name, item['name'], item.get('url'), item['icon'],
                             item.get('table_name'), item['spa_path'], item['order'], parent_id,
                             1, item.get('is_realtime', 0), item.get('order_columns'), item.get('order_by'))
                    if db.executeSql(sql, params):
                        result = db.executeSqlFetch(
                            "SELECT id FROM system_menu WHERE name = %s AND parent_id = %s ORDER BY id DESC LIMIT 1",
                            (item['name'], parent_id)
                        )
                        if result and len(result) > 0:
                            print(f"  + 插入: {item['name']} (ID: {result[0][0]})")
                        else:
                            print(f"  ✗ 插入失败: {item['name']}")
                    else:
                        print(f"  ✗ 插入失败: {item['name']}")
        print("\n✅ 菜单迁移完成！")
        print(f"\n统计信息:")
        print(f"  - 第一级菜单: {len(level1_ids)} 个")
        print(f"  - 第二级菜单: {len(level2_ids)} 个")
        
        # 统计第三级菜单数量
        level3_count = sum(len(children) for children in menu_structure['level3'].values())
        print(f"  - 第三级菜单: {level3_count} 个")
        print(f"  - 总计: {len(level1_ids) + len(level2_ids) + level3_count} 个菜单项")
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        raise

if __name__ == '__main__':
    migrate_menu_hierarchy()

