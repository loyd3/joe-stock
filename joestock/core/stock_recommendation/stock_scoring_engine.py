#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票综合评分引擎
整合基本面、技术面、资金面、新闻、市场环境等多维度数据进行评分
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class StockScore:
    """股票评分结果"""
    code: str
    name: str
    date: str
    total_score: float  # 总分 (0-100)
    fundamental_score: float  # 基本面评分 (0-30)
    technical_score: float  # 技术面评分 (0-25)
    capital_score: float  # 资金面评分 (0-15)
    news_score: float  # 新闻评分 (0-15)
    market_score: float  # 市场环境评分 (0-15)
    risk_level: str  # 风险等级: low, medium, high
    recommendation: str  # 推荐等级: strong_buy, buy, hold, sell, strong_sell
    details: Dict[str, Any]  # 详细评分信息


class StockScoringEngine:
    """股票综合评分引擎"""
    
    def __init__(self):
        """初始化评分引擎"""
        # 评分权重配置
        self.weights = {
            'fundamental': 0.30,  # 基本面权重 30%
            'technical': 0.25,    # 技术面权重 25%
            'capital': 0.15,      # 资金面权重 15%
            'news': 0.15,         # 新闻权重 15%
            'market': 0.15,       # 市场环境权重 15%
        }
        
        # 行业PE/PB/ROE标准（用于行业调整）
        self.industry_standards = {
            '银行': {'pe_max': 10, 'pb_max': 1.5, 'roe_min': 10},
            '保险': {'pe_max': 15, 'pb_max': 2.0, 'roe_min': 12},
            '房地产': {'pe_max': 15, 'pb_max': 2.5, 'roe_min': 12},
            '科技': {'pe_max': 50, 'pb_max': 15, 'roe_min': 20},
            '消费': {'pe_max': 30, 'pb_max': 8, 'roe_min': 15},
            '医药': {'pe_max': 40, 'pb_max': 10, 'roe_min': 18},
            '制造业': {'pe_max': 25, 'pb_max': 5, 'roe_min': 15},
            '能源': {'pe_max': 20, 'pb_max': 3, 'roe_min': 12},
            '公用事业': {'pe_max': 20, 'pb_max': 2, 'roe_min': 10},
        }
        
        logger.info("股票评分引擎初始化完成")
    
    def calculate_stock_score(
        self,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]] = None,
        news_data: Optional[List[Dict[str, Any]]] = None,
        market_data: Optional[Dict[str, Any]] = None,
        analysis_date: Optional[str] = None
    ) -> StockScore:
        """
        计算股票综合评分
        
        Args:
            basic_data: 基本数据（来自cn_stock_spot表）
            indicators_data: 技术指标数据（来自cn_stock_indicators表）
            news_data: 新闻数据列表
            market_data: 市场环境数据
            analysis_date: 分析日期
            
        Returns:
            StockScore: 股票评分结果
        """
        code = basic_data.get('code', '')
        name = basic_data.get('name', '')
        date_str = analysis_date or basic_data.get('date', str(date.today()))
        
        logger.info(f"开始计算股票评分: {code} {name}")
        
        # 1. 基本面评分
        fundamental_score, fundamental_details = self._calculate_fundamental_score(basic_data)
        
        # 2. 技术面评分
        technical_score, technical_details = self._calculate_technical_score(
            basic_data, indicators_data
        )
        
        # 3. 资金面评分
        capital_score, capital_details = self._calculate_capital_score(basic_data)
        
        # 4. 新闻评分
        news_score, news_details = self._calculate_news_score(code, name, news_data)
        
        # 5. 市场环境评分
        market_score, market_details = self._calculate_market_score(
            code, name, basic_data, market_data
        )
        
        # 6. 计算总分
        total_score = (
            fundamental_score * self.weights['fundamental'] +
            technical_score * self.weights['technical'] +
            capital_score * self.weights['capital'] +
            news_score * self.weights['news'] +
            market_score * self.weights['market']
        )
        
        # 7. 确定风险等级和推荐等级
        risk_level = self._determine_risk_level(total_score, basic_data, indicators_data)
        recommendation = self._determine_recommendation(total_score, risk_level)
        
        # 8. 构建详细评分信息
        details = {
            'fundamental': fundamental_details,
            'technical': technical_details,
            'capital': capital_details,
            'news': news_details,
            'market': market_details,
            'weights': self.weights,
        }
        
        score = StockScore(
            code=code,
            name=name,
            date=date_str,
            total_score=round(total_score, 2),
            fundamental_score=round(fundamental_score, 2),
            technical_score=round(technical_score, 2),
            capital_score=round(capital_score, 2),
            news_score=round(news_score, 2),
            market_score=round(market_score, 2),
            risk_level=risk_level,
            recommendation=recommendation,
            details=details
        )
        
        logger.info(f"股票评分完成: {code} {name}, 总分: {total_score:.2f}, 推荐: {recommendation}")
        
        return score
    
    def _calculate_fundamental_score(self, basic_data: Dict[str, Any]) -> tuple:
        """计算基本面评分 (0-30分)"""
        score = 0.0
        details = {}
        
        try:
            # 1. 估值指标评分 (10分)
            pe_score = 0.0
            pb_score = 0.0
            
            # PE评分 (5分) - 放宽标准
            pe = basic_data.get('pe9') or basic_data.get('pe')
            if pe and pe > 0:
                if pe <= 20:
                    pe_score = 5.0
                elif pe <= 30:
                    pe_score = 4.5
                elif pe <= 50:
                    pe_score = 4.0
                elif pe <= 80:
                    pe_score = 3.0
                elif pe <= 100:
                    pe_score = 2.0
                else:
                    pe_score = 1.5  # 即使PE很高也给基础分
            details['pe'] = {'value': pe, 'score': pe_score}
            
            # PB评分 (5分) - 放宽标准
            pb = basic_data.get('pb') or basic_data.get('pbnewmrq')
            if pb and pb > 0:
                if pb <= 2:
                    pb_score = 5.0
                elif pb <= 4:
                    pb_score = 4.5
                elif pb <= 6:
                    pb_score = 4.0
                elif pb <= 10:
                    pb_score = 3.0
                elif pb <= 15:
                    pb_score = 2.0
                else:
                    pb_score = 1.5  # 即使PB很高也给基础分
            details['pb'] = {'value': pb, 'score': pb_score}
            
            score += pe_score + pb_score
            
            # 2. 盈利能力评分 (10分) - 放宽标准，给基础分
            roe_score = 2.0  # 基础分，即使没有ROE数据也给基础分
            roe = basic_data.get('roe_weight') or basic_data.get('roe')
            if roe:
                if roe >= 15:
                    roe_score = 10.0
                elif roe >= 10:
                    roe_score = 8.0
                elif roe >= 5:
                    roe_score = 6.0
                elif roe >= 0:
                    roe_score = 4.0
                else:
                    roe_score = 2.0  # 即使ROE为负也给基础分
            details['roe'] = {'value': roe, 'score': roe_score}
            
            score += roe_score
            
            # 3. 财务质量评分 (10分)
            quality_score = 0.0
            
            # 毛利率 (3分) - 放宽标准，给基础分
            gross_margin = basic_data.get('sale_gpr')
            if gross_margin:
                if gross_margin >= 30:
                    quality_score += 3.0
                elif gross_margin >= 20:
                    quality_score += 2.5
                elif gross_margin >= 10:
                    quality_score += 2.0
                elif gross_margin >= 0:
                    quality_score += 1.0
            else:
                quality_score += 0.5  # 没有数据也给基础分
            details['gross_margin'] = {'value': gross_margin, 'score': quality_score}
            
            # 资产负债率 (3分) - 越低越好，放宽标准
            debt_ratio = basic_data.get('debt_asset_ratio')
            if debt_ratio is not None:
                if debt_ratio <= 40:
                    quality_score += 3.0
                elif debt_ratio <= 60:
                    quality_score += 2.5
                elif debt_ratio <= 75:
                    quality_score += 2.0
                elif debt_ratio <= 90:
                    quality_score += 1.5
                else:
                    quality_score += 0.5  # 即使负债率高也给基础分
            else:
                quality_score += 1.0  # 没有数据也给基础分
            details['debt_ratio'] = {'value': debt_ratio, 'score': quality_score - details.get('gross_margin', {}).get('score', 0)}
            
            # 净利润增长率 (4分) - 放宽标准，给基础分
            profit_growth = basic_data.get('netprofit_yoy_ratio')
            if profit_growth is not None:
                if profit_growth >= 20:
                    quality_score += 4.0
                elif profit_growth >= 10:
                    quality_score += 3.0
                elif profit_growth >= 0:
                    quality_score += 2.0
                elif profit_growth >= -10:
                    quality_score += 1.0
                else:
                    quality_score += 0.5  # 即使负增长也给基础分
            else:
                quality_score += 1.0  # 没有数据也给基础分
            details['profit_growth'] = {'value': profit_growth, 'score': quality_score - (details.get('gross_margin', {}).get('score', 0) + details.get('debt_ratio', {}).get('score', 0))}
            
            score += quality_score
            
            # 行业调整
            industry = basic_data.get('industry', '')
            if industry:
                for industry_key, standards in self.industry_standards.items():
                    if industry_key in industry:
                        # 根据行业标准调整PE/PB评分
                        if pe and pe > standards['pe_max']:
                            pe_score = max(0, pe_score - 2.0)
                        if pb and pb > standards['pb_max']:
                            pb_score = max(0, pb_score - 2.0)
                        if roe and roe < standards['roe_min']:
                            roe_score = max(0, roe_score - 2.0)
                        break
            
            # 重新计算总分（考虑行业调整）
            score = pe_score + pb_score + roe_score + quality_score
            
        except Exception as e:
            logger.error(f"计算基本面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-30范围内
        score = max(0, min(30, score))
        details['total'] = score
        
        return score, details
    
    def _calculate_technical_score(
        self,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]]
    ) -> tuple:
        """计算技术面评分 (0-25分)，整合K线形态和策略数据"""
        score = 0.0
        details = {}
        
        try:
            # 1. 趋势指标评分 (10分)
            trend_score = 0.0
            
            # MACD (3分) - 放宽标准，给基础分
            if indicators_data:
                macd = indicators_data.get('macd')
                macds = indicators_data.get('macds')
                macdh = indicators_data.get('macdh')
                if macd and macds and macdh:
                    if macd > macds and macdh > 0:
                        trend_score += 3.0
                    elif macd > macds:
                        trend_score += 2.5
                    elif macdh > 0:
                        trend_score += 2.0
                    else:
                        trend_score += 1.0  # 即使MACD不理想也给基础分
                else:
                    trend_score += 0.5  # 没有MACD数据也给基础分
            else:
                trend_score += 1.0  # 没有指标数据也给基础分
                details['macd'] = {'value': {'macd': macd, 'macds': macds, 'macdh': macdh}, 'score': trend_score}
            
            # KDJ (3分) - 放宽标准，给基础分
            if indicators_data:
                kdj_k = indicators_data.get('kdj_k')
                kdj_d = indicators_data.get('kdj_d')
                kdj_j = indicators_data.get('kdj_j')
                if kdj_k and kdj_d and kdj_j:
                    if kdj_k > kdj_d and kdj_k < 85:
                        trend_score += 3.0
                    elif kdj_k > kdj_d:
                        trend_score += 2.5
                    elif kdj_k < 25:
                        trend_score += 2.0
                    else:
                        trend_score += 1.0  # 即使KDJ不理想也给基础分
                else:
                    trend_score += 0.5  # 没有KDJ数据也给基础分
                details['kdj'] = {'value': {'k': kdj_k, 'd': kdj_d, 'j': kdj_j}, 'score': trend_score - details.get('macd', {}).get('score', 0)}
            
            # RSI (4分) - 放宽标准，给基础分
            if indicators_data:
                rsi = indicators_data.get('rsi')
                if rsi:
                    if 25 <= rsi <= 75:
                        trend_score += 4.0
                    elif 20 <= rsi < 25 or 75 < rsi <= 85:
                        trend_score += 3.0
                    elif 15 <= rsi < 20 or 85 < rsi <= 90:
                        trend_score += 2.0
                    else:
                        trend_score += 1.0  # 即使RSI极端也给基础分
                else:
                    trend_score += 1.0  # 没有RSI数据也给基础分
                details['rsi'] = {'value': rsi, 'score': trend_score - (details.get('macd', {}).get('score', 0) + details.get('kdj', {}).get('score', 0))}
            
            score += min(trend_score, 10.0)
            
            # 1.5. K线形态评分（额外加分，最多5分）
            kline_bonus = 0.0
            # 看涨形态
            bullish_patterns = ['morning_star', 'hammer', 'engulfing_pattern', 'piercing_pattern', 
                              'three_white_soldiers', 'abandoned_baby']
            # 看跌形态
            bearish_patterns = ['evening_star', 'hanging_man', 'shooting_star', 'dark_cloud_cover',
                              'three_black_crows', 'evening_doji_star']
            
            for pattern in bullish_patterns:
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_bonus += 1.0
                    break  # 只计算第一个匹配的形态
            
            for pattern in bearish_patterns:
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_bonus -= 1.0
                    break
            
            # 策略匹配加分（最多3分）
            strategy_bonus = 0.0
            strategy_matches = basic_data.get('strategy_matches', [])
            if strategy_matches:
                strategy_bonus = min(3.0, len(strategy_matches) * 0.5)  # 每个策略0.5分，最多3分
            
            score += min(kline_bonus + strategy_bonus, 5.0)
            details['kline_patterns'] = {'value': kline_bonus, 'score': kline_bonus}
            details['strategy_matches'] = {'value': strategy_matches, 'score': strategy_bonus}
            
            # 2. 价格趋势评分 (8分)
            price_score = 0.0
            
            # 涨跌幅 (4分) - 放宽标准，给基础分
            change_rate = basic_data.get('change_rate', 0)
            if change_rate > 0:
                if change_rate >= 3:
                    price_score += 4.0
                elif change_rate >= 1:
                    price_score += 3.0
                elif change_rate >= 0.5:
                    price_score += 2.5
                else:
                    price_score += 2.0  # 即使涨幅很小也给分
            elif change_rate >= -3:
                price_score += 1.0  # 小幅下跌也给基础分
            elif change_rate >= -5:
                price_score += 0.5  # 中等下跌给少量分
            # 大幅下跌（<-5%）才扣分
            details['change_rate'] = {'value': change_rate, 'score': price_score}
            
            # 60日涨跌幅 (4分) - 放宽标准，给基础分
            speed_60d = basic_data.get('speed_increase_60')
            if speed_60d:
                if speed_60d >= 15:
                    price_score += 4.0
                elif speed_60d >= 5:
                    price_score += 3.5
                elif speed_60d >= 0:
                    price_score += 3.0
                elif speed_60d >= -5:
                    price_score += 2.0
                elif speed_60d >= -15:
                    price_score += 1.0
                else:
                    price_score += 0.5  # 即使大幅下跌也给基础分
            else:
                price_score += 1.0  # 没有数据也给基础分
            details['speed_60d'] = {'value': speed_60d, 'score': price_score - details.get('change_rate', {}).get('score', 0)}
            
            score += min(price_score, 8.0)
            
            # 3. 成交量评分 (7分)
            volume_score = 0.0
            
            # 量比 (4分) - 放宽标准，给基础分
            volume_ratio = basic_data.get('volume_ratio')
            if volume_ratio:
                if 1.0 <= volume_ratio <= 4:
                    volume_score += 4.0
                elif 0.8 <= volume_ratio < 1.0 or 4 < volume_ratio <= 6:
                    volume_score += 3.5
                elif volume_ratio > 6:
                    volume_score += 3.0
                elif volume_ratio >= 0.5:
                    volume_score += 2.0
                else:
                    volume_score += 1.0  # 即使量比很低也给基础分
            else:
                volume_score += 1.5  # 没有数据也给基础分
            details['volume_ratio'] = {'value': volume_ratio, 'score': volume_score}
            
            # 换手率 (3分) - 放宽标准，给基础分
            turnover = basic_data.get('turnoverrate')
            if turnover:
                if 2 <= turnover <= 12:
                    volume_score += 3.0
                elif 1 <= turnover < 2 or 12 < turnover <= 25:
                    volume_score += 2.5
                elif turnover > 25:
                    volume_score += 2.0
                elif turnover >= 0.5:
                    volume_score += 1.5
                else:
                    volume_score += 1.0  # 即使换手率很低也给基础分
            else:
                volume_score += 1.0  # 没有数据也给基础分
            details['turnover'] = {'value': turnover, 'score': volume_score - details.get('volume_ratio', {}).get('score', 0)}
            
            score += min(volume_score, 7.0)
            
        except Exception as e:
            logger.error(f"计算技术面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-25范围内（基础分20分 + K线形态和策略加分最多5分）
        score = max(0, min(25, score))
        details['total'] = score
        
        return score, details
    
    def _calculate_capital_score(self, basic_data: Dict[str, Any]) -> tuple:
        """计算资金面评分 (0-15分)"""
        score = 0.0
        details = {}
        
        try:
            # 1. 成交额评分 (8分) - 放宽标准，给基础分
            amount_score = 2.0  # 基础分
            deal_amount = basic_data.get('deal_amount') or basic_data.get('amount')
            if deal_amount:
                # 成交额越大，流动性越好
                if deal_amount >= 5_0000_0000:  # 5亿
                    amount_score = 8.0
                elif deal_amount >= 1_0000_0000:  # 1亿
                    amount_score = 7.0
                elif deal_amount >= 5000_0000:  # 5000万
                    amount_score = 6.0
                elif deal_amount >= 2000_0000:  # 2000万
                    amount_score = 4.0
                elif deal_amount >= 1000_0000:  # 1000万
                    amount_score = 3.0
                else:
                    amount_score = 2.0  # 即使成交额很小也给基础分
            # 没有数据时使用基础分
            details['deal_amount'] = {'value': deal_amount, 'score': amount_score}
            
            score += amount_score
            
            # 2. 市值评分 (7分) - 放宽标准，给基础分
            market_cap_score = 3.0  # 基础分
            total_mv = basic_data.get('total_market_cap') or basic_data.get('total_mv')
            if total_mv:
                # 中等市值（50-500亿）通常更稳定
                if 50_0000_0000 <= total_mv <= 500_0000_0000:  # 50-500亿
                    market_cap_score = 7.0
                elif 20_0000_0000 <= total_mv < 50_0000_0000 or 500_0000_0000 < total_mv <= 1000_0000_0000:
                    market_cap_score = 6.5
                elif total_mv > 1000_0000_0000:  # 1000亿以上
                    market_cap_score = 6.0
                elif 10_0000_0000 <= total_mv < 20_0000_0000:
                    market_cap_score = 5.0
                elif 5_0000_0000 <= total_mv < 10_0000_0000:
                    market_cap_score = 4.0
                else:
                    market_cap_score = 3.0  # 即使市值很小也给基础分
            # 没有数据时使用基础分
            details['market_cap'] = {'value': total_mv, 'score': market_cap_score}
            
            score += market_cap_score
            
        except Exception as e:
            logger.error(f"计算资金面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-15范围内
        score = max(0, min(15, score))
        details['total'] = score
        
        return score, details
    
    def _calculate_news_score(
        self,
        code: str,
        name: str,
        news_data: Optional[List[Dict[str, Any]]]
    ) -> tuple:
        """计算新闻评分 (0-15分) - 放宽标准，无新闻也给基础分"""
        score = 5.0  # 基础分，即使没有新闻也给基础分
        details = {}
        
        try:
            if not news_data:
                details['message'] = '无新闻数据，给予基础分'
                return score, details
            
            # 分析新闻情绪
            positive_count = 0
            negative_count = 0
            neutral_count = 0
            total_relevance = 0.0
            
            for news in news_data:
                sentiment = news.get('sentiment', 'neutral')
                relevance = news.get('relevance', 0.5)
                
                if sentiment == 'positive':
                    positive_count += 1
                elif sentiment == 'negative':
                    negative_count += 1
                else:
                    neutral_count += 1
                
                total_relevance += relevance
            
            total_news = len(news_data)
            if total_news > 0:
                # 正面新闻占比 (10分) - 在基础分上增加
                positive_ratio = positive_count / total_news
                if positive_ratio >= 0.6:
                    score += 5.0
                elif positive_ratio >= 0.4:
                    score += 4.0
                elif positive_ratio >= 0.2:
                    score += 3.0
                elif positive_ratio >= 0.1:
                    score += 2.0
                else:
                    score += 1.0  # 即使没有正面新闻也加分
                
                # 负面新闻占比 (扣分) - 减少扣分力度
                negative_ratio = negative_count / total_news
                if negative_ratio >= 0.7:
                    score -= 3.0  # 减少扣分
                elif negative_ratio >= 0.5:
                    score -= 2.0
                elif negative_ratio >= 0.3:
                    score -= 1.0
                # 负面新闻占比低于30%不扣分
                
                # 新闻相关性 (5分)
                avg_relevance = total_relevance / total_news
                score += avg_relevance * 5.0
                
                details['positive_count'] = positive_count
                details['negative_count'] = negative_count
                details['neutral_count'] = neutral_count
                details['avg_relevance'] = avg_relevance
                details['total_news'] = total_news
            
        except Exception as e:
            logger.error(f"计算新闻评分失败: {e}", exc_info=True)
        
        # 确保分数在0-15范围内
        score = max(0, min(15, score))
        details['total'] = score
        
        return score, details
    
    def _calculate_market_score(
        self,
        code: str,
        name: str,
        basic_data: Dict[str, Any],
        market_data: Optional[Dict[str, Any]]
    ) -> tuple:
        """计算市场环境评分 (0-15分)"""
        score = 7.5  # 基础分（中性市场）
        details = {}
        
        try:
            if market_data:
                # 市场整体情绪 (5分)
                market_sentiment = market_data.get('sentiment', 0)
                if market_sentiment > 0.3:
                    score += 5.0
                elif market_sentiment > 0.1:
                    score += 3.0
                elif market_sentiment < -0.3:
                    score -= 5.0
                elif market_sentiment < -0.1:
                    score -= 3.0
                
                details['market_sentiment'] = market_sentiment
                
                # 行业表现 (5分)
                industry_performance = market_data.get('industry_performance', 0)
                if industry_performance > 0.1:
                    score += 5.0
                elif industry_performance > 0:
                    score += 3.0
                elif industry_performance < -0.1:
                    score -= 5.0
                elif industry_performance < 0:
                    score -= 3.0
                
                details['industry_performance'] = industry_performance
                
                # 市场趋势 (5分)
                market_trend = market_data.get('trend', 'neutral')
                if market_trend == 'bull':
                    score += 5.0
                elif market_trend == 'bear':
                    score -= 5.0
                
                details['market_trend'] = market_trend
            else:
                details['message'] = '无市场环境数据，使用默认中性评分'
        
        except Exception as e:
            logger.error(f"计算市场环境评分失败: {e}", exc_info=True)
        
        # 确保分数在0-15范围内
        score = max(0, min(15, score))
        details['total'] = score
        
        return score, details
    
    def _determine_risk_level(
        self,
        total_score: float,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]]
    ) -> str:
        """确定风险等级"""
        risk_factors = 0
        
        # 1. 评分低
        if total_score < 50:
            risk_factors += 1
        
        # 2. 高波动
        amplitude = basic_data.get('amplitude', 0)
        if amplitude > 10:
            risk_factors += 1
        
        # 3. 高换手率（可能过度炒作）
        turnover = basic_data.get('turnoverrate', 0)
        if turnover > 20:
            risk_factors += 1
        
        # 4. 高负债率
        debt_ratio = basic_data.get('debt_asset_ratio', 0)
        if debt_ratio > 70:
            risk_factors += 1
        
        # 5. 技术指标超买
        if indicators_data:
            rsi = indicators_data.get('rsi', 50)
            if rsi > 80:
                risk_factors += 1
        
        # 放宽风险等级判断标准
        if risk_factors >= 4:  # 从3提高到4
            return 'high'
        elif risk_factors >= 3:  # 从2提高到3
            return 'medium'
        else:
            return 'low'
    
    def _determine_recommendation(self, total_score: float, risk_level: str) -> str:
        """确定推荐等级（放宽标准，让更多股票能进入推荐）"""
        # 根据总分和风险等级确定推荐（降低阈值）
        if total_score >= 70 and risk_level == 'low':
            return 'strong_buy'
        elif total_score >= 60 and risk_level in ['low', 'medium']:
            return 'buy'
        elif total_score >= 50:
            return 'hold'
        elif total_score >= 40:
            return 'sell'
        else:
            return 'strong_sell'

