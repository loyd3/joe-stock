#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票推荐服务核心模块

功能描述:
1. 整合多源数据：从外部数据源 (ExternalDataSource) 获取实时行情、新闻情绪、基本面和技术指标。
2. 股票评分管理：协调评分引擎 (StockScoringEngine) 对股票进行多维度（基本面、技术面、资金面、新闻、市场环境）的量化打分。
3. 并行计算推荐：利用线程池 (ThreadPoolExecutor) 提高大批量股票评分的计算效率。
4. 市场环境分析：提供市场整体环境的获取和分析接口。

项目使用情况:
1. Web API 接口 (web/modules/stock_recommendation/handlers/recommendation_handler.py): 
   作为推荐功能的后端服务，响应前端的推荐请求，根据用户提供的筛选条件生成股票推荐列表。
2. 推荐结果持久化: 通过 ScoringEngine 生成s的 StockScore 对象，将评分细节返回给前端展示或存入数据库。
"""

import logging
import pandas as pd
import json
import datetime
import pymysql.cursors
from typing import Dict, List, Optional, Any
from datetime import datetime as dt, date
from concurrent.futures import ThreadPoolExecutor, as_completed

import joestock.lib.database as mdb
from .stock_scoring_engine import StockScoringEngine, StockScore
from .external_data_source import ExternalDataSource

logger = logging.getLogger(__name__)


class StockRecommendationService:
    """股票推荐服务"""
    
    _market_data_cache = {}  # 市场数据缓存
    
    def __init__(self):
        """初始化推荐服务"""
        self.scoring_engine = StockScoringEngine()
        self.external_data_source = ExternalDataSource()
        logger.info("股票推荐服务初始化完成")
    
    def generate_recommendations(
        self,
        stocks_data: List[Dict[str, Any]],
        indicators_data: Optional[Dict[str, str]] = None,
        news_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        market_data: Optional[Dict[str, Any]] = None,
        analysis_date: Optional[str] = None,
        min_score: float = 0.0,
        max_recommendations: int = 50,
        recommendation_types: Optional[List[str]] = None
    ) -> List[StockScore]:
        """
        生成股票推荐列表
        """
        logger.info(f"开始生成股票推荐，股票数量: {len(stocks_data)}")
        
        # 获取所有股票代码
        stock_codes = [stock.get('code', '') for stock in stocks_data if stock.get('code')]
        if not stock_codes:
            return []

        # 1. 整合外部数据源（并行获取不同类型的数据以提高效率）
        logger.info(f"从外部数据源获取更详尽的数据，股票数量: {len(stock_codes)}")
        
        with ThreadPoolExecutor(max_workers=5) as data_executor:
            future_real_time = data_executor.submit(self.external_data_source.get_real_time_data, stock_codes)
            future_news = data_executor.submit(self.external_data_source.get_news_data, stock_codes) if not news_data else None
            future_sentiment = data_executor.submit(self.external_data_source.get_social_media_sentiment, stock_codes)
            future_fundamental = data_executor.submit(self.external_data_source.get_fundamental_indicators, stock_codes)
            future_technical = data_executor.submit(self.external_data_source.get_technical_indicators, stock_codes)
            
            real_time_data = future_real_time.result()
            if future_news:
                news_data = future_news.result()
            social_media_sentiment = future_sentiment.result()
            fundamental_indicators = future_fundamental.result()
            external_technical_indicators = future_technical.result()

        # 2. 获取或补充市场环境数据
        if not market_data:
            # 自动识别市场类型，默认 A股
            market_type = stocks_data[0].get('market_type', 'A股') if stocks_data else 'A股'
            market_data = self.get_market_environment(analysis_date, market_type)
        else:
            external_market_data = self.get_market_environment(analysis_date, market_data.get('market_type', 'A股'))
            market_data = {**external_market_data, **market_data}
        
        logger.info("外部数据获取完成，开始整合数据")
        
        # 3. 整合数据（使用字典映射加速）
        indicators_data = indicators_data or {}
        
        for stock in stocks_data:
            code = stock.get('code', '')
            if not code: continue
            
            if code in real_time_data: stock.update(real_time_data[code])
            if code in fundamental_indicators: stock.update(fundamental_indicators[code])
            if code in social_media_sentiment: stock['social_media_sentiment'] = social_media_sentiment[code]
            
            if code in external_technical_indicators:
                if code not in indicators_data:
                    indicators_data[code] = {}
                indicators_data[code].update(external_technical_indicators[code])
        
        # 4. 并行计算评分
        recommendations = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {
                executor.submit(
                    self.scoring_engine.calculate_stock_score,
                    basic_data=stock,
                    indicators_data=indicators_data.get(stock.get('code')),
                    news_data=news_data.get(stock.get('code')) if news_data else None,
                    market_data=market_data,
                    analysis_date=analysis_date
                ): stock.get('code')
                for stock in stocks_data if stock.get('code')
            }
            
            for future in as_completed(futures):
                code = futures[future]
                try:
                    score = future.result(timeout=30)
                    if min_score <= 0 or score.total_score >= min_score:
                        recommendations.append(score)
                except Exception as e:
                    logger.error(f"计算股票 {code} 评分失败: {e}")
            
        # 5. 排序与截断
        recommendations.sort(key=lambda x: x.total_score, reverse=True)
        return recommendations[:max_recommendations]
    
    def get_market_environment(
        self,
        analysis_date: Optional[str] = None,
        market_type: str = 'A股'
    ) -> Dict[str, Any]:
        """获取市场环境数据（带缓存）"""
        date_str = analysis_date or date.today().strftime('%Y-%m-%d')
        cache_key = f"{date_str}_{market_type}"
        
        if cache_key in self._market_data_cache:
            return self._market_data_cache[cache_key]
            
        try:
            # 1. 优先从数据库获取详细数据
            market_data = self._get_market_data_from_db(date_str, market_type)
            
            # 2. 如果没有，则尝试获取简单数据
            if not market_data:
                market_data = self._get_market_data_simple(date_str, market_type)
            
            # 3. 如果还是没有，返回默认值
            if not market_data:
                market_data = {
                    'sentiment': 0.0,
                    'trend': 'neutral',
                    'industry_performance': 0.0,
                    'market_index_change': 0.0,
                }
            
            self._market_data_cache[cache_key] = market_data
            return market_data
            
        except Exception as e:
            logger.error(f"获取市场环境数据失败: {e}")
            return {'sentiment': 0.0, 'trend': 'neutral', 'industry_performance': 0.0, 'market_index_change': 0.0}

    def _get_market_data_from_db(self, date_str: str, market_type: str) -> Optional[Dict[str, Any]]:
        """从数据库获取市场分析数据"""
        try:
            # 1. 从 market_summary_daily 表获取
            sql_summary = """
                SELECT weekly_avg_change, avg_change, up_count, down_count, total_stocks
                FROM market_summary_daily
                WHERE date = %s AND market_type = %s
                ORDER BY date DESC LIMIT 1
            """
            result = mdb.executeSqlFetch(sql_summary, (date_str, market_type))
            
            if not result:
                # 尝试从 market_analysis_summary 获取
                sql_analysis = "SELECT sentiment, trend, industry_performance, market_index_change FROM market_analysis_summary WHERE date = %s AND market_type = %s LIMIT 1"
                result = mdb.executeSqlFetch(sql_analysis, (date_str, market_type))
                if result:
                    return {
                        'sentiment': float(result[0].get('sentiment', 0)),
                        'trend': result[0].get('trend', 'neutral'),
                        'industry_performance': float(result[0].get('industry_performance', 0)),
                        'market_index_change': float(result[0].get('market_index_change', 0)),
                    }
                return None

            summary = result[0]
            weekly_avg_change = float(summary.get('weekly_avg_change', 0) or 0)
            avg_change = float(summary.get('avg_change', 0) or 0)
            up_count = int(summary.get('up_count', 0) or 0)
            total_stocks = int(summary.get('total_stocks', 1) or 1)
            
            market_index_change = weekly_avg_change if weekly_avg_change != 0 else avg_change
            sentiment = min(1.0, max(-1.0, market_index_change / 5.0))
            
            up_ratio = up_count / total_stocks
            trend = 'bull' if up_ratio > 0.6 and market_index_change > 1 else 'bear' if up_ratio < 0.4 and market_index_change < -1 else 'neutral'
            
            return {
                'sentiment': sentiment,
                'trend': trend,
                'market_index_change': market_index_change,
                'industry_performance': 0.0 # 行业数据另行获取
            }
        except Exception as e:
            logger.debug(f"DB获取市场数据失败: {e}")
        return None

    def _get_market_data_simple(self, date_str: str, market_type: str) -> Optional[Dict[str, Any]]:
        """通过主要指数简单获取市场数据"""
        index_codes = {'A股': ['000001', '399001'], '港股': ['HSI'], '美股': ['SPX', 'DJI']}
        codes = index_codes.get(market_type, ['000001'])
        
        try:
            sql = f"SELECT AVG(change_rate) as avg_change FROM cn_stock_spot WHERE date = %s AND code IN ({','.join(['%s']*len(codes))})"
            result = mdb.executeSqlFetch(sql, [date_str] + codes)
            if result and result[0].get('avg_change') is not None:
                avg_change = float(result[0]['avg_change'])
                return {
                    'sentiment': min(1.0, max(-1.0, avg_change / 5.0)),
                    'trend': 'bull' if avg_change > 1 else 'bear' if avg_change < -1 else 'neutral',
                    'industry_performance': avg_change / 10.0,
                    'market_index_change': avg_change,
                }
        except Exception as e:
            logger.debug(f"简单获取市场数据失败: {e}")
        return None

    def get_stock_news(self, code: str, name: str, max_news: int = 10, analysis_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取股票新闻"""
        target_date = analysis_date or date.today().strftime('%Y-%m-%d')
        
        try:
            sql = "SELECT news_data FROM hotspot_news_daily WHERE date = %s AND filter_finance = 1 ORDER BY updated_at DESC LIMIT 1"
            result = mdb.executeSqlFetch(sql, (target_date,))
            if not result or not result[0].get('news_data'):
                return []
            
            news_data = result[0]['news_data']
            all_news = json.loads(news_data) if isinstance(news_data, str) else news_data
            
            # 优化匹配算法：预提取数字部分
            code_digits = ''.join(filter(str.isdigit, code))
            matched_news = []
            
            for news_item in all_news:
                title = news_item.get('title', '') or news_item.get('text', '') or ''
                content = news_item.get('content', '') or news_item.get('summary', '') or ''
                
                relevance = self._calculate_news_relevance(title, content, code, code_digits, name)
                if relevance >= 0.3:
                    matched_news.append({
                        'title': title,
                        'content': content,
                        'url': news_item.get('url', '') or news_item.get('link', ''),
                        'sentiment': self._analyze_news_sentiment(title, content),
                        'relevance': relevance,
                        'code': code,
                        'name': name,
                        'source': news_item.get('source', '热点新闻'),
                        'date': news_item.get('date', '') or news_item.get('time', '')
                    })
            
            matched_news.sort(key=lambda x: x['relevance'], reverse=True)
            return matched_news[:max_news]
        except Exception as e:
            logger.error(f"获取股票 {code} 新闻失败: {e}")
            return []

    def _calculate_news_relevance(self, title: str, content: str, code: str, code_digits: str, name: str) -> float:
        """计算新闻相关性"""
        relevance = 0.0
        text = (title + ' ' + content).lower()
        
        if code in text or code_digits in text: relevance += 0.5
        if name and name in text: relevance += 0.4
        if code in title.lower() or code_digits in title.lower(): relevance += 0.2
        if name and name in title: relevance += 0.2
        
        finance_keywords = ['业绩', '财报', '公告', '重组', '并购', '分红', '派息', '高管', '股东', '增持', '减持', '回购', '涨停', '跌停']
        keyword_count = sum(1 for keyword in finance_keywords if keyword in text)
        relevance += min(0.3, keyword_count * 0.1)
        
        return min(1.0, relevance)

    def _analyze_news_sentiment(self, title: str, content: str) -> str:
        """分析新闻情绪"""
        text = (title + ' ' + content).lower()
        pos_words = ['涨', '升', '利好', '增长', '盈利', '突破', '大涨', '创新高', '超预期']
        neg_words = ['跌', '降', '利空', '亏损', '风险', '大跌', '暴跌', '创新低', '不及预期']
        
        pos_count = sum(1 for word in pos_words if word in text)
        neg_count = sum(1 for word in neg_words if word in text)
        
        return 'positive' if pos_count > neg_count else 'negative' if neg_count > pos_count else 'neutral'

    def format_recommendations_for_display(self, recommendations: List[StockScore]) -> List[Dict[str, Any]]:
        """格式化推荐结果用于前端显示"""
        formatted = []
        for rec in recommendations:
            item = {
                'code': rec.code,
                'name': rec.name,
                'date': rec.date,
                'total_score': rec.total_score,
                'fundamental_score': rec.fundamental_score,
                'technical_score': rec.technical_score,
                'capital_score': rec.capital_score,
                'market_score': rec.market_score,
                'risk_level': rec.risk_level,
                'risk_level_cn': self._get_risk_level_cn(rec.risk_level),
                **self._generate_comprehensive_recommendation(rec),
                'details': rec.details,
            }
            
            # 将 basic_data 中的字段合并到顶层，方便前端直接访问
            if 'basic_data' in rec.details:
                item.update(rec.details['basic_data'])
                
            formatted.append(item)
            
        return formatted

    def _generate_comprehensive_recommendation(self, rec: StockScore) -> Dict[str, Any]:
        """生成综合推荐理由"""
        details = rec.details
        ov_risk = details.get('overvaluation_risk', {})
        risk_level = ov_risk.get('risk_level', 'low')
        risk_score = ov_risk.get('risk_score', 0.0)
        risk_factors = ov_risk.get('factors', [])
        
        # 简化版的推荐逻辑判断
        score = rec.total_score
        if score >= 80 and risk_level == 'low': base = 'strong_buy'
        elif score >= 70 and risk_level == 'low': base = 'buy'
        elif score >= 75 and risk_level != 'high': base = 'buy'
        elif score >= 60: base = 'buy' if risk_level == 'low' else 'hold'
        elif score >= 40: base = 'hold'
        else: base = 'sell'
        
        reasons = []
        if rec.fundamental_score >= 20: reasons.append("基本面良好")
        if rec.technical_score >= 25: reasons.append("技术面走强")
        if rec.capital_score >= 8: reasons.append("资金活跃")
        
        if risk_level == 'high':
            reasons.append(f"⚠️ 风险提示: {risk_factors[0] if risk_factors else '高估风险'}")
            if base in ['strong_buy', 'buy']: base = 'hold'
            
        return {
            'recommendation': base,
            'recommendation_cn': self._get_recommendation_cn(base),
            'reason': "；".join(reasons[:5]),
            'overvaluation_warning': f"⚠️ 高估风险({risk_score:.0f})" if risk_level == 'high' else None,
            'overvaluation_risk_score': risk_score,
            'overvaluation_risk_level': risk_level
        }

    def _get_recommendation_cn(self, recommendation: str) -> str:
        return {'strong_buy': '强烈买入', 'buy': '买入', 'hold': '持有', 'sell': '卖出', 'strong_sell': '强烈卖出'}.get(recommendation, recommendation)

    def _get_risk_level_cn(self, risk_level: str) -> str:
        return {'low': '低风险', 'medium': '中风险', 'high': '高风险'}.get(risk_level, risk_level)

