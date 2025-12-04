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
            analysis_date = filters.get('date')
            min_score = data.get('minScore', 40.0)  # 进一步降低默认评分阈值
            max_recommendations = data.get('maxRecommendations', 50)
            recommendation_types = data.get('recommendationTypes', ['strong_buy', 'buy', 'hold'])
            
            logging.info(f"筛选条件: filters={filters}, min_score={min_score}, max_recommendations={max_recommendations}")
            
            # 获取股票数据
            stocks_data = yield self._get_stocks_data(filters)
            logging.info(f"获取到 {len(stocks_data) if stocks_data else 0} 条股票数据")
            
            if not stocks_data:
                self.set_header('Content-Type', 'application/json; charset=utf-8')
                self.write(json.dumps({
                    'status': 'error',
                    'message': '未找到股票数据，请检查日期和市场类型设置'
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
            
            # 获取新闻数据（集成新闻分析模块）
            news_data = yield self._get_news_data(stocks_data)
            logging.info(f"获取到 {len(news_data) if news_data else 0} 条新闻数据")
            
            # 获取市场环境数据（集成市场分析模块）
            market_type = filters.get('marketType', 'A股')
            market_data = self.recommendation_service.get_market_environment(analysis_date, market_type)
            logging.info(f"市场环境数据: {market_data}")
            
            # 合并K线形态和策略数据到基本数据中
            for stock in stocks_data:
                code = stock.get('code')
                if code in kline_patterns_data:
                    stock.update(kline_patterns_data[code])
                if code in strategy_data:
                    stock['strategy_matches'] = strategy_data[code]
            
            # 生成推荐
            logging.info("开始生成推荐...")
            recommendations = self.recommendation_service.generate_recommendations(
                stocks_data=stocks_data,
                indicators_data=indicators_data,
                news_data=news_data,
                market_data=market_data,
                analysis_date=analysis_date,
                min_score=min_score,
                max_recommendations=max_recommendations,
                recommendation_types=recommendation_types
            )
            logging.info(f"生成推荐完成，共 {len(recommendations) if recommendations else 0} 条推荐")
            
            # 对推荐股票进行AI分析（可选，如果启用）
            ai_analysis_results = {}
            if data.get('enableAIAnalysis', False) and recommendations:
                logging.info("开始AI分析推荐股票...")
                ai_analysis_results = yield self._run_ai_analysis_for_recommendations(
                    recommendations[:10],  # 只分析前10只
                    market_type,
                    data.get('llmProvider', 'deepseek'),
                    data.get('llmModel'),
                    data.get('researchDepth', 2)
                )
                logging.info(f"AI分析完成，共分析 {len(ai_analysis_results)} 只股票")
            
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
                yield self._save_recommendations_to_db(recommendations, analysis_date, ai_analysis_results if ai_analysis_results else None)
            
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
    
    @gen.coroutine
    def _get_stocks_data(self, filters: dict):
        """获取股票基本数据"""
        try:
            where_parts = []
            params = []
            
            # 日期条件
            if filters.get('date'):
                where_parts.append('date = %s')
                params.append(filters['date'])
            else:
                # 使用最新日期
                latest_date_sql = "SELECT MAX(date) as max_date FROM cn_stock_spot"
                latest_result = self.db.query(latest_date_sql)
                if latest_result and latest_result[0].get('max_date'):
                    where_parts.append('date = %s')
                    params.append(str(latest_result[0]['max_date']))
            
            # 市场类型过滤
            if filters.get('marketType'):
                market_type = filters['marketType']
                if market_type == 'A股':
                    where_parts.append('(code LIKE "6%%" OR code LIKE "0%%" OR code LIKE "3%%")')
            
            # 代码过滤
            if filters.get('code'):
                where_parts.append('code = %s')
                params.append(filters['code'])
            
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
            
            # 日期条件
            if filters.get('date'):
                where_parts.append('date = %s')
                params.append(filters['date'])
            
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
            
            # 日期条件
            if filters.get('date'):
                where_parts.append('date = %s')
                params.append(filters['date'])
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = """
                SELECT code, date,
                       tow_crows, three_black_crows, dark_cloud_cover,
                       evening_doji_star, hanging_man, shooting_star,
                       engulfing_pattern, abandoned_baby, doji,
                       hammer, harami_pattern, morning_star,
                       piercing_pattern, three_white_soldiers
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
            
            # 日期条件
            if filters.get('date'):
                where_parts.append('date = %s')
                params.append(filters['date'])
            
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
    def _get_news_data(self, stocks_data: list):
        """获取新闻数据（集成新闻分析模块）"""
        try:
            news_dict = {}
            
            # 只获取前50只股票的新闻（避免过多请求）
            stocks_to_analyze = stocks_data[:50]
            
            for stock in stocks_to_analyze:
                code = stock.get('code')
                name = stock.get('name', '')
                if code and name:
                    try:
                        news = self.recommendation_service.get_stock_news(code, name, max_news=5)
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
        research_depth: int
    ):
        """对推荐股票进行AI分析"""
        ai_results = {}
        
        try:
            # 导入AI分析模块
            from joestock.web.aiAnalysisHandler import AIAnalysisHandler
            
            # 创建临时handler实例（仅用于调用分析方法）
            temp_handler = AIAnalysisHandler()
            
            # 并行分析（限制并发数）
            from concurrent.futures import ThreadPoolExecutor, as_completed
            
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = []
                
                for rec in recommendations:
                    code = rec.code
                    name = rec.name
                    
                    future = executor.submit(
                        temp_handler._run_analysis,
                        code=code,
                        date=rec.date,
                        name=name,
                        market_type=market_type,
                        llm_provider=llm_provider,
                        llm_model=llm_model,
                        research_depth=research_depth,
                        analysts=['market', 'fundamentals'],  # 只使用市场和基本面分析
                        api_keys=None
                    )
                    futures.append((code, future))
                
                # 收集结果
                for code, future in futures:
                    try:
                        result = future.result(timeout=300)  # 5分钟超时
                        if result and result.get('status') == 'success':
                            ai_results[code] = {
                                'decision': result.get('decision', {}),
                                'confidence': result.get('decision', {}).get('confidence', 0),
                                'risk_score': result.get('risk_assessment', {}).get('overall_risk', 0),
                            }
                    except Exception as e:
                        logging.warning(f"股票 {code} AI分析失败: {e}")
                        continue
            
        except Exception as e:
            logging.error(f"AI分析执行失败: {e}", exc_info=True)
        
        return ai_results
    
    @gen.coroutine
    def _save_recommendations_to_db(self, recommendations: list, analysis_date: str, ai_analysis_results: dict = None):
        """保存推荐结果到数据库（包含AI分析结果）"""
        try:
            if not recommendations:
                return
            
            table_name = 'cn_stock_recommendation'
            
            # 检查表是否存在，不存在则报错
            if not mdb.checkTableIsExist(table_name):
                error_msg = f"数据表 {table_name} 不存在，请先执行数据库初始化脚本 database/init_all.sql 创建表"
                logging.error(error_msg)
                raise Exception(error_msg)
            
            # 删除该日期的旧数据
            del_sql = f"DELETE FROM `{table_name}` WHERE `date` = %s"
            mdb.executeSql(del_sql, (analysis_date,))
            
            # 插入新数据
            for rec in recommendations:
                # 获取AI分析结果
                ai_analysis = None
                ai_confidence = None
                ai_risk_score = None
                
                if ai_analysis_results and rec.code in ai_analysis_results:
                    ai_data = ai_analysis_results[rec.code]
                    ai_analysis = json.dumps(ai_data, ensure_ascii=False)
                    ai_confidence = ai_data.get('confidence')
                    ai_risk_score = ai_data.get('risk_score')
                
                # 插入数据（包含AI分析字段，如果表有这些字段）
                insert_sql = f"""
                    INSERT INTO `{table_name}` 
                    (date, code, name, total_score, fundamental_score, technical_score,
                     capital_score, news_score, market_score, risk_level, recommendation, 
                     details, ai_analysis, ai_confidence, ai_risk_score)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                mdb.executeSql(insert_sql, (
                    analysis_date,
                    rec.code,
                    rec.name,
                    rec.total_score,
                    rec.fundamental_score,
                    rec.technical_score,
                    rec.capital_score,
                    rec.news_score,
                    rec.market_score,
                    rec.risk_level,
                    rec.recommendation,
                    json.dumps(rec.details, ensure_ascii=False),
                    ai_analysis,
                    ai_confidence,
                    ai_risk_score
                ))
            
            logging.info(f"推荐结果已保存到数据库，日期: {analysis_date}, 数量: {len(recommendations)}")
            
        except Exception as e:
            logging.error(f"保存推荐结果到数据库失败：{e}", exc_info=True)
            raise  # 重新抛出异常，让调用者知道失败
    
    @gen.coroutine
    def get(self):
        """获取历史推荐记录"""
        try:
            date_param = self.get_argument('date', None)
            limit = int(self.get_argument('limit', 50))
            
            where_parts = []
            params = []
            
            if date_param:
                where_parts.append('date = %s')
                params.append(date_param)
            
            where_clause = ' AND '.join(where_parts) if where_parts else '1=1'
            
            sql = f"""
                SELECT date, code, name, total_score, fundamental_score, 
                       technical_score, capital_score, news_score, market_score,
                       risk_level, recommendation, details, ai_analysis,
                       ai_confidence, ai_risk_score, create_time
                FROM cn_stock_recommendation
                WHERE {where_clause}
                ORDER BY date DESC, total_score DESC
                LIMIT %s
            """
            
            params.append(limit)
            rows = self.db.query(sql, *params)
            
            if not rows:
                rows = []
            
            # 格式化结果
            formatted_recommendations = []
            for row in rows:
                formatted_recommendations.append({
                    'date': str(row.get('date', '')),
                    'code': row.get('code', ''),
                    'name': row.get('name', ''),
                    'total_score': float(row.get('total_score', 0)),
                    'fundamental_score': float(row.get('fundamental_score', 0)),
                    'technical_score': float(row.get('technical_score', 0)),
                    'capital_score': float(row.get('capital_score', 0)),
                    'news_score': float(row.get('news_score', 0)),
                    'market_score': float(row.get('market_score', 0)),
                    'risk_level': row.get('risk_level', 'medium'),
                    'recommendation': row.get('recommendation', 'hold'),
                    'recommendation_cn': self.recommendation_service._get_recommendation_cn(
                        row.get('recommendation', 'hold')
                    ),
                    'risk_level_cn': self.recommendation_service._get_risk_level_cn(
                        row.get('risk_level', 'medium')
                    ),
                    'create_time': str(row.get('create_time', ''))
                })
            
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'success',
                'data': {
                    'recommendations': formatted_recommendations,
                    'total': len(formatted_recommendations)
                }
            }, cls=MyEncoder, ensure_ascii=False))
            
        except Exception as e:
            logging.error(f"获取历史推荐记录失败：{e}", exc_info=True)
            self.set_status(500)
            self.set_header('Content-Type', 'application/json; charset=utf-8')
            self.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }, ensure_ascii=False))

