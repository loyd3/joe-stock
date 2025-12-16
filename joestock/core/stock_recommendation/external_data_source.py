#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
外部数据源整合模块
用于获取更详尽的股票数据，包括外部API、新闻、社交媒体等
"""

import logging
import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)


class ExternalDataSource:
    """外部数据源整合"""
    
    def __init__(self):
        """初始化外部数据源"""
        self.api_keys = {
            'eastmoney': '',  # 东方财富API密钥
            'tushare': '',     # 聚宽API密钥
            'sina': '',        # 新浪财经API密钥
        }
        
        # API端点配置
        self.api_endpoints = {
            'eastmoney_news': 'http://push2.eastmoney.com/api/qt/stock/get',
            'tushare_indicators': 'http://api.tushare.pro/',
            'sina_realtime': 'http://hq.sinajs.cn/list=',
        }
        
        # 请求头配置
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        }
        
        logger.info("外部数据源初始化完成")
    
    def get_real_time_data(self, stock_codes: List[str]) -> Dict[str, Any]:
        """
        获取实时股票数据
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, Any]: 实时股票数据 {code: data_dict}
        """
        real_time_data = {}
        
        try:
            # 使用新浪财经API批量获取实时数据，提高效率
            if not stock_codes:
                return real_time_data
                
            # 将股票代码转换为新浪财经格式并批量请求
            sina_codes = []
            code_mapping = {}  # 新浪代码到原代码的映射
            
            for code in stock_codes:
                if code.startswith('6'):
                    sina_code = f'sh{code}'
                else:
                    sina_code = f'sz{code}'
                sina_codes.append(sina_code)
                code_mapping[sina_code] = code
            
            # 新浪财经支持批量请求，用逗号分隔多个代码
            batch_url = f"{self.api_endpoints['sina_realtime']}{','.join(sina_codes)}"
            response = requests.get(batch_url, headers=self.headers, timeout=10)
            response.encoding = 'gb2312'
            
            if response.status_code == 200:
                data_lines = response.text.split(';')
                
                for line in data_lines:
                    line = line.strip()
                    if not line or '=' not in line:
                        continue
                    
                    try:
                        # 解析行数据
                        code_part, data_part = line.split('=')
                        # 提取新浪代码
                        sina_code = code_part.split('_')[-1]
                        if sina_code not in code_mapping:
                            continue
                        
                        # 提取原代码
                        original_code = code_mapping[sina_code]
                        
                        # 解析数据部分
                        data_str = data_part.strip('"')
                        data_list = data_str.split(',')
                        
                        if len(data_list) >= 32:
                            real_time_data[original_code] = {
                                'name': data_list[0],
                                'open_price': float(data_list[1]),
                                'previous_close': float(data_list[2]),
                                'current_price': float(data_list[3]),
                                'high_price': float(data_list[4]),
                                'low_price': float(data_list[5]),
                                'buy_price': float(data_list[6]),
                                'sell_price': float(data_list[7]),
                                'volume': int(data_list[8]),
                                'amount': float(data_list[9]),
                                'buy1_volume': int(data_list[10]),
                                'buy1_price': float(data_list[11]),
                                'buy2_volume': int(data_list[12]),
                                'buy2_price': float(data_list[13]),
                                'buy3_volume': int(data_list[14]),
                                'buy3_price': float(data_list[15]),
                                'buy4_volume': int(data_list[16]),
                                'buy4_price': float(data_list[17]),
                                'buy5_volume': int(data_list[18]),
                                'buy5_price': float(data_list[19]),
                                'sell1_volume': int(data_list[20]),
                                'sell1_price': float(data_list[21]),
                                'sell2_volume': int(data_list[22]),
                                'sell2_price': float(data_list[23]),
                                'sell3_volume': int(data_list[24]),
                                'sell3_price': float(data_list[25]),
                                'sell4_volume': int(data_list[26]),
                                'sell4_price': float(data_list[27]),
                                'sell5_volume': int(data_list[28]),
                                'sell5_price': float(data_list[29]),
                                'date': data_list[30],
                                'time': data_list[31],
                                # 计算额外指标
                                'change': float(data_list[3]) - float(data_list[2]),
                                'change_rate': ((float(data_list[3]) - float(data_list[2])) / float(data_list[2])) * 100,
                                'amplitude': ((float(data_list[4]) - float(data_list[5])) / float(data_list[2])) * 100,
                                'volume_ratio': int(data_list[8]) / 1000000,  # 转换为万手
                            }
                    except Exception as e:
                        logger.error(f"解析实时数据失败: {e}, line: {line}")
                        continue
                
            logger.info(f"成功获取 {len(real_time_data)} 只股票的实时数据")
            
        except Exception as e:
            logger.error(f"获取实时股票数据失败: {e}", exc_info=True)
        
        return real_time_data
    
    def get_news_data(self, stock_codes: List[str], days: int = 7) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取股票新闻数据
        
        Args:
            stock_codes: 股票代码列表
            days: 获取最近多少天的新闻
            
        Returns:
            Dict[str, List[Dict[str, Any]]]: 新闻数据 {code: news_list}
        """
        news_data = {}
        
        try:
            # 这里可以集成东方财富、新浪财经等新闻API
            # 由于API密钥限制，先使用模拟数据
            for code in stock_codes:
                news_list = []
                # 模拟新闻数据
                for i in range(5):
                    news_item = {
                        'title': f"{code} 相关新闻 {i+1}",
                        'content': f"这是关于股票 {code} 的新闻内容 {i+1}，包含公司公告、行业动态等信息。",
                        'source': "模拟新闻源",
                        'date': (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d %H:%M:%S'),
                        'url': f"http://example.com/news/{code}_{i+1}",
                        'sentiment': 0.5,  # 情绪分数 (-1到1)
                    }
                    news_list.append(news_item)
                news_data[code] = news_list
            
            logger.info(f"成功获取 {len(stock_codes)} 只股票的新闻数据")
            
        except Exception as e:
            logger.error(f"获取股票新闻数据失败: {e}", exc_info=True)
        
        return news_data
    
    def get_social_media_sentiment(self, stock_codes: List[str]) -> Dict[str, float]:
        """
        获取社交媒体情绪分析
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, float]: 社交媒体情绪分数 {code: sentiment_score}
        """
        sentiment_data = {}
        
        try:
            # 这里可以集成微博、雪球等社交媒体API
            # 由于API限制，先使用模拟数据
            for code in stock_codes:
                # 模拟情绪分数 (-1到1)
                sentiment_data[code] = 0.3  # 中性偏积极
            
            logger.info(f"成功获取 {len(stock_codes)} 只股票的社交媒体情绪数据")
            
        except Exception as e:
            logger.error(f"获取社交媒体情绪数据失败: {e}", exc_info=True)
        
        return sentiment_data
    
    def get_fundamental_indicators(self, stock_codes: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        获取更详尽的基本面指标
        
        Args:
            stock_codes: 股票代码列表
            
        Returns:
            Dict[str, Dict[str, Any]]: 基本面指标数据 {code: indicators_dict}
        """
        fundamental_data = {}
        
        try:
            # 这里可以集成Wind、Choice等金融数据API
            # 由于API限制，先使用模拟数据
            for code in stock_codes:
                indicators = {
                    'eps_ttm': 1.25,  # 滚动市盈率
                    'pe_ttm': 15.8,   # 滚动市盈率
                    'pb_ttm': 2.1,    # 滚动市净率
                    'roe_ttm': 12.5,  # 滚动净资产收益率
                    'roa_ttm': 8.3,   # 滚动资产收益率
                    'operating_margin': 18.5,  # 营业利润率
                    'net_profit_margin': 12.3,  # 净利润率
                    'revenue_growth_ttm': 25.6,  # 滚动营收增长率
                    'profit_growth_ttm': 32.8,  # 滚动利润增长率
                    'debt_to_equity': 0.65,  # 资产负债率
                    'current_ratio': 1.8,  # 流动比率
                    'quick_ratio': 1.2,  # 速动比率
                    'inventory_turnover': 6.5,  # 存货周转率
                    'accounts_receivable_turnover': 8.2,  # 应收账款周转率
                }
                fundamental_data[code] = indicators
            
            logger.info(f"成功获取 {len(stock_codes)} 只股票的基本面指标数据")
            
        except Exception as e:
            logger.error(f"获取基本面指标数据失败: {e}", exc_info=True)
        
        return fundamental_data
    
    def get_technical_indicators(self, stock_codes: List[str], period: str = 'daily') -> Dict[str, Dict[str, Any]]:
        """
        获取更详尽的技术指标
        
        Args:
            stock_codes: 股票代码列表
            period: 周期 (daily, weekly, monthly)
            
        Returns:
            Dict[str, Dict[str, Any]]: 技术指标数据 {code: indicators_dict}
        """
        technical_data = {}
        
        try:
            # 这里可以集成各种技术指标API
            # 由于API限制，先使用模拟数据
            for code in stock_codes:
                indicators = {
                    'macd': 0.5,
                    'macds': 0.3,
                    'macdh': 0.2,
                    'kdj_k': 65.2,
                    'kdj_d': 58.3,
                    'kdj_j': 79.0,
                    'rsi': 62.5,
                    'boll': 25.8,
                    'boll_ub': 28.5,
                    'boll_lb': 23.1,
                    'cci': 125.3,
                    'wr': -35.2,
                    'cr': 185.6,
                    'adx': 28.3,
                    'pdi': 32.5,
                    'mdi': 25.1,
                    'obv': 1250000,
                    'vr': 135.2,
                    'mfi': 68.3,
                    'bias': 3.2,
                    'trix': 0.8,
                    'roc': 15.6,
                    'sar': 24.8,
                    'psy': 65.2,
                    'ar': 112.5,
                    'br': 108.3,
                    'emv': 0.6,
                    'supertrend': 25.2,
                    'vhf': 0.35,
                    'momentum_10d': 3.2,  # 10日动量
                    'momentum_20d': 8.5,  # 20日动量
                    'volatility_20d': 2.8,  # 20日波动率
                    'volatility_60d': 3.5,  # 60日波动率
                    'relative_strength_20d': 1.1,  # 20日相对强度
                    'relative_strength_60d': 1.2,  # 60日相对强度
                }
                technical_data[code] = indicators
            
            logger.info(f"成功获取 {len(stock_codes)} 只股票的技术指标数据")
            
        except Exception as e:
            logger.error(f"获取技术指标数据失败: {e}", exc_info=True)
        
        return technical_data
    
    def get_market_environment(self) -> Dict[str, Any]:
        """
        获取更详尽的市场环境数据
        
        Returns:
            Dict[str, Any]: 市场环境数据
        """
        try:
            # 获取新浪财经的市场指数数据
            index_codes = ['sh000001', 'sz399001', 'sz399006', 'sh000300', 'sh000016']  # 上证指数、深证成指、创业板指、沪深300、上证50
            index_data = {}
            
            for index_code in index_codes:
                try:
                    url = f"{self.api_endpoints['sina_realtime']}{index_code}"
                    response = requests.get(url, headers=self.headers, timeout=5)
                    response.encoding = 'gb2312'
                    
                    if response.status_code == 200:
                        data_str = response.text
                        if '=' in data_str:
                            data_part = data_str.split('=')[1].strip('"')
                            data_list = data_part.split(',')
                            if len(data_list) >= 6:
                                current = float(data_list[3])
                                prev_close = float(data_list[2])
                                change = current - prev_close
                                change_rate = (change / prev_close) * 100
                                
                                index_data[index_code] = {
                                    'name': data_list[0],
                                    'open': float(data_list[1]),
                                    'previous_close': prev_close,
                                    'current': current,
                                    'high': float(data_list[4]),
                                    'low': float(data_list[5]),
                                    'change': change,
                                    'change_rate': change_rate,
                                }
                except Exception as e:
                    logger.error(f"获取指数 {index_code} 数据失败: {e}")
                    continue
            
            # 计算市场整体趋势
            market_trend = 'neutral'
            if index_data:
                # 统计上涨的指数数量
                up_count = sum(1 for idx in index_data.values() if idx['change_rate'] > 0)
                avg_change_rate = sum(idx['change_rate'] for idx in index_data.values()) / len(index_data)
                
                if avg_change_rate > 1.5 and up_count >= 4:
                    market_trend = 'bull'
                elif avg_change_rate < -1.5 and up_count <= 1:
                    market_trend = 'bear'
            
            # 计算市场情绪
            market_sentiment = 0.5  # 默认中性
            if index_data:
                avg_change_rate = sum(idx['change_rate'] for idx in index_data.values()) / len(index_data)
                market_sentiment = min(1.0, max(-1.0, avg_change_rate / 5.0))  # 将涨跌幅映射到-1到1范围
            
            # 模拟行业热点数据（未来可替换为真实API）
            hot_industries = [
                {'name': '新能源', 'avg_change_rate': 3.2, 'avg_fund_rate': 5.8, 'rank': 1},
                {'name': '半导体', 'avg_change_rate': 2.8, 'avg_fund_rate': 4.5, 'rank': 2},
                {'name': '人工智能', 'avg_change_rate': 2.5, 'avg_fund_rate': 4.2, 'rank': 3},
                {'name': '生物医药', 'avg_change_rate': 1.8, 'avg_fund_rate': 3.5, 'rank': 4},
                {'name': '消费电子', 'avg_change_rate': 1.5, 'avg_fund_rate': 3.2, 'rank': 5},
                {'name': '高端装备', 'avg_change_rate': 1.2, 'avg_fund_rate': 2.8, 'rank': 6},
            ]
            
            # 模拟资金流向数据
            foreign_capital_flow = {
                'north': 25.8,  # 北向资金净流入 (亿元)
                'south': -4.2,  # 南向资金净流入 (亿元)
                'total_market': 158.3,  # 市场总资金净流入 (亿元)
                'industry_flow': {
                    'inflow_top': ['新能源', '半导体', '人工智能'],
                    'outflow_top': ['银行', '房地产', '保险'],
                }
            }
            
            # 计算短期市场指标
            short_term_indicators = {
                # 60天市场动量（模拟数据，未来可替换为真实API）
                'market_momentum_60d': 8.5,  # 模拟60天平均涨幅8.5%
                # 10天市场动量（保留，用于对比）
                'market_momentum_10d': 2.3,  # 模拟10天平均涨幅2.3%
                # 5天市场动量（新增）
                'market_momentum_5d': 3.2,  # 模拟5天平均涨幅3.2%
                # 市场波动率（模拟数据）
                'market_volatility': 5.2,  # 模拟市场平均振幅5.2%
                # 5天波动率（新增）
                'volatility_5d': 4.8,  # 模拟5天平均波动率4.8%
                # 量价配合指标
                'volume_price_ratio': 1.2,  # 量价配合良好
                # 5天成交量比率（新增）
                'trading_volume_ratio_5d': 1.3,  # 模拟5天成交量比率1.3倍
            }
            
            # 构建市场环境数据
            market_environment = {
                'market_indexes': index_data,
                'sentiment': market_sentiment,  # 市场情绪 (-1到1)
                'trend': market_trend,  # 市场趋势: bull, bear, neutral
                'hot_industries': hot_industries,  # 热门行业列表
                'industry_performance': {
                    'top_industries': [ind['name'] for ind in hot_industries[:3]],
                    'bottom_industries': ['房地产', '银行', '保险'],
                    'avg_top_change': sum(ind['avg_change_rate'] for ind in hot_industries[:3]) / 3 if hot_industries[:3] else 0,
                    'avg_bottom_change': -2.5,  # 模拟底部行业平均跌幅
                },
                'market_liquidity': 0.75,  # 市场流动性 (0到1)
                'volatility_index': 0.35,  # 波动率指数 (0到1)
                'foreign_capital_flow': foreign_capital_flow,
                'short_term_indicators': short_term_indicators,  # 新增短期市场指标
                'macro_economic': {
                    'gdp_growth': 5.2,  # GDP增长率
                    'cpi': 2.3,  # 通货膨胀率
                    'interest_rate': 3.8,  # 利率
                },
                # 新增行业资金流向数据
                'industry_fund_flow': {
                    'top_inflow': [
                        {'industry': '新能源', 'fund_flow': 25.8},  # 亿元
                        {'industry': '半导体', 'fund_flow': 18.5},
                        {'industry': '人工智能', 'fund_flow': 15.2},
                    ],
                    'top_outflow': [
                        {'industry': '房地产', 'fund_flow': -12.3},
                        {'industry': '银行', 'fund_flow': -8.5},
                        {'industry': '保险', 'fund_flow': -5.2},
                    ],
                },
                # 新增市场结构指标
                'market_structure': {
                    'up_stocks_ratio': 0.65,  # 上涨股票比例
                    'up_vol_ratio': 0.72,  # 上涨股票成交量比例
                    'index_divergence': 0.15,  # 指数背离程度
                    'large_cap_performance': 0.3,  # 大盘股表现
                    'small_cap_performance': 0.5,  # 小盘股表现
                },
                # 新增技术面市场指标
                'technical_market': {
                    'market_rsi_14d': 58.5,  # 市场RSI指标
                    'market_macd': 0.3,  # 市场MACD指标
                    'market_bollinger': {'upper': 10500, 'middle': 10200, 'lower': 9900},  # 市场布林带
                    'market_kdj': {'k': 62.3, 'd': 58.5, 'j': 70.1},  # 市场KDJ指标
                }
            }
            
            logger.info("成功获取市场环境数据")
            return market_environment
            
        except Exception as e:
            logger.error(f"获取市场环境数据失败: {e}", exc_info=True)
            return {
                'market_indexes': {},
                'sentiment': 0.0,
                'trend': 'neutral',
                'hot_industries': [],
                'industry_performance': {'top_industries': [], 'bottom_industries': []},
                'market_liquidity': 0.5,
                'volatility_index': 0.5,
                'foreign_capital_flow': {'north': 0, 'south': 0, 'total_market': 0, 'industry_flow': {'inflow_top': [], 'outflow_top': []}},
                'macro_economic': {'gdp_growth': 0, 'cpi': 0, 'interest_rate': 0},
                'short_term_indicators': {
                    'market_momentum_60d': 0,
                    'market_momentum_10d': 0,
                    'market_momentum_5d': 0,
                    'market_volatility': 0,
                    'volatility_5d': 0,
                    'volume_price_ratio': 1.0,
                    'trading_volume_ratio_5d': 1.0
                }
            }
