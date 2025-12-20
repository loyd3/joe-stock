#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票推荐 API Handler
"""

from tornado import gen
import tornado.escape
import logging
import json
from decimal import Decimal
import datetime
from typing import Optional
import threading
from concurrent.futures import ThreadPoolExecutor
from tornado.ioloop import IOLoop
from tornado import gen
import functools
import os

import joestock.web.base as webBase
import joestock.lib.database as mdb
from joestock.core.stock_recommendation import StockRecommendationService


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


class StockRecommendationHandler(webBase.BaseHandler):
    """股票推荐 Handler"""
    
    _provider_api_key_cache = {}
    _provider_api_key_cache_lock = threading.Lock()
    
    def initialize(self):
        """初始化 handler"""
        self.recommendation_service = StockRecommendationService()
        logging.info("StockRecommendationHandler initialized")
    
    @gen.coroutine
    def post(self):
        """生成股票推荐"""
        try:
            data = tornado.escape.json_decode(self.request.body)
            logging.info(f"收到推荐请求: {json.dumps(data, ensure_ascii=False)}")
            
            # 获取参数
            filters = data.get('filters', {})
            # 注意：analysis_date 会在 _get_stocks_data 后更新为实际使用的交易日
            analysis_date = filters.get('date')
            min_score = data.get('minScore', 60.0)  # 默认最低评分60分
            max_recommendations = data.get('maxRecommendations', 50)
            
            logging.info(f"筛选条件: filters={filters}, min_score={min_score}, max_recommendations={max_recommendations}")
            
            # 获取股票数据（会自动跳过非交易日）
            stocks_data = yield self._get_stocks_data(filters)
            logging.info(f"获取到 {len(stocks_data) if stocks_data else 0} 条股票数据")
            
            # 更新analysis_date为实际使用的交易日
            actual_date = filters.get('_actual_date')
            if actual_date:
                analysis_date = actual_date
                logging.info(f"使用实际交易日: {analysis_date} (原始请求日期: {filters.get('date', '未指定')})")
            
            if not stocks_data:
                # 如果仍然没有数据，提供更详细的错误信息
                original_date = filters.get('date', '未指定')
                actual_date_used = filters.get('_actual_date', '无')
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': f'未找到股票数据。原始日期: {original_date}, 尝试使用的交易日: {actual_date_used}。请检查市场类型设置或联系管理员。'
                }, ensure_ascii=False))
                return
            
            # 获取技术指标数据
            indicators_data = yield self._get_indicators_data(filters)
            logging.info(f"获取到 {len(indicators_data) if indicators_data else 0} 条技术指标数据")
            
            # 获取K线形态数据
            kline_patterns_data = yield self._get_kline_patterns_data(filters)
            logging.info(f"获取到 {len(kline_patterns_data) if kline_patterns_data else 0} 条K线形态数据")
            
            # 获取策略数据
            strategy_data = yield self._get_strategy_data(filters)
            logging.info(f"获取到 {len(strategy_data) if strategy_data else 0} 条策略数据")
            
            # 获取买入/卖出信号数据（包含计数指标）
            buy_sell_signals = yield self._get_buy_sell_signals(filters)
            logging.info(f"获取到 {len(buy_sell_signals) if buy_sell_signals else 0} 条买入/卖出信号数据")
            
            # 获取新闻数据（集成新闻分析模块）
            news_data = yield self._get_news_data(stocks_data)
            logging.info(f"获取到 {len(news_data) if news_data else 0} 条新闻数据")
            
            # 获取市场环境数据（集成市场分析模块）
            market_type = filters.get('marketType', 'A股')
            market_data = self.recommendation_service.get_market_environment(analysis_date, market_type)
            logging.info(f"市场环境数据: {market_data}")
            
            # 合并K线形态、策略数据和买入/卖出信号到基本数据中
            for stock in stocks_data:
                code = stock.get('code')
                if code in kline_patterns_data:
                    stock.update(kline_patterns_data[code])
                if code in strategy_data:
                    stock['strategy_matches'] = strategy_data[code]
                if code in buy_sell_signals:
                    stock.update(buy_sell_signals[code])
            
            # 生成推荐
            logging.info("开始生成推荐...")
            recommendations = self.recommendation_service.generate_recommendations(
                stocks_data=stocks_data,
                indicators_data=indicators_data,
                news_data=news_data,
                market_data=market_data,
                analysis_date=analysis_date,
                min_score=min_score,
                max_recommendations=max_recommendations
            )
            logging.info(f"生成推荐完成，共 {len(recommendations) if recommendations else 0} 条推荐")
            
            # 对推荐股票进行AI分析（支持用户自定义分析范围）
            ai_analysis_results = {}
            enable_ai = data.get('enableAIAnalysis', True)  # 默认启用
            if enable_ai and recommendations:
                # 获取分析范围配置
                analysis_scope = data.get('aiAnalysisScope', 'top')  # top, score, all
                analysis_count = data.get('aiAnalysisCount', 10)  # 前N只
                min_score = data.get('aiMinScore', 60)  # 最低分数
                
                # 按分数降序排序所有推荐股票
                sorted_recommendations = sorted(
                    recommendations,
                    key=lambda x: x.total_score,
                    reverse=True
                )
                
                # 根据用户选择的分析范围筛选股票
                if analysis_scope == 'top':
                    # 前N只
                    stocks_to_analyze = sorted_recommendations[:analysis_count]
                    logging.info(f"分析范围：前 {analysis_count} 只股票（按分数排序）")
                elif analysis_scope == 'score':
                    # 分数>=X
                    stocks_to_analyze = [
                        rec for rec in sorted_recommendations 
                        if rec.total_score >= min_score
                    ]
                    logging.info(f"分析范围：分数 >= {min_score} 的股票，共 {len(stocks_to_analyze)} 只")
                else:  # all
                    # 全部
                    stocks_to_analyze = sorted_recommendations
                    logging.info(f"分析范围：全部股票，共 {len(stocks_to_analyze)} 只")
                
                if stocks_to_analyze:
                    # 获取分析速度配置
                    llm_provider = data.get('llmProvider', 'deepseek')
                    llm_model = data.get('llmModel')
                    # 如果没有提供模型名称，使用默认模型
                    if not llm_model:
                        default_models = {
                            'deepseek': 'deepseek-chat',
                            'openai': 'gpt-4o-mini',
                            'dashscope': 'qwen-plus',
                            'alibaba': 'qwen-plus',
                            'anthropic': 'claude-3-haiku-20240307',
                            'google': 'gemini-pro'
                        }
                        llm_model = default_models.get(llm_provider.lower(), 'deepseek-chat')
                        logging.info(f"未提供模型名称，使用默认模型: {llm_model}")
                    research_depth = data.get('researchDepth', 1)  # 默认快速模式：深度1
                    # 可选超时控制（秒）：默认不限制
                    try:
                        timeout_sec = int(data.get('timeoutSec', 0) or 0)
                    except Exception:
                        timeout_sec = 0
                    
                    # 获取新的分析配置参数
                    analysts = data.get('analysts', ['market', 'fundamentals'])  # 默认使用市场和基本面分析师
                    
                    logging.info(f"开始AI分析 {len(stocks_to_analyze)} 只股票（深度={research_depth}，模型={llm_model}，分析师={analysts}）")
                    ai_analysis_results = yield self._run_ai_analysis_for_recommendations(
                        stocks_to_analyze,
                        market_type,
                        llm_provider,
                        llm_model,
                        research_depth,
                        timeout_sec,
                        analysts
                    )
                    logging.info(f"AI分析完成，共分析 {len(ai_analysis_results)} 只股票")
                else:
                    logging.info("没有符合条件的股票需要AI分析")
            
            # 格式化结果
            formatted_recommendations = self.recommendation_service.format_recommendations_for_display(
                recommendations
            )
            
            # 添加AI分析结果到推荐中
            for rec in formatted_recommendations:
                code = rec.get('code')
                if code in ai_analysis_results:
                    rec['ai_analysis'] = ai_analysis_results[code]
            
            # 保存到数据库（默认保存）
            save_to_db = data.get('saveToDatabase', True)  # 默认保存
            if save_to_db:
                # 确保 analysis_date 不为 None
                if not analysis_date:
                    # 优先从推荐结果中获取日期（每个推荐结果都有date字段）
                    if recommendations and len(recommendations) > 0:
                        analysis_date = recommendations[0].date
                    # 如果推荐结果也没有日期，使用股票数据中的日期
                    if not analysis_date and stocks_data and len(stocks_data) > 0:
                        analysis_date = stocks_data[0].get('date')
                    # 最后使用今天日期
                    if not analysis_date:
                        analysis_date = datetime.date.today().strftime('%Y-%m-%d')
                    logging.info(f"analysis_date 为空，使用默认日期: {analysis_date}")
                
                # 按日期分组保存推荐结果（支持不同日期的推荐结果）
                yield self._save_recommendations_to_db(formatted_recommendations, analysis_date, ai_analysis_results if ai_analysis_results else None)
            
            # 返回结果
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'recommendations': formatted_recommendations,
                    'total': len(formatted_recommendations),
                    'market_data': market_data,
                    'analysis_date': analysis_date or datetime.date.today().strftime('%Y-%m-%d'),
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"StockRecommendationHandler处理异常：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))
    
    def _find_nearest_trading_date(self, target_date: Optional[str] = None, max_days_back: int = 10) -> Optional[str]:
        """
        查找最近的交易日
        
        Args:
            target_date: 目标日期（格式：YYYY-MM-DD），如果为None则使用最新日期
            max_days_back: 最多向前查找的天数，默认10天
            
        Returns:
            最近的交易日（格式：YYYY-MM-DD），如果找不到则返回None
        """
        try:
            if target_date:
                # 从指定日期开始向前查找
                date_obj = datetime.datetime.strptime(target_date, '%Y-%m-%d').date()
            else:
                # 使用当前日期
                date_obj = datetime.date.today()
            
            # 向前查找最多max_days_back天
            for i in range(max_days_back):
                check_date = date_obj - datetime.timedelta(days=i)
                date_str = check_date.strftime('%Y-%m-%d')
                
                # 检查该日期是否有数据
                check_sql = "SELECT COUNT(*) as cnt FROM cn_stock_spot WHERE date = %s LIMIT 1"
                result = self.db.query(check_sql, date_str)
                
                if result and result[0].get('cnt', 0) > 0:
                    logging.info(f"找到交易日: {date_str} (目标日期: {target_date or '最新'}, 向前查找了 {i} 天)")
                    return date_str
            
            # 如果向前查找没找到，尝试使用数据库中的最新日期
            latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
            latest_result = self.db.query(latest_date_sql)
            if latest_result and latest_result[0].get('max_date'):
                latest_date = str(latest_result[0]['max_date'])
                logging.info(f"使用数据库最新交易日: {latest_date}")
                return latest_date
            
            logging.warning(f"未找到交易日（目标日期: {target_date or '最新'}, 向前查找了 {max_days_back} 天）")
            return None
            
        except Exception as e:
            logging.error(f"查找交易日失败: {e}", exc_info=True)
            # 降级方案：使用数据库最新日期
            try:
                latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
                latest_result = self.db.query(latest_date_sql)
                if latest_result and latest_result[0].get('max_date'):
                    return str(latest_result[0]['max_date'])
            except:
                pass
            return None
    
    @gen.coroutine
    def _get_stocks_data(self, filters: dict):
        """获取股票基本数据"""
        try:
            where_parts = []
            params = []
            
            # 日期条件 - 自动跳过非交易日
            target_date = filters.get('date')
            actual_date = None
            
            if target_date:
                # 查找最近的交易日
                actual_date = self._find_nearest_trading_date(target_date)
                if actual_date:
                    where_parts.append('date = %s')
                    params.append(actual_date)
                    # 如果实际使用的日期与目标日期不同，记录日志
                    if actual_date != target_date:
                        logging.info(f"日期调整: 目标日期 {target_date} 无数据，使用最近交易日 {actual_date}")
                else:
                    # 如果找不到交易日，使用数据库最新日期
                    latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
                    latest_result = self.db.query(latest_date_sql)
                    if latest_result and latest_result[0].get('max_date'):
                        actual_date = str(latest_result[0]['max_date'])
                        where_parts.append('date = %s')
                        params.append(actual_date)
                        logging.info(f"使用数据库最新交易日: {actual_date}")
            else:
                # 使用最新日期
                latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
                latest_result = self.db.query(latest_date_sql)
                if latest_result and latest_result[0].get('max_date'):
                    actual_date = str(latest_result[0]['max_date'])
                    where_parts.append('date = %s')
                    params.append(actual_date)
            
            # 保存实际使用的日期到filters中，供其他方法使用
            if actual_date:
                filters['_actual_date'] = actual_date
            
            # 市场类型过滤
            if filters.get('marketType'):
                market_type = filters['marketType']
                if market_type == 'A股':
                    where_parts.append('(code LIKE "6%%" OR code LIKE "0%%" OR code LIKE "3%%")')
            
            # 代码过滤
            if filters.get('code'):
                where_parts.append('code = %s')
                params.append(filters['code'])
            
            # 不再默认过滤涨停股票，将涨停股票也纳入评分范畴
            # 用户可以通过filters中的includeLimitUp参数来控制是否排除涨停股票（默认包含）
            include_limit_up = filters.get('includeLimitUp', True)  # 默认包含涨停股票
            if not include_limit_up:
                where_parts.append('change_rate < 9.5')  # 如果用户明确要求排除，则过滤掉涨停股票
                logging.info("筛股策略：用户要求排除当日涨停股票（涨幅>=9.5%）")
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = """
                SELECT code, name, date,
                       open_price, new_price,
                       high_price, low_price,
                       pre_close_price,
                       volume, deal_amount as amount,
                       volume_ratio, turnoverrate,
                       change_rate, ups_downs, amplitude,
                       speed_increase_60, speed_increase_all,
                       pe, pe9, pbnewmrq as pb,
                       basic_eps, bvps,
                       roe_weight as roe, sale_gpr, debt_asset_ratio,
                       total_operate_income, toi_yoy_ratio,
                       parent_netprofit, netprofit_yoy_ratio,
                       total_market_cap as total_mv, free_cap as free_mv,
                       industry, listing_date
                FROM cn_stock_spot
                WHERE """ + where_clause + """
                ORDER BY code
                LIMIT 1000
            """
            
            rows = self.db.query(sql, *params)
            return rows if rows else []
            
        except Exception as e:
            logging.error(f"获取股票数据失败：{e}", exc_info=True)
            return []
    
    @gen.coroutine
    def _get_indicators_data(self, filters: dict):
        """获取技术指标数据"""
        try:
            where_parts = []
            params = []
            
            # 日期条件 - 使用实际交易日（如果已调整）
            actual_date = filters.get('_actual_date') or filters.get('date')
            if actual_date:
                where_parts.append('date = %s')
                params.append(actual_date)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = """
                SELECT code, date,
                       macd, macds, macdh,
                       kdjk as kdj_k, kdjd as kdj_d, kdjj as kdj_j,
                       rsi, rsi_6, rsi_12, rsi_24,
                       boll, boll_ub, boll_lb
                FROM cn_stock_indicators
                WHERE """ + where_clause + """
            """
            
            rows = self.db.query(sql, *params)
            
            # 转换为字典格式 {code: indicators_dict}
            indicators_dict = {}
            for row in rows:
                code = row.get('code')
                if code:
                    indicators_dict[code] = row
            
            return indicators_dict
            
        except Exception as e:
            logging.error(f"获取技术指标数据失败：{e}", exc_info=True)
            return {}
    
    @gen.coroutine
    def _get_kline_patterns_data(self, filters: dict):
        """获取K线形态数据"""
        try:
            where_parts = []
            params = []
            
            # 日期条件 - 使用实际交易日（如果已调整）
            actual_date = filters.get('_actual_date') or filters.get('date')
            if actual_date:
                where_parts.append('date = %s')
                params.append(actual_date)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = """
                SELECT code, date,
                       -- 强烈看涨形态
                       three_white_soldiers, morning_star, morning_doji_star,
                       engulfing_pattern, abandoned_baby, piercing_pattern,
                       -- 中等看涨形态
                       hammer, inverted_hammer, dragonfly_doji,
                       three_inside_up_down, three_outside_up_down, breakaway,
                       belt_hold, three_stars_in_the_south, ladder_bottom,
                       matching_low, homing_pigeon, concealing_baby_swallow,
                       -- 轻微看涨形态
                       harami_pattern, harami_cross_pattern, takuri,
                       long_line_candle, mat_hold, counterattack,
                       -- 强烈看跌形态
                       three_black_crows, evening_star, evening_doji_star,
                       dark_cloud_cover, three_line_strike,
                       -- 中等看跌形态
                       hanging_man, shooting_star, gravestone_doji,
                       tow_crows, upside_gap_two_crows, identical_three_crows,
                       hikkake_pattern, modified_hikkake_pattern, in_neck_pattern,
                       on_neck_pattern, thrusting_pattern, stalled_pattern,
                       advance_block, high_wave_candle,
                       -- 轻微看跌形态
                       doji, doji_Star, spinning_top, short_line_candle,
                       rickshaw_man, marubozu, closing_marubozu,
                       -- 中性形态（用于组合分析）
                       up_down_gap, upside_downside_gap, tasuki_gap,
                       tristar_pattern, unique_3_river, rising_falling_three,
                       separating_lines, kicking, kicking_bull_bear,
                       stick_sandwich
                FROM cn_stock_pattern
                WHERE """ + where_clause + """
            """
            
            rows = self.db.query(sql, *params)
            
            # 转换为字典格式 {code: patterns_dict}
            patterns_dict = {}
            for row in rows:
                code = row.get('code')
                if code:
                    patterns_dict[code] = row
            
            return patterns_dict
            
        except Exception as e:
            logging.error(f"获取K线形态数据失败：{e}", exc_info=True)
            return {}
    
    @gen.coroutine
    def _get_strategy_data(self, filters: dict):
        """获取策略数据"""
        try:
            where_parts = []
            params = []
            
            # 日期条件 - 使用实际交易日（如果已调整）
            actual_date = filters.get('_actual_date') or filters.get('date')
            if actual_date:
                where_parts.append('date = %s')
                params.append(actual_date)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            # 查询所有策略表
            strategy_tables = [
                'cn_stock_strategy_enter',
                'cn_stock_strategy_keep_increasing',
                'cn_stock_strategy_parking_apron',
                'cn_stock_strategy_backtrace_ma250',
                'cn_stock_strategy_breakthrough_platform',
                'cn_stock_strategy_low_backtrace_increase',
                'cn_stock_strategy_turtle_trade',
                'cn_stock_strategy_high_tight_flag',
                'cn_stock_strategy_climax_limitdown',
                'cn_stock_strategy_low_atr',
                'cn_stock_strategy_n_shape_low_buy',
            ]
            
            strategy_dict = {}
            
            for table in strategy_tables:
                try:
                    sql = f"""
                        SELECT code, date
                        FROM {table}
                        WHERE """ + where_clause + """
                    """
                    rows = self.db.query(sql, *params)
                    
                    for row in rows:
                        code = row.get('code')
                        if code:
                            if code not in strategy_dict:
                                strategy_dict[code] = []
                            strategy_dict[code].append(table)
                except Exception as e:
                    logging.debug(f"查询策略表 {table} 失败（可能不存在）: {e}")
                    continue
            
            return strategy_dict
            
        except Exception as e:
            logging.error(f"获取策略数据失败：{e}", exc_info=True)
            return {}
    
    @gen.coroutine
    def _get_buy_sell_signals(self, filters: dict):
        """获取买入/卖出信号数据（包含计数指标：连续买入/卖出天数）"""
        try:
            where_parts = []
            params = []
            
            # 日期条件 - 使用实际交易日（如果已调整）
            target_date = filters.get('_actual_date') or filters.get('date')
            if not target_date:
                # 如果没有指定日期，使用当前日期
                target_date = datetime.date.today().strftime('%Y-%m-%d')
            
            where_parts.append('date = %s')
            params.append(target_date)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            signals_dict = {}
            
            # 1. 获取当日买入信号
            try:
                sql_buy = f"""
                    SELECT code, date, name
                    FROM cn_stock_indicators_buy
                    WHERE {where_clause}
                """
                buy_rows = self.db.query(sql_buy, *params)
                buy_codes = set()
                for row in buy_rows:
                    code = row.get('code')
                    if code:
                        buy_codes.add(code)
                        signals_dict[code] = {
                            'has_buy_signal': True,
                            'has_sell_signal': False,
                            'buy_signal_date': target_date
                        }
            except Exception as e:
                logging.debug(f"查询买入信号表失败: {e}")
            
            # 2. 获取当日卖出信号
            try:
                sql_sell = f"""
                    SELECT code, date, name
                    FROM cn_stock_indicators_sell
                    WHERE {where_clause}
                """
                sell_rows = self.db.query(sql_sell, *params)
                sell_codes = set()
                for row in sell_rows:
                    code = row.get('code')
                    if code:
                        sell_codes.add(code)
                        if code not in signals_dict:
                            signals_dict[code] = {
                                'has_buy_signal': False,
                                'has_sell_signal': True,
                                'sell_signal_date': target_date
                            }
                        else:
                            signals_dict[code]['has_sell_signal'] = True
                            signals_dict[code]['sell_signal_date'] = target_date
            except Exception as e:
                logging.debug(f"查询卖出信号表失败: {e}")
            
            # 3. 计算连续买入/卖出天数（计数指标）
            # 对于有信号的股票，计算连续天数
            all_codes = set(signals_dict.keys())
            
            for code in all_codes:
                try:
                    # 计算连续买入天数（计数指标）
                    if signals_dict[code].get('has_buy_signal'):
                        # 查询最近30天内的买入信号，手动计算连续天数
                        sql_recent_buy = """
                            SELECT date
                            FROM cn_stock_indicators_buy
                            WHERE code = %s AND date <= %s
                            ORDER BY date DESC
                            LIMIT 30
                        """
                        recent_buy_dates = self.db.query(sql_recent_buy, code, target_date)
                        if recent_buy_dates:
                            consecutive_buy_days = self._calculate_consecutive_days(recent_buy_dates, target_date)
                            signals_dict[code]['consecutive_buy_days'] = consecutive_buy_days
                        else:
                            signals_dict[code]['consecutive_buy_days'] = 1  # 当天有信号，至少1天
                    
                    # 计算连续卖出天数（计数指标）
                    if signals_dict[code].get('has_sell_signal'):
                        sql_recent_sell = """
                            SELECT date
                            FROM cn_stock_indicators_sell
                            WHERE code = %s AND date <= %s
                            ORDER BY date DESC
                            LIMIT 30
                        """
                        recent_sell_dates = self.db.query(sql_recent_sell, code, target_date)
                        if recent_sell_dates:
                            consecutive_sell_days = self._calculate_consecutive_days(recent_sell_dates, target_date)
                            signals_dict[code]['consecutive_sell_days'] = consecutive_sell_days
                        else:
                            signals_dict[code]['consecutive_sell_days'] = 1  # 当天有信号，至少1天
                    
                except Exception as e:
                    logging.debug(f"计算股票 {code} 连续天数失败: {e}")
                    # 设置默认值
                    if signals_dict[code].get('has_buy_signal'):
                        signals_dict[code]['consecutive_buy_days'] = 1
                    if signals_dict[code].get('has_sell_signal'):
                        signals_dict[code]['consecutive_sell_days'] = 1
            
            return signals_dict
            
        except Exception as e:
            logging.error(f"获取买入/卖出信号数据失败：{e}", exc_info=True)
            return {}
    
    def _calculate_consecutive_days(self, date_rows, target_date):
        """计算连续天数"""
        try:
            import datetime
            
            if not date_rows:
                return 0
            
            # 将日期字符串转换为date对象
            dates = []
            for row in date_rows:
                date_str = row.get('date')
                if isinstance(date_str, str):
                    date_obj = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
                elif isinstance(date_str, datetime.date):
                    date_obj = date_str
                else:
                    continue
                dates.append(date_obj)
            
            if not dates:
                return 0
            
            # 排序（降序）
            dates.sort(reverse=True)
            
            # 计算连续天数
            consecutive_days = 1
            target = datetime.datetime.strptime(target_date, '%Y-%m-%d').date() if isinstance(target_date, str) else target_date
            
            # 从目标日期开始向前查找连续日期
            current_date = target
            for i, date in enumerate(dates):
                if date == current_date:
                    if i < len(dates) - 1:
                        next_date = dates[i + 1]
                        # 检查是否是连续的前一天
                        if (current_date - next_date).days == 1:
                            consecutive_days += 1
                            current_date = next_date
                        else:
                            break
                    else:
                        break
                elif date < current_date:
                    # 如果日期不连续，停止计数
                    break
            
            return consecutive_days
            
        except Exception as e:
            logging.debug(f"计算连续天数失败: {e}")
            return 1  # 默认返回1天
    
    @gen.coroutine
    def _get_news_data(self, stocks_data: list):
        """获取新闻数据（从数据库热点新闻表获取）"""
        try:
            news_dict = {}
            
            # 获取分析日期
            analysis_date = None
            if stocks_data and len(stocks_data) > 0:
                analysis_date = stocks_data[0].get('date')
            
            # 获取所有股票的新闻（从数据库批量获取）
            for stock in stocks_data:
                code = stock.get('code')
                name = stock.get('name', '')
                if code and name:
                    try:
                        # 从数据库获取新闻
                        news = self.recommendation_service.get_stock_news(
                            code, 
                            name, 
                            max_news=5,
                            analysis_date=analysis_date
                        )
                        if news:
                            news_dict[code] = news
                    except Exception as e:
                        logging.debug(f"获取股票 {code} 新闻失败: {e}")
                        continue
            
            return news_dict
            
        except Exception as e:
            logging.error(f"获取新闻数据失败：{e}", exc_info=True)
            return {}
    
    @gen.coroutine
    def _run_ai_analysis_for_recommendations(
        self,
        recommendations: list,
        market_type: str,
        llm_provider: str,
        llm_model: Optional[str],
        research_depth: int,
        timeout_sec: Optional[int] = 0,
        analysts: Optional[list] = None
    ):
        """对推荐股票进行AI分析"""
        ai_results = {}
        
        try:
            # 导入AI分析模块
            try:
                from joestock.web.aiAnalysisHandler import AIAnalysisHandler
            except ImportError as e:
                logging.error(f"无法导入AIAnalysisHandler: {e}")
                return {}
            
            # 检查TradingAgents是否可用
            try:
                from joestock.tradingagents.utils.stock_validator import prepare_stock_data
                from joestock.tradingagents.default_config import DEFAULT_CONFIG
                from joestock.tradingagents.graph.trading_graph import TradingAgentsGraph
            except ImportError as e:
                logging.error(f"TradingAgents模块不可用: {e}")
                return {}
            
            # 从数据库获取API密钥
            api_key = None
            try:
                provider_config_map = {
                    'dashscope': 'api_key_dashscope',
                    'alibaba': 'api_key_dashscope',  # 阿里百炼使用 dashscope
                    'openai': 'api_key_openai',
                    'anthropic': 'api_key_anthropic',
                    'google': 'api_key_google',
                    'deepseek': 'api_key_deepseek',
                }
                api_key_config_key = provider_config_map.get(llm_provider.lower())
                if not api_key_config_key:
                    api_key_config_key = f"api_key_{llm_provider.lower()}"
                
                # 从全局配置读取（智能选股使用全局配置）
                cache_key = llm_provider.lower()
                cached = None
                with StockRecommendationHandler._provider_api_key_cache_lock:
                    cached = StockRecommendationHandler._provider_api_key_cache.get(cache_key)
                if cached:
                    api_key = cached
                else:
                    env_map = {
                        'dashscope': 'DASHSCOPE_API_KEY',
                        'alibaba': 'DASHSCOPE_API_KEY',
                        'openai': 'OPENAI_API_KEY',
                        'anthropic': 'ANTHROPIC_API_KEY',
                        'google': 'GOOGLE_API_KEY',
                        'deepseek': 'DEEPSEEK_API_KEY',
                    }
                    env_key = env_map.get(llm_provider.lower())
                    env_val = os.environ.get(env_key) if env_key else None
                    if env_val:
                        api_key = env_val
                        with StockRecommendationHandler._provider_api_key_cache_lock:
                            StockRecommendationHandler._provider_api_key_cache[cache_key] = api_key
                    else:
                        api_key_sql = "SELECT config_value FROM ai_config WHERE config_key = %s AND is_active = 1 ORDER BY user_id DESC, updated_at DESC LIMIT 1"
                        api_key_result = self.db.query(api_key_sql, api_key_config_key)
                        if api_key_result and len(api_key_result) > 0 and api_key_result[0].get('config_value'):
                            api_key = api_key_result[0]['config_value'].strip()
                            if api_key:
                                if env_key:
                                    os.environ[env_key] = api_key
                                with StockRecommendationHandler._provider_api_key_cache_lock:
                                    StockRecommendationHandler._provider_api_key_cache[cache_key] = api_key
            except Exception as e:
                logging.warning(f"⚠️ 读取配置表 API 密钥失败: {e}", exc_info=True)
            
            if not api_key:
                logging.error(f"❌ 无法获取 {llm_provider} API 密钥，AI分析无法继续")
                return {}
            
            # 串行分析（逐个处理，避免并行）
            # 定义辅助函数来运行分析（避免实例化RequestHandler）
            def run_ai_analysis(code, date, name, market_type, llm_provider, llm_model, research_depth, api_key):
                """运行AI分析的辅助函数"""
                try:
                    logging.info(f"开始AI分析股票: {code} {name}")
                    
                    # 批量分析简化：减少数据准备时间
                    period_days = 10  # 只使用最近10天的数据，加快速度
                    preparation_result = prepare_stock_data(
                        stock_code=code,
                        market_type=market_type,
                        period_days=period_days,
                        analysis_date=date
                    )
                    
                    if not preparation_result.is_valid:
                        return {
                            "status": "error",
                            "message": f"股票数据验证失败: {preparation_result.error_message}",
                            "code": code,
                            "date": date
                        }
                    
                    # 创建配置
                    config = DEFAULT_CONFIG.copy()
                    config["llm_provider"] = llm_provider
                    # 确保模型名称不为None
                    if not llm_model:
                        default_models = {
                            'deepseek': 'deepseek-chat',
                            'openai': 'gpt-4o-mini',
                            'dashscope': 'qwen-plus',
                            'alibaba': 'qwen-plus',
                            'anthropic': 'claude-3-haiku-20240307',
                            'google': 'gemini-pro'
                        }
                        llm_model = default_models.get(llm_provider.lower(), 'deepseek-chat')
                        logging.warning(f"模型名称为None，使用默认模型: {llm_model}")
                    config["deep_think_llm"] = llm_model
                    config["quick_think_llm"] = llm_model
                    
                    # 设置API密钥到config中
                    if llm_provider.lower() in ['dashscope', 'alibaba']:
                        config["dashscope_api_key"] = api_key
                    elif llm_provider.lower() == 'openai':
                        config["openai_api_key"] = api_key
                    elif llm_provider.lower() == 'anthropic':
                        config["anthropic_api_key"] = api_key
                    elif llm_provider.lower() == 'google':
                        config["google_api_key"] = api_key
                    elif llm_provider.lower() == 'deepseek':
                        config["deepseek_api_key"] = api_key
                    else:
                        config[f"{llm_provider.lower()}_api_key"] = api_key
                    
                    # 批量分析：禁用并行处理，使用串行处理以确保稳定性
                    config["enable_parallel_analysts"] = False
                    config["enable_parallel_data_fetch"] = False
                    
                    # 禁用辩论功能
                    # 辩论功能始终开启（但为了批量分析速度，减少轮数）
                    config["max_debate_rounds"] = 1
                    config["max_risk_discuss_rounds"] = 1
                    config["memory_enabled"] = False  # 禁用内存功能，加快速度
                    config["enable_debates"] = True
                    # 使用用户指定的分析师
                    analysts_to_use = analysts or ['market', 'fundamentals']
                    
                    # 格式化股票代码（用于propagate方法）
                    if market_type == "A股":
                        formatted_symbol = code
                    elif market_type == "港股":
                        formatted_symbol = code.upper()
                        if not formatted_symbol.endswith('.HK') and formatted_symbol.isdigit():
                            formatted_symbol = f"{formatted_symbol.zfill(4)}.HK"
                    else:  # 美股
                        formatted_symbol = code.upper()
                    
                    # 创建分析图并运行
                    graph = TradingAgentsGraph(selected_analysts=analysts_to_use, config=config, debug=False)
                    state, decision = graph.propagate(formatted_symbol, date)
                    
                    # 格式化决策结果（包含平衡机制）
                    action_translation = {
                        'BUY': '买入',
                        'SELL': '卖出',
                        'HOLD': '持有',
                        'buy': '买入',
                        'sell': '卖出',
                        'hold': '持有',
                        '买入': '买入',
                        '卖出': '卖出',
                        '持有': '持有'
                    }
                    
                    if isinstance(decision, str):
                        original_action = action_translation.get(decision.strip(), '持有')
                        confidence = 0.7
                        reasoning = f"基于AI分析，建议{original_action}"
                    elif isinstance(decision, dict):
                        action = decision.get('action', 'HOLD')
                        original_action = action_translation.get(action, '持有')
                        confidence = decision.get('confidence', 0.5)
                        reasoning = decision.get('reasoning', '暂无分析推理')
                    else:
                        original_action = '持有'
                        confidence = 0.5
                        reasoning = f"分析结果: {str(decision)}"
                    
                    # 应用平衡机制（使用类方法）
                    balanced = AIAnalysisHandler._balance_decision(original_action, confidence, reasoning)
                    
                    # 构建格式化决策
                    formatted_decision = {
                        "action": balanced['action'],
                        "confidence": balanced['confidence'],
                        "risk_score": decision.get('risk_score', 0.3) if isinstance(decision, dict) else 0.3,
                        "reasoning": balanced['reasoning']
                    }
                    
                    # 如果有目标价格，保留它
                    if isinstance(decision, dict) and decision.get('target_price'):
                        formatted_decision["target_price"] = decision.get('target_price')
                    
                    logging.info(f"AI分析完成: {code} {name}, 建议: {formatted_decision.get('action')}, 置信度: {formatted_decision.get('confidence'):.2f}")
                    
                    return {
                        "status": "success",
                        "code": code,
                        "name": name,
                        "date": date,
                        "decision": formatted_decision,
                        "state": state
                    }
                except Exception as e:
                    logging.error(f"AI分析执行失败 (code={code}): {e}", exc_info=True)
                    return {
                        "status": "error",
                        "message": f"分析执行失败: {str(e)}",
                        "code": code,
                        "date": date
                    }
            
            # 使用线程池执行以支持超时控制（保持单线程以避免资源竞争）
            executor = ThreadPoolExecutor(max_workers=1)
            total_count = len(recommendations)
            for idx, rec in enumerate(recommendations, 1):
                code = rec.code
                name = rec.name
                
                try:
                    logging.info(f"[{idx}/{total_count}] 开始AI分析: {code} {name}")
                    future = IOLoop.current().run_in_executor(
                        executor,
                        functools.partial(
                            run_ai_analysis,
                            code=code,
                            date=rec.date,
                            name=name,
                            market_type=market_type,
                            llm_provider=llm_provider,
                            llm_model=llm_model,
                            research_depth=research_depth,
                            api_key=api_key
                        )
                    )
                    if timeout_sec and timeout_sec > 0:
                        result = yield gen.with_timeout(IOLoop.current().time() + timeout_sec, future)
                    else:
                        result = yield future
                    
                    if result and result.get('status') == 'success':
                        decision = result.get('decision', {})
                        # 保存完整的decision对象，前端需要访问decision.action和decision.confidence
                        ai_results[code] = {
                            'decision': decision,  # 包含action, confidence, risk_score, reasoning等
                        }
                        action = decision.get('action', '持有')
                        confidence = decision.get('confidence', 0)
                        logging.info(f"[{idx}/{total_count}] ✅ {code} {name} AI分析完成: {action}, 置信度: {confidence:.2f}")
                    else:
                        error_msg = result.get('message', '未知错误') if result else '无返回结果'
                        logging.warning(f"[{idx}/{total_count}] ⚠️ {code} {name} AI分析失败: {error_msg}")
                    
                    # 等待一段时间再处理下一个（避免API限流和资源竞争）
                    if idx < total_count:  # 最后一个不需要等待
                        wait_seconds = 2
                        logging.info(f"[{idx}/{total_count}] 等待 {wait_seconds} 秒后处理下一个...")
                        yield gen.sleep(wait_seconds)
                        
                except gen.TimeoutError:
                    logging.warning(f"[{idx}/{total_count}] ⏱️ 股票 {code} {name} AI分析超时（>{timeout_sec}s）")
                    # 记录失败结果以便前端显示状态
                    ai_results[code] = {
                        'decision': {},
                    }
                    # 不中断后续任务
                except Exception as e:
                    logging.warning(f"[{idx}/{total_count}] ⚠️ 股票 {code} AI分析异常: {e}")
                    # 即使出错也等待一段时间
                    if idx < total_count:
                        yield gen.sleep(1)
                    continue
            
            try:
                executor.shutdown(wait=False)
            except Exception:
                pass
            
        except Exception as e:
            logging.error(f"AI分析执行失败: {e}", exc_info=True)
        
        return ai_results
    
    @gen.coroutine
    def _save_recommendations_to_db(self, recommendations: list, default_date: str = None, ai_analysis_results: dict = None):
        """
        保存推荐结果到数据库（包含AI分析结果）
        支持按日期分组保存，每个推荐结果使用自己的日期字段
        
        Args:
            recommendations: 推荐结果列表（每个结果都有date字段）
            default_date: 默认日期（如果推荐结果没有日期则使用此日期）
            ai_analysis_results: AI分析结果字典
        """
        try:
            if not recommendations:
                logging.warning("推荐结果为空，跳过保存")
                return
            
            if not default_date:
                default_date = datetime.date.today().strftime('%Y-%m-%d')
                logging.warning(f"default_date 为空，使用今天日期: {default_date}")
            
            table_name = 'cn_stock_recommendation'
            
            if not mdb.checkTableIsExist(table_name):
                error_msg = f"数据表 {table_name} 不存在，请先执行数据库初始化脚本 database/init_all.sql 创建表"
                logging.error(error_msg)
                raise Exception(error_msg)
            
            # 分组准备（在主线程做轻量逻辑）
            recommendations_by_date = {}
            for rec in recommendations:
                rec_date = rec.date if hasattr(rec, 'date') and rec.date else default_date
                recommendations_by_date.setdefault(rec_date, []).append(rec)
            
            # 在线程池中执行批量数据库写入，避免阻塞IOLoop
            def _save_sync():
                import pymysql
                conn = mdb.get_connection()
                if conn is None:
                    raise Exception("无法获取数据库连接用于保存推荐结果")
                try:
                    with conn.cursor() as cursor:
                        total_saved_local = 0
                        for date_key, date_recommendations in recommendations_by_date.items():
                            # 删除旧数据（该日期）
                            del_sql = f"DELETE FROM `{table_name}` WHERE `date` = %s"
                            cursor.execute(del_sql, (date_key,))
                            
                            # 构建批量插入参数
                            insert_sql = f"""
                                INSERT INTO `{table_name}` 
                                (date, code, name, total_score, fundamental_score, technical_score,
                                 capital_score, news_score, market_score, risk_level, recommendation, 
                                 details, ai_analysis, ai_confidence, ai_risk_score)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """
                            # 先按 code 去重（保留得分更高的或最后出现的）
                            rec_map = {}
                            for rec in date_recommendations:
                                # 兼容 dict 和对象
                                if isinstance(rec, dict):
                                    rec_code = rec.get('code')
                                    rec_name = rec.get('name')
                                    rec_total_score = rec.get('total_score')
                                    rec_fundamental_score = rec.get('fundamental_score')
                                    rec_technical_score = rec.get('technical_score')
                                    rec_capital_score = rec.get('capital_score')
                                    rec_news_score = rec.get('news_score')
                                    rec_market_score = rec.get('market_score')
                                    rec_risk_level = rec.get('risk_level')
                                    rec_recommendation = None  # 不再使用推荐等级
                                    rec_details = rec.get('details', {})
                                    rec_date = rec.get('date') or date_key
                                else:
                                    rec_code = getattr(rec, 'code', None)
                                    rec_name = getattr(rec, 'name', None)
                                    rec_total_score = getattr(rec, 'total_score', None)
                                    rec_fundamental_score = getattr(rec, 'fundamental_score', None)
                                    rec_technical_score = getattr(rec, 'technical_score', None)
                                    rec_capital_score = getattr(rec, 'capital_score', None)
                                    rec_news_score = getattr(rec, 'news_score', None)
                                    rec_market_score = getattr(rec, 'market_score', None)
                                    rec_risk_level = getattr(rec, 'risk_level', None)
                                    rec_recommendation = None  # 不再使用推荐等级
                                    rec_details = getattr(rec, 'details', {})
                                    rec_date = getattr(rec, 'date', None) or date_key
                                if not rec_code:
                                    continue
                                existing = rec_map.get(rec_code)
                                if (existing is None) or ((rec_total_score or 0) >= (existing.get('total_score') or 0)):
                                    rec_map[rec_code] = {
                                        'date': rec_date,
                                        'code': rec_code,
                                        'name': rec_name,
                                        'total_score': rec_total_score,
                                        'fundamental_score': rec_fundamental_score,
                                        'technical_score': rec_technical_score,
                                        'capital_score': rec_capital_score,
                                        'news_score': rec_news_score,
                                        'market_score': rec_market_score,
                                        'risk_level': rec_risk_level,
                                        'recommendation': rec_recommendation,
                                        'details': rec_details
                                    }
                            
                            # 生成批量插入列表
                            params_list = []
                            for rec_code, rec_data in rec_map.items():
                                ai_analysis = None
                                ai_confidence = None
                                ai_risk_score = None
                                if ai_analysis_results and rec_code in ai_analysis_results:
                                    ai_data = ai_analysis_results[rec_code]
                                    ai_analysis = json.dumps(ai_data, ensure_ascii=False)
                                    decision = ai_data.get('decision', {})
                                    if isinstance(decision, dict):
                                        ai_confidence = decision.get('confidence')
                                        ai_risk_score = decision.get('risk_score')
                                params_list.append((
                                    rec_data['date'],
                                    rec_data['code'],
                                    rec_data['name'],
                                    rec_data['total_score'],
                                    rec_data['fundamental_score'],
                                    rec_data['technical_score'],
                                    rec_data['capital_score'],
                                    rec_data['news_score'],
                                    rec_data['market_score'],
                                    rec_data['risk_level'],
                                    rec_data['recommendation'],
                                    json.dumps(rec_data['details'], ensure_ascii=False),
                                    ai_analysis,
                                    ai_confidence,
                                    ai_risk_score
                                ))
                            
                            if params_list:
                                cursor.executemany(insert_sql, params_list)
                                total_saved_local += len(params_list)
                        conn.commit()
                        return total_saved_local
                finally:
                    try:
                        conn.close()
                    except Exception:
                        pass
            
            future = IOLoop.current().run_in_executor(None, _save_sync)
            total_saved = yield future
            logging.info(f"所有推荐结果已保存到数据库（后台批量写入），总计 {total_saved} 条记录")
            
        except Exception as e:
            logging.error(f"保存推荐结果到数据库失败：{e}", exc_info=True)
            raise
    
    @gen.coroutine
    def get(self):
        """获取历史推荐记录"""
        try:
            date_param = self.get_argument('date', None)
            limit = int(self.get_argument('limit', 50))
            risk_level_param = self.get_argument('riskLevel', None)
            code_param = self.get_argument('code', None)
            min_score = self.get_argument('minScore', None)
            ai_decision_action_param = self.get_argument('aiDecisionAction', None)
            
            where_parts = []
            params = []
            
            if date_param:
                where_parts.append('date = %s')
                params.append(date_param)
            
            if risk_level_param:
                where_parts.append('risk_level = %s')
                params.append(risk_level_param)
            
            if code_param:
                where_parts.append('code = %s')
                params.append(code_param)
            
            if min_score:
                try:
                    min_score_float = float(min_score)
                    where_parts.append('total_score >= %s')
                    params.append(min_score_float)
                except ValueError:
                    pass
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = f"""
                SELECT r.date, r.code, r.name, r.total_score, r.fundamental_score, 
                       r.technical_score, r.capital_score, r.news_score, r.market_score,
                       r.risk_level, r.recommendation, r.details, r.ai_analysis,
                       r.ai_confidence, r.ai_risk_score, r.create_time, r.id,
                       (SELECT a.decision_action 
                        FROM cn_stock_ai_analysis a 
                        WHERE a.code = r.code 
                        ORDER BY a.updated_at DESC 
                        LIMIT 1) as ai_decision_action,
                       (SELECT a.decision_reasoning 
                        FROM cn_stock_ai_analysis a 
                        WHERE a.code = r.code 
                        ORDER BY a.updated_at DESC 
                        LIMIT 1) as ai_reasoning,
                       (SELECT a.analysis_result 
                        FROM cn_stock_ai_analysis a 
                        WHERE a.code = r.code 
                        ORDER BY a.updated_at DESC 
                        LIMIT 1) as ai_analysis_result
                FROM cn_stock_recommendation r
                WHERE {where_clause}
                ORDER BY r.date DESC, r.create_time DESC, r.total_score DESC, r.id DESC
                LIMIT %s
            """
            
            params.append(limit)
            
            # 执行数据库查询
            logging.debug(f"查询推荐记录: SQL={sql}, Params={params}")
            if params:
                rows = self.db.query(sql, *params)
            else:
                rows = self.db.query(sql)
            
            if not rows:
                rows = []
            
            # 格式化结果
            formatted_recommendations = []
            seen_keys = set()
            for row in rows:
                try:
                    key = (str(row.get('date', '')), row.get('code', ''))
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    # torndb 返回的是字典，可以直接使用 get 方法
                    # 解析 details JSON 字段
                    details_str = row.get('details', '{}')
                    details = {}
                    if details_str:
                        try:
                            if isinstance(details_str, str):
                                details = json.loads(details_str)
                            else:
                                details = details_str
                        except:
                            details = {}
                    
                    # 生成推荐理由（从 details 中提取或重新生成）
                    recommendation_reason = self._generate_recommendation_reason_from_details(
                        row.get('total_score', 0),
                        row.get('fundamental_score', 0),
                        row.get('technical_score', 0),
                        row.get('capital_score', 0),
                        row.get('market_score', 0),
                        None,  # 不再使用推荐等级
                        details
                    )
                    
                    # 解析AI分析结果（如果存在）
                    ai_analysis = None
                    ai_analysis_str = row.get('ai_analysis')
                    if ai_analysis_str:
                        try:
                            if isinstance(ai_analysis_str, str):
                                ai_analysis = json.loads(ai_analysis_str)
                            else:
                                ai_analysis = ai_analysis_str
                        except:
                            ai_analysis = None
                    
                    # 如果没有解析到decision，尝试从confidence和risk_score构建
                    if ai_analysis and not ai_analysis.get('decision'):
                        ai_confidence = row.get('ai_confidence')
                        ai_risk_score = row.get('ai_risk_score')
                        if ai_confidence is not None:
                            # 根据置信度和风险评分推断决策
                            if ai_confidence >= 0.7:
                                action = '买入'
                            elif ai_confidence >= 0.4:
                                action = '持有'
                            else:
                                action = '卖出'
                            ai_analysis['decision'] = {
                                'action': action,
                                'confidence': float(ai_confidence) if ai_confidence else 0.5,
                                'risk_score': float(ai_risk_score) if ai_risk_score else 0.3
                            }
                    
                    # 提取AI建议字段以便前端直接展示
                    ai_decision_action = None
                    ai_decision_confidence = None
                    ai_decision_risk_score = None
                    if ai_analysis and isinstance(ai_analysis, dict):
                        decision_obj = ai_analysis.get('decision')
                        if isinstance(decision_obj, dict):
                            ai_decision_action = decision_obj.get('action')
                            ai_decision_confidence = decision_obj.get('confidence')
                            ai_decision_risk_score = decision_obj.get('risk_score')
                    
                    # 应用AI建议动作筛选（仅当提供筛选条件时）
                    if ai_decision_action_param:
                        # 仅保留存在AI建议且动作匹配的记录
                        if not ai_decision_action or ai_decision_action != ai_decision_action_param:
                            continue
                    
                    # 从历史记录中恢复 StockScore 对象以生成综合推荐
                    from joestock.core.stock_recommendation.stock_scoring_engine import StockScore
                    historical_rec = StockScore(
                        code=row.get('code', ''),
                        name=row.get('name', ''),
                        date=str(row.get('date', '')),
                        total_score=float(row.get('total_score') or 0),
                        fundamental_score=float(row.get('fundamental_score') or 0),
                        technical_score=float(row.get('technical_score') or 0),
                        capital_score=float(row.get('capital_score') or 0),
                        news_score=float(row.get('news_score') or 0),
                        market_score=float(row.get('market_score') or 0),
                        risk_level=row.get('risk_level', 'medium'),
                        details=details
                    )
                    
                    # 生成综合推荐
                    comprehensive = self.recommendation_service._generate_comprehensive_recommendation(historical_rec)
                    
                    # 获取AI建议和决策（优先从连表查询的结果获取，如果没有则从ai_analysis中提取）
                    ai_reasoning = row.get('ai_reasoning')
                    ai_decision_action_from_db = row.get('ai_decision_action')
                    ai_analysis_result_str = row.get('ai_analysis_result')
                    
                    # 如果连表查询没有结果，尝试从ai_analysis JSON中提取
                    if not ai_reasoning and ai_analysis and isinstance(ai_analysis, dict):
                        decision_obj = ai_analysis.get('decision')
                        if isinstance(decision_obj, dict):
                            ai_reasoning = decision_obj.get('reasoning')
                            if not ai_decision_action_from_db:
                                ai_decision_action_from_db = decision_obj.get('action')
                    
                    # 解析AI分析结果（如果从数据库获取到）
                    ai_analysis_from_db = None
                    if ai_analysis_result_str:
                        try:
                            if isinstance(ai_analysis_result_str, str):
                                ai_analysis_from_db = json.loads(ai_analysis_result_str)
                            else:
                                ai_analysis_from_db = ai_analysis_result_str
                        except:
                            ai_analysis_from_db = None
                    
                    # 优先使用数据库中的AI分析结果，如果没有则使用推荐记录中的
                    final_ai_analysis = ai_analysis_from_db if ai_analysis_from_db else ai_analysis
                    final_ai_decision_action = ai_decision_action_from_db if ai_decision_action_from_db else ai_decision_action
                    
                    formatted_recommendations.append({
                        'date': str(row.get('date', '')),
                        'code': row.get('code', ''),
                        'name': row.get('name', ''),
                        'total_score': float(row.get('total_score') or 0),
                        'fundamental_score': float(row.get('fundamental_score') or 0),
                        'technical_score': float(row.get('technical_score') or 0),
                        'capital_score': float(row.get('capital_score') or 0),
                        'news_score': float(row.get('news_score') or 0),
                        'market_score': float(row.get('market_score') or 0),
                        'risk_level': row.get('risk_level', 'medium'),
                        'risk_level_cn': self.recommendation_service._get_risk_level_cn(
                            row.get('risk_level', 'medium')
                        ),
                        'recommendation': comprehensive.get('recommendation', 'hold'),
                        'recommendation_cn': comprehensive.get('recommendation_cn', '持有'),
                        'recommendation_reason': comprehensive.get('reason', recommendation_reason),
                        'overvaluation_warning': comprehensive.get('overvaluation_warning'),
                        'overvaluation_risk_score': comprehensive.get('overvaluation_risk_score', 0),
                        'overvaluation_risk_level': comprehensive.get('overvaluation_risk_level', 'low'),
                        'details': details,
                        'ai_analysis': final_ai_analysis,  # 添加AI分析结果（优先使用数据库中的）
                        'ai_decision_action': final_ai_decision_action,  # 添加AI决策（优先使用数据库中的）
                        'ai_decision_confidence': ai_decision_confidence,
                        'ai_decision_risk_score': ai_decision_risk_score,
                        'ai_reasoning': ai_reasoning or '',  # 添加AI建议
                        'create_time': str(row.get('create_time', ''))
                    })
                except Exception as row_error:
                    logging.error(f"格式化推荐记录行失败: {row_error}, row: {row}, row_type: {type(row)}", exc_info=True)
                    continue
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'recommendations': formatted_recommendations,
                    'total': len(formatted_recommendations)
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            error_msg = str(e)
            logging.error(f"获取历史推荐记录失败：{error_msg}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'获取推荐记录失败: {error_msg}',
                'error': error_msg
            }, ensure_ascii=False))
    
    @gen.coroutine
    def delete(self):
        """删除推荐记录"""
        try:
            # 获取参数
            data = tornado.escape.json_decode(self.request.body) if self.request.body else {}
            date_param = data.get('date') or self.get_argument('date', None)
            code_param = data.get('code') or self.get_argument('code', None)
            
            if not date_param and not code_param:
                self.set_status(400)
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '至少需要提供日期或股票代码'
                }, ensure_ascii=False))
                return
            
            # 构建删除SQL
            where_parts = []
            params = []
            
            if date_param:
                where_parts.append('date = %s')
                params.append(date_param)
            
            if code_param:
                where_parts.append('code = %s')
                params.append(code_param)
            
            where_clause = ' AND '.join(where_parts)
            
            # 先查询要删除的记录数量
            count_sql = f"SELECT COUNT(*) as cnt FROM cn_stock_recommendation WHERE {where_clause}"
            if params:
                count_result = self.db.query(count_sql, *params)
            else:
                count_result = self.db.query(count_sql)
            
            deleted_count = 0
            if count_result and len(count_result) > 0:
                deleted_count = count_result[0].get('cnt', 0) if isinstance(count_result[0], dict) else count_result[0][0]
            
            # 执行删除（torndb 使用 execute 方法）
            delete_sql = f"DELETE FROM cn_stock_recommendation WHERE {where_clause}"
            if params:
                self.db.execute(delete_sql, *params)
            else:
                self.db.execute(delete_sql)
            
            logging.info(f"删除推荐记录: date={date_param}, code={code_param}, deleted_count={deleted_count}")
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'message': f'成功删除 {deleted_count} 条推荐记录',
                'deleted_count': deleted_count
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            error_msg = str(e)
            logging.error(f"删除推荐记录失败：{error_msg}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': f'删除推荐记录失败: {error_msg}',
                'error': error_msg
            }, ensure_ascii=False))
    
    def _generate_recommendation_reason_from_details(
        self,
        total_score: float,
        fundamental_score: float,
        technical_score: float,
        capital_score: float,
        market_score: float,
        recommendation: Optional[str],  # 已废弃，保留以兼容旧代码
        details: dict
    ) -> str:
        """
        根据评分详情生成推荐理由
        
        Args:
            total_score: 总分
            fundamental_score: 基本面评分
            technical_score: 技术面评分
            capital_score: 资金面评分
            market_score: 市场评分
            recommendation: 推荐等级（已废弃，不再使用）
            details: 详细评分信息
            
        Returns:
            str: 推荐理由
        """
        reasons = []
        
        # 基本面原因
        if fundamental_score >= 25:
            reasons.append("基本面优秀")
        elif fundamental_score >= 20:
            reasons.append("基本面良好")
        
        fundamental_details = details.get('fundamental', {})
        if fundamental_details.get('roe', {}).get('score', 0) >= 8:
            reasons.append("ROE较高")
        if fundamental_details.get('pe', {}).get('value') and fundamental_details['pe']['value'] <= 20:
            reasons.append("估值合理")
        
        # 技术面原因
        if technical_score >= 40:
            reasons.append("技术面强势")
        elif technical_score >= 30:
            reasons.append("技术面良好")
        
        technical_details = details.get('technical', {})
        if technical_details.get('macd', {}).get('score', 0) > 0:
            reasons.append("MACD看涨")
        if technical_details.get('kdj', {}).get('score', 0) > 0:
            reasons.append("KDJ指标良好")
        if technical_details.get('kline_patterns', {}).get('score', 0) > 0:
            reasons.append("K线形态看涨")
        if technical_details.get('strategy_matches', {}).get('value'):
            strategy_count = len(technical_details['strategy_matches']['value'])
            if strategy_count > 0:
                reasons.append(f"符合{strategy_count}个策略")
        
        # 资金面原因
        if capital_score >= 12:
            reasons.append("资金面活跃")
        
        # 市场原因
        if market_score >= 12:
            reasons.append("市场环境有利")
        
        # 如果没有具体原因，根据总分生成通用原因
        if not reasons:
            if total_score >= 80:
                reasons.append("综合评分优秀")
            elif total_score >= 60:
                reasons.append("综合评分良好")
            elif total_score >= 40:
                reasons.append("综合评分中等")
            else:
                reasons.append("综合评分一般")
        
        return "；".join(reasons) if reasons else "暂无推荐理由"

