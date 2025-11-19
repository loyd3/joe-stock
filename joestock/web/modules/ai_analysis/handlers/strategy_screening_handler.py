#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

"""
策略筛选 Handler
将整合数据和策略信息传递给AI，让AI参考这些策略进行股票分析
"""

from tornado import gen
import tornado.escape
import logging
import json
from decimal import Decimal
import datetime

import joestock.web.base as webBase
import joestock.core.tablestructure as tbs


class MyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)


class StrategyScreeningHandler(webBase.BaseHandler):
    """策略筛选 Handler - 将策略信息传递给AI进行分析"""
    
    @gen.coroutine
    def post(self):
        """将整合数据和策略信息传递给AI，让AI参考策略进行股票分析"""
        try:
            data = tornado.escape.json_decode(self.request.body)
            integrated_data = data.get('data', {})
            selected_strategies = data.get('strategies', [])  # 选中的策略列表
            analysis_date = data.get('date', None)  # 分析日期
            llm_provider = data.get('llmProvider', 'deepseek')  # LLM提供商
            llm_model = data.get('llmModel', None)  # LLM模型
            research_depth = data.get('researchDepth', 3)  # 研究深度
            
            if not integrated_data:
                raise Exception('没有提供整合数据')
            
            if not selected_strategies:
                raise Exception('请至少选择一个策略')
            
            # 从整合数据中提取股票列表
            basic_data = integrated_data.get('basicData', [])
            indicators_data = integrated_data.get('indicators', [])
            
            if not basic_data:
                raise Exception('整合数据中没有基本数据')
            
            # 获取分析日期（如果没有提供，使用最新日期）
            if not analysis_date:
                dates = [item.get('date') for item in basic_data if item.get('date')]
                if dates:
                    analysis_date = max(dates)
                else:
                    raise Exception('无法确定分析日期')
            
            # 获取所有策略配置
            all_strategies = tbs.TABLE_CN_STOCK_STRATEGIES
            strategy_map = {strategy['name']: strategy for strategy in all_strategies}
            
            # 构建策略描述信息
            selected_strategy_configs = []
            strategy_descriptions = []
            for strategy_name in selected_strategies:
                if strategy_name in strategy_map:
                    strategy_config = strategy_map[strategy_name]
                    selected_strategy_configs.append(strategy_config)
                    strategy_descriptions.append(strategy_config['cn'])
                else:
                    logging.warning(f"策略 {strategy_name} 不存在，跳过")
            
            if not selected_strategy_configs:
                raise Exception('没有有效的策略配置')
            
            # 构建策略说明文本（用于传递给AI）
            strategy_context = self._build_strategy_context(selected_strategy_configs)
            
            # 准备股票数据摘要（用于传递给AI）
            stock_summary = self._build_stock_summary(basic_data, indicators_data, analysis_date)
            
            # 构建AI分析提示词
            ai_prompt = self._build_ai_prompt(
                stock_summary=stock_summary,
                strategy_context=strategy_context,
                selected_strategies=strategy_descriptions,
                analysis_date=analysis_date
            )
            
            logging.info(f"准备对 {len(basic_data)} 只股票进行AI策略分析，参考策略: {', '.join(strategy_descriptions)}")
            
            # 返回结果，包含策略信息和数据，供前端调用AI分析
            result = {
                'status': 'success',
                'data': {
                    'totalStocks': len(basic_data),
                    'analysisDate': analysis_date,
                    'selectedStrategies': strategy_descriptions,
                    'strategyContext': strategy_context,
                    'stockSummary': stock_summary,
                    'aiPrompt': ai_prompt,
                    'integratedData': integrated_data,
                    'llmProvider': llm_provider,
                    'llmModel': llm_model,
                    'researchDepth': research_depth
                }
            }
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps(result, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StrategyScreeningHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    def _build_strategy_context(self, strategy_configs):
        """构建策略上下文说明"""
        strategy_docs = {
            'cn_stock_strategy_enter': '放量上涨：当日比前一天上涨小于2%或收盘价小于开盘价，当日成交额不低于2亿，当日成交量/5日平均成交量>=2',
            'cn_stock_strategy_keep_increasing': '均线多头：30日前的30日均线<20日前的30日均线<10日前的30日均线<当日的30日均线，且当日的30日均线/30日前的30日均线>1.2',
            'cn_stock_strategy_parking_apron': '停机坪：连续涨停后出现平台整理，成交量萎缩，等待突破',
            'cn_stock_strategy_backtrace_ma250': '回踩年线：股价回调至250日均线附近，获得支撑后反弹',
            'cn_stock_strategy_breakthrough_platform': '突破平台：60日内某日收盘价>=60日均线>开盘价，且放量上涨，且之前时间任意一天收盘价与60日均线偏离在-5%~20%之间',
            'cn_stock_strategy_low_backtrace_increase': '无大幅回撤：股价持续上涨，回调幅度较小，趋势稳定',
            'cn_stock_strategy_turtle_trade': '海龟交易法则：当日收盘价>=最近60日最高收盘价',
            'cn_stock_strategy_high_tight_flag': '高而窄的旗形：股价在高位形成窄幅整理，龙虎榜上有机构',
            'cn_stock_strategy_climax_limitdown': '放量跌停：出现放量跌停，可能是洗盘或反转信号',
            'cn_stock_strategy_low_atr': '低ATR成长：ATR（平均真实波幅）较低，但股价持续上涨',
            'cn_stock_strategy_n_shape_low_buy': 'N型低吸模式：第一天涨停（首板），第二天继续冲高，第三天低开低走（洗盘，缩量），第四天低开但有资金介入快速拉升'
        }
        
        context_parts = []
        for strategy_config in strategy_configs:
            strategy_name = strategy_config['name']
            strategy_cn = strategy_config['cn']
            strategy_desc = strategy_docs.get(strategy_name, f'{strategy_cn}策略')
            context_parts.append(f"- {strategy_cn}：{strategy_desc}")
        
        return "\n".join(context_parts)
    
    def _build_stock_summary(self, basic_data, indicators_data, analysis_date):
        """构建股票数据摘要"""
        summary = {
            'totalStocks': len(basic_data),
            'analysisDate': analysis_date,
            'sampleStocks': []
        }
        
        # 取前10只股票作为示例
        for i, item in enumerate(basic_data[:10]):
            code = item.get('code', '')
            name = item.get('name', '')
            close = item.get('close') or item.get('new_price')
            change_rate = item.get('change_rate')
            volume = item.get('volume')
            
            # 查找对应的技术指标
            indicator_info = {}
            if indicators_data:
                matching_indicator = next((ind for ind in indicators_data if ind.get('code') == code), None)
                if matching_indicator:
                    indicator_info = {
                        'macd': matching_indicator.get('macd'),
                        'kdj_k': matching_indicator.get('kdj_k'),
                        'rsi': matching_indicator.get('rsi'),
                        'boll': matching_indicator.get('boll')
                    }
            
            summary['sampleStocks'].append({
                'code': code,
                'name': name,
                'close': close,
                'changeRate': change_rate,
                'volume': volume,
                'indicators': indicator_info
            })
        
        return summary
    
    def _build_ai_prompt(self, stock_summary, strategy_context, selected_strategies, analysis_date):
        """构建AI分析提示词"""
        prompt = f"""你是一位专业的股票分析师。请根据提供的股票数据和选股策略，对股票进行分析和筛选。

## 分析日期
{analysis_date}

## 股票数据概览
共 {stock_summary['totalStocks']} 只股票需要分析。

## 需要参考的选股策略
请重点关注以下策略，并在分析中考虑这些策略的特征：

{strategy_context}

## 分析要求
1. 请根据上述策略的特征，分析每只股票是否符合这些策略
2. 对于符合策略的股票，说明符合哪些策略以及原因
3. 给出投资建议（买入/持有/卖出）和置信度
4. 评估风险等级
5. 提供目标价位（如适用）

## 输出格式
请以JSON格式输出分析结果，包含：
- 股票代码和名称
- 匹配的策略列表
- 投资建议和置信度
- 风险评分
- 分析理由
- 目标价位（如适用）

请开始分析。"""
        
        return prompt

