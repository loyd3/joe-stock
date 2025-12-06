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
from decimal import Decimal, ROUND_HALF_UP

logger = logging.getLogger(__name__)


@dataclass
class StockScore:
    """股票评分结果"""
    code: str
    name: str
    date: str
    total_score: float  # 总分 (0-100)
    fundamental_score: float  # 基本面评分 (0-30)
    technical_score: float  # 技术面评分 (0-55)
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
        # 评分权重配置（移除新闻评分，重新分配权重，确保总分能到100分）
        # 各维度满分：基本面30分，技术面55分，资金面15分，市场15分
        # 权重计算：需要将各维度分数归一化到100分
        self.weights = {
            'fundamental': 1.0,   # 基本面权重 1.0（30分满分）
            'technical': 1.0,     # 技术面权重 1.0（55分满分）
            'capital': 1.0,       # 资金面权重 1.0（15分满分）
            'market': 1.0,        # 市场环境权重 1.0（15分满分）
        }
        # 总分 = 30 + 55 + 15 + 15 = 115分（超过100分，但实际会限制在合理范围）
        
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
        
        # 1. 基本面评分
        fundamental_score, fundamental_details = self._calculate_fundamental_score(basic_data)
        
        # 2. 技术面评分
        technical_score, technical_details = self._calculate_technical_score(
            basic_data, indicators_data, market_data
        )
        
        # 3. 资金面评分
        capital_score, capital_details = self._calculate_capital_score(basic_data)
        
        # 4. 市场环境评分（移除新闻评分）
        market_score, market_details = self._calculate_market_score(
            code, name, basic_data, market_data
        )
        
        # 5. 计算总分（移除新闻评分，直接相加）
        # 各维度分数：基本面(0-30) + 技术面(0-60) + 资金面(0-15) + 市场(0-15) = 总分(0-120)
        # 注意：技术面评分包括：K线形态(12分) + 策略匹配(8分) + 买卖信号(5分) + 趋势指标(10分) + 扩展技术指标(12分) + 价格趋势(8分) + 成交量(4分) + 相对强度(1分) + 波动率(1分) = 61分
        # 实际总分可能超过100，但这是合理的，因为技术面分析更全面（包含K线形态、趋势强度、多技术指标组合、相对强度、波动率等）
        # 使用 Decimal 进行精确计算，避免浮点数精度问题
        total_score = float(
            Decimal(str(fundamental_score)) +
            Decimal(str(technical_score)) +
            Decimal(str(capital_score)) +
            Decimal(str(market_score))
        )
        
        # 格式化所有分数，确保至少保留两位小数
        total_score = self._format_score(total_score, 2)
        fundamental_score = self._format_score(fundamental_score, 2)
        technical_score = self._format_score(technical_score, 2)
        capital_score = self._format_score(capital_score, 2)
        market_score = self._format_score(market_score, 2)
        
        # 7. 确定风险等级和推荐等级
        risk_level = self._determine_risk_level(total_score, basic_data, indicators_data)
        recommendation = self._determine_recommendation(total_score, risk_level)
        
        # 6. 构建详细评分信息（移除新闻评分）
        details = {
            'fundamental': fundamental_details,
            'technical': technical_details,
            'capital': capital_details,
            'market': market_details,
            'weights': self.weights,
        }
        
        score = StockScore(
            code=code,
            name=name,
            date=date_str,
            total_score=total_score,
            fundamental_score=fundamental_score,
            technical_score=technical_score,
            capital_score=capital_score,
            news_score=0.0,  # 新闻评分设为0
            market_score=market_score,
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
            quality_details = {}
            
            # 毛利率 (3分) - 放宽标准，给基础分
            gross_margin = basic_data.get('sale_gpr')
            gross_margin_score = 0.5  # 基础分
            if gross_margin:
                if gross_margin >= 30:
                    gross_margin_score = 3.0
                elif gross_margin >= 20:
                    gross_margin_score = 2.5
                elif gross_margin >= 10:
                    gross_margin_score = 2.0
                elif gross_margin >= 0:
                    gross_margin_score = 1.0
            quality_score += gross_margin_score
            quality_details['gross_margin'] = {'value': gross_margin, 'score': gross_margin_score}
            
            # 资产负债率 (3分) - 越低越好，放宽标准
            debt_ratio = basic_data.get('debt_asset_ratio')
            debt_ratio_score = 1.0  # 基础分
            if debt_ratio is not None:
                if debt_ratio <= 40:
                    debt_ratio_score = 3.0
                elif debt_ratio <= 60:
                    debt_ratio_score = 2.5
                elif debt_ratio <= 75:
                    debt_ratio_score = 2.0
                elif debt_ratio <= 90:
                    debt_ratio_score = 1.5
                else:
                    debt_ratio_score = 0.5  # 即使负债率高也给基础分
            quality_score += debt_ratio_score
            quality_details['debt_ratio'] = {'value': debt_ratio, 'score': debt_ratio_score}
            
            # 净利润增长率 (2分) - 放宽标准，给基础分
            profit_growth = basic_data.get('netprofit_yoy_ratio')
            profit_growth_score = 1.0  # 基础分
            if profit_growth is not None:
                if profit_growth >= 20:
                    profit_growth_score = 2.0
                elif profit_growth >= 10:
                    profit_growth_score = 1.8
                elif profit_growth >= 0:
                    profit_growth_score = 1.5
                elif profit_growth >= -10:
                    profit_growth_score = 1.2
                else:
                    profit_growth_score = 1.0  # 即使负增长也给基础分
            quality_score += profit_growth_score
            quality_details['profit_growth'] = {'value': profit_growth, 'score': profit_growth_score}
            
            # 营收增长率 (2分) - 新增：评估公司成长性
            revenue_growth = basic_data.get('toi_yoy_ratio')
            revenue_growth_score = 0.5  # 基础分
            if revenue_growth is not None:
                if revenue_growth >= 20:
                    revenue_growth_score = 2.0
                elif revenue_growth >= 10:
                    revenue_growth_score = 1.5
                elif revenue_growth >= 0:
                    revenue_growth_score = 1.0
                elif revenue_growth >= -10:
                    revenue_growth_score = 0.8
                else:
                    revenue_growth_score = 0.5  # 即使负增长也给基础分
            quality_score += revenue_growth_score
            quality_details['revenue_growth'] = {'value': revenue_growth, 'score': revenue_growth_score}
            
            # EPS每股收益分析 (1分) - 新增：评估盈利能力
            eps = basic_data.get('basic_eps')
            eps_score = 0.3  # 基础分
            if eps is not None:
                if eps >= 1.0:  # 每股收益1元以上
                    eps_score = 1.0
                elif eps >= 0.5:  # 每股收益0.5-1元
                    eps_score = 0.8
                elif eps >= 0.1:  # 每股收益0.1-0.5元
                    eps_score = 0.6
                elif eps >= 0:  # 每股收益为正
                    eps_score = 0.4
                else:  # 每股收益为负
                    eps_score = 0.2
            quality_score += eps_score
            quality_details['eps'] = {'value': eps, 'score': eps_score}
            
            # BVPS每股净资产分析 (1分) - 新增：评估资产质量
            bvps = basic_data.get('bvps')
            bvps_score = 0.3  # 基础分
            if bvps is not None:
                if bvps >= 5.0:  # 每股净资产5元以上
                    bvps_score = 1.0
                elif bvps >= 3.0:  # 每股净资产3-5元
                    bvps_score = 0.8
                elif bvps >= 1.0:  # 每股净资产1-3元
                    bvps_score = 0.6
                elif bvps >= 0:  # 每股净资产为正
                    bvps_score = 0.4
                else:  # 每股净资产为负
                    bvps_score = 0.2
            quality_score += bvps_score
            quality_details['bvps'] = {'value': bvps, 'score': bvps_score}
            
            details.update(quality_details)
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
        """计算技术面评分 (0-60分)，重点结合K线形态、策略数据、买入/卖出信号、趋势强度、多技术指标组合、相对强度和波动率分析"""
        score = 0.0
        details = {}
        
        try:
            # 1. 技术形态和策略评分（核心部分，20分：K线形态12分 + 策略8分）
            pattern_strategy_score = 0.0
            
            # 1.1 K线形态评分（12分，提升权重，纳入更多形态）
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
            
            # K线形态得分限制在-12到12分之间
            kline_score = max(-12.0, min(12.0, kline_score))
            # 转换为0-12分（负分转为0，正分保持）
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
            
            # 1.2 策略匹配评分（8分，略微提升）
            strategy_score = 0.0
            strategy_matches = basic_data.get('strategy_matches', [])
            
            if strategy_matches:
                # 策略重要性分级
                high_value_strategies = [
                    'cn_stock_strategy_keep_increasing',      # 均线多头策略（高价值）
                    'cn_stock_strategy_breakthrough_platform', # 突破平台策略（高价值）
                    'cn_stock_strategy_turtle_trade',          # 海龟交易法则（高价值）
                    'cn_stock_strategy_low_backtrace_increase', # 无大幅回撤策略（高价值）
                ]
                
                medium_value_strategies = [
                    'cn_stock_strategy_enter',                # 放量上涨策略
                    'cn_stock_strategy_backtrace_ma250',      # 回踩年线策略
                    'cn_stock_strategy_high_tight_flag',      # 高而窄的旗形策略
                    'cn_stock_strategy_low_atr',              # 低ATR成长策略
                ]
                
                # 计算策略得分
                high_count = sum(1 for s in strategy_matches if s in high_value_strategies)
                medium_count = sum(1 for s in strategy_matches if s in medium_value_strategies)
                other_count = len(strategy_matches) - high_count - medium_count
                
                # 高价值策略：每个2.0分
                # 中等价值策略：每个1.0分
                # 其他策略：每个0.5分
                strategy_score = (high_count * 2.0) + (medium_count * 1.0) + (other_count * 0.5)
                
                # 策略数量奖励（多个策略叠加有额外奖励）
                if len(strategy_matches) >= 3:
                    strategy_score += 1.0  # 3个或以上策略额外奖励
                elif len(strategy_matches) >= 2:
                    strategy_score += 0.5  # 2个策略额外奖励
                
                # 限制在8分以内
                strategy_score = min(8.0, strategy_score)
            else:
                strategy_score = 0.0
            
            pattern_strategy_score += strategy_score
            
            details['strategy_matches'] = {
                'value': strategy_matches,
                'score': strategy_score,
                'count': len(strategy_matches) if strategy_matches else 0
            }
            
            # 技术形态和策略总分（20分：K线形态12分 + 策略8分）
            score += min(pattern_strategy_score, 20.0)
            
            # 1.3 买入/卖出信号和计数指标评分（5分）
            signal_score = 0.0
            
            # 买入信号评分（3分）
            has_buy_signal = basic_data.get('has_buy_signal', False)
            consecutive_buy_days = basic_data.get('consecutive_buy_days', 0)
            
            if has_buy_signal:
                # 基础买入信号：1.5分
                signal_score += 1.5
                # 连续买入天数奖励（计数指标）
                if consecutive_buy_days >= 3:
                    signal_score += 1.5  # 连续3天或以上买入，额外奖励
                elif consecutive_buy_days >= 2:
                    signal_score += 0.8  # 连续2天买入，中等奖励
                else:
                    signal_score += 0.2  # 单日买入信号，少量奖励
            else:
                # 没有买入信号，但检查是否有连续买入历史（可能刚结束）
                if consecutive_buy_days > 0:
                    signal_score += 0.3  # 最近有买入历史，给少量分
            
            # 卖出信号评分（扣分，最多扣2分）
            has_sell_signal = basic_data.get('has_sell_signal', False)
            consecutive_sell_days = basic_data.get('consecutive_sell_days', 0)
            
            if has_sell_signal:
                # 基础卖出信号：扣1.0分
                signal_score -= 1.0
                # 连续卖出天数惩罚（计数指标）
                if consecutive_sell_days >= 3:
                    signal_score -= 1.0  # 连续3天或以上卖出，额外扣分
                elif consecutive_sell_days >= 2:
                    signal_score -= 0.5  # 连续2天卖出，中等扣分
                else:
                    signal_score -= 0.2  # 单日卖出信号，少量扣分
            else:
                # 没有卖出信号，但检查是否有连续卖出历史（可能刚结束）
                if consecutive_sell_days > 0:
                    signal_score -= 0.2  # 最近有卖出历史，少量扣分
            
            # 信号得分限制在-2到5分之间，但最终只加正分（负分会从总分中扣除）
            signal_score = max(-2.0, min(5.0, signal_score))
            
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
            
            # 买入/卖出信号评分（最多5分，负分会降低总分）
            score += min(max(0.0, signal_score), 5.0)
            
            # 2. 趋势指标评分（10分）
            trend_score = 0.0
            
            # MACD (3.5分)
            macd = None
            macds = None
            macdh = None
            macd_score = 0.5  # 基础分
            
            if indicators_data:
                macd = indicators_data.get('macd')
                macds = indicators_data.get('macds')
                macdh = indicators_data.get('macdh')
                if macd is not None and macds is not None and macdh is not None:
                    # MACD金叉且MACD柱为正（强烈看涨）
                    if macd > macds and macdh > 0:
                        macd_score = 3.5
                    # MACD金叉但MACD柱为负（看涨但较弱）
                    elif macd > macds:
                        macd_score = 2.5
                    # MACD柱为正但未金叉（有上涨动能）
                    elif macdh > 0:
                        macd_score = 2.0
                    # MACD死叉且MACD柱为负（看跌）
                    elif macd < macds and macdh < 0:
                        macd_score = 0.5
                    # 其他情况（中性）
                    else:
                        macd_score = 1.0
                else:
                    macd_score = 0.5  # 没有MACD数据给基础分
            
            trend_score += macd_score
            details['macd'] = {'value': {'macd': macd, 'macds': macds, 'macdh': macdh}, 'score': macd_score}
            
            # KDJ (3.5分)
            kdj_k = None
            kdj_d = None
            kdj_j = None
            kdj_score = 0.5  # 基础分
            
            if indicators_data:
                kdj_k = indicators_data.get('kdj_k')
                kdj_d = indicators_data.get('kdj_d')
                kdj_j = indicators_data.get('kdj_j')
                if kdj_k is not None and kdj_d is not None and kdj_j is not None:
                    # KDJ金叉且在合理区间（20-80为最佳）
                    if kdj_k > kdj_d and 20 <= kdj_k <= 80:
                        kdj_score = 3.5
                    # KDJ金叉但接近超买区
                    elif kdj_k > kdj_d and 80 < kdj_k <= 90:
                        kdj_score = 2.5
                    # KDJ金叉但接近超卖区
                    elif kdj_k > kdj_d and 10 <= kdj_k < 20:
                        kdj_score = 3.0
                    # KDJ在超卖区（可能反弹）
                    elif kdj_k < 20:
                        kdj_score = 2.0
                    # KDJ死叉
                    elif kdj_k < kdj_d:
                        kdj_score = 0.5
                    # KDJ在超买区
                    elif kdj_k > 80:
                        kdj_score = 1.0
                    else:
                        kdj_score = 1.5
                else:
                    kdj_score = 0.5  # 没有KDJ数据给基础分
            
            trend_score += kdj_score
            details['kdj'] = {'value': {'k': kdj_k, 'd': kdj_d, 'j': kdj_j}, 'score': kdj_score}
            
            # RSI (3分)
            rsi = None
            rsi_score = 1.0  # 基础分（中性）
            
            if indicators_data:
                rsi = indicators_data.get('rsi')
                if rsi is not None:
                    # RSI在最佳区间（30-70）
                    if 30 <= rsi <= 70:
                        rsi_score = 3.0
                    # RSI在合理区间（20-30或70-80）
                    elif 20 <= rsi < 30 or 70 < rsi <= 80:
                        rsi_score = 2.0
                    # RSI在超卖区（可能反弹）
                    elif rsi < 20:
                        rsi_score = 1.5
                    # RSI在超买区（可能回调）
                    elif rsi > 80:
                        rsi_score = 1.0
                    # RSI极端超卖
                    elif rsi < 10:
                        rsi_score = 0.5
                    # RSI极端超买
                    elif rsi > 90:
                        rsi_score = 0.3
                    else:
                        rsi_score = 1.0
                else:
                    rsi_score = 1.0  # 没有RSI数据给基础分
            
            trend_score += rsi_score
            details['rsi'] = {'value': rsi, 'score': rsi_score}
            
            # 趋势指标总分（MACD 3.5分 + KDJ 3.5分 + RSI 3分 = 10分）
            score += min(trend_score, 10.0)
            
            # 2.1 趋势强度分析（新增，3分）- 多周期均线系统分析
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
                if cci is not None:
                    if cci > 100:
                        cci_score = 1.5  # 强势上涨
                    elif cci > 0:
                        cci_score = 1.0  # 上涨趋势
                    elif cci > -100:
                        cci_score = 0.5  # 下跌趋势
                    else:
                        cci_score = 0.3  # 强势下跌
                    extended_indicators_score += cci_score
                    extended_details['cci'] = {'value': cci, 'score': cci_score}
                
                # WR威廉指标分析 (1.5分)
                wr_6 = indicators_data.get('wr_6')
                if wr_6 is not None:
                    # WR在-20到-80之间为正常区间
                    if -20 <= wr_6 <= -80:
                        wr_score = 1.5
                    # WR > -20（超买）
                    elif wr_6 > -20:
                        wr_score = 0.5
                    # WR < -80（超卖，可能反弹）
                    else:
                        wr_score = 1.2
                    extended_indicators_score += wr_score
                    extended_details['wr'] = {'value': wr_6, 'score': wr_score}
                
                # CR能量指标分析 (1.5分)
                cr = indicators_data.get('cr')
                cr_ma1 = indicators_data.get('cr_ma1')
                cr_ma2 = indicators_data.get('cr_ma2')
                if cr is not None:
                    cr_score = 0.5  # 基础分
                    # CR在合理区间（40-300）
                    if 40 <= cr <= 300:
                        cr_score = 1.5
                    # CR > 300（能量过强，可能回调）
                    elif cr > 300:
                        cr_score = 1.0
                    # CR < 40（能量不足）
                    else:
                        cr_score = 0.5
                    
                    # CR与均线关系
                    if cr_ma1 is not None and cr_ma2 is not None:
                        if cr > cr_ma1 > cr_ma2:  # CR在均线上方，能量充足
                            cr_score += 0.3
                        elif cr < cr_ma1 < cr_ma2:  # CR在均线下方，能量不足
                            cr_score -= 0.2
                    
                    extended_indicators_score += max(0.0, min(cr_score, 1.5))
                    extended_details['cr'] = {'value': {'cr': cr, 'cr_ma1': cr_ma1, 'cr_ma2': cr_ma2}, 'score': max(0.0, min(cr_score, 1.5))}
                
                # ADX趋向指标分析 (1.5分)
                adx = indicators_data.get('adx')
                pdi = indicators_data.get('pdi')
                mdi = indicators_data.get('mdi')
                if adx is not None:
                    adx_score = 0.5  # 基础分
                    # ADX > 25（趋势明显）
                    if adx > 25:
                        adx_score = 1.5
                        # ADX > 50（趋势非常强烈）
                        if adx > 50:
                            adx_score = 1.5
                    # ADX在20-25之间（趋势形成中）
                    elif adx >= 20:
                        adx_score = 1.0
                    # ADX < 20（无明确趋势）
                    else:
                        adx_score = 0.5
                    
                    # +DI和-DI关系
                    if pdi is not None and mdi is not None:
                        if pdi > mdi and adx > 20:  # 上升趋势
                            adx_score += 0.3
                        elif mdi > pdi and adx > 20:  # 下降趋势
                            adx_score -= 0.2
                    
                    extended_indicators_score += max(0.0, min(adx_score, 1.5))
                    extended_details['adx'] = {'value': {'adx': adx, 'pdi': pdi, 'mdi': mdi}, 'score': max(0.0, min(adx_score, 1.5))}
                
                # OBV能量潮分析 (1分) - 增强：结合价格趋势
                obv = indicators_data.get('obv')
                close_price = indicators_data.get('close') or basic_data.get('new_price') or basic_data.get('close_price')
                change_rate = basic_data.get('change_rate', 0)
                obv_score = 0.5  # 基础分
                if obv is not None:
                    # OBV上升表示资金流入，下降表示资金流出
                    if obv > 0:
                        obv_score = 1.0
                        # 价涨量增（OBV与价格同向，资金流入推动上涨）
                        if change_rate > 0:
                            obv_score = 1.0
                        # 价跌但OBV为正（可能见底，资金在流入）
                        elif change_rate < -2:
                            obv_score = 0.8
                    else:
                        obv_score = 0.3  # OBV为负，资金流出
                extended_indicators_score += obv_score
                extended_details['obv'] = {'value': obv, 'score': obv_score}
                
                # VR成交量变异率分析 (1分) - 新增
                vr = indicators_data.get('vr')
                vr_ma = indicators_data.get('vr_6_sma') or indicators_data.get('vr_ma')
                if vr is not None:
                    vr_score = 0.5  # 基础分
                    # VR在合理区间（80-150为最佳）
                    if 80 <= vr <= 150:
                        vr_score = 1.0
                    # VR > 150（成交量活跃，可能过热）
                    elif vr > 150:
                        vr_score = 0.8
                    # VR < 80（成交量不足）
                    elif vr >= 40:
                        vr_score = 0.6
                    else:
                        vr_score = 0.3
                    
                    # VR与均线关系
                    if vr_ma is not None:
                        if vr > vr_ma:
                            vr_score += 0.2  # VR在均线上方，成交量活跃
                    
                    extended_indicators_score += min(vr_score, 1.0)
                    extended_details['vr'] = {'value': {'vr': vr, 'vr_ma': vr_ma}, 'score': min(vr_score, 1.0)}
                
                # MFI资金流量指标分析 (1分) - 新增
                mfi = indicators_data.get('mfi')
                if mfi is not None:
                    mfi_score = 0.5  # 基础分
                    # MFI在合理区间（20-80为最佳）
                    if 20 <= mfi <= 80:
                        mfi_score = 1.0
                    # MFI > 80（超买，可能回调）
                    elif mfi > 80:
                        mfi_score = 0.7
                    # MFI < 20（超卖，可能反弹）
                    elif mfi < 20:
                        mfi_score = 0.8
                    else:
                        mfi_score = 0.5
                    extended_indicators_score += mfi_score
                    extended_details['mfi'] = {'value': mfi, 'score': mfi_score}
                
                # BIAS乖离率分析 (0.5分) - 新增
                bias = indicators_data.get('bias')
                if bias is not None:
                    bias_score = 0.3  # 基础分
                    # BIAS在合理区间（-5%到5%为最佳）
                    if -5 <= bias <= 5:
                        bias_score = 0.5
                    # BIAS < -10（超卖，可能反弹）
                    elif bias < -10:
                        bias_score = 0.4
                    # BIAS > 10（超买，可能回调）
                    elif bias > 10:
                        bias_score = 0.2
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
                
                # SAR抛物线转向指标分析 (1分) - 新增
                sar = indicators_data.get('sar')
                close_price = indicators_data.get('close') or basic_data.get('new_price')
                if sar is not None and close_price is not None:
                    sar_score = 0.5  # 基础分
                    # SAR在价格下方（看涨信号）
                    if close_price > sar:
                        sar_score = 1.0
                        # 价格远离SAR（趋势强劲）
                        if (close_price - sar) / sar > 0.05:
                            sar_score = 1.0
                    # SAR在价格上方（看跌信号）
                    else:
                        sar_score = 0.2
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
            
            # 扩展技术指标总分（最多12分，包含新增的SAR、PSY、AR/BR、EMV、SuperTrend、VHF）
            score += min(extended_indicators_score, 12.0)
            details['extended_indicators'] = extended_details
            
            # 3. 价格趋势评分 (8分) - 增加相对强度和波动率分析
            price_score = 0.0
            
            # 涨跌幅 (3分)
            change_rate = basic_data.get('change_rate', 0)
            if change_rate > 0:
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
            details['change_rate'] = {'value': change_rate, 'score': price_score}
            
            # 60日涨跌幅 (3分)
            speed_60d = basic_data.get('speed_increase_60')
            if speed_60d:
                if speed_60d >= 15:
                    price_score += 3.0
                elif speed_60d >= 5:
                    price_score += 2.5
                elif speed_60d >= 0:
                    price_score += 2.0
                elif speed_60d >= -5:
                    price_score += 1.5
                elif speed_60d >= -15:
                    price_score += 1.0
                else:
                    price_score += 0.5  # 即使大幅下跌也给基础分
            else:
                price_score += 0.5  # 没有数据也给基础分
            details['speed_60d'] = {'value': speed_60d, 'score': price_score - details.get('change_rate', {}).get('score', 0)}
            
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
            
            # 波动率分析 (1分) - 新增：使用ATR和振幅评估风险
            volatility_score = 0.5  # 基础分
            atr = indicators_data.get('atr') if indicators_data else None
            amplitude = basic_data.get('amplitude', 0)
            close_price = basic_data.get('new_price') or (indicators_data.get('close') if indicators_data else None)
            
            if atr is not None and close_price is not None and close_price > 0:
                # ATR相对价格比率（波动率）
                atr_ratio = (atr / close_price) * 100
                if 1 <= atr_ratio <= 3:  # 合理波动率
                    volatility_score = 1.0
                elif 3 < atr_ratio <= 5:  # 中等波动率
                    volatility_score = 0.7
                elif atr_ratio > 5:  # 高波动率（风险较高）
                    volatility_score = 0.3
                else:  # 低波动率（可能缺乏活力）
                    volatility_score = 0.6
                details['atr_ratio'] = {'value': atr_ratio, 'score': volatility_score}
            
            # 振幅分析
            if amplitude > 0:
                if 2 <= amplitude <= 5:  # 合理振幅
                    volatility_score = max(volatility_score, 0.8)
                elif 5 < amplitude <= 8:  # 中等振幅
                    volatility_score = max(volatility_score, 0.6)
                elif amplitude > 8:  # 高振幅（风险较高）
                    volatility_score = max(volatility_score, 0.3)
                else:  # 低振幅
                    volatility_score = max(volatility_score, 0.5)
                details['amplitude'] = {'value': amplitude, 'score': volatility_score}
            
            price_score += volatility_score
            details['volatility'] = {'score': volatility_score}
            
            score += min(price_score, 8.0)  # 价格趋势总分最多8分（从6分增加到8分）
            details['price_trend'] = min(price_score, 8.0)
            
            # 4. 成交量评分 (4分) - 增强量价配合分析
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
            score += min(volume_score, 4.0)
            
        except Exception as e:
            logger.error(f"计算技术面评分失败: {e}", exc_info=True)
        
        # 确保分数在0-55范围内
        # 技术形态和策略20分（K线形态12分 + 策略8分）+ 买入/卖出信号5分 + 趋势指标10分 + 趋势强度3分 + 扩展技术指标8分 + 价格趋势6分 + 成交量4分 = 55分
        score = max(0, min(55, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_capital_score(self, basic_data: Dict[str, Any]) -> tuple:
        """计算资金面评分 (0-15分) - 增强：增加换手率与成交量的关系分析"""
        score = 0.0
        details = {}
        
        try:
            # 1. 成交额评分 (7分) - 放宽标准，给基础分
            amount_score = 2.0  # 基础分
            deal_amount = basic_data.get('deal_amount') or basic_data.get('amount')
            if deal_amount:
                # 成交额越大，流动性越好
                if deal_amount >= 5_0000_0000:  # 5亿
                    amount_score = 7.0
                elif deal_amount >= 1_0000_0000:  # 1亿
                    amount_score = 6.5
                elif deal_amount >= 5000_0000:  # 5000万
                    amount_score = 6.0
                elif deal_amount >= 2000_0000:  # 2000万
                    amount_score = 4.5
                elif deal_amount >= 1000_0000:  # 1000万
                    amount_score = 3.5
                else:
                    amount_score = 2.0  # 即使成交额很小也给基础分
            # 没有数据时使用基础分
            details['deal_amount'] = {'value': deal_amount, 'score': amount_score}
            
            score += amount_score
            
            # 2. 市值评分 (5分) - 放宽标准，给基础分
            market_cap_score = 2.0  # 基础分
            total_mv = basic_data.get('total_market_cap') or basic_data.get('total_mv')
            if total_mv:
                # 中等市值（50-500亿）通常更稳定
                if 50_0000_0000 <= total_mv <= 500_0000_0000:  # 50-500亿
                    market_cap_score = 5.0
                elif 20_0000_0000 <= total_mv < 50_0000_0000 or 500_0000_0000 < total_mv <= 1000_0000_0000:
                    market_cap_score = 4.5
                elif total_mv > 1000_0000_0000:  # 1000亿以上
                    market_cap_score = 4.0
                elif 10_0000_0000 <= total_mv < 20_0000_0000:
                    market_cap_score = 3.5
                elif 5_0000_0000 <= total_mv < 10_0000_0000:
                    market_cap_score = 3.0
                else:
                    market_cap_score = 2.0  # 即使市值很小也给基础分
            # 没有数据时使用基础分
            details['market_cap'] = {'value': total_mv, 'score': market_cap_score}
            
            score += market_cap_score
            
            # 3. 资金活跃度评分（新增，3分）- 结合换手率和成交额
            liquidity_score = 1.0  # 基础分
            turnover = basic_data.get('turnoverrate')
            volume_ratio = basic_data.get('volume_ratio')
            
            if turnover and deal_amount:
                # 换手率在合理区间（2-12%）且成交额较大，说明资金活跃
                if 2 <= turnover <= 12 and deal_amount >= 2000_0000:
                    liquidity_score = 3.0
                # 换手率较高（12-25%）且成交额大，说明非常活跃
                elif 12 < turnover <= 25 and deal_amount >= 5000_0000:
                    liquidity_score = 2.8
                # 换手率适中（1-2%或12-20%）且成交额中等
                elif (1 <= turnover < 2 or 12 < turnover <= 20) and deal_amount >= 1000_0000:
                    liquidity_score = 2.5
                # 换手率较低但成交额较大（可能是大盘股）
                elif turnover < 1 and deal_amount >= 1_0000_0000:
                    liquidity_score = 2.0
                # 换手率较高但成交额较小（可能是小盘股）
                elif turnover > 20 and deal_amount < 2000_0000:
                    liquidity_score = 1.5
                else:
                    liquidity_score = 1.0
            
            # 结合量比分析
            if volume_ratio:
                if volume_ratio > 1.5 and liquidity_score < 3.0:
                    liquidity_score += 0.3  # 量比大，资金活跃度提升
                elif volume_ratio < 0.5:
                    liquidity_score -= 0.2  # 量比小，资金活跃度降低
            
            liquidity_score = max(0.5, min(3.0, liquidity_score))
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
        
        # 确保分数在0-15范围内
        score = max(0, min(15, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_news_score(
        self,
        code: str,
        name: str,
        news_data: Optional[List[Dict[str, Any]]]
    ) -> tuple:
        """计算新闻评分 (0-15分) - 无新闻时评分为0"""
        score = 0.0
        details = {}
        
        try:
            if not news_data or len(news_data) == 0:
                details['message'] = '无新闻数据，评分为0'
                score = self._format_score(0.0, 2)
                details['total'] = score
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
                # 正面新闻占比 (10分)
                positive_ratio = positive_count / total_news
                if positive_ratio >= 0.6:
                    score += 10.0
                elif positive_ratio >= 0.4:
                    score += 8.0
                elif positive_ratio >= 0.2:
                    score += 6.0
                elif positive_ratio >= 0.1:
                    score += 4.0
                else:
                    score += 2.0  # 即使正面新闻较少也加分
                
                # 负面新闻占比 (扣分)
                negative_ratio = negative_count / total_news
                if negative_ratio >= 0.7:
                    score -= 5.0  # 负面新闻占主导，大幅扣分
                elif negative_ratio >= 0.5:
                    score -= 3.0
                elif negative_ratio >= 0.3:
                    score -= 1.5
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
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
        details['total'] = score
        
        return score, details
    
    def _calculate_market_score(
        self,
        code: str,
        name: str,
        basic_data: Dict[str, Any],
        market_data: Optional[Dict[str, Any]]
    ) -> tuple:
        """计算市场环境评分 (0-15分) - 基于近一周市场走势分析和板块趋势"""
        score = 7.5  # 基础分（中性市场）
        details = {}
        
        try:
            if market_data:
                # 1. 市场整体情绪评分 (5分) - 基于近一周市场走势
                market_sentiment = market_data.get('sentiment', 0)
                weekly_avg_change = market_data.get('weekly_avg_change', 0)
                sentiment_score = 0.0
                
                # 优先使用一周平均涨跌幅
                if weekly_avg_change != 0:
                    if weekly_avg_change > 2:
                        sentiment_score = 5.0  # 一周大涨，非常乐观
                    elif weekly_avg_change > 1:
                        sentiment_score = 4.0  # 一周上涨，乐观
                    elif weekly_avg_change > 0.3:
                        sentiment_score = 3.5  # 一周略涨，略乐观
                    elif weekly_avg_change > -0.3:
                        sentiment_score = 2.5  # 一周震荡，中性
                    elif weekly_avg_change > -1:
                        sentiment_score = 1.5  # 一周略跌，略悲观
                    elif weekly_avg_change > -2:
                        sentiment_score = 1.0  # 一周下跌，悲观
                    else:
                        sentiment_score = 0.0  # 一周大跌，非常悲观
                else:
                    # 使用市场情绪值
                    if market_sentiment > 0.5:
                        sentiment_score = 5.0
                    elif market_sentiment > 0.3:
                        sentiment_score = 4.0
                    elif market_sentiment > 0.1:
                        sentiment_score = 3.5
                    elif market_sentiment > -0.1:
                        sentiment_score = 2.5
                    elif market_sentiment > -0.3:
                        sentiment_score = 1.5
                    elif market_sentiment > -0.5:
                        sentiment_score = 1.0
                    else:
                        sentiment_score = 0.0
                
                score = 7.5 + (sentiment_score - 2.5)  # 以7.5为基准调整
                details['market_sentiment'] = market_sentiment
                details['weekly_avg_change'] = weekly_avg_change
                details['sentiment_score'] = sentiment_score
                
                # 2. 市场趋势评分 (4分) - 基于近一周趋势
                market_trend = market_data.get('trend', 'neutral')
                trend_score = 0.0
                
                if market_trend == 'bull':
                    trend_score = 4.0  # 牛市
                elif market_trend == 'bear':
                    trend_score = 0.0  # 熊市
                else:
                    trend_score = 2.0  # 震荡市
                
                score += (trend_score - 2.0)  # 以2.0为基准调整
                details['market_trend'] = market_trend
                details['trend_score'] = trend_score
                
                # 3. 板块趋势评分 (6分) - 重点：判断股票所属板块是否为当前市场趋势偏向的板块
                stock_industry = basic_data.get('industry', '')
                hot_industries = market_data.get('hot_industries', [])
                sector_score = 0.0
                is_hot_sector = False
                
                if stock_industry and hot_industries:
                    # 检查股票所属行业是否在热门板块列表中
                    for hot_ind in hot_industries:
                        hot_name = hot_ind.get('name', '')
                        # 模糊匹配行业名称
                        if hot_name and stock_industry:
                            if hot_name in stock_industry or stock_industry in hot_name:
                                is_hot_sector = True
                                # 根据板块热度给分
                                avg_fund_rate = hot_ind.get('avg_fund_rate', 0)
                                avg_change_rate = hot_ind.get('avg_change_rate', 0)
                                
                                # 资金流入率越高，得分越高
                                if avg_fund_rate > 5:
                                    sector_score = 6.0  # 资金大幅流入
                                elif avg_fund_rate > 2:
                                    sector_score = 5.0  # 资金明显流入
                                elif avg_fund_rate > 0.5:
                                    sector_score = 4.0  # 资金小幅流入
                                else:
                                    sector_score = 3.0  # 资金略有流入
                                
                                # 板块涨跌幅加成
                                if avg_change_rate > 3:
                                    sector_score += 1.0  # 板块大涨，额外加分
                                elif avg_change_rate > 1:
                                    sector_score += 0.5
                                
                                sector_score = min(6.0, sector_score)
                                break
                
                if not is_hot_sector:
                    # 不在热门板块，根据整体行业表现给分
                    industry_performance = market_data.get('industry_performance', 0)
                    if industry_performance > 0.2:
                        sector_score = 3.0  # 行业整体表现好
                    elif industry_performance > 0:
                        sector_score = 2.0  # 行业整体表现略好
                    elif industry_performance > -0.1:
                        sector_score = 1.5  # 行业整体表现一般
                    else:
                        sector_score = 1.0  # 行业整体表现较差
                
                score += (sector_score - 2.0)  # 以2.0为基准调整
                details['stock_industry'] = stock_industry
                details['is_hot_sector'] = is_hot_sector
                details['sector_score'] = sector_score
                details['hot_industries_count'] = len(hot_industries)
                
                # 4. 大盘涨跌幅影响 (额外调整)
                market_index_change = market_data.get('market_index_change', 0)
                index_adjustment = 0.0
                if market_index_change:
                    if market_index_change > 2:
                        index_adjustment = 0.5  # 大盘大涨，加分
                    elif market_index_change > 0.5:
                        index_adjustment = 0.3
                    elif market_index_change < -2:
                        index_adjustment = -0.5  # 大盘大跌，扣分
                    elif market_index_change < -0.5:
                        index_adjustment = -0.3
                
                score += index_adjustment
                details['market_index_change'] = market_index_change
                details['index_adjustment'] = index_adjustment
                
                # 5. 行业轮动分析（新增，额外调整，最多±1分）
                industry_rotation_score = 0.0
                stock_industry = basic_data.get('industry', '')
                
                if stock_industry and hot_industries:
                    # 检查股票所属行业在热门板块中的排名
                    for idx, hot_ind in enumerate(hot_industries[:5]):  # 只看前5个热门板块
                        hot_name = hot_ind.get('name', '')
                        if hot_name and stock_industry:
                            if hot_name in stock_industry or stock_industry in hot_name:
                                # 根据排名给分（排名越靠前，得分越高）
                                if idx == 0:
                                    industry_rotation_score = 1.0  # 第一热门板块
                                elif idx == 1:
                                    industry_rotation_score = 0.8  # 第二热门板块
                                elif idx == 2:
                                    industry_rotation_score = 0.6  # 第三热门板块
                                elif idx <= 4:
                                    industry_rotation_score = 0.4  # 前五热门板块
                                break
                
                # 如果不在热门板块，但行业整体表现好，也给少量分
                if industry_rotation_score == 0.0:
                    industry_performance = market_data.get('industry_performance', 0)
                    if industry_performance > 0.3:
                        industry_rotation_score = 0.2  # 行业整体表现好
                
                score += industry_rotation_score
                details['industry_rotation'] = {
                    'value': {
                        'stock_industry': stock_industry,
                        'is_hot_sector': industry_rotation_score > 0,
                        'rotation_score': industry_rotation_score
                    },
                    'score': industry_rotation_score
                }
            else:
                details['message'] = '无市场环境数据，使用默认中性评分'
        
        except Exception as e:
            logger.error(f"计算市场环境评分失败: {e}", exc_info=True)
        
        # 确保分数在0-15范围内
        score = max(0, min(15, score))
        # 格式化分数，确保至少保留两位小数
        score = self._format_score(score, 2)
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
        """确定推荐等级（大幅放宽标准，让更多股票能进入推荐）"""
        # 根据总分和风险等级确定推荐（大幅降低阈值）
        if total_score >= 60 and risk_level == 'low':
            return 'strong_buy'
        elif total_score >= 50 and risk_level in ['low', 'medium']:
            return 'buy'
        elif total_score >= 30:
            return 'hold'
        elif total_score >= 15:
            return 'sell'
        else:
            return 'strong_sell'

