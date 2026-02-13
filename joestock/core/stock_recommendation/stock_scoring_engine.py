#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票综合评分引擎
整合基本面、技术面、资金面、新闻、市场环境等多维度数据进行评分

1. 在项目中的用途
它是整个股票推荐系统的“大脑”，主要职能包括：
- 量化评估：将复杂的股票指标（基本面、技术面、资金面等）转化为 0-100 的直观分数。
- 风险分级：识别高估值风险，对潜在“陷阱”股票进行减分，并划分风险等级（低、中、高）。
- 决策支持：为 stock_recommendation_service.py 提供核心评分数据，决定哪些股票进入推荐名单。

2. 核心算法分析
该引擎采用多维度加权评分模型，结合了动态权重和向量化计算技术：

A. 多维度评分体系
评分满分为 100 分，初始权重分配如下（会根据市场环境动态调整）：
- 技术面 (40分)：涵盖趋势指标（MACD、KDJ、RSI）、形态分析（布林带、均线系统）及量价关系（OBV、VR）。
- 基本面 (25分)：分析估值（PE、PB）、盈利能力（ROE）及财务质量（毛利、资产负债率、增长率）。
- 市场面 (25分)：结合宏观趋势、行业标准及新闻情绪。
- 资金面 (10分)：追踪资金流入流出情况。

B. 关键技术特性
- 动态权重调整 (_calculate_dynamic_weights)：根据行情（牛市/熊市/高波动）动态调整各维度权重。
- NumPy 向量化加速 (_calculate_score_from_thresholds)：使用 np.digitize 实现高效阈值区间匹配，极大提升批量计算效率。
- 高估风险评估与惩罚 (_assess_overvaluation_risk)：遵循“宁愿错过也不要被套”原则，对风险股票进行阶梯式扣分。
- 行业基准校准：针对不同行业设定差异化的 PE/PB/ROE 标准。
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

logger = logging.getLogger(__name__)


@dataclass
class StockScore:
    """股票评分结果"""
    code: str
    name: str
    date: str
    total_score: float  # 总分 (0-100)
    fundamental_score: float  # 基本面评分 (0-25)
    technical_score: float  # 技术面评分 (0-40)
    capital_score: float  # 资金面评分 (0-10)
    news_score: float  # 新闻评分 (0-10)
    market_score: float  # 市场环境评分 (0-25)
    risk_level: str  # 风险等级: low, medium, high
    recommendation: str  # 推荐建议: strong_buy, buy, hold, sell, strong_sell
    details: Dict[str, Any]  # 详细评分信息


class StockScoringEngine:
    """股票综合评分引擎"""
    
    def __init__(self):
        """初始化评分引擎"""
        # 优化后的评分权重配置
        # 总分限制在100分
        # 技术面：40分 (强调技术形态和技术指标)
        # 基本面：25分
        # 市场面：25分 (结合政策、新闻和市场走势)
        # 资金面：10分
        self.weights = {
            'technical': 1.0,     # 技术面权重 (40分满分)
            'fundamental': 1.0,   # 基本面权重 (25分满分)
            'market': 1.0,        # 市场面权重 (25分满分)
            'capital': 1.0,       # 资金面权重 (10分满分)
        }
        
        # 动态权重调整配置 (新增)
        self.dynamic_weight_config = {
            'market_bull': {'technical': 1.2, 'fundamental': 1.0, 'market': 0.8, 'capital': 1.0},
            'market_bear': {'technical': 0.8, 'fundamental': 1.2, 'market': 1.0, 'capital': 1.0},
            'high_volatility': {'technical': 1.1, 'fundamental': 0.9, 'market': 1.0, 'capital': 1.0}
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
    
    @staticmethod
    def _format_score(score: float, decimals: int = 2) -> float:
        """
        格式化分数，确保至少保留指定的小数位数，并处理精度问题
        
        Args:
            score: 原始分数
            decimals: 保留的小数位数（默认2位）
            
        Returns:
            float: 格式化后的分数
        """
        try:
            # 使用 Decimal 处理精度问题，避免浮点数误差
            decimal_score = Decimal(str(score))
            # 四舍五入到指定小数位
            if decimals == 2:
                quantize_value = Decimal('0.01')
            else:
                quantize_value = Decimal('0.' + '0' * (decimals - 1) + '1')
            
            rounded = decimal_score.quantize(quantize_value, rounding=ROUND_HALF_UP)
            return float(rounded)
        except (ValueError, TypeError):
            # 如果转换失败，使用 round 函数
            return round(float(score or 0), decimals)
    
    def _calculate_dynamic_weights(self, market_data: Optional[Dict[str, Any]], basic_data: Dict[str, Any]) -> Dict[str, float]:
        """
        根据市场环境动态调整各维度权重
        
        算法逻辑：
        1. 趋势敏感：牛市放大技术面权重（1.2x），追求上涨弹性；熊市放大基本面权重（1.2x），强调安全边际。
        2. 波动敏感：当个股振幅 > 5% 时，视为高波动状态，此时强化技术形态参考，减少噪音干扰。
        3. 归一化处理：最后将权重重新映射，确保四个维度的权重比例之和维持在初始的 4.0 基准。
        """
        weights = self.weights.copy()
        if not market_data:
            return weights
            
        market_trend = market_data.get('trend', 'neutral')
        amplitude = basic_data.get('amplitude', 0)
        
        # 1. 牛市增加技术面权重，熊市增加基本面权重
        if market_trend == 'bull':
            config = self.dynamic_weight_config['market_bull']
            for k, v in config.items():
                weights[k] *= v
        elif market_trend == 'bear':
            config = self.dynamic_weight_config['market_bear']
            for k, v in config.items():
                weights[k] *= v
                
        # 2. 高波动时期适当增加技术形态参考，减少基本面干扰
        if amplitude > 5:
            config = self.dynamic_weight_config['high_volatility']
            for k, v in config.items():
                weights[k] *= v
                
        # 归一化权重，确保总和比例大致维持
        total = sum(weights.values())
        if total > 0:
            for k in weights:
                weights[k] = (weights[k] / total) * 4.0 # 维持初始 1.0 * 4 的比例
                
        return weights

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
        # 确保日期格式为 'YYYY-MM-DD'
        if analysis_date:
            date_str = analysis_date
        elif basic_data.get('date'):
            date_str = basic_data.get('date')
            # 如果是 datetime 对象，转换为字符串
            if isinstance(date_str, (datetime, date)):
                date_str = date_str.strftime('%Y-%m-%d')
        else:
            date_str = date.today().strftime('%Y-%m-%d')
        
        logger.info(f"开始计算股票评分: {code} {name}")
        
        # 0. 计算动态权重
        current_weights = self._calculate_dynamic_weights(market_data, basic_data)
        
        # 1. 基本面评分 (25分)
        fundamental_score, fundamental_details = self._calculate_fundamental_score(basic_data)
        fundamental_score *= current_weights['fundamental']
        
        # 2. 技术面评分 (40分)
        technical_score, technical_details = self._calculate_technical_score(
            basic_data, indicators_data, market_data
        )
        technical_score *= current_weights['technical']
        
        # 3. 资金面评分 (10分)
        capital_score, capital_details = self._calculate_capital_score(basic_data)
        capital_score *= current_weights['capital']
        
        # 4. 市场环境评分 (25分，包含政策、新闻和市场走势)
        market_score, market_details = self._calculate_market_score(
            code, name, basic_data, market_data, news_data
        )
        market_score *= current_weights['market']
        
        # 5. 计算总分
        # 各维度分数：基本面(0-25) + 技术面(0-40) + 资金面(0-10) + 市场(0-25) = 总分(0-100)
        # 使用 Decimal 进行精确计算，避免浮点数精度问题
        total_score = float(
            Decimal(str(fundamental_score)) +
            Decimal(str(technical_score)) +
            Decimal(str(capital_score)) +
            Decimal(str(market_score))
        )
        
        # 确保总分不超过100
        total_score = min(100.0, total_score)
        
        # 格式化所有分数，确保至少保留两位小数（先格式化，用于高估风险评估）
        fundamental_score = self._format_score(fundamental_score, 2)
        technical_score = self._format_score(technical_score, 2)
        capital_score = self._format_score(capital_score, 2)
        market_score = self._format_score(market_score, 2)
        total_score = self._format_score(total_score, 2)
        
        # 记录动态权重信息到详情中
        details_weights = {k: self._format_score(v, 2) for k, v in current_weights.items()}
        
        # 6. 评估高估风险（使用格式化后的分数）
        overvaluation_risk = self._assess_overvaluation_risk(
            total_score=total_score,
            basic_data=basic_data,
            indicators_data=indicators_data,
            market_data=market_data,
            fundamental_score=fundamental_score,
            technical_score=technical_score,
            market_score=market_score
        )
        
        # 7. 根据高估风险调整总分（高风险降低评分，秉承"宁愿错过也不要被套"原则）
        risk_level_ov = overvaluation_risk.get('risk_level', 'low')
        risk_score_ov = overvaluation_risk.get('risk_score', 0.0)
        original_total_score = total_score
        
        # 优化扣分机制：降低扣分力度，避免过度惩罚正常股票
        # 同时考虑总分高低，高分股票扣分比例适当降低
        if risk_level_ov == 'high' and risk_score_ov >= 35:
            # 高风险：降低总分，但扣分力度降低
            # 风险分数越高，降分越多，最高可降20分（从30分降低）
            # 公式：降分 = min(20, risk_score * 0.4)（从0.6降低到0.4）
            # 如果原分较高（>=70），扣分比例再降低20%
            base_penalty = min(20.0, risk_score_ov * 0.4)
            if original_total_score >= 70:
                penalty = base_penalty * 0.8  # 高分股票扣分减少20%
            else:
                penalty = base_penalty
            total_score = max(0.0, total_score - penalty)
            logger.info(f"高风险降分: {code} {name}, 原分: {original_total_score:.2f}, 风险分: {risk_score_ov:.2f}, 降分: {penalty:.2f}, 最终分: {total_score:.2f}")
        elif risk_level_ov == 'medium' and risk_score_ov >= 20:
            # 中风险：中等降低总分，扣分力度降低
            # 风险分数越高，降分越多，最高可降10分（从15分降低）
            # 公式：降分 = min(10, (risk_score - 20) * 0.4)（从0.5降低到0.4）
            # 如果原分较高（>=70），扣分比例再降低20%
            base_penalty = min(10.0, (risk_score_ov - 20) * 0.4)
            if original_total_score >= 70:
                penalty = base_penalty * 0.8  # 高分股票扣分减少20%
            else:
                penalty = base_penalty
            total_score = max(0.0, total_score - penalty)
            logger.info(f"中风险降分: {code} {name}, 原分: {original_total_score:.2f}, 风险分: {risk_score_ov:.2f}, 降分: {penalty:.2f}, 最终分: {total_score:.2f}")
        elif risk_level_ov == 'low_medium' and risk_score_ov >= 10:
            # 低中风险：轻微降低总分，扣分力度降低
            # 风险分数越高，降分越多，最高可降5分（从8分降低）
            # 公式：降分 = min(5, (risk_score - 10) * 0.3)（从0.4降低到0.3）
            base_penalty = min(5.0, (risk_score_ov - 10) * 0.3)
            if original_total_score >= 70:
                penalty = base_penalty * 0.8  # 高分股票扣分减少20%
            else:
                penalty = base_penalty
            total_score = max(0.0, total_score - penalty)
            logger.info(f"低中风险降分: {code} {name}, 原分: {original_total_score:.2f}, 风险分: {risk_score_ov:.2f}, 降分: {penalty:.2f}, 最终分: {total_score:.2f}")
        
        # 格式化调整后的总分
        total_score = self._format_score(total_score, 2)
        
        # 8. 确定风险等级和推荐建议
        risk_level = self._determine_risk_level(total_score, basic_data, indicators_data)
        recommendation = self._determine_recommendation(total_score, risk_level, overvaluation_risk)
        
        # 9. 构建详细评分信息
        details = {
            'basic_data': basic_data,  # 包含成交额、涨跌幅等原始数据
            'fundamental': fundamental_details,
            'technical': technical_details,
            'capital': capital_details,
            'market': market_details,
            'weights': details_weights,
            'overvaluation_risk': overvaluation_risk,
            'recommendation': recommendation,
            'score_adjustment': {
                'original_score': original_total_score,
                'penalty': original_total_score - total_score,
                'final_score': total_score,
                'risk_level': risk_level_ov,
                'risk_score': risk_score_ov
            }
        }
        
        score = StockScore(
            code=code,
            name=name,
            date=date_str,
            total_score=total_score,
            fundamental_score=fundamental_score,
            technical_score=technical_score,
            capital_score=capital_score,
            news_score=0.0,
            market_score=market_score,
            risk_level=risk_level,
            recommendation=recommendation,
            details=details
        )
        
        if original_total_score != total_score:
            logger.info(f"股票评分完成: {code} {name}, 原分: {original_total_score:.2f}, 降分: {original_total_score - total_score:.2f}, 最终分: {total_score:.2f}, 风险等级: {risk_level}, 高估风险: {risk_level_ov}({risk_score_ov:.2f}分)")
        else:
            logger.info(f"股票评分完成: {code} {name}, 总分: {total_score:.2f}, 风险等级: {risk_level}")
        
        return score
    
    @staticmethod
    def _calculate_score_from_thresholds(value: Optional[float], thresholds: List[float], scores: List[float], ascending: bool = True) -> float:
        """
        通用阈值评分函数，使用 NumPy 提升效率
        
        Args:
            value: 待评分数值
            thresholds: 阈值列表（需有序）
            scores: 对应的分值列表（长度应为 len(thresholds) + 1）
            ascending: 阈值是否为升序
        """
        if value is None:
            return scores[0] if scores else 0.0
            
        try:
            val = float(value)
            # 使用 np.digitize 快速定位区间
            idx = np.digitize([val], thresholds, right=True)[0]
            
            # 如果是降序，调整索引
            if not ascending:
                idx = len(thresholds) - idx
                
            if idx < len(scores):
                return scores[idx]
            return scores[-1]
        except (ValueError, TypeError, IndexError):
            return scores[0] if scores else 0.0

    @staticmethod
    def _calculate_macd_score(indicators_data: Optional[Dict[str, Any]]) -> float:
        """计算 MACD 评分"""
        if not indicators_data:
            return 0.5
        macd = indicators_data.get('macd')
        macds = indicators_data.get('macds')
        macdh = indicators_data.get('macdh')
        if macd is None or macds is None or macdh is None:
            return 0.5
        if macd > macds and macdh > 0: return 5.0
        if macd > macds: return 3.5
        if macdh > 0: return 3.0
        if macd < macds and macdh < 0: return 0.5
        return 1.5

    @staticmethod
    def _calculate_kdj_score(indicators_data: Optional[Dict[str, Any]]) -> float:
        """计算 KDJ 评分"""
        if not indicators_data:
            return 0.5
        k = indicators_data.get('kdj_k')
        d = indicators_data.get('kdj_d')
        j = indicators_data.get('kdj_j')
        if k is None or d is None or j is None:
            return 0.5
        if k > d:
            if 20 <= k <= 80: return 5.0
            if 80 < k <= 90: return 3.5
            if 10 <= k < 20: return 4.0
            return 2.0
        if k < 20: return 3.0
        if k < d: return 0.5
        if k > 80: return 1.5
        return 2.0

    def calculate_stock_scores_batch(
        self,
        stocks_data: List[Dict[str, Any]],
        indicators_data: Optional[Dict[str, Dict[str, Any]]] = None,
        news_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        market_data: Optional[Dict[str, Any]] = None,
        analysis_date: Optional[str] = None
    ) -> List[StockScore]:
        """
        批量计算股票评分，利用并行化和局部向量化提升效率
        """
        # 如果数据量较小，直接循环
        if len(stocks_data) < 10:
            return [
                self.calculate_stock_score(
                    stock, 
                    indicators_data.get(stock.get('code')) if indicators_data else None,
                    news_data.get(stock.get('code')) if news_data else None,
                    market_data,
                    analysis_date
                )
                for stock in stocks_data
            ]
            
        results = []
        for stock in stocks_data:
            code = stock.get('code')
            results.append(
                self.calculate_stock_score(
                    stock,
                    indicators_data.get(code) if indicators_data else None,
                    news_data.get(code) if news_data else None,
                    market_data,
                    analysis_date
                )
            )
        return results

    def _calculate_fundamental_score(self, basic_data: Dict[str, Any]) -> tuple:
        """
        计算基本面评分 (0-25分)
        
        算法逻辑：
        1. 估值维度 (10分)：通过 PE (市盈率) 和 PB (市净率) 评估，采用 np.digitize 阶梯评分，低估值获高分。
        2. 盈利能力 (10分)：核心指标为 ROE (净资产收益率)，通常 >15% 为优秀。
        3. 财务质量 (10分)：
           - 毛利率 (3分)：体现产品竞争力。
           - 资产负债率 (3分)：评估财务杠杆风险，40%-60% 为健康区间。
           - 增长率 (4分)：涵盖利润增长和营收增长。
           - 基础分析 (2分)：EPS 和 BVPS 的绝对值贡献。
        4. 行业校准：针对银行、科技等不同行业，应用特定的 PE/PB 阈值进行分数微调。
        """
        score = 0.0
        details = {}
        
        try:
            # 1. 估值指标评分 (10分)
            pe = basic_data.get('pe9') or basic_data.get('pe')
            pe_score = self._calculate_score_from_thresholds(
                pe, [20, 30, 50, 80, 100], [5.0, 4.5, 4.0, 3.0, 2.0, 1.5], ascending=True
            )
            details['pe'] = {'value': pe, 'score': pe_score}
            
            pb = basic_data.get('pb') or basic_data.get('pbnewmrq')
            pb_score = self._calculate_score_from_thresholds(
                pb, [2, 4, 6, 10, 15], [5.0, 4.5, 4.0, 3.0, 2.0, 1.5], ascending=True
            )
            details['pb'] = {'value': pb, 'score': pb_score}
            
            # 2. 盈利能力评分 (10分)
            roe = basic_data.get('roe_weight') or basic_data.get('roe')
            roe_score = self._calculate_score_from_thresholds(
                roe, [0, 5, 10, 15], [2.0, 4.0, 6.0, 8.0, 10.0], ascending=True
            )
            details['roe'] = {'value': roe, 'score': roe_score}
            
            # 3. 财务质量评分 (10分)
            quality_details = {}
            
            # 毛利率 (3分)
            gross_margin = basic_data.get('sale_gpr')
            gm_score = self._calculate_score_from_thresholds(
                gross_margin, [0, 10, 20, 30], [0.5, 1.0, 2.0, 2.5, 3.0], ascending=True
            )
            quality_details['gross_margin'] = {'value': gross_margin, 'score': gm_score}
            
            # 资产负债率 (3分)
            debt_ratio = basic_data.get('debt_asset_ratio')
            dr_score = self._calculate_score_from_thresholds(
                debt_ratio, [40, 60, 75, 90], [3.0, 2.5, 2.0, 1.5, 0.5], ascending=True
            )
            quality_details['debt_ratio'] = {'value': debt_ratio, 'score': dr_score}
            
            # 净利润增长率 (2分)
            profit_growth = basic_data.get('netprofit_yoy_ratio')
            pg_score = self._calculate_score_from_thresholds(
                profit_growth, [-10, 0, 10, 20], [1.0, 1.2, 1.5, 1.8, 2.0], ascending=True
            )
            quality_details['profit_growth'] = {'value': profit_growth, 'score': pg_score}
            
            # 营收增长率 (2分)
            revenue_growth = basic_data.get('toi_yoy_ratio')
            rg_score = self._calculate_score_from_thresholds(
                revenue_growth, [-10, 0, 10, 20], [0.5, 0.8, 1.0, 1.5, 2.0], ascending=True
            )
            quality_details['revenue_growth'] = {'value': revenue_growth, 'score': rg_score}
            
            # EPS每股收益分析 (1分)
            eps = basic_data.get('basic_eps')
            eps_score = self._calculate_score_from_thresholds(
                eps, [0, 0.1, 0.5, 1.0], [0.2, 0.4, 0.6, 0.8, 1.0], ascending=True
            )
            quality_details['eps'] = {'value': eps, 'score': eps_score}
            
            # BVPS每股净资产分析 (1分)
            bvps = basic_data.get('bvps')
            bvps_score = self._calculate_score_from_thresholds(
                bvps, [0, 1.0, 3.0, 5.0], [0.2, 0.4, 0.6, 0.8, 1.0], ascending=True
            )
            quality_details['bvps'] = {'value': bvps, 'score': bvps_score}
            
            quality_score = gm_score + dr_score + pg_score + rg_score + eps_score + bvps_score
            details.update(quality_details)
            
            # 行业调整
            industry = basic_data.get('industry', '')
            if industry:
                for industry_key, standards in self.industry_standards.items():
                    if industry_key in industry:
                        if pe and pe > standards['pe_max']:
                            pe_score = max(0, pe_score - 2.0)
                        if pb and pb > standards['pb_max']:
                            pb_score = max(0, pb_score - 2.0)
                        if roe and roe < standards['roe_min']:
                            roe_score = max(0, roe_score - 2.0)
                        break
            
            score = pe_score + pb_score + roe_score + quality_score
            
        except Exception as e:
            logger.error(f"计算基本面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-25范围内
        score = max(0, min(25, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_technical_score(
        self,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]] = None,
        market_data: Optional[Dict[str, Any]] = None
    ) -> tuple:
        """
        计算技术面评分 (0-40分)
        
        算法逻辑：
        1. 核心形态与策略 (22分)：重点分析 K 线形态 (14分) 和策略匹配度 (8分)，占比超过 50%。
        2. 交易信号 (4分)：基于买入/卖出信号及连续天数奖惩。
        3. 趋势指标 (8分)：整合 MACD、KDJ、RSI 等标准技术指标。
        4. 趋势强度与扩展指标 (15分)：包含均线多头排列、BOLL 通道、CCI、ADX 等多周期强度分析。
        5. 量价能量 (2分)：评估资金推动力（OBV、VR 等）。
        6. 动态限制：最终技术面总分限制在 40 分上限。
        """
        score = 0.0
        details = {}
        
        try:
            # 1. 技术形态和策略评分（核心部分，22分：K线形态14分 + 策略8分）
            pattern_strategy_score = 0.0
            
            # 1.1 K线形态评分（14分，提升权重，纳入更多形态）
            kline_score = 0.0
            pattern_details = {}
            
            # 强烈看涨形态（高分）
            strong_bullish_patterns = {
                'three_white_soldiers': 5.0,      # 三白兵（强烈看涨）
                'morning_star': 4.5,              # 晨星（看涨）
                'morning_doji_star': 4.0,         # 晨星十字（看涨）
                'engulfing_pattern': 4.5,         # 吞没形态（看涨）
                'abandoned_baby': 4.0,            # 弃婴形态（看涨）
            }
            
            # 中等看涨形态
            moderate_bullish_patterns = {
                'piercing_pattern': 3.0,          # 刺透形态（看涨）
                'hammer': 3.0,                    # 锤子线（看涨）
                'inverted_hammer': 2.5,           # 倒锤子线（看涨）
                'dragonfly_doji': 2.5,            # 蜻蜓十字（看涨）
                'three_inside_up_down': 2.5,     # 三内升（看涨）
                'three_outside_up_down': 2.5,     # 三外升（看涨）
                'breakaway': 2.5,                 # 脱离形态（看涨）
                'ladder_bottom': 2.5,             # 梯底形态（看涨）
                'matching_low': 2.0,              # 匹配低点（看涨）
                'homing_pigeon': 2.0,             # 家鸽形态（看涨）
                'concealing_baby_swallow': 2.0,   # 隐藏婴儿燕子（看涨）
            }
            
            # 轻微看涨形态
            weak_bullish_patterns = {
                'belt_hold': 1.5,                 # 带柄形态（看涨）
                'three_stars_in_the_south': 1.5,  # 南方三星（看涨）
                'harami_pattern': 1.0,            # 孕线形态（看涨）
                'harami_cross_pattern': 1.0,      # 十字孕线（看涨）
                'takuri': 1.0,                    # 探水杆（看涨）
                'long_line_candle': 1.0,          # 长线蜡烛（看涨）
                'mat_hold': 1.0,                  # 垫子形态（看涨）
                'counterattack': 1.0,             # 反击形态（看涨）
            }
            
            # 强烈看跌形态（扣高分）
            strong_bearish_patterns = {
                'three_black_crows': -5.0,        # 三只乌鸦（强烈看跌）
                'evening_star': -4.5,             # 暮星（看跌）
                'evening_doji_star': -4.0,        # 暮星十字（看跌）
                'dark_cloud_cover': -4.5,         # 乌云盖顶（看跌）
                'three_line_strike': -4.0,        # 三线打击（看跌）
            }
            
            # 中等看跌形态
            moderate_bearish_patterns = {
                'hanging_man': -3.0,              # 上吊线（看跌）
                'shooting_star': -3.0,            # 射击之星（看跌）
                'gravestone_doji': -2.5,          # 墓碑十字（看跌）
                'tow_crows': -2.5,                # 两只乌鸦（看跌）
                'upside_gap_two_crows': -2.5,     # 向上跳空的两只乌鸦（看跌）
                'identical_three_crows': -2.5,    # 三胞胎乌鸦（看跌）
                'hikkake_pattern': -2.0,           # 陷阱形态（看跌）
                'modified_hikkake_pattern': -2.0,  # 修改陷阱形态（看跌）
                'in_neck_pattern': -2.0,          # 颈内形态（看跌）
                'on_neck_pattern': -2.0,          # 颈上形态（看跌）
                'thrusting_pattern': -2.0,        # 推入形态（看跌）
                'stalled_pattern': -2.0,          # 停滞形态（看跌）
                'advance_block': -2.0,             # 前进阻挡（看跌）
                'high_wave_candle': -1.5,         # 高波蜡烛（看跌）
            }
            
            # 轻微看跌形态
            weak_bearish_patterns = {
                'doji': -0.5,                      # 十字星（中性偏跌）
                'doji_Star': -0.5,                 # 十字星（中性偏跌）
                'spinning_top': -0.5,              # 纺锤顶（中性偏跌）
                'short_line_candle': -0.5,         # 短线蜡烛（中性偏跌）
                'rickshaw_man': -0.5,              # 人力车夫（中性偏跌）
                'marubozu': -0.3,                  # 光头光脚（中性）
                'closing_marubozu': -0.3,          # 收盘光头光脚（中性）
            }
            
            # 合并所有看涨形态
            all_bullish_patterns = {**strong_bullish_patterns, **moderate_bullish_patterns, **weak_bullish_patterns}
            # 合并所有看跌形态
            all_bearish_patterns = {**strong_bearish_patterns, **moderate_bearish_patterns, **weak_bearish_patterns}
            
            # 检查所有看涨形态（累加）
            found_bullish = []
            found_strong_bullish = []
            found_moderate_bullish = []
            found_weak_bullish = []
            
            for pattern, pattern_score in strong_bullish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score
                    found_bullish.append(pattern)
                    found_strong_bullish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            for pattern, pattern_score in moderate_bullish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score
                    found_bullish.append(pattern)
                    found_moderate_bullish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            for pattern, pattern_score in weak_bullish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score
                    found_bullish.append(pattern)
                    found_weak_bullish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            # 检查所有看跌形态（累加扣分）
            found_bearish = []
            found_strong_bearish = []
            found_moderate_bearish = []
            found_weak_bearish = []
            
            for pattern, pattern_score in strong_bearish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score  # 负数，所以是扣分
                    found_bearish.append(pattern)
                    found_strong_bearish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            for pattern, pattern_score in moderate_bearish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score
                    found_bearish.append(pattern)
                    found_moderate_bearish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            for pattern, pattern_score in weak_bearish_patterns.items():
                if basic_data.get(pattern) and basic_data[pattern] > 0:
                    kline_score += pattern_score
                    found_bearish.append(pattern)
                    found_weak_bearish.append(pattern)
                    pattern_details[pattern] = pattern_score
            
            # K线形态组合分析（多个形态同时出现时给予额外奖励/惩罚）
            combination_bonus = 0.0
            if len(found_strong_bullish) >= 2:
                combination_bonus += 2.0  # 多个强烈看涨形态组合
            elif len(found_strong_bullish) >= 1 and len(found_moderate_bullish) >= 2:
                combination_bonus += 1.5  # 强烈+中等看涨形态组合
            elif len(found_moderate_bullish) >= 3:
                combination_bonus += 1.0  # 多个中等看涨形态组合
            
            if len(found_strong_bearish) >= 2:
                combination_bonus -= 2.0  # 多个强烈看跌形态组合
            elif len(found_strong_bearish) >= 1 and len(found_moderate_bearish) >= 2:
                combination_bonus -= 1.5  # 强烈+中等看跌形态组合
            elif len(found_moderate_bearish) >= 3:
                combination_bonus -= 1.0  # 多个中等看跌形态组合
            
            kline_score += combination_bonus
            
            # K线形态得分限制在-14到14分之间
            kline_score = max(-14.0, min(14.0, kline_score))
            # 转换为0-14分（负分转为0，正分保持）
            kline_final_score = max(0.0, kline_score)
            pattern_strategy_score += kline_final_score
            
            details['kline_patterns'] = {
                'value': {
                    'strong_bullish': found_strong_bullish,
                    'moderate_bullish': found_moderate_bullish,
                    'weak_bullish': found_weak_bullish,
                    'strong_bearish': found_strong_bearish,
                    'moderate_bearish': found_moderate_bearish,
                    'weak_bearish': found_weak_bearish,
                    'all_bullish': found_bullish,
                    'all_bearish': found_bearish,
                    'raw_score': kline_score,
                    'combination_bonus': combination_bonus
                },
                'score': kline_final_score,
                'pattern_count': len(found_bullish) + len(found_bearish)
            }
            
            # 1.2 策略匹配评分（8分，提升）- 根据新优化的策略逻辑进行质量评估
            strategy_score = 0.0
            strategy_matches = basic_data.get('strategy_matches', [])
            change_rate = basic_data.get('change_rate', 0)
            code = basic_data.get('code', '')
            name = basic_data.get('name', '')
            
            if strategy_matches:
                # 检查当日是否涨停（涨幅>=9.5%）
                # 策略的买入点应该在涨停之后，而不是当日涨停时，当日涨停风险极高
                is_limit_up_today = change_rate >= 9.5
                is_near_limit_up_today = change_rate >= 7.0
                
                # 策略重要性分级（根据新优化的策略逻辑）
                high_value_strategies = [
                    'cn_stock_strategy_keep_increasing',      # 均线多头策略（高价值，已优化：检查价格位置、成交量）
                    'cn_stock_strategy_breakthrough_platform', # 突破平台策略（高价值，已优化：检查突破时效性）
                    'cn_stock_strategy_turtle_trade',          # 海龟交易法则（高价值，已优化：检查突破有效性、成交量）
                    'cn_stock_strategy_low_backtrace_increase', # 无大幅回撤策略（高价值，已优化：检查趋势强度、成交量）
                    'cn_stock_strategy_leading_dragon',        # 龙头战法（高价值，核心龙头）
                ]
                
                medium_value_strategies = [
                    'cn_stock_strategy_enter',                # 放量上涨策略（已优化：排除涨停）
                    'cn_stock_strategy_backtrace_ma250',      # 回踩年线策略（已优化：检查价格位置、成交量）
                    'cn_stock_strategy_high_tight_flag',      # 高而窄的旗形策略（已优化：检查成交量）
                    'cn_stock_strategy_low_atr',              # 低ATR成长策略（已优化：检查趋势强度、成交量）
                ]
                
                # 需要历史涨停作为条件的策略（买入点不在当日涨停时）
                limitup_based_strategies = [
                    'cn_stock_strategy_parking_apron',         # 停机坪策略（买入点在涨停后第4天）
                    'cn_stock_strategy_n_shape_low_buy',       # N型低吸模式（买入点在涨停后第4天）
                    'cn_stock_strategy_high_tight_flag',       # 高而窄的旗形（需要历史涨停）
                ]
                
                # 计算基础策略得分
                high_count = sum(1 for s in strategy_matches if s in high_value_strategies)
                medium_count = sum(1 for s in strategy_matches if s in medium_value_strategies)
                other_count = len(strategy_matches) - high_count - medium_count
                base_score = (high_count * 2.0) + (medium_count * 1.0) + (other_count * 0.5)
                
                # 检查是否匹配了需要历史涨停的策略
                has_limitup_based_strategy = any(s in strategy_matches for s in limitup_based_strategies)
                
                # 如果当日涨停，且匹配了需要历史涨停的策略，说明买入点可能不对，适当降分
                if is_limit_up_today and has_limitup_based_strategy:
                    # 当日涨停且匹配了需要历史涨停的策略：买入点可能不对，适当降分（从0分提高到50%）
                    strategy_score = base_score * 0.5  # 从0分提高到50%
                    logger.info(f"策略匹配: {code} {name} 当日涨停({change_rate:.2f}%)但匹配了需要历史涨停的策略，策略分: {strategy_score:.2f}")
                elif is_limit_up_today:
                    # 当日涨停但匹配了其他策略：给予正常评分（从20%提高到80%）
                    strategy_score = base_score * 0.8  # 从20%提高到80%
                    logger.info(f"策略匹配: {code} {name} 当日涨停({change_rate:.2f}%)，策略分: {strategy_score:.2f}")
                elif is_near_limit_up_today:
                    # 接近涨停：给予较高评分（从50%提高到90%）
                    strategy_score = base_score * 0.9  # 从50%提高到90%
                else:
                    # 正常情况：按原逻辑给分，然后根据策略质量调整
                    strategy_score = base_score
                    
                    # 策略质量评估（根据新优化的策略逻辑）
                    quality_factor = 1.0  # 质量因子，初始为1.0
                    quality_reasons = []  # 质量评估原因列表
                    
                    # 1. 成交量合理性检查（根据策略类型）
                    volume_ratio = basic_data.get('volume_ratio')
                    if volume_ratio is not None:
                        # 回踩类策略（回踩年线）：应该缩量（0.3-1.5倍）
                        if 'cn_stock_strategy_backtrace_ma250' in strategy_matches:
                            if 0.3 <= volume_ratio <= 1.5:
                                quality_factor *= 1.1  # 成交量合理，加分10%
                                quality_reasons.append("回踩年线成交量合理")
                            elif volume_ratio < 0.3 or volume_ratio > 1.5:
                                quality_factor *= 0.8  # 成交量不合理，降分20%
                                quality_reasons.append("回踩年线成交量异常")
                        
                        # 突破类策略（突破平台、海龟交易）：应该放量（1.2-3倍）
                        if 'cn_stock_strategy_breakthrough_platform' in strategy_matches or \
                           'cn_stock_strategy_turtle_trade' in strategy_matches:
                            if 1.2 <= volume_ratio <= 3.0:
                                quality_factor *= 1.1  # 成交量合理，加分10%
                                quality_reasons.append("突破成交量合理")
                            elif volume_ratio < 1.2:
                                quality_factor *= 0.7  # 突破时没有放量，可能是假突破，降分30%
                                quality_reasons.append("突破时未放量，可能是假突破")
                            elif volume_ratio > 3.0:
                                quality_factor *= 0.8  # 异常放量，降分20%
                                quality_reasons.append("突破时异常放量")
                        
                        # 整理类策略（高而窄的旗形）：应该缩量（0.3-1.5倍）
                        if 'cn_stock_strategy_high_tight_flag' in strategy_matches:
                            if 0.3 <= volume_ratio <= 1.5:
                                quality_factor *= 1.1  # 成交量合理，加分10%
                                quality_reasons.append("整理阶段成交量合理")
                            elif volume_ratio < 0.3 or volume_ratio > 1.5:
                                quality_factor *= 0.8  # 成交量不合理，降分20%
                                quality_reasons.append("整理阶段成交量异常")

                        # 龙头战法（核心龙头）：应该有极高的人气和合力，成交额通常很大
                        if 'cn_stock_strategy_leading_dragon' in strategy_matches:
                            deal_amount = basic_data.get('deal_amount', 0)
                            if deal_amount >= 1000000000: # 10亿以上
                                quality_factor *= 1.2 # 超强人气，加分20%
                                quality_reasons.append("核心龙头，超强人气（成交额>10亿）")
                            elif deal_amount >= 500000000: # 5亿以上
                                quality_factor *= 1.1 # 人气充足，加分10%
                                quality_reasons.append("龙头标的，人气充足（成交额>5亿）")
                            
                            # 龙头股通常在MA5之上
                            close = basic_data.get('new_price', 0)
                            ma5 = basic_data.get('ma5', 0)
                            if ma5 > 0 and close > ma5:
                                quality_factor *= 1.1 # 趋势强势，加分10%
                                quality_reasons.append("龙头趋势强势（在MA5之上）")
                        
                        # 其他策略：成交量应该在0.5-3倍之间
                        other_strategies = [s for s in strategy_matches if s not in [
                            'cn_stock_strategy_backtrace_ma250',
                            'cn_stock_strategy_breakthrough_platform',
                            'cn_stock_strategy_turtle_trade',
                            'cn_stock_strategy_high_tight_flag'
                        ]]
                        if other_strategies:
                            if 0.5 <= volume_ratio <= 3.0:
                                quality_factor *= 1.05  # 成交量合理，加分5%
                            elif volume_ratio < 0.5 or volume_ratio > 3.0:
                                quality_factor *= 0.9  # 成交量异常，降分10%
                    
                    # 2. 价格位置检查（避免追高）
                    close_price = basic_data.get('close', 0)
                    # 回踩年线策略：价格应该在年线附近（0.98-1.08倍）
                    if 'cn_stock_strategy_backtrace_ma250' in strategy_matches:
                        # 尝试从技术指标获取年线数据
                        if indicators_data:
                            ma250 = indicators_data.get('ma250')
                            if ma250 and ma250 > 0:
                                price_ma_ratio = close_price / ma250
                                if 0.98 <= price_ma_ratio <= 1.08:
                                    quality_factor *= 1.15  # 价格位置合理，加分15%
                                    quality_reasons.append("回踩年线价格位置合理")
                                elif price_ma_ratio < 0.98:
                                    quality_factor *= 0.9  # 价格低于年线，可能不是回踩，降分10%
                                elif price_ma_ratio > 1.08:
                                    quality_factor *= 0.85  # 价格偏离年线太远，可能追高，降分15%
                    
                    # 均线多头策略：价格应该在30日均线附近（0.95-1.15倍）
                    if 'cn_stock_strategy_keep_increasing' in strategy_matches:
                        if indicators_data:
                            ma30 = indicators_data.get('ma30')
                            if ma30 and ma30 > 0:
                                price_ma_ratio = close_price / ma30
                                if 0.95 <= price_ma_ratio <= 1.15:
                                    quality_factor *= 1.1  # 价格位置合理，加分10%
                                    quality_reasons.append("均线多头价格位置合理")
                                elif price_ma_ratio < 0.95:
                                    quality_factor *= 0.95  # 价格低于均线，降分5%
                                elif price_ma_ratio > 1.15:
                                    quality_factor *= 0.8  # 价格偏离均线太远，可能追高，降分20%
                    
                    # 3. 趋势强度检查（无大幅回撤策略、低ATR成长策略）
                    if 'cn_stock_strategy_low_backtrace_increase' in strategy_matches or \
                       'cn_stock_strategy_low_atr' in strategy_matches:
                        # 检查最近10日趋势（如果有数据）
                        # 这里简化处理，通过技术指标判断趋势
                        if indicators_data:
                            # 使用MACD或RSI判断趋势强度
                            macd = indicators_data.get('macd')
                            rsi = indicators_data.get('rsi')
                            if macd and macd > 0:
                                quality_factor *= 1.05  # MACD为正，趋势向上，加分5%
                                quality_reasons.append("趋势向上")
                            if rsi and 30 <= rsi <= 70:
                                quality_factor *= 1.05  # RSI在合理区间，加分5%
                            elif rsi and rsi > 70:
                                quality_factor *= 0.9  # RSI过高，可能超买，降分10%
                    
                    # 应用质量因子
                    strategy_score = strategy_score * quality_factor
                    
                    # 策略数量奖励（多个策略叠加有额外奖励）
                    if len(strategy_matches) >= 3:
                        strategy_score += 1.0  # 3个或以上策略额外奖励
                    elif len(strategy_matches) >= 2:
                        strategy_score += 0.5  # 2个策略额外奖励
                
                # 限制在8分以内
                strategy_score = min(8.0, max(0.0, strategy_score))
                
                # 记录策略质量评估信息
                if quality_reasons:
                    logger.info(f"策略质量评估: {code} {name}, 质量因子: {quality_factor:.2f}, 原因: {', '.join(quality_reasons)}")
            else:
                strategy_score = 0.0
                quality_factor = 1.0
                quality_reasons = []
            
            pattern_strategy_score += strategy_score
            
            # 记录策略匹配和质量评估信息
            strategy_details = {
                'value': strategy_matches,
                'score': strategy_score,
                'count': len(strategy_matches) if strategy_matches else 0
            }
            
            # 如果有质量评估信息，添加到details中
            if strategy_matches and quality_factor != 1.0:
                quality_info = {
                    'quality_factor': quality_factor,
                    'quality_reasons': quality_reasons
                }
                
                # 记录成交量合理性
                volume_ratio = basic_data.get('volume_ratio')
                if volume_ratio is not None:
                    quality_info['volume_ratio'] = volume_ratio
                    quality_info['volume_ratio_reasonable'] = 0.5 <= volume_ratio <= 3.0
                
                # 记录价格位置信息
                close_price = basic_data.get('close', 0)
                if indicators_data:
                    if 'cn_stock_strategy_backtrace_ma250' in strategy_matches:
                        ma250 = indicators_data.get('ma250')
                        if ma250 and ma250 > 0:
                            quality_info['price_ma250_ratio'] = close_price / ma250
                            quality_info['price_position_reasonable'] = 0.98 <= (close_price / ma250) <= 1.08
                    if 'cn_stock_strategy_keep_increasing' in strategy_matches:
                        ma30 = indicators_data.get('ma30')
                        if ma30 and ma30 > 0:
                            quality_info['price_ma30_ratio'] = close_price / ma30
                            quality_info['price_position_reasonable'] = 0.95 <= (close_price / ma30) <= 1.15
                
                strategy_details['quality_assessment'] = quality_info
            
            details['strategy_matches'] = strategy_details
            
            # 技术形态和策略总分（22分：K线形态14分 + 策略8分）
            score += min(pattern_strategy_score, 22.0)
            
            # 1.3 买入/卖出信号和计数指标评分（7分）
            signal_score = 0.0
            
            # 买入信号评分（4分）
            has_buy_signal = basic_data.get('has_buy_signal', False)
            consecutive_buy_days = basic_data.get('consecutive_buy_days', 0)
            
            if has_buy_signal:
                # 基础买入信号：2分
                signal_score += 2.0
                # 连续买入天数奖励（计数指标）
                if consecutive_buy_days >= 3:
                    signal_score += 2.0  # 连续3天或以上买入，额外奖励
                elif consecutive_buy_days >= 2:
                    signal_score += 1.0  # 连续2天买入，中等奖励
                else:
                    signal_score += 0.3  # 单日买入信号，少量奖励
            else:
                # 没有买入信号，但检查是否有连续买入历史（可能刚结束）
                if consecutive_buy_days > 0:
                    signal_score += 0.5  # 最近有买入历史，给少量分
            
            # 卖出信号评分（扣分，最多扣3分）
            has_sell_signal = basic_data.get('has_sell_signal', False)
            consecutive_sell_days = basic_data.get('consecutive_sell_days', 0)
            
            if has_sell_signal:
                # 基础卖出信号：扣1.5分
                signal_score -= 1.5
                # 连续卖出天数惩罚（计数指标）
                if consecutive_sell_days >= 3:
                    signal_score -= 1.5  # 连续3天或以上卖出，额外扣分
                elif consecutive_sell_days >= 2:
                    signal_score -= 0.8  # 连续2天卖出，中等扣分
                else:
                    signal_score -= 0.3  # 单日卖出信号，少量扣分
            else:
                # 没有卖出信号，但检查是否有连续卖出历史（可能刚结束）
                if consecutive_sell_days > 0:
                    signal_score -= 0.3  # 最近有卖出历史，少量扣分
            
            # 信号得分限制在-2到4分之间，但最终只加正分（负分会从总分中扣除）
            signal_score = max(-2.0, min(4.0, signal_score))
            
            details['buy_sell_signals'] = {
                'value': {
                    'has_buy_signal': has_buy_signal,
                    'has_sell_signal': has_sell_signal,
                    'consecutive_buy_days': consecutive_buy_days,
                    'consecutive_sell_days': consecutive_sell_days
                },
                'score': signal_score,
                'raw_score': signal_score
            }
            
            # 买入/卖出信号评分（最多4分，负分会降低总分）
            score += min(max(0.0, signal_score), 4.0)
            
            # 2. 趋势指标评分（8分）
            trend_score = 0.0
            
            # MACD (5分)
            macd_score = self._calculate_macd_score(indicators_data)
            trend_score += macd_score
            details['macd'] = {
                'value': {
                    'macd': indicators_data.get('macd') if indicators_data else None,
                    'macds': indicators_data.get('macds') if indicators_data else None,
                    'macdh': indicators_data.get('macdh') if indicators_data else None
                },
                'score': macd_score
            }
            
            # KDJ (5分)
            kdj_score = self._calculate_kdj_score(indicators_data)
            trend_score += kdj_score
            details['kdj'] = {
                'value': {
                    'k': indicators_data.get('kdj_k') if indicators_data else None,
                    'd': indicators_data.get('kdj_d') if indicators_data else None,
                    'j': indicators_data.get('kdj_j') if indicators_data else None
                },
                'score': kdj_score
            }
            
            # RSI (5分)
            rsi = indicators_data.get('rsi') if indicators_data else None
            rsi_score = self._calculate_score_from_thresholds(
                rsi, [10, 20, 30, 70, 80, 90], [0.5, 1.0, 2.5, 5.0, 3.5, 1.5, 0.5], ascending=True
            )
            # 修正 RSI 评分逻辑以匹配原有逻辑的特殊区间处理
            if rsi is not None:
                if 30 <= rsi <= 70: rsi_score = 5.0
                elif 20 <= rsi < 30 or 70 < rsi <= 80: rsi_score = 3.5
                elif rsi < 10: rsi_score = 1.0
                elif rsi > 90: rsi_score = 0.5
                elif rsi < 20: rsi_score = 2.5
                elif rsi > 80: rsi_score = 1.5
            else:
                rsi_score = 1.5

            trend_score += rsi_score
            details['rsi'] = {'value': rsi, 'score': rsi_score}
            
            # 趋势指标总分（MACD 5分 + KDJ 5分 + RSI 5分 = 15分 -> 限制为8分）
            score += min(trend_score, 8.0)
            
            # 2.1 趋势强度分析（新增，2分）- 多周期均线系统分析
            trend_strength_score = 0.0
            trend_strength_details = {}
            
            if indicators_data:
                # 尝试从指标数据中获取均线信息（如果数据库中有存储）
                # 或者根据价格和指标计算趋势强度
                close_price = indicators_data.get('close') or basic_data.get('new_price') or basic_data.get('close_price')
                change_rate = basic_data.get('change_rate', 0)
                speed_60d = basic_data.get('speed_increase_60', 0)
                speed_all = basic_data.get('speed_increase_all', 0)
                
                # 多周期趋势强度分析
                trend_signals = 0
                
                # 短期趋势（当日涨跌）
                if change_rate > 0:
                    trend_signals += 1
                elif change_rate < -2:
                    trend_signals -= 1
                
                # 中期趋势（60日涨跌幅）
                if speed_60d > 5:
                    trend_signals += 2  # 中期强势
                elif speed_60d > 0:
                    trend_signals += 1
                elif speed_60d < -10:
                    trend_signals -= 1
                
                # 长期趋势（全部涨跌幅）
                if speed_all > 20:
                    trend_signals += 1  # 长期强势
                elif speed_all < -20:
                    trend_signals -= 1
                
                # 根据趋势信号数量给分
                if trend_signals >= 3:
                    trend_strength_score = 3.0  # 多周期共振，趋势强烈
                elif trend_signals >= 2:
                    trend_strength_score = 2.5
                elif trend_signals >= 1:
                    trend_strength_score = 2.0
                elif trend_signals == 0:
                    trend_strength_score = 1.5  # 中性
                elif trend_signals >= -1:
                    trend_strength_score = 1.0
                else:
                    trend_strength_score = 0.5  # 趋势较弱
                
                trend_strength_details['trend_strength'] = {
                    'value': {
                        'change_rate': change_rate,
                        'speed_60d': speed_60d,
                        'speed_all': speed_all,
                        'trend_signals': trend_signals
                    },
                    'score': trend_strength_score
                }
            
            score += trend_strength_score
            details['trend_strength'] = trend_strength_details.get('trend_strength', {})
            
            # 2.2 扩展技术指标分析（8分）- 加强对数据库中技术指标的分析
            extended_indicators_score = 0.0
            extended_details = {}
            
            if indicators_data:
                # BOLL布林带分析 (2分)
                boll = indicators_data.get('boll')
                boll_ub = indicators_data.get('boll_ub')
                boll_lb = indicators_data.get('boll_lb')
                close_price = indicators_data.get('close') or basic_data.get('close') or basic_data.get('new_price')
                
                if boll is not None and boll_ub is not None and boll_lb is not None and close_price:
                    # 价格在布林带中轨上方（看涨）
                    if close_price > boll:
                        boll_score = 1.5
                        # 价格接近上轨但未突破（强势但需注意）
                        if close_price >= boll_ub * 0.98:
                            boll_score = 1.0
                        # 价格突破上轨（超买，可能回调）
                        elif close_price > boll_ub:
                            boll_score = 0.5
                    # 价格在布林带中轨下方（看跌）
                    elif close_price < boll:
                        boll_score = 0.5
                        # 价格接近下轨（可能反弹）
                        if close_price <= boll_lb * 1.02:
                            boll_score = 1.0
                        # 价格跌破下轨（超卖，可能反弹）
                        elif close_price < boll_lb:
                            boll_score = 1.2
                    else:
                        boll_score = 1.0  # 价格在中轨附近
                    
                    # 布林带宽度分析（带宽越窄，突破可能性越大）
                    band_width = (boll_ub - boll_lb) / boll if boll > 0 else 0
                    if 0 < band_width < 0.1:  # 带宽很窄，可能即将突破
                        boll_score += 0.5
                    
                    extended_indicators_score += min(boll_score, 2.0)
                    extended_details['boll'] = {
                        'value': {'boll': boll, 'boll_ub': boll_ub, 'boll_lb': boll_lb, 'close': close_price, 'band_width': band_width},
                        'score': min(boll_score, 2.0)
                    }
                
                # CCI商品通道指数分析 (1.5分)
                cci = indicators_data.get('cci')
                cci_score = self._calculate_score_from_thresholds(
                    cci, [-100, 0, 100], [0.3, 0.5, 1.0, 1.5], ascending=True
                )
                extended_indicators_score += cci_score
                extended_details['cci'] = {'value': cci, 'score': cci_score}
                
                # WR威廉指标分析 (1.5分)
                wr_6 = indicators_data.get('wr_6')
                wr_score = 1.2 # 默认值
                if wr_6 is not None:
                    if -20 <= wr_6 <= -80: wr_score = 1.5
                    elif wr_6 > -20: wr_score = 0.5
                    else: wr_score = 1.2
                extended_indicators_score += wr_score
                extended_details['wr'] = {'value': wr_6, 'score': wr_score}
                
                # CR能量指标分析 (1.5分)
                cr = indicators_data.get('cr')
                cr_ma1 = indicators_data.get('cr_ma1')
                cr_ma2 = indicators_data.get('cr_ma2')
                cr_score = self._calculate_score_from_thresholds(
                    cr, [40, 300], [0.5, 1.5, 1.0], ascending=True
                )
                if cr is not None and cr_ma1 is not None and cr_ma2 is not None:
                    if cr > cr_ma1 > cr_ma2: cr_score += 0.3
                    elif cr < cr_ma1 < cr_ma2: cr_score -= 0.2
                
                cr_score = max(0.0, min(cr_score, 1.5))
                extended_indicators_score += cr_score
                extended_details['cr'] = {'value': {'cr': cr, 'cr_ma1': cr_ma1, 'cr_ma2': cr_ma2}, 'score': cr_score}
                
                # ADX趋向指标分析 (1.5分)
                adx = indicators_data.get('adx')
                pdi = indicators_data.get('pdi')
                mdi = indicators_data.get('mdi')
                adx_score = self._calculate_score_from_thresholds(
                    adx, [20, 25, 50], [0.5, 1.0, 1.5, 1.5], ascending=True
                )
                if adx is not None and pdi is not None and mdi is not None:
                    if pdi > mdi and adx > 20: adx_score += 0.3
                    elif mdi > pdi and adx > 20: adx_score -= 0.2
                
                adx_score = max(0.0, min(adx_score, 1.5))
                extended_indicators_score += adx_score
                extended_details['adx'] = {'value': {'adx': adx, 'pdi': pdi, 'mdi': mdi}, 'score': adx_score}
                
                # OBV能量潮分析 (1分)
                obv = indicators_data.get('obv')
                change_rate = basic_data.get('change_rate', 0)
                obv_score = 0.5
                if obv is not None:
                    if obv > 0:
                        obv_score = 1.0
                        if change_rate < -2: obv_score = 0.8
                    else:
                        obv_score = 0.3
                extended_indicators_score += obv_score
                extended_details['obv'] = {'value': obv, 'score': obv_score}
                
                # VR成交量变异率分析 (1分)
                vr = indicators_data.get('vr')
                vr_ma = indicators_data.get('vr_6_sma') or indicators_data.get('vr_ma')
                vr_score = self._calculate_score_from_thresholds(
                    vr, [40, 80, 150], [0.3, 0.6, 1.0, 0.8], ascending=True
                )
                if vr is not None and vr_ma is not None and vr > vr_ma:
                    vr_score += 0.2
                
                vr_score = min(vr_score, 1.0)
                extended_indicators_score += vr_score
                extended_details['vr'] = {'value': {'vr': vr, 'vr_ma': vr_ma}, 'score': vr_score}
                
                # MFI资金流量指标分析 (1分)
                mfi = indicators_data.get('mfi')
                mfi_score = self._calculate_score_from_thresholds(
                    mfi, [20, 80], [0.8, 1.0, 0.7], ascending=True
                )
                extended_indicators_score += mfi_score
                extended_details['mfi'] = {'value': mfi, 'score': mfi_score}
                
                # BIAS乖离率分析 (0.5分)
                bias = indicators_data.get('bias')
                bias_score = self._calculate_score_from_thresholds(
                    bias, [-10, -5, 5, 10], [0.4, 0.3, 0.5, 0.3, 0.2], ascending=True
                )
                extended_indicators_score += bias_score
                extended_details['bias'] = {'value': bias, 'score': bias_score}
                
                # TRIX三重指数平滑移动平均分析 (1分)
                trix = indicators_data.get('trix')
                trma = indicators_data.get('trma') or indicators_data.get('trix_20_sma')
                if trix is not None:
                    trix_score = 0.5
                    # TRIX > 0（上升趋势）
                    if trix > 0:
                        trix_score = 1.0
                        # TRIX在均线上方（强势）
                        if trma is not None and trix > trma:
                            trix_score = 1.0
                    # TRIX < 0（下降趋势）
                    else:
                        trix_score = 0.3
                    extended_indicators_score += trix_score
                    extended_details['trix'] = {'value': {'trix': trix, 'trma': trma}, 'score': trix_score}
                
                # ROC变动率指标分析 (0.5分)
                roc = indicators_data.get('roc')
                if roc is not None:
                    if roc > 5:
                        roc_score = 0.5  # 变动率大，趋势明显
                    elif roc > 0:
                        roc_score = 0.3  # 正向变动
                    else:
                        roc_score = 0.1  # 负向变动
                    extended_indicators_score += roc_score
                    extended_details['roc'] = {'value': roc, 'score': roc_score}
                
                # SAR抛物线转向指标分析 (1.5分) - 增强权重，中短期趋势重要指标
                sar = indicators_data.get('sar')
                close_price = indicators_data.get('close') or basic_data.get('new_price')
                if sar is not None and close_price is not None:
                    sar_score = 0.5  # 基础分
                    # SAR在价格下方（看涨信号）
                    if close_price > sar:
                        sar_score = 1.5
                        # 价格远离SAR（趋势强劲）
                        if (close_price - sar) / sar > 0.05:
                            sar_score = 1.5
                    # SAR在价格上方（看跌信号）
                    else:
                        sar_score = 0.3
                    extended_indicators_score += sar_score
                    extended_details['sar'] = {'value': {'sar': sar, 'close': close_price}, 'score': sar_score}
                
                # PSY心理线分析 (0.5分) - 新增
                psy = indicators_data.get('psy')
                psyma = indicators_data.get('psyma')
                if psy is not None:
                    psy_score = 0.3  # 基础分
                    # PSY在合理区间（25-75为最佳）
                    if 25 <= psy <= 75:
                        psy_score = 0.5
                    # PSY < 25（超卖，可能反弹）
                    elif psy < 25:
                        psy_score = 0.4
                    # PSY > 75（超买，可能回调）
                    elif psy > 75:
                        psy_score = 0.2
                    
                    # PSY与均线关系
                    if psyma is not None:
                        if psy > psyma:
                            psy_score += 0.1  # PSY在均线上方
                    extended_indicators_score += min(psy_score, 0.5)
                    extended_details['psy'] = {'value': {'psy': psy, 'psyma': psyma}, 'score': min(psy_score, 0.5)}
                
                # AR/BR人气意愿指标分析 (1分) - 新增
                ar = indicators_data.get('ar')
                br = indicators_data.get('br')
                if ar is not None and br is not None:
                    arbr_score = 0.5  # 基础分
                    # AR在合理区间（80-150为最佳）
                    if 80 <= ar <= 150:
                        arbr_score = 0.6
                    # AR > 150（人气过热，可能回调）
                    elif ar > 150:
                        arbr_score = 0.4
                    # AR < 80（人气不足）
                    else:
                        arbr_score = 0.3
                    
                    # BR在合理区间（70-150为最佳）
                    if 70 <= br <= 150:
                        arbr_score += 0.4
                    # BR > 150（意愿过热）
                    elif br > 150:
                        arbr_score += 0.2
                    # BR < 70（意愿不足）
                    else:
                        arbr_score += 0.2
                    
                    extended_indicators_score += min(arbr_score, 1.0)
                    extended_details['ar_br'] = {'value': {'ar': ar, 'br': br}, 'score': min(arbr_score, 1.0)}
                
                # EMV简易波动指标分析 (0.5分) - 新增
                emv = indicators_data.get('emv')
                emva = indicators_data.get('emva')
                if emv is not None:
                    emv_score = 0.3  # 基础分
                    # EMV > 0（上升趋势）
                    if emv > 0:
                        emv_score = 0.5
                        # EMV在均线上方（强势）
                        if emva is not None and emv > emva:
                            emv_score = 0.5
                    # EMV < 0（下降趋势）
                    else:
                        emv_score = 0.2
                    extended_indicators_score += emv_score
                    extended_details['emv'] = {'value': {'emv': emv, 'emva': emva}, 'score': emv_score}
                
                # SuperTrend超级趋势分析 (1分) - 新增
                supertrend = indicators_data.get('supertrend')
                supertrend_ub = indicators_data.get('supertrend_ub')
                supertrend_lb = indicators_data.get('supertrend_lb')
                close_price = indicators_data.get('close') or basic_data.get('new_price')
                if supertrend is not None and close_price is not None:
                    st_score = 0.5  # 基础分
                    # 价格在SuperTrend上方（看涨）
                    if close_price > supertrend:
                        st_score = 1.0
                        # 价格接近上轨（强势）
                        if supertrend_ub is not None and close_price > supertrend_ub * 0.98:
                            st_score = 1.0
                    # 价格在SuperTrend下方（看跌）
                    else:
                        st_score = 0.2
                    extended_indicators_score += st_score
                    extended_details['supertrend'] = {'value': {'st': supertrend, 'close': close_price}, 'score': st_score}
                
                # VHF垂直水平过滤器分析 (0.5分) - 新增：判断趋势强度
                vhf = indicators_data.get('vhf')
                if vhf is not None:
                    vhf_score = 0.3  # 基础分
                    # VHF > 0.3（趋势明显）
                    if vhf > 0.3:
                        vhf_score = 0.5
                    # VHF在0.2-0.3之间（趋势形成中）
                    elif vhf >= 0.2:
                        vhf_score = 0.4
                    # VHF < 0.2（震荡行情）
                    else:
                        vhf_score = 0.2
                    extended_indicators_score += vhf_score
                    extended_details['vhf'] = {'value': vhf, 'score': vhf_score}
            
            # 扩展技术指标总分（最多6分，包含新增的SAR、PSY、AR/BR、EMV、SuperTrend、VHF）
            score += min(extended_indicators_score, 6.0)
            details['extended_indicators'] = extended_details
            
            # 3. 价格趋势评分 (5分) - 增加相对强度和波动率分析
            price_score = 0.0
            
            # 涨跌幅 (3分) - 将涨停股票也纳入评分范畴，不再过度排斥
            change_rate = basic_data.get('change_rate', 0)
            code = basic_data.get('code', '')
            name = basic_data.get('name', '')
            
            # 涨停股票（涨幅>=9.5%）：给予合理评分，不再直接给0分
            if change_rate >= 9.5:
                # 涨停股票：给予基础分1.5分（从0分提高到1.5分），表示强势但需注意风险
                price_score += 1.5
                details['change_rate'] = {
                    'value': change_rate, 
                    'score': 1.5,
                    'is_limit_up': True,
                    'note': '当日涨停，强势表现，需注意追高风险'
                }
                logger.info(f"涨停股票: {code} {name}, 涨幅: {change_rate:.2f}%, 价格趋势分: 1.5")
            elif change_rate >= 7.0:
                # 接近涨停（7-9.5%）：给予较高分
                price_score += 2.0  # 从0.5提高到2.0
                details['change_rate'] = {
                    'value': change_rate, 
                    'score': 2.0,
                    'is_near_limit_up': True,
                    'note': '接近涨停，强势表现'
                }
            elif change_rate >= 5.0:
                # 大幅上涨（5-7%）：给予正常分
                price_score += 2.5  # 从1.0提高到2.5
                details['change_rate'] = {
                    'value': change_rate, 
                    'score': 2.5,
                    'note': '涨幅较大，表现强势'
                }
            elif change_rate > 0:
                # 正常上涨：根据涨幅给分
                if change_rate >= 3:
                    price_score += 3.0
                elif change_rate >= 1:
                    price_score += 2.5
                elif change_rate >= 0.5:
                    price_score += 2.0
                else:
                    price_score += 1.5  # 即使涨幅很小也给分
            elif change_rate >= -3:
                price_score += 1.0  # 小幅下跌也给基础分
            elif change_rate >= -5:
                price_score += 0.5  # 中等下跌给少量分
            # 大幅下跌（<-5%）不给分
            
            if 'change_rate' not in details:
                details['change_rate'] = {'value': change_rate, 'score': price_score}
            
            # 60日涨跌幅 (4分) - 增强中短期动量权重，细化评分逻辑
            speed_60d = basic_data.get('speed_increase_60')
            # 同时检查外部数据源提供的60天动量数据
            momentum_60d = None
            if market_data:
                short_term_indicators = market_data.get('short_term_indicators', {})
                momentum_60d = short_term_indicators.get('market_momentum_60d', None)
            
            # 优先使用外部数据源的动量数据，如果没有则使用数据库中的60日涨跌幅
            # 添加数据质量验证和回退机制
            actual_momentum = None
            data_source = 'none'
            
            # 验证外部数据源的动量数据质量
            if momentum_60d is not None and isinstance(momentum_60d, (int, float)):
                # 检查数据是否在合理范围内（-50%到100%的涨幅）
                if -50 <= momentum_60d <= 100:
                    actual_momentum = momentum_60d
                    data_source = 'external'
                    logger.debug(f"使用外部数据源的60天动量数据: {momentum_60d}%")
                else:
                    logger.warning(f"外部数据源的60天动量数据超出合理范围: {momentum_60d}%")
            
            # 如果外部数据不可用或质量不佳，使用数据库数据
            if actual_momentum is None and speed_60d is not None and isinstance(speed_60d, (int, float)):
                if -50 <= speed_60d <= 100:
                    actual_momentum = speed_60d
                    data_source = 'database'
                    logger.debug(f"使用数据库的60天动量数据: {speed_60d}%")
                else:
                    logger.warning(f"数据库的60天动量数据超出合理范围: {speed_60d}%")
            
            # 如果两种数据都不可用或质量不佳，使用默认值并记录日志
            if actual_momentum is None:
                actual_momentum = 0.0
                data_source = 'default'
                logger.info(f"没有可用的60天动量数据，使用默认值: {actual_momentum}%")
            
            if actual_momentum:
                if actual_momentum >= 20:  # 强烈上涨趋势
                    price_score += 4.0
                elif actual_momentum >= 15:  # 强劲上涨趋势
                    price_score += 3.8
                elif actual_momentum >= 10:  # 良好上涨趋势
                    price_score += 3.5
                elif actual_momentum >= 5:   # 温和上涨趋势
                    price_score += 3.0
                elif actual_momentum >= 0:   # 震荡上行
                    price_score += 2.0
                elif actual_momentum >= -3:  # 小幅回调
                    price_score += 1.2
                elif actual_momentum >= -6:  # 中等回调
                    price_score += 0.8
                elif actual_momentum >= -10: # 较大回调
                    price_score += 0.4
                else:                       # 大幅下跌
                    price_score += 0.2  # 大幅下跌给少量基础分
            else:
                price_score += 0.5  # 没有数据也给基础分
            details['speed_60d'] = {'value': actual_momentum, 'score': price_score - details.get('change_rate', {}).get('score', 0), 'source': 'external' if momentum_60d is not None else 'database'}
            
            # 相对强度分析 (1分) - 新增：股票相对于大盘的表现
            relative_strength_score = 0.0
            if market_data:
                market_index_change = market_data.get('market_index_change', 0)
                if market_index_change is not None and change_rate is not None:
                    relative_strength = change_rate - market_index_change
                    if relative_strength > 2:  # 明显跑赢大盘
                        relative_strength_score = 1.0
                    elif relative_strength > 1:  # 跑赢大盘
                        relative_strength_score = 0.8
                    elif relative_strength > 0:  # 略跑赢大盘
                        relative_strength_score = 0.6
                    elif relative_strength > -1:  # 略跑输大盘
                        relative_strength_score = 0.4
                    else:  # 明显跑输大盘
                        relative_strength_score = 0.2
                    price_score += relative_strength_score
                    details['relative_strength'] = {'value': relative_strength, 'score': relative_strength_score}
            
            # 波动率分析 (2分) - 增强：提高权重至2分，细化评分规则，结合外部数据和价格趋势
            volatility_score = 0.5  # 基础分
            atr = indicators_data.get('atr') if indicators_data else None
            amplitude = basic_data.get('amplitude', 0)
            close_price = basic_data.get('new_price') or (indicators_data.get('close') if indicators_data else None)
            change_rate = basic_data.get('change_rate', 0)  # 当前涨跌幅
            
            # 从外部数据源获取更多波动率信息
            external_volatility = None
            volume_price_ratio = None
            if market_data:
                short_term_indicators = market_data.get('short_term_indicators', {})
                external_volatility = short_term_indicators.get('market_volatility', None)
                volume_price_ratio = short_term_indicators.get('volume_price_ratio', 1.0)
            
            # 内部ATR波动率分析（权重50%）
            atr_ratio = None
            atr_based_score = volatility_score
            if atr is not None and close_price is not None and close_price > 0:
                # ATR相对价格比率（波动率）
                atr_ratio = (atr / close_price) * 100
                if 1 <= atr_ratio <= 2.5:  # 较低波动率，适合稳健操作
                    atr_based_score = 1.2
                elif 2.5 < atr_ratio <= 3.5:  # 合理波动率，适合中短期操作
                    atr_based_score = 2.0  # 最高评分，最佳中短期波动率
                elif 3.5 < atr_ratio <= 5:  # 适中波动率，有一定机会
                    atr_based_score = 1.5
                elif 5 < atr_ratio <= 6.5:  # 中等波动率，注意风险
                    atr_based_score = 1.0
                elif atr_ratio > 6.5:  # 高波动率，风险较高
                    atr_based_score = 0.5
                else:  # 极低波动率（可能缺乏活力）
                    atr_based_score = 0.8
                details['atr_ratio'] = {'value': atr_ratio, 'score': atr_based_score}
            
            # 振幅分析（结合外部数据，权重30%）
            amplitude_based_score = 0.5  # 基础分
            if amplitude > 0:
                # 结合外部波动率数据调整评分
                combined_amplitude = amplitude
                if external_volatility is not None:
                    # 外部数据权重30%，内部振幅权重70%
                    combined_amplitude = (amplitude * 0.7) + (external_volatility * 0.3)
                
                # 获取更多市场环境因素
                market_trend = market_data.get('trend', 'neutral') if market_data else 'neutral'
                market_volatility_5d = market_data.get('short_term_indicators', {}).get('volatility_5d', None) if market_data else None
                market_momentum_5d = market_data.get('short_term_indicators', {}).get('market_momentum_5d', None) if market_data else None
                
                # 计算市场动量修正因子
                momentum_factor = 1.0
                if market_momentum_5d is not None:
                    if market_momentum_5d > 3:
                        momentum_factor = 1.2  # 短期强动量增强振幅机会
                    elif market_momentum_5d < -2:
                        momentum_factor = 0.8  # 短期弱势降低振幅机会
                
                # 计算5天波动率修正因子
                volatility_5d_factor = 1.0
                if market_volatility_5d is not None:
                    if 2 <= market_volatility_5d < 5:
                        volatility_5d_factor = 1.1  # 适中的短期波动率增强机会
                    elif market_volatility_5d >= 5:
                        volatility_5d_factor = 0.9  # 过高的短期波动率增加风险
                
                # 根据振幅区间、市场趋势和动量/波动率因子综合评分
                if combined_amplitude < 0.5:
                    # 极低振幅，缺乏活力
                    amplitude_based_score = 0.3
                elif 0.5 <= combined_amplitude < 1.5:
                    # 低振幅，适合稳健操作
                    amplitude_based_score = 0.7
                elif 1.5 <= combined_amplitude < 2.5:
                    # 温和振幅，市场稳定
                    if market_trend == 'bull':
                        amplitude_based_score = 1.0
                    else:
                        amplitude_based_score = 0.8
                elif 2.5 <= combined_amplitude < 3.5:
                    # 合理振幅，适合中短期操作
                    if market_trend == 'bull':
                        amplitude_based_score = 1.4
                    else:
                        amplitude_based_score = 1.1
                elif 3.5 <= combined_amplitude < 4.5:
                    # 良好振幅，有较好机会
                    if market_trend == 'bull':
                        amplitude_based_score = 1.8
                    else:
                        amplitude_based_score = 1.5
                elif 4.5 <= combined_amplitude < 5.5:
                    # 适中振幅，机会与风险并存
                    if market_trend == 'bull':
                        amplitude_based_score = 2.0
                    elif market_trend == 'bear':
                        amplitude_based_score = 1.4
                    else:
                        amplitude_based_score = 1.7
                elif 5.5 <= combined_amplitude < 6.5:
                    # 较高振幅，需要谨慎
                    if market_trend == 'bull':
                        amplitude_based_score = 1.8
                    elif market_trend == 'bear':
                        amplitude_based_score = 1.2
                    else:
                        amplitude_based_score = 1.5
                elif 6.5 <= combined_amplitude < 7.5:
                    # 高振幅，风险较高
                    if market_trend == 'bull':
                        amplitude_based_score = 1.6
                    elif market_trend == 'bear':
                        amplitude_based_score = 1.0
                    else:
                        amplitude_based_score = 1.3
                elif 7.5 <= combined_amplitude < 9:
                    # 非常高振幅，风险极大
                    if market_trend == 'bull':
                        amplitude_based_score = 1.3
                    elif market_trend == 'bear':
                        amplitude_based_score = 0.8
                    else:
                        amplitude_based_score = 1.0
                else:
                    # 极高振幅，极度危险
                    amplitude_based_score = 0.5
                
                # 应用修正因子
                amplitude_based_score *= momentum_factor * volatility_5d_factor
                # 确保分数在合理范围内
                amplitude_based_score = max(0.3, min(amplitude_based_score, 2.0))
                
                details['amplitude'] = {
                    'value': combined_amplitude,
                    'score': amplitude_based_score,
                    'source': 'combined' if external_volatility is not None else 'internal',
                    'market_trend': market_trend
                }
            
            # 量价配合波动率分析（权重20%）
            price_trend_based_score = volatility_score
            if volume_price_ratio is not None:
                # 获取5天成交量比率（新增：更全面的量价分析）
                trading_volume_ratio_5d = short_term_indicators.get('trading_volume_ratio_5d', 1.0)
                
                # 结合量价配合指标和5天成交量比率调整波动率评分
                if volume_price_ratio > 1.0 and change_rate > 0:
                    # 价涨量增，波动率更有意义
                    if trading_volume_ratio_5d > 1.2:
                        # 短期成交量持续放大，增强中短期机会
                        price_trend_based_score = 2.0
                    else:
                        price_trend_based_score = 1.5
                elif volume_price_ratio > 1.0 and change_rate < -1.0:
                    # 价跌量增，可能见底反弹
                    price_trend_based_score = 1.2
                elif volume_price_ratio < 0.8 and abs(change_rate) > 2.0:
                    # 量价背离，波动率可能不可持续
                    if trading_volume_ratio_5d < 0.8:
                        # 短期成交量持续萎缩，增加风险
                        price_trend_based_score = 0.3
                    else:
                        price_trend_based_score = 0.5
                elif trading_volume_ratio_5d > 1.5:
                    # 短期成交量大幅放大，即使当前量价配合一般，也可能有机会
                    price_trend_based_score = 1.2
            
            # 综合波动率评分
            volatility_score = (atr_based_score * 0.5) + (amplitude_based_score * 0.3) + (price_trend_based_score * 0.2)
            volatility_score = min(max(volatility_score, 0.3), 2.0)  # 限制在0.3-2.0之间
            
            price_score += volatility_score
            details['volatility'] = {
                'score': volatility_score,
                'external_volatility': external_volatility,
                'volume_price_ratio': volume_price_ratio,
                'components': {
                    'atr_based': atr_based_score,
                    'amplitude_based': amplitude_based_score,
                    'price_trend_based': price_trend_based_score
                }
            }
            
            score += min(price_score, 5.0)  # 价格趋势总分最多5分
            details['price_trend'] = min(price_score, 5.0)
            
            # 4. 成交量评分 (3分) - 增强量价配合分析
            volume_score = 0.0
            volume_details = {}
            
            # 量比 (2.5分)
            volume_ratio = basic_data.get('volume_ratio')
            volume_ratio_score = 0.5  # 基础分
            if volume_ratio:
                if 1.0 <= volume_ratio <= 4:
                    volume_ratio_score = 2.5
                elif 0.8 <= volume_ratio < 1.0 or 4 < volume_ratio <= 6:
                    volume_ratio_score = 2.0
                elif volume_ratio > 6:
                    volume_ratio_score = 1.5
                elif volume_ratio >= 0.5:
                    volume_ratio_score = 1.0
                else:
                    volume_ratio_score = 0.5  # 即使量比很低也给基础分
            volume_score += volume_ratio_score
            volume_details['volume_ratio'] = {'value': volume_ratio, 'score': volume_ratio_score}
            
            # 换手率 (1.5分)
            turnover = basic_data.get('turnoverrate')
            turnover_score = 0.5  # 基础分
            if turnover:
                if 2 <= turnover <= 12:
                    turnover_score = 1.5
                elif 1 <= turnover < 2 or 12 < turnover <= 25:
                    turnover_score = 1.2
                elif turnover > 25:
                    turnover_score = 1.0
                elif turnover >= 0.5:
                    turnover_score = 0.8
                else:
                    turnover_score = 0.5  # 即使换手率很低也给基础分
            volume_score += turnover_score
            volume_details['turnover'] = {'value': turnover, 'score': turnover_score}
            
            # 量价配合分析（新增，额外加分项，最多+1分）
            change_rate = basic_data.get('change_rate', 0)
            price_volume_score = 0.0
            if volume_ratio and change_rate:
                # 价涨量增（最佳配合）
                if change_rate > 0 and volume_ratio > 1.2:
                    price_volume_score = 1.0
                # 价涨量缩（可能上涨乏力）
                elif change_rate > 0 and volume_ratio < 0.8:
                    price_volume_score = 0.3
                # 价跌量增（可能见底）
                elif change_rate < -2 and volume_ratio > 1.5:
                    price_volume_score = 0.5
                # 价跌量缩（正常调整）
                elif change_rate < 0 and volume_ratio < 0.8:
                    price_volume_score = 0.2
                # 价平量增（可能突破）
                elif abs(change_rate) < 0.5 and volume_ratio > 1.5:
                    price_volume_score = 0.6
            volume_score += price_volume_score
            volume_details['price_volume_match'] = {'value': {'change_rate': change_rate, 'volume_ratio': volume_ratio}, 'score': price_volume_score}
            
            details.update(volume_details)
            score += min(volume_score, 3.0)
            
        except Exception as e:
            logger.error(f"计算技术面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-40范围内
        # 技术形态和策略22分 + 买入/卖出信号4分 + 趋势指标8分 + 趋势强度2分 + 扩展技术指标6分 + 价格趋势5分 + 成交量3分 = 50分 -> 限制为40分
        score = max(0, min(40.0, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_capital_score(self, basic_data: Dict[str, Any]) -> tuple:
        """
        计算资金面评分 (0-10分)
        
        算法逻辑：
        1. 换手率分析 (4分)：
           - 活跃度：换手率在 2%-5% 之间被视为理想活跃，分数最高。
           - 异常识别：过低（<1%）或过高（>15%）的换手率会被降分。
        2. 成交量配合 (6分)：
           - 量比：分析当前成交量与均量的比例。
           - 价量配合：价涨量增获高分，价涨量缩获低分，价跌量缩视为正常回调。
        """
        score = 0.0
        details = {}
        
        try:
            # 1. 成交额评分 (4.5分) - 放宽标准，给基础分
            amount_score = 1.5  # 基础分
            deal_amount = basic_data.get('deal_amount') or basic_data.get('amount')
            if deal_amount:
                # 成交额越大，流动性越好
                if deal_amount >= 5_0000_0000:  # 5亿
                    amount_score = 4.5
                elif deal_amount >= 1_0000_0000:  # 1亿
                    amount_score = 4.0
                elif deal_amount >= 5000_0000:  # 5000万
                    amount_score = 3.5
                elif deal_amount >= 2000_0000:  # 2000万
                    amount_score = 3.0
                elif deal_amount >= 1000_0000:  # 1000万
                    amount_score = 2.5
                else:
                    amount_score = 1.5  # 即使成交额很小也给基础分
            # 没有数据时使用基础分
            details['deal_amount'] = {'value': deal_amount, 'score': amount_score}
            
            score += amount_score
            
            # 2. 市值评分 (3.5分) - 放宽标准，给基础分
            market_cap_score = 1.5  # 基础分
            total_mv = basic_data.get('total_market_cap') or basic_data.get('total_mv')
            if total_mv:
                # 中等市值（50-500亿）通常更稳定
                if 50_0000_0000 <= total_mv <= 500_0000_0000:  # 50-500亿
                    market_cap_score = 3.5
                elif 20_0000_0000 <= total_mv < 50_0000_0000 or 500_0000_0000 < total_mv <= 1000_0000_0000:
                    market_cap_score = 3.0
                elif total_mv > 1000_0000_0000:  # 1000亿以上
                    market_cap_score = 2.5
                elif 10_0000_0000 <= total_mv < 20_0000_0000:
                    market_cap_score = 2.0
                elif 5_0000_0000 <= total_mv < 10_0000_0000:
                    market_cap_score = 1.8
                else:
                    market_cap_score = 1.5  # 即使市值很小也给基础分
            # 没有数据时使用基础分
            details['market_cap'] = {'value': total_mv, 'score': market_cap_score}
            
            score += market_cap_score
            
            # 3. 资金活跃度评分（新增，2分）- 结合换手率和成交额
            liquidity_score = 0.5  # 基础分
            turnover = basic_data.get('turnoverrate')
            volume_ratio = basic_data.get('volume_ratio')
            
            if turnover and deal_amount:
                # 换手率在合理区间（2-12%）且成交额较大，说明资金活跃
                if 2 <= turnover <= 12 and deal_amount >= 2000_0000:
                    liquidity_score = 2.0
                # 换手率较高（12-25%）且成交额大，说明非常活跃
                elif 12 < turnover <= 25 and deal_amount >= 5000_0000:
                    liquidity_score = 1.8
                # 换手率适中（1-2%或12-20%）且成交额中等
                elif (1 <= turnover < 2 or 12 < turnover <= 20) and deal_amount >= 1000_0000:
                    liquidity_score = 1.5
                # 换手率较低但成交额较大（可能是大盘股）
                elif turnover < 1 and deal_amount >= 1_0000_0000:
                    liquidity_score = 1.2
                # 换手率较高但成交额较小（可能是小盘股）
                elif turnover > 20 and deal_amount < 2000_0000:
                    liquidity_score = 1.0
                else:
                    liquidity_score = 0.8
            
            # 结合量比分析
            if volume_ratio:
                if volume_ratio > 1.5 and liquidity_score < 2.0:
                    liquidity_score += 0.2  # 量比大，资金活跃度提升
                elif volume_ratio < 0.5:
                    liquidity_score -= 0.1  # 量比小，资金活跃度降低
            
            liquidity_score = max(0.3, min(2.0, liquidity_score))
            details['liquidity'] = {
                'value': {
                    'turnover': turnover,
                    'deal_amount': deal_amount,
                    'volume_ratio': volume_ratio
                },
                'score': liquidity_score
            }
            
            score += liquidity_score
            
        except Exception as e:
            logger.error(f"计算资金面评分失败: {e}", exc_info=True)
            
        # 确保分数在0-10范围内
        score = max(0, min(10.0, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_policy_news_score(
        self,
        code: str,
        name: str,
        news_data: Optional[List[Dict[str, Any]]]
    ) -> tuple:
        """计算政策与新闻评分 (0-10分) - 结合政策导向和新闻情绪"""
        score = 0.0
        details = {}
        
        try:
            if not news_data or len(news_data) == 0:
                details['message'] = '无新闻数据，评分为0'
                score = self._format_score(0.0, 2)
                details['total'] = score
                return score, details
            
            # 政策关键词
            policy_keywords = ['政策', '国务院', '央行', '证监会', '发改委', '战略', '规划', '改革', '支持', '鼓励', '利好']
            
            # 分析新闻情绪和政策相关性
            positive_count = 0
            negative_count = 0
            neutral_count = 0
            policy_count = 0
            total_relevance = 0.0
            
            for news in news_data:
                sentiment = news.get('sentiment', 'neutral')
                relevance = news.get('relevance', 0.5)
                title = news.get('title', '')
                content = news.get('content', '')
                
                # 检查政策关键词
                is_policy = False
                for keyword in policy_keywords:
                    if keyword in title or keyword in content:
                        is_policy = True
                        break
                
                if is_policy:
                    policy_count += 1
                
                if sentiment == 'positive':
                    positive_count += 1
                    if is_policy:
                        score += 1.0  # 正面政策新闻额外加分
                elif sentiment == 'negative':
                    negative_count += 1
                    if is_policy:
                        score -= 1.0  # 负面政策新闻额外扣分
                else:
                    neutral_count += 1
                    if is_policy:
                        score += 0.2  # 中性政策新闻少量加分
                
                total_relevance += relevance
            
            total_news = len(news_data)
            if total_news > 0:
                # 正面新闻占比 (5分)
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
                    score += 1.0
                
                # 负面新闻占比 (扣分)
                negative_ratio = negative_count / total_news
                if negative_ratio >= 0.7:
                    score -= 3.0
                elif negative_ratio >= 0.5:
                    score -= 2.0
                elif negative_ratio >= 0.3:
                    score -= 1.0
                
                # 政策相关性 (3分)
                if policy_count > 0:
                    policy_ratio = policy_count / total_news
                    score += min(3.0, policy_ratio * 5.0)
                
                # 新闻相关性 (2分)
                avg_relevance = total_relevance / total_news
                score += avg_relevance * 2.0
                
                details['positive_count'] = positive_count
                details['negative_count'] = negative_count
                details['neutral_count'] = neutral_count
                details['policy_count'] = policy_count
                details['avg_relevance'] = avg_relevance
                details['total_news'] = total_news
            
        except Exception as e:
            logger.error(f"计算政策新闻评分失败: {e}", exc_info=True)
        
        # 确保分数在0-10范围内
        score = max(0, min(10, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_market_score(
        self,
        code: str,
        name: str,
        basic_data: Dict[str, Any],
        market_data: Optional[Dict[str, Any]] = None,
        news_data: Optional[List[Dict[str, Any]]] = None
    ) -> tuple:
        """
        计算市场环境评分 (0-25分)
        
        算法逻辑：
        1. 指数趋势 (10分)：分析大盘 (如上证指数) 的当前趋势。大盘走强时，个股评分获得加成。
        2. 行业表现 (5分)：分析所属行业的整体走势。
        3. 新闻情绪 (10分)：
           - 关键词提取：通过预定义的利好/利空关键词对新闻标题进行情感分类。
           - 相关性过滤：通过股票代码和简称确保新闻与该股直接相关。
           - 情感加权：利好新闻加分，利空新闻扣分。
        """
        score = 0.0
        details = {}
        
        try:
            if market_data:
                # 1. 市场整体情绪与趋势评分 (10分)
                # 整合市场情绪、趋势、结构和中短期动量
                market_sentiment = market_data.get('sentiment', 0)
                market_trend = market_data.get('trend', 'neutral')
                short_term_indicators = market_data.get('short_term_indicators', {})
                market_momentum_5d = short_term_indicators.get('market_momentum_5d', 0)
                
                # 基础分 5.0
                trend_score = 5.0
                
                # 情绪调整 (+-2.0)
                if market_sentiment > 0.5:
                    trend_score += 2.0
                elif market_sentiment > 0.2:
                    trend_score += 1.0
                elif market_sentiment < -0.5:
                    trend_score -= 2.0
                elif market_sentiment < -0.2:
                    trend_score -= 1.0
                    
                # 趋势调整 (+-2.0)
                if market_trend == 'bull':
                    trend_score += 2.0
                elif market_trend == 'bear':
                    trend_score -= 2.0
                    
                # 动量调整 (+-1.0)
                if market_momentum_5d > 3:
                    trend_score += 1.0
                elif market_momentum_5d < -3:
                    trend_score -= 1.0
                
                # 确保在0-10分范围内
                trend_score = max(0, min(10.0, trend_score))
                score += trend_score
                details['market_trend'] = {
                    'score': trend_score,
                    'sentiment': market_sentiment,
                    'trend': market_trend,
                    'momentum': market_momentum_5d
                }
                
                # 2. 政策与新闻评分 (10分)
                policy_score, policy_details = self._calculate_policy_news_score(code, name, news_data)
                score += policy_score
                details['policy_news'] = policy_details
                
                # 3. 行业热点评分 (5分)
                stock_industry = basic_data.get('industry', '')
                hot_industries = market_data.get('hot_industries', [])
                
                industry_score = 0.0
                is_hot = False
                
                if stock_industry and hot_industries:
                    for idx, hot_ind in enumerate(hot_industries):
                        hot_name = hot_ind.get('name', '')
                        if hot_name and (hot_name in stock_industry or stock_industry in hot_name):
                            is_hot = True
                            # 排名评分
                            if idx < 3:
                                industry_score = 5.0  # 前三热门直接满分
                            elif idx < 5:
                                industry_score = 4.0
                            elif idx < 10:
                                industry_score = 3.0
                            else:
                                industry_score = 2.0
                            break
                
                if not is_hot:
                    # 非热门行业，给个基础分
                    industry_score = 1.0
                    
                score += industry_score
                details['industry'] = {
                    'score': industry_score,
                    'is_hot': is_hot,
                    'industry': stock_industry
                }
                
            else:
                # 无市场数据，给个默认分
                score = 10.0
                details['message'] = '无市场环境数据，使用默认评分'
        
        except Exception as e:
            logger.error(f"计算市场环境评分失败: {e}", exc_info=True)
            score = 10.0 # 出错给个中间分
        
        # 确保分数在0-25范围内
        score = max(0, min(25.0, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _assess_overvaluation_risk(
        self,
        total_score: float,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]] = None,
        market_data: Optional[Dict[str, Any]] = None,
        fundamental_score: float = 0.0,
        technical_score: float = 0.0,
        market_score: float = 0.0
    ) -> Dict[str, Any]:
        """
        评估高估风险（防套机制）
        
        算法逻辑：
        1. 估值泡沫检测：检查 PE/PB 是否大幅偏离行业均值或处于极端高位（尤其是基本面分低时）。
        2. 技术超买检测：通过 RSI (>80) 和 BOLL (突破上轨) 识别短期过度投机。
        3. 涨幅与能量背离：分析短期涨幅过大但成交量/资金流未同步跟进的风险。
        4. 惩罚机制：根据累计风险分划分风险等级，并提供推荐降级建议 (adjustment)。
        """
        risk_score = 0.0
        factors = []
        adjustment = 0
        
        try:
            # 行业信息在 PE/PB 阈值判断中都会用到，提前取一次避免 UnboundLocalError
            industry = basic_data.get('industry', '')
            # 1. 估值过高风险（PE/PB过高，但基本面评分不高）- 更敏感的风险检测
            pe = basic_data.get('pe9') or basic_data.get('pe')
            pb = basic_data.get('pb') or basic_data.get('pbnewmrq')
            roe = basic_data.get('roe_weight') or basic_data.get('roe')
            
            # 检查PE是否过高（适当放宽阈值，避免过度敏感）
            if pe and pe > 0:
                # 根据行业标准判断
                pe_threshold = 50  # 默认阈值
                for industry_key, standards in self.industry_standards.items():
                    if industry_key in industry:
                        pe_threshold = standards['pe_max'] * 1.3  # 从1.2倍提高到1.3倍，适当放宽
                        break
                
                if pe > pe_threshold:
                    # PE过高，但基本面评分不高（说明估值与基本面不匹配）
                    if fundamental_score < 15:  # 从18降低到15，适当放宽
                        risk_score += 20  # 从25降低到20，减少风险分数
                        factors.append(f'PE过高({pe:.1f})但基本面评分低({fundamental_score:.1f})')
                    elif pe > pe_threshold * 1.5:  # 从1.3倍提高到1.5倍，只对极端情况扣分
                        risk_score += 15  # 从20降低到15
                        factors.append(f'PE极端过高({pe:.1f})')
                    elif pe > pe_threshold * 1.4:  # 新增：1.4-1.5倍才增加风险
                        risk_score += 8  # 从10降低到8
                        factors.append(f'PE偏高({pe:.1f})')
            
            # 检查PB是否过高（适当放宽阈值）
            if pb and pb > 0:
                pb_threshold = 10  # 默认阈值
                for industry_key, standards in self.industry_standards.items():
                    if industry_key in industry:
                        pb_threshold = standards['pb_max'] * 1.3  # 从1.2倍提高到1.3倍
                        break
                
                if pb > pb_threshold:
                    if fundamental_score < 15:  # 从18降低到15
                        risk_score += 15  # 从20降低到15
                        factors.append(f'PB过高({pb:.1f})但基本面评分低({fundamental_score:.1f})')
                    elif pb > pb_threshold * 1.5:  # 从1.3倍提高到1.5倍
                        risk_score += 12  # 从15降低到12
                        factors.append(f'PB极端过高({pb:.1f})')
                    elif pb > pb_threshold * 1.4:  # 新增：1.4-1.5倍才增加风险
                        risk_score += 6  # 从8降低到6
                        factors.append(f'PB偏高({pb:.1f})')
            
            # 2. 技术指标超买风险
            if indicators_data:
                rsi = indicators_data.get('rsi')
                kdj_k = indicators_data.get('kdj_k')
                kdj_d = indicators_data.get('kdj_d')
                kdj_j = indicators_data.get('kdj_j')
                
                # RSI超买（适当放宽阈值）
                if rsi is not None:
                    if rsi > 78:  # 从75提高到78，避免正常上涨被误判
                        risk_score += 15  # 从20降低到15
                        factors.append(f'RSI超买({rsi:.1f})')
                    elif rsi > 75:  # 从70提高到75
                        risk_score += 8  # 从12降低到8
                        factors.append(f'RSI接近超买({rsi:.1f})')
                    elif rsi > 72:  # 新增：72-75才增加少量风险
                        risk_score += 3  # 从5降低到3
                        factors.append(f'RSI偏高({rsi:.1f})')
                
                # KDJ超买（适当放宽阈值）
                if kdj_k is not None and kdj_d is not None:
                    if kdj_k > 78 and kdj_k > kdj_d:  # 从75提高到78
                        risk_score += 12  # 从18降低到12
                        factors.append(f'KDJ超买(K={kdj_k:.1f})')
                    elif kdj_k > 75:  # 从70提高到75
                        risk_score += 6  # 从10降低到6
                        factors.append(f'KDJ接近超买(K={kdj_k:.1f})')
                    elif kdj_k > 72:  # 新增：72-75才增加少量风险
                        risk_score += 3  # 从5降低到3
                        factors.append(f'KDJ偏高(K={kdj_k:.1f})')
                
                # 多个技术指标同时超买（更敏感）
                overbought_count = 0
                if rsi and rsi > 75:  # 从70提高到75
                    overbought_count += 1
                if kdj_k and kdj_k > 75:  # 从70提高到75
                    overbought_count += 1
                if overbought_count >= 2:
                    risk_score += 10  # 从15降低到10
                    factors.append('多个技术指标同时超买')
                elif overbought_count >= 1:
                    risk_score += 3  # 从5降低到3
                    factors.append('技术指标超买')
            
            # 3. 技术面与基本面背离风险（适当放宽阈值）
            if technical_score > 30 and fundamental_score < 12:  # 从25/15调整为30/12，放宽要求
                score_gap = technical_score - fundamental_score
                if score_gap > 20:  # 从15提高到20，只对严重背离扣分
                    risk_score += 20  # 从25降低到20
                    factors.append(f'技术面与基本面严重背离(技术面{technical_score:.1f}分，基本面{fundamental_score:.1f}分)')
                elif score_gap > 15:  # 从10提高到15
                    risk_score += 12  # 从18降低到12
                    factors.append(f'技术面与基本面背离(技术面{technical_score:.1f}分，基本面{fundamental_score:.1f}分)')
                elif score_gap > 10:  # 从5提高到10，只对明显差距扣分
                    risk_score += 5  # 从8降低到5
                    factors.append(f'技术面与基本面存在差距(技术面{technical_score:.1f}分，基本面{fundamental_score:.1f}分)')
            
            # 4. 价格涨幅过大但基本面不支持 - 将涨停股票也纳入评分范畴，不再过度排斥
            change_rate = basic_data.get('change_rate', 0)
            speed_60d = basic_data.get('speed_increase_60', 0)
            
            # 涨停股票（涨幅>=9.5%）：适当增加风险分数，但不再过度排斥
            if change_rate >= 9.5:
                # 涨停股票：如果基本面不支持，才增加风险分数（从40降低到15）
                if fundamental_score < 15:  # 从20降低到15
                    risk_score += 15  # 从40降低到15，大幅减少风险分数
                    factors.append(f'当日涨停({change_rate:.1f}%)但基本面评分低({fundamental_score:.1f})，需注意风险')
                elif fundamental_score < 20:
                    risk_score += 8  # 新增：基本面一般时，只增加少量风险
                    factors.append(f'当日涨停({change_rate:.1f}%)，基本面评分一般({fundamental_score:.1f})')
                else:
                    # 基本面评分较高时，涨停是强势表现，不增加风险分数
                    factors.append(f'当日涨停({change_rate:.1f}%)，基本面评分良好({fundamental_score:.1f})，强势表现')
            elif change_rate >= 7.0:
                # 接近涨停（7-9.5%）：如果基本面不支持，才增加风险分数
                if fundamental_score < 15:  # 从18降低到15
                    risk_score += 10  # 从25降低到10
                    factors.append(f'接近涨停({change_rate:.1f}%)但基本面评分低({fundamental_score:.1f})')
                elif fundamental_score < 20:
                    risk_score += 5  # 新增：基本面一般时，只增加少量风险
                    factors.append(f'接近涨停({change_rate:.1f}%)，基本面评分一般({fundamental_score:.1f})')
                else:
                    # 基本面评分较高时，接近涨停是强势表现
                    factors.append(f'接近涨停({change_rate:.1f}%)，基本面评分良好({fundamental_score:.1f})，强势表现')
            elif change_rate > 5.0 and fundamental_score < 18:
                # 大幅上涨（5-7%）：中高风险
                risk_score += 20
                factors.append(f'当日涨幅过大({change_rate:.1f}%)但基本面评分低({fundamental_score:.1f})')
            elif change_rate > 4 and fundamental_score < 15:  # 从3提高到4，从18降低到15
                risk_score += 12  # 从18降低到12
                factors.append(f'当日涨幅过大({change_rate:.1f}%)但基本面评分低({fundamental_score:.1f})')
            elif change_rate > 3 and fundamental_score < 12:  # 新增：3-4%且基本面很低才增加风险
                risk_score += 5  # 从8降低到5
                factors.append(f'当日涨幅偏高({change_rate:.1f}%)但基本面评分低({fundamental_score:.1f})')
            
            if speed_60d > 30 and fundamental_score < 15:  # 从25提高到30，从18降低到15
                risk_score += 15  # 从20降低到15
                factors.append(f'60日涨幅过大({speed_60d:.1f}%)但基本面评分低({fundamental_score:.1f})')
            elif speed_60d > 25 and fundamental_score < 12:  # 新增：25-30%且基本面很低才增加风险
                risk_score += 8  # 从10降低到8
                factors.append(f'60日涨幅偏高({speed_60d:.1f}%)但基本面评分低({fundamental_score:.1f})')
            
            # 5. 成交量异常放大但价格涨幅有限（可能是炒作）- 适当放宽阈值
            volume_ratio = basic_data.get('volume_ratio')
            if volume_ratio and change_rate is not None:
                if volume_ratio > 3.0 and abs(change_rate) < 2.0:  # 从2.5提高到3.0，从2.5降低到2.0
                    risk_score += 12  # 从15降低到12
                    factors.append(f'成交量异常放大(量比{volume_ratio:.1f})但涨幅有限({change_rate:.1f}%)')
                elif volume_ratio > 5 and change_rate < 3:  # 从4提高到5，从4降低到3
                    risk_score += 15  # 从20降低到15
                    factors.append(f'成交量极度放大(量比{volume_ratio:.1f})但涨幅不足({change_rate:.1f}%)')
                elif volume_ratio > 2.5 and abs(change_rate) < 2.5:  # 新增：2.5-3.0才增加风险
                    risk_score += 5  # 从8降低到5
                    factors.append(f'成交量放大(量比{volume_ratio:.1f})但涨幅不足({change_rate:.1f}%)')
            
            # 6. 市场情绪过热但基本面不支持
            if market_data:
                market_sentiment = market_data.get('sentiment', 0)
                market_trend = market_data.get('trend', 'neutral')
                
                if market_sentiment > 0.6 and market_trend == 'bull':
                    # 市场情绪过热
                    if fundamental_score < 15:
                        risk_score += 12
                        factors.append(f'市场情绪过热但基本面评分低({fundamental_score:.1f})')
                    elif market_score > 20 and fundamental_score < 18:
                        risk_score += 8
                        factors.append('市场环境评分高但基本面评分偏低')
            
            # 7. 高换手率但基本面不支持（适当放宽阈值）
            turnover = basic_data.get('turnoverrate', 0)
            if turnover > 20 and fundamental_score < 15:  # 从15提高到20，从18降低到15
                risk_score += 12  # 从15降低到12
                factors.append(f'换手率过高({turnover:.1f}%)但基本面评分低({fundamental_score:.1f})')
            elif turnover > 15 and fundamental_score < 12:  # 新增：15-20%且基本面很低才增加风险
                risk_score += 5  # 从8降低到5
                factors.append(f'换手率偏高({turnover:.1f}%)但基本面评分低({fundamental_score:.1f})')
            
            # 8. 综合评分过高但存在多个风险因素（适当放宽阈值）
            if total_score > 70:  # 从65提高到70
                risk_factor_count = len(factors)
                if risk_factor_count >= 3:  # 从2提高到3，需要更多风险因素
                    risk_score += 15  # 从20降低到15
                    factors.append(f'综合评分高({total_score:.1f})但存在多个风险因素({risk_factor_count}个)')
                elif risk_factor_count >= 2:  # 从1提高到2
                    risk_score += 8  # 从12降低到8
                    factors.append(f'综合评分高({total_score:.1f})但存在风险因素({risk_factor_count}个)')
            
            # 限制风险分数在0-100之间
            risk_score = min(100.0, max(0.0, risk_score))
            
            # 根据风险分数确定风险等级（平衡风险控制与选股能力）
            # 适当提高阈值，避免过度敏感，确保能选出正常能买的股票
            if risk_score >= 45:  # 从35提高到45，避免正常股票被误判为高风险
                risk_level = 'high'
                # 高风险：降级3级（strong_buy -> sell, buy -> strong_sell）
                adjustment = 3
            elif risk_score >= 30:  # 从20提高到30，避免正常股票被误判为中风险
                risk_level = 'medium'
                # 中风险：降级2级（strong_buy -> hold, buy -> sell）
                adjustment = 2
            elif risk_score >= 15:  # 从10提高到15，轻微风险也降级，但阈值提高
                risk_level = 'low_medium'
                # 低中风险：降级1级
                adjustment = 1
            else:
                risk_level = 'low'
                adjustment = 0
            
        except Exception as e:
            logger.error(f"评估高估风险失败: {e}", exc_info=True)
            risk_level = 'low'
            risk_score = 0.0
            adjustment = 0
        
        return {
            'risk_level': risk_level,
            'risk_score': self._format_score(risk_score, 2),
            'factors': factors,
            'adjustment': adjustment
        }
    
    def _determine_risk_level(
        self,
        total_score: float,
        basic_data: Dict[str, Any],
        indicators_data: Optional[Dict[str, Any]]
    ) -> str:
        """
        确定综合风险等级
        
        算法逻辑：
        1. 加权风险计算：结合评分表现、价格波动、市值规模等多个因子。
        2. 市值风险补偿：对小盘股 (市值 < 50亿) 增加风险权重，反映流动性风险。
        3. 阈值划分：根据累计风险分划分为低 (Low)、中 (Medium)、高 (High) 三个等级。
        """
        risk_factors = 0.0
        
        # 1. 评分低 (基础权重 1.0)
        if total_score < 40:
            risk_factors += 1.5 # 极低分风险更高
        elif total_score < 50:
            risk_factors += 1.0
        
        # 2. 高波动 (基础权重 1.0)
        amplitude = basic_data.get('amplitude', 0)
        if amplitude > 15:
            risk_factors += 1.5 # 极高波动
        elif amplitude > 10:
            risk_factors += 1.0
        
        # 3. 高换手率 (基础权重 0.8)
        turnover = basic_data.get('turnoverrate', 0)
        if turnover > 30:
            risk_factors += 1.2
        elif turnover > 20:
            risk_factors += 0.8
        
        # 4. 高负债率 (基础权重 0.5)
        debt_ratio = basic_data.get('debt_asset_ratio', 0)
        if debt_ratio > 85:
            risk_factors += 1.0
        elif debt_ratio > 70:
            risk_factors += 0.5
        
        # 5. 技术指标超买 (基础权重 1.2)
        if indicators_data:
            rsi = indicators_data.get('rsi', 50)
            if rsi > 85:
                risk_factors += 1.5
            elif rsi > 80:
                risk_factors += 1.2
        
        # 6. 市值因素 (新增：小盘股风险加成)
        market_cap = basic_data.get('market_cap', 100) # 假设默认100亿
        if market_cap < 30: # 30亿以下小盘股
            risk_factors += 0.5
            
        # 综合判定阈值
        if risk_factors >= 4.0:
            return 'high'
        elif risk_factors >= 2.5:
            return 'medium'
        else:
            return 'low'
    
    def _determine_recommendation(
        self, 
        total_score: float, 
        risk_level: str,
        overvaluation_risk: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        确定最终推荐建议
        
        算法逻辑：
        1. 矩阵映射：基于“总分”与“综合风险等级”两个维度进行二维矩阵匹配。
        2. 降级逻辑：即使总分极高，如果高估风险 (overvaluation_risk) 为 'high'，则强制将建议降级（最高降两级）。
        3. 建议分布：
           - 强力买入：总分 >= 85 且 低风险。
           - 买入：总分 >= 75 且 低/中风险。
           - 持有：总分 >= 65 且 非高风险。
           - 观望：总分 >= 50 或 存在中高风险。
           - 卖出/强力卖出：总分 < 50 或 极高风险。
        """
        # 1. 基础映射矩阵 (基于总分和风险等级)
        if risk_level == 'high':
            if total_score >= 80: base = 'hold'      # 极高分但高风险，仅持股
            elif total_score >= 60: base = 'sell'
            else: base = 'strong_sell'
        elif risk_level == 'medium':
            if total_score >= 85: base = 'strong_buy' # 极高分抵消中风险
            elif total_score >= 70: base = 'buy'
            elif total_score >= 50: base = 'hold'
            elif total_score >= 30: base = 'sell'
            else: base = 'strong_sell'
        else: # low risk
            if total_score >= 80: base = 'strong_buy'
            elif total_score >= 60: base = 'buy'
            elif total_score >= 40: base = 'hold'
            elif total_score >= 20: base = 'sell'
            else: base = 'strong_sell'
            
        base_recommendation = base
        
        # 2. 考虑高估风险进行二次调整
        if overvaluation_risk:
            adjustment = overvaluation_risk.get('adjustment', 0)
            if adjustment > 0:
                recommendation_levels = ['strong_sell', 'sell', 'hold', 'buy', 'strong_buy']
                try:
                    current_index = recommendation_levels.index(base_recommendation)
                    # 降级 adjustment 级
                    new_index = max(0, current_index - adjustment)
                    base_recommendation = recommendation_levels[new_index]
                    if adjustment > 0:
                        logger.info(f"因高估风险降级: {recommendation_levels[current_index]} -> {base_recommendation} (-{adjustment})")
                except ValueError:
                    pass
                    
        return base_recommendation

