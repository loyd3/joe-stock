#!/usr/local/bin/python
# -*- coding: utf-8 -*-

import joestock.core.tablestructure as tbs
from joestock.lib.singleton_type import singleton_type
import joestock.core.web_module_data as wmd

__author__ = 'joe '
__date__ = '2023/3/10 '


class stock_web_module_data(metaclass=singleton_type):
    """
    定义了 Web 模块的默认配置数据（硬编码）。

    主要用途：
    作为系统菜单和模块配置的**兜底（Fallback）机制**。
    在 `joestock.web.base` 中被调用：
    1. 当数据库表 `system_menu` 不存在或读取失败时，系统会加载此类中的 `data_list` 来构建左侧菜单。
    2. 当需要获取某个特定模块的元数据（如列定义、排序规则）且数据库中未找到时，会查询此类。

    如果生产环境数据库配置正常，此文件代码可能不会被执行；主要用于开发环境初始化或灾备恢复。
    """
    def __init__(self):
        _data = {}
        self.data_list = [wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_SPOT['cn'],
            table_name=tbs.TABLE_CN_STOCK_SPOT['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_SPOT['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_SPOT['columns']),
            primary_key=[],
            is_realtime=True,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_FUND_FLOW['cn'],
            table_name=tbs.TABLE_CN_STOCK_FUND_FLOW['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_FUND_FLOW['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_FUND_FLOW['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_BONUS['cn'],
            table_name=tbs.TABLE_CN_STOCK_BONUS['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_BONUS['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_BONUS['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_TOP['cn'],
            table_name=tbs.TABLE_CN_STOCK_TOP['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_TOP['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_TOP['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_BLOCKTRADE['cn'],
            table_name=tbs.TABLE_CN_STOCK_BLOCKTRADE['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_BLOCKTRADE['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_BLOCKTRADE['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY['cn'],
            table_name=tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_FUND_FLOW_INDUSTRY['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `fund_amount` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT['cn'],
            table_name=tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_FUND_FLOW_CONCEPT['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `fund_amount` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票基本数据",
            ico="fa fa-book",
            name=tbs.TABLE_CN_ETF_SPOT['cn'],
            table_name=tbs.TABLE_CN_ETF_SPOT['name'],
            columns=tuple(tbs.TABLE_CN_ETF_SPOT['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_ETF_SPOT['columns']),
            primary_key=[],
            is_realtime=True,
            order_by=" `change_rate` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票指标数据",
            ico="fa fa-indent",
            name=tbs.TABLE_CN_STOCK_INDICATORS['cn'],
            table_name=tbs.TABLE_CN_STOCK_INDICATORS['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_INDICATORS['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_INDICATORS['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票指标数据",
            ico="fa fa-indent",
            name=tbs.TABLE_CN_STOCK_INDICATORS_BUY['cn'],
            table_name=tbs.TABLE_CN_STOCK_INDICATORS_BUY['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_INDICATORS_BUY['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_INDICATORS_BUY['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票指标数据",
            ico="fa fa-indent",
            name=tbs.TABLE_CN_STOCK_INDICATORS_SELL['cn'],
            table_name=tbs.TABLE_CN_STOCK_INDICATORS_SELL['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_INDICATORS_SELL['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_INDICATORS_SELL['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票K线形态",
            ico="fa fa-tag",
            name=tbs.TABLE_CN_STOCK_KLINE_PATTERN['cn'],
            table_name=tbs.TABLE_CN_STOCK_KLINE_PATTERN['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_KLINE_PATTERN['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_KLINE_PATTERN['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        ), wmd.web_module_data(
            mode="query",
            type="股票策略数据",
            ico="fa fa-check-square-o",
            name=tbs.TABLE_CN_STOCK_SPOT_BUY['cn'],
            table_name=tbs.TABLE_CN_STOCK_SPOT_BUY['name'],
            columns=tuple(tbs.TABLE_CN_STOCK_SPOT_BUY['columns']),
            column_names=tbs.get_field_cns(tbs.TABLE_CN_STOCK_SPOT_BUY['columns']),
            primary_key=[],
            is_realtime=False,
            order_by=" `date` DESC"
        )]

        for table in tbs.TABLE_CN_STOCK_STRATEGIES:
            self.data_list.append(
                wmd.web_module_data(
                    mode="query",
                    type="股票策略数据",
                    ico="fa fa-check-square-o",
                    name=table['cn'],
                    table_name=table['name'],
                    columns=tuple(table['columns']),
                    column_names=tbs.get_field_cns(table['columns']),
                    primary_key=[],
                    is_realtime=False,
                    order_by=" `date` DESC"
                )
            )
        # 添加数据管理菜单项
        data_mgmt = wmd.web_module_data(
            mode="query",
            type="系统管理",
            ico="fa fa-cog",
            name="数据管理",
            table_name="data_management",
            columns=tuple(),
            column_names=tuple(),
            primary_key=[],
            is_realtime=False,
            order_by=None
        )
        # 设置数据管理的URL
        data_mgmt.url = "/joestock/data/management"
        self.data_list.append(data_mgmt)
        
        for tmp in self.data_list:
            _data[tmp.table_name] = tmp
        self.data = _data

    def get_data_list(self):
        return self.data_list

    def get_data(self, name):
        if name == "data_management":
            # 返回数据管理的虚拟数据对象
            return wmd.web_module_data(
                mode="query",
                type="系统管理",
                ico="fa fa-cog",
                name="数据管理",
                table_name="data_management",
                columns=tuple(),
                column_names=tuple(),
                primary_key=[],
                is_realtime=False,
                order_by=None
            )
        return self.data[name]
