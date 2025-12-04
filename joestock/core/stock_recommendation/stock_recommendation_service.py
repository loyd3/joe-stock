#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票推荐服务
整合数据、市场环境、新闻，生成股票推荐列表
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from concurrent.futures import ThreadPoolExecutor, as_completed

from .stock_scoring_engine import StockScoringEngine, StockScore

logger = logging.getLogger(__name__)


class StockRecommendationService:
    """股票推荐服务"""
    
    def __init__(self):
        """初始化推荐服务"""
        self.scoring_engine = StockScoringEngine()
        logger.info("股票推荐服务初始化完成")
    
    def generate_recommendations(
        self,
        stocks_data: List[Dict[str, Any]],
        indicators_data: Optional[Dict[str, str]] = None,
        news_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        market_data: Optional[Dict[str, Any]] = None,
        analysis_date: Optional[str] = None,
        min_score: float = 45.0,  # 降低默认最低评分阈值
        max_recommendations: int = 50,
        recommendation_types: Optional[List[str]] = None
    ) -> List[StockScore]:
        """
        生成股票推荐列表
        
        Args:
            stocks_data: 股票基本数据列表
            indicators_data: 技术指标数据字典 {code: indicators_dict}
            news_data: 新闻数据字典 {code: news_list}
            market_data: 市场环境数据
            analysis_date: 分析日期
            min_score: 最低评分阈值
            max_recommendations: 最大推荐数量
            recommendation_types: 推荐类型过滤 ['strong_buy', 'buy', 'hold']
            
        Returns:
            List[StockScore]: 推荐股票列表（按评分降序）
        """
        logger.info(f"开始生成股票推荐，股票数量: {len(stocks_data)}")
        
        if recommendation_types is None:
            recommendation_types = ['strong_buy', 'buy', 'hold']
        
        recommendations = []
        
        # 并行计算评分
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = []
            
            for stock in stocks_data:
                code = stock.get('code')
                if not code:
                    continue
                
                # 获取该股票的技术指标
                indicators = None
                if indicators_data and code in indicators_data:
                    indicators = indicators_data[code]
                
                # 获取该股票的新闻
                news = None
                if news_data and code in news_data:
                    news = news_data[code]
                
                # 提交评分任务
                future = executor.submit(
                    self.scoring_engine.calculate_stock_score,
                    basic_data=stock,
                    indicators_data=indicators,
                    news_data=news,
                    market_data=market_data,
                    analysis_date=analysis_date
                )
                futures.append((code, future))
            
            # 收集结果
            for code, future in futures:
                try:
                    score = future.result(timeout=30)
                    
                    # 过滤条件
                    if score.total_score < min_score:
                        continue
                    
                    if score.recommendation not in recommendation_types:
                        continue
                    
                    recommendations.append(score)
                    
                except Exception as e:
                    logger.error(f"计算股票 {code} 评分失败: {e}", exc_info=True)
                    continue
        
        # 按评分降序排序
        recommendations.sort(key=lambda x: x.total_score, reverse=True)
        
        # 限制推荐数量
        recommendations = recommendations[:max_recommendations]
        
        logger.info(f"推荐生成完成，共 {len(recommendations)} 只股票")
        
        return recommendations
    
    def get_market_environment(
        self,
        analysis_date: Optional[str] = None,
        market_type: str = 'A股'
    ) -> Dict[str, Any]:
        """
        获取市场环境数据（集成市场分析模块）
        
        Args:
            analysis_date: 分析日期
            market_type: 市场类型（A股/港股/美股）
            
        Returns:
            Dict: 市场环境数据
        """
        try:
            # 尝试从数据库获取市场分析结果
            market_data = self._get_market_data_from_db(analysis_date, market_type)
            if market_data:
                logger.info(f"从数据库获取市场环境数据: {market_data}")
                return market_data
            
            # 如果数据库没有，尝试调用市场分析API（简化版，不阻塞）
            try:
                market_data = self._get_market_data_simple(analysis_date, market_type)
                if market_data:
                    return market_data
            except Exception as e:
                logger.warning(f"获取市场分析数据失败，使用默认值: {e}")
            
            # 返回默认值
            return {
                'sentiment': 0.0,  # 市场情绪 (-1到1)
                'trend': 'neutral',  # 市场趋势: bull, bear, neutral
                'industry_performance': 0.0,  # 行业表现 (-1到1)
                'market_index_change': 0.0,  # 大盘涨跌幅
            }
            
        except Exception as e:
            logger.error(f"获取市场环境数据失败: {e}", exc_info=True)
            return {
                'sentiment': 0.0,
                'trend': 'neutral',
                'industry_performance': 0.0,
                'market_index_change': 0.0,
            }
    
    def _get_market_data_from_db(self, analysis_date: Optional[str], market_type: str) -> Optional[Dict[str, Any]]:
        """从数据库获取市场分析数据"""
        try:
            import joestock.lib.database as mdb
            
            date_str = analysis_date or date.today().strftime('%Y-%m-%d')
            
            # 查询市场分析结果表（如果存在）
            sql = """
                SELECT sentiment, trend, industry_performance, market_index_change
                FROM market_analysis_summary
                WHERE date = %s AND market_type = %s
                ORDER BY create_time DESC
                LIMIT 1
            """
            result = mdb.query(sql, (date_str, market_type))
            if result:
                return {
                    'sentiment': float(result[0].get('sentiment', 0)),
                    'trend': result[0].get('trend', 'neutral'),
                    'industry_performance': float(result[0].get('industry_performance', 0)),
                    'market_index_change': float(result[0].get('market_index_change', 0)),
                }
        except Exception as e:
            logger.debug(f"从数据库获取市场数据失败（可能表不存在）: {e}")
        return None
    
    def _get_market_data_simple(self, analysis_date: Optional[str], market_type: str) -> Optional[Dict[str, Any]]:
        """简单获取市场数据（通过主要指数）"""
        try:
            import joestock.lib.database as mdb
            
            # 根据市场类型选择主要指数
            index_codes = {
                'A股': ['000001', '399001'],  # 上证指数、深证成指
                '港股': ['HSI'],  # 恒生指数
                '美股': ['SPX', 'DJI'],  # 标普500、道琼斯
            }
            
            codes = index_codes.get(market_type, ['000001'])
            
            # 查询主要指数的涨跌幅
            date_str = analysis_date or date.today().strftime('%Y-%m-%d')
            placeholders = ','.join(['%s'] * len(codes))
            sql = f"""
                SELECT AVG(change_rate) as avg_change
                FROM cn_stock_spot
                WHERE date = %s AND code IN ({placeholders})
            """
            
            result = mdb.query(sql, [date_str] + codes)
            if result and result[0].get('avg_change') is not None:
                avg_change = float(result[0]['avg_change'])
                return {
                    'sentiment': min(1.0, max(-1.0, avg_change / 5.0)),  # 归一化到-1到1
                    'trend': 'bull' if avg_change > 1 else 'bear' if avg_change < -1 else 'neutral',
                    'industry_performance': avg_change / 10.0,  # 归一化
                    'market_index_change': avg_change,
                }
        except Exception as e:
            logger.debug(f"简单获取市场数据失败: {e}")
        return None
    
    def _get_market_data_from_db(self, analysis_date: Optional[str], market_type: str) -> Optional[Dict[str, Any]]:
        """从数据库获取市场分析数据"""
        try:
            import joestock.lib.database as mdb
            
            # 查询市场分析结果表（如果存在）
            sql = """
                SELECT sentiment, trend, industry_performance, market_index_change
                FROM market_analysis_summary
                WHERE date = %s AND market_type = %s
                ORDER BY create_time DESC
                LIMIT 1
            """
            result = mdb.query(sql, (analysis_date or datetime.date.today().strftime('%Y-%m-%d'), market_type))
            if result:
                return {
                    'sentiment': float(result[0].get('sentiment', 0)),
                    'trend': result[0].get('trend', 'neutral'),
                    'industry_performance': float(result[0].get('industry_performance', 0)),
                    'market_index_change': float(result[0].get('market_index_change', 0)),
                }
        except Exception as e:
            logger.debug(f"从数据库获取市场数据失败（可能表不存在）: {e}")
        return None
    
    def _get_market_data_simple(self, analysis_date: Optional[str], market_type: str) -> Optional[Dict[str, Any]]:
        """简单获取市场数据（通过主要指数）"""
        try:
            import joestock.lib.database as mdb
            
            # 根据市场类型选择主要指数
            index_codes = {
                'A股': ['000001', '399001'],  # 上证指数、深证成指
                '港股': ['HSI'],  # 恒生指数
                '美股': ['SPX', 'DJI'],  # 标普500、道琼斯
            }
            
            codes = index_codes.get(market_type, ['000001'])
            
            # 查询主要指数的涨跌幅
            date_str = analysis_date or datetime.date.today().strftime('%Y-%m-%d')
            sql = """
                SELECT AVG(change_rate) as avg_change
                FROM cn_stock_spot
                WHERE date = %s AND code IN ({})
            """.format(','.join(['%s'] * len(codes)))
            
            result = mdb.query(sql, [date_str] + codes)
            if result and result[0].get('avg_change') is not None:
                avg_change = float(result[0]['avg_change'])
                return {
                    'sentiment': min(1.0, max(-1.0, avg_change / 5.0)),  # 归一化到-1到1
                    'trend': 'bull' if avg_change > 1 else 'bear' if avg_change < -1 else 'neutral',
                    'industry_performance': avg_change / 10.0,  # 归一化
                    'market_index_change': avg_change,
                }
        except Exception as e:
            logger.debug(f"简单获取市场数据失败: {e}")
        return None
    
    def get_stock_news(
        self,
        code: str,
        name: str,
        max_news: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取股票新闻（集成新闻分析模块）
        
        Args:
            code: 股票代码
            name: 股票名称
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表，包含 sentiment, relevance 等字段
        """
        try:
            from joestock.tradingagents.dataflows.china_news_utils import get_china_stock_news
            
            # 获取新闻文本
            news_text = get_china_stock_news(code, max_news=max_news)
            
            if not news_text or "❌" in news_text:
                logger.debug(f"未获取到股票 {code} 的新闻")
                return []
            
            # 解析新闻文本并提取情绪
            news_list = self._parse_news_text(news_text, code, name)
            
            logger.info(f"获取到股票 {code} 的 {len(news_list)} 条新闻")
            return news_list
            
        except ImportError:
            logger.warning("新闻模块不可用，跳过新闻分析")
            return []
        except Exception as e:
            logger.error(f"获取股票 {code} 新闻失败: {e}", exc_info=True)
            return []
    
    def _parse_news_text(self, news_text: str, code: str, name: str) -> List[Dict[str, Any]]:
        """解析新闻文本，提取情绪和相关性"""
        news_list = []
        
        try:
            # 简单的新闻解析（可以根据实际格式调整）
            lines = news_text.split('\n')
            current_news = None
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # 检测新闻标题（通常包含日期或特殊标记）
                if any(keyword in line for keyword in ['日期', '时间', '来源', '标题']):
                    if current_news:
                        news_list.append(current_news)
                    current_news = {
                        'title': line,
                        'content': '',
                        'sentiment': 'neutral',
                        'relevance': 0.5,
                        'code': code,
                        'name': name
                    }
                elif current_news:
                    current_news['content'] += line + ' '
                    
                    # 简单情绪分析
                    positive_words = ['涨', '升', '利好', '增长', '盈利', '突破', '上涨']
                    negative_words = ['跌', '降', '利空', '下降', '亏损', '下跌', '风险']
                    
                    if any(word in line for word in positive_words):
                        current_news['sentiment'] = 'positive'
                        current_news['relevance'] = 0.8
                    elif any(word in line for word in negative_words):
                        current_news['sentiment'] = 'negative'
                        current_news['relevance'] = 0.8
                    
                    # 如果包含股票代码或名称，提高相关性
                    if code in line or name in line:
                        current_news['relevance'] = min(1.0, current_news['relevance'] + 0.2)
            
            if current_news:
                news_list.append(current_news)
            
        except Exception as e:
            logger.error(f"解析新闻文本失败: {e}", exc_info=True)
        
        return news_list
    
    def format_recommendations_for_display(
        self,
        recommendations: List[StockScore]
    ) -> List[Dict[str, Any]]:
        """
        格式化推荐结果用于前端显示
        
        Args:
            recommendations: 推荐列表
            
        Returns:
            List[Dict]: 格式化后的推荐列表
        """
        formatted = []
        
        for rec in recommendations:
            # 生成推荐原因
            recommendation_reason = self._generate_recommendation_reason(rec)
            
            formatted.append({
                'code': rec.code,
                'name': rec.name,
                'date': rec.date,
                'total_score': rec.total_score,
                'fundamental_score': rec.fundamental_score,
                'technical_score': rec.technical_score,
                'capital_score': rec.capital_score,
                'news_score': rec.news_score,
                'market_score': rec.market_score,
                'risk_level': rec.risk_level,
                'recommendation': rec.recommendation,
                'recommendation_cn': self._get_recommendation_cn(rec.recommendation),
                'risk_level_cn': self._get_risk_level_cn(rec.risk_level),
                'recommendation_reason': recommendation_reason,
                'details': rec.details,
            })
        
        return formatted
    
    def _generate_recommendation_reason(self, rec: StockScore) -> str:
        """
        生成推荐原因说明
        
        Args:
            rec: 股票评分结果
            
        Returns:
            str: 推荐原因说明
        """
        reasons = []
        details = rec.details
        
        # 基本面原因
        if rec.fundamental_score >= 25:
            reasons.append("基本面优秀")
        elif rec.fundamental_score >= 20:
            reasons.append("基本面良好")
        
        fundamental_details = details.get('fundamental', {})
        if fundamental_details.get('roe', {}).get('score', 0) >= 8:
            reasons.append("ROE较高")
        if fundamental_details.get('pe', {}).get('value') and fundamental_details['pe']['value'] <= 20:
            reasons.append("估值合理")
        
        # 技术面原因
        if rec.technical_score >= 20:
            reasons.append("技术面强势")
        elif rec.technical_score >= 15:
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
        if rec.capital_score >= 12:
            reasons.append("资金面活跃")
        
        # 新闻原因
        if rec.news_score >= 10:
            reasons.append("新闻面积极")
        elif rec.news_score >= 7:
            reasons.append("新闻面良好")
        
        # 市场原因
        if rec.market_score >= 12:
            reasons.append("市场环境有利")
        
        # 如果没有具体原因，使用通用说明
        if not reasons:
            if rec.total_score >= 80:
                reasons.append("综合评分优秀")
            elif rec.total_score >= 70:
                reasons.append("综合评分良好")
            elif rec.total_score >= 60:
                reasons.append("综合评分中等")
            else:
                reasons.append("综合评分一般")
        
        return "；".join(reasons[:5])  # 最多显示5个原因
    
    def _get_recommendation_cn(self, recommendation: str) -> str:
        """获取推荐等级中文"""
        mapping = {
            'strong_buy': '强烈买入',
            'buy': '买入',
            'hold': '持有',
            'sell': '卖出',
            'strong_sell': '强烈卖出',
        }
        return mapping.get(recommendation, recommendation)
    
    def _get_risk_level_cn(self, risk_level: str) -> str:
        """获取风险等级中文"""
        mapping = {
            'low': '低风险',
            'medium': '中风险',
            'high': '高风险',
        }
        return mapping.get(risk_level, risk_level)

