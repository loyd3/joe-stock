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
from .external_data_source import ExternalDataSource

logger = logging.getLogger(__name__)


class StockRecommendationService:
    """股票推荐服务"""
    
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
        min_score: float = 0.0,  # 去掉评分限制，设置为0表示不过滤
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
            recommendation_types: 已废弃，不再使用（保留以兼容旧代码）
            
        Returns:
            List[StockScore]: 推荐股票列表（按评分降序）
        """
        logger.info(f"开始生成股票推荐，股票数量: {len(stocks_data)}")
        
        recommendations = []
        
        # 获取所有股票代码
        stock_codes = [stock.get('code', '') for stock in stocks_data if stock.get('code')]
        
        # 整合外部数据源，获取更详尽的数据
        logger.info(f"从外部数据源获取更详尽的数据，股票数量: {len(stock_codes)}")
        
        # 1. 获取实时股票数据
        real_time_data = self.external_data_source.get_real_time_data(stock_codes)
        
        # 2. 获取或补充新闻数据
        if not news_data:
            news_data = self.external_data_source.get_news_data(stock_codes)
        
        # 3. 获取社交媒体情绪数据
        social_media_sentiment = self.external_data_source.get_social_media_sentiment(stock_codes)
        
        # 4. 获取更详尽的基本面指标
        fundamental_indicators = self.external_data_source.get_fundamental_indicators(stock_codes)
        
        # 5. 获取更详尽的技术指标
        external_technical_indicators = self.external_data_source.get_technical_indicators(stock_codes)
        
        # 6. 获取或补充市场环境数据
        if not market_data:
            market_data = self.external_data_source.get_market_environment()
        else:
            # 合并市场环境数据
            external_market_data = self.external_data_source.get_market_environment()
            market_data = {**external_market_data, **market_data}
        
        logger.info("外部数据获取完成，开始整合数据")
        
        # 整合数据到stocks_data中
        for stock in stocks_data:
            code = stock.get('code', '')
            if not code:
                continue
            
            # 整合实时数据
            if code in real_time_data:
                stock.update(real_time_data[code])
            
            # 整合基本面指标
            if code in fundamental_indicators:
                stock.update(fundamental_indicators[code])
            
            # 添加社交媒体情绪数据
            if code in social_media_sentiment:
                stock['social_media_sentiment'] = social_media_sentiment[code]
        
        # 整合技术指标数据
        if not indicators_data:
            indicators_data = {}
        
        for code in stock_codes:
            if code in external_technical_indicators:
                if code not in indicators_data:
                    indicators_data[code] = {}
                indicators_data[code].update(external_technical_indicators[code])
        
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
                    
                    # 过滤条件：最低评分
                    if min_score > 0 and score.total_score < min_score:
                        logger.debug(f"股票 {code} 评分 {score.total_score:.2f} 低于最低评分 {min_score}，已过滤")
                        continue
                    
                    recommendations.append(score)
                    
                except Exception as e:
                    logger.error(f"计算股票 {code} 评分失败: {e}", exc_info=True)
                    continue
            
            logger.info(f"过滤后剩余: {len(recommendations)} 只股票")
        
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
        """从数据库获取市场分析数据（基于近一周市场走势分析）"""
        try:
            import joestock.lib.database as mdb
            import datetime
            
            date_str = analysis_date or date.today().strftime('%Y-%m-%d')
            date_obj = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            
            # 1. 从 market_summary_daily 表获取近一周市场走势数据
            market_summary = None
            try:
                sql_summary = """
                    SELECT 
                        weekly_avg_change,
                        weekly_avg_volume,
                        weekly_avg_amount,
                        avg_change,
                        up_count,
                        down_count,
                        total_stocks
                    FROM market_summary_daily
                    WHERE date = %s AND market_type = %s
                    ORDER BY date DESC
                    LIMIT 1
                """
                result = mdb.executeSqlFetch(sql_summary, (date_str, market_type))
                if result and len(result) > 0:
                    market_summary = result[0]
            except Exception as e:
                logger.debug(f"查询market_summary_daily表失败: {e}")
            
            # 2. 从 cn_stock_fund_flow_industry 表获取近一周行业资金流向数据，找出热门板块
            hot_industries = []
            try:
                # 查询近7天的行业资金流向数据
                start_date = (date_obj - datetime.timedelta(days=7)).strftime('%Y-%m-%d')
                sql_industry = """
                    SELECT 
                        name as industry_name,
                        AVG(change_rate) as avg_change_rate,
                        SUM(fund_amount) as total_fund_amount,
                        AVG(fund_rate) as avg_fund_rate,
                        AVG(change_rate_5) as avg_change_rate_5,
                        SUM(fund_amount_5) as total_fund_amount_5
                    FROM cn_stock_fund_flow_industry
                    WHERE date >= %s AND date <= %s
                    GROUP BY name
                    HAVING AVG(fund_rate) > 0 OR SUM(fund_amount) > 0
                    ORDER BY AVG(fund_rate) DESC, SUM(fund_amount) DESC
                    LIMIT 10
                """
                industry_result = mdb.executeSqlFetch(sql_industry, (start_date, date_str))
                if industry_result:
                    hot_industries = [
                        {
                            'name': row.get('industry_name', ''),
                            'avg_change_rate': float(row.get('avg_change_rate', 0) or 0),
                            'total_fund_amount': float(row.get('total_fund_amount', 0) or 0),
                            'avg_fund_rate': float(row.get('avg_fund_rate', 0) or 0),
                            'avg_change_rate_5': float(row.get('avg_change_rate_5', 0) or 0),
                            'total_fund_amount_5': float(row.get('total_fund_amount_5', 0) or 0),
                        }
                        for row in industry_result
                    ]
            except Exception as e:
                logger.debug(f"查询cn_stock_fund_flow_industry表失败: {e}")
            
            # 3. 计算市场情绪和趋势
            sentiment = 0.0
            trend = 'neutral'
            market_index_change = 0.0
            industry_performance = 0.0
            
            if market_summary:
                weekly_avg_change = float(market_summary.get('weekly_avg_change', 0) or 0)
                avg_change = float(market_summary.get('avg_change', 0) or 0)
                up_count = int(market_summary.get('up_count', 0) or 0)
                down_count = int(market_summary.get('down_count', 0) or 0)
                total_stocks = int(market_summary.get('total_stocks', 1) or 1)
                
                # 基于一周平均涨跌幅计算市场情绪
                market_index_change = weekly_avg_change if weekly_avg_change != 0 else avg_change
                sentiment = min(1.0, max(-1.0, market_index_change / 5.0))  # 归一化到-1到1
                
                # 基于涨跌股票比例判断趋势
                if total_stocks > 0:
                    up_ratio = up_count / total_stocks
                    if up_ratio > 0.6 and market_index_change > 1:
                        trend = 'bull'
                    elif up_ratio < 0.4 and market_index_change < -1:
                        trend = 'bear'
                    else:
                        trend = 'neutral'
            
            # 4. 基于热门板块计算行业表现
            if hot_industries:
                # 计算热门板块的平均表现
                avg_hot_industry_change = sum(ind.get('avg_change_rate', 0) for ind in hot_industries) / len(hot_industries)
                avg_hot_industry_fund_rate = sum(ind.get('avg_fund_rate', 0) for ind in hot_industries) / len(hot_industries)
                industry_performance = min(1.0, max(-1.0, (avg_hot_industry_change / 10.0 + avg_hot_industry_fund_rate / 100.0)))
            
            return {
                'sentiment': sentiment,
                'trend': trend,
                'industry_performance': industry_performance,
                'market_index_change': market_index_change,
                'hot_industries': hot_industries,  # 热门板块列表
                'weekly_avg_change': market_summary.get('weekly_avg_change', 0) if market_summary else 0,
            }
            
        except Exception as e:
            logger.debug(f"从数据库获取市场数据失败: {e}")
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
        max_news: int = 10,
        analysis_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取股票新闻（从数据库热点新闻表获取）
        
        Args:
            code: 股票代码
            name: 股票名称
            max_news: 最大新闻数量
            analysis_date: 分析日期（可选）
            
        Returns:
            List[Dict]: 新闻列表，包含 sentiment, relevance 等字段
        """
        try:
            import joestock.lib.database as mdb
            import pymysql.cursors
            from datetime import date, datetime
            
            # 确定查询日期
            if analysis_date:
                target_date = analysis_date
            else:
                target_date = date.today().strftime('%Y-%m-%d')
            
            # 从数据库获取热点新闻
            sql = """
                SELECT news_data, total_count, updated_at
                FROM hotspot_news_daily
                WHERE date = %s AND filter_finance = 1
                ORDER BY updated_at DESC
                LIMIT 1
            """
            
            # 使用 DictCursor 获取字典格式的结果
            conn = mdb.get_connection()
            if conn is None:
                logger.error("无法获取数据库连接")
                return []
            
            try:
                with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                    cursor.execute(sql, (target_date,))
                    result = cursor.fetchall()
                    
                    if not result or len(result) == 0:
                        logger.debug(f"未找到日期 {target_date} 的热点新闻数据")
                        return []
                    
                    row = result[0]
                    news_data_json = row.get('news_data')
                    if not news_data_json:
                        logger.debug(f"日期 {target_date} 的热点新闻数据为空")
                        return []
            finally:
                conn.close()
            
            # 解析JSON数据
            if isinstance(news_data_json, str):
                import json
                all_news = json.loads(news_data_json)
            else:
                all_news = news_data_json
            
            if not all_news or not isinstance(all_news, list):
                logger.debug(f"日期 {target_date} 的热点新闻数据格式错误")
                return []
            
            # 匹配与股票相关的新闻
            matched_news = self._match_stock_news(all_news, code, name, max_news)
            
            logger.info(f"从数据库获取到股票 {code} 的 {len(matched_news)} 条相关新闻")
            return matched_news
            
        except Exception as e:
            logger.error(f"从数据库获取股票 {code} 新闻失败: {e}", exc_info=True)
            return []
    
    def _match_stock_news(
        self,
        all_news: List[Dict[str, Any]],
        code: str,
        name: str,
        max_news: int = 10
    ) -> List[Dict[str, Any]]:
        """
        从热点新闻中匹配与股票相关的新闻
        
        Args:
            all_news: 所有热点新闻列表
            code: 股票代码
            name: 股票名称
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 匹配的新闻列表
        """
        matched_news = []
        
        try:
            # 提取股票代码的纯数字部分（用于匹配）
            code_digits = ''.join(filter(str.isdigit, code))
            
            for news_item in all_news:
                if not isinstance(news_item, dict):
                    continue
                
                # 获取新闻标题和内容
                title = news_item.get('title', '') or news_item.get('text', '') or ''
                content = news_item.get('content', '') or news_item.get('summary', '') or ''
                url = news_item.get('url', '') or news_item.get('link', '')
                
                if not title:
                    continue
                
                # 计算相关性
                relevance = self._calculate_news_relevance(title, content, code, code_digits, name)
                
                # 只保留相关性较高的新闻
                if relevance >= 0.3:
                    # 分析情绪
                    sentiment = self._analyze_news_sentiment(title, content)
                    
                    matched_news.append({
                        'title': title,
                        'content': content,
                        'url': url,
                        'sentiment': sentiment,
                        'relevance': relevance,
                        'code': code,
                        'name': name,
                        'source': news_item.get('source', '热点新闻'),
                        'date': news_item.get('date', '') or news_item.get('time', '')
                    })
            
            # 按相关性排序，取前max_news条
            matched_news.sort(key=lambda x: x['relevance'], reverse=True)
            matched_news = matched_news[:max_news]
            
        except Exception as e:
            logger.error(f"匹配股票新闻失败: {e}", exc_info=True)
        
        return matched_news
    
    def _calculate_news_relevance(
        self,
        title: str,
        content: str,
        code: str,
        code_digits: str,
        name: str
    ) -> float:
        """
        计算新闻与股票的相关性
        
        Args:
            title: 新闻标题
            content: 新闻内容
            code: 股票代码
            code_digits: 股票代码数字部分
            name: 股票名称
            
        Returns:
            float: 相关性评分 (0-1)
        """
        relevance = 0.0
        text = (title + ' ' + content).lower()
        
        # 1. 标题或内容中直接包含股票代码（高分）
        if code in text or code_digits in text:
            relevance += 0.5
            logger.debug(f"新闻标题/内容包含股票代码 {code}: +0.5")
        
        # 2. 标题或内容中直接包含股票名称（高分）
        if name and name in text:
            relevance += 0.4
            logger.debug(f"新闻标题/内容包含股票名称 {name}: +0.4")
        
        # 3. 标题中包含股票代码或名称（额外加分）
        if code in title.lower() or code_digits in title.lower():
            relevance += 0.2
        if name and name in title:
            relevance += 0.2
        
        # 4. 检查财经相关关键词（提高相关性）
        finance_keywords = ['业绩', '财报', '公告', '重组', '并购', '分红', '派息',
                           '高管', '董事', '股东', '增持', '减持', '回购',
                           '年报', '季报', '半年报', '业绩预告', '业绩快报',
                           '停牌', '复牌', '涨停', '跌停', '限售解禁']
        
        keyword_count = sum(1 for keyword in finance_keywords if keyword in text)
        if keyword_count > 0:
            relevance += min(0.3, keyword_count * 0.1)
            logger.debug(f"检测到 {keyword_count} 个财经关键词: +{min(0.3, keyword_count * 0.1)}")
        
        # 确保相关性在0-1范围内
        relevance = min(1.0, relevance)
        
        return relevance
    
    def _analyze_news_sentiment(self, title: str, content: str) -> str:
        """
        分析新闻情绪
        
        Args:
            title: 新闻标题
            content: 新闻内容
            
        Returns:
            str: 情绪类型 (positive, negative, neutral)
        """
        text = (title + ' ' + content).lower()
        
        # 正面关键词
        positive_words = ['涨', '升', '利好', '增长', '盈利', '突破', '上涨', '上涨',
                         '大涨', '飙升', '创新高', '超预期', '业绩', '增长', '盈利',
                         '分红', '派息', '增持', '回购', '合作', '签约', '中标']
        
        # 负面关键词
        negative_words = ['跌', '降', '利空', '下降', '亏损', '下跌', '风险', '下跌',
                         '大跌', '暴跌', '创新低', '不及预期', '亏损', '下降', '减持',
                         '违规', '处罚', '调查', '风险', '警告', '退市']
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        if positive_count > negative_count:
            return 'positive'
        elif negative_count > positive_count:
            return 'negative'
        else:
            return 'neutral'
    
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
            # 生成综合推荐（考虑高估风险）
            comprehensive = self._generate_comprehensive_recommendation(rec)
            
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
                'risk_level_cn': self._get_risk_level_cn(rec.risk_level),
                'recommendation': comprehensive.get('recommendation', 'hold'),
                'recommendation_cn': comprehensive.get('recommendation_cn', '持有'),
                'recommendation_reason': comprehensive.get('reason', '暂无推荐原因'),
                'overvaluation_warning': comprehensive.get('overvaluation_warning'),
                'overvaluation_risk_score': comprehensive.get('overvaluation_risk_score', 0),
                'overvaluation_risk_level': comprehensive.get('overvaluation_risk_level', 'low'),
                'details': rec.details,
            })
        
        return formatted
    
    def _generate_comprehensive_recommendation(self, rec: StockScore) -> Dict[str, Any]:
        """
        生成综合推荐，考虑高估风险
        
        Args:
            rec: 股票评分结果
            
        Returns:
            Dict包含：
            - recommendation: 综合推荐等级 ('strong_buy', 'buy', 'hold', 'sell', 'strong_sell')
            - recommendation_cn: 综合推荐中文
            - reason: 推荐原因
            - overvaluation_warning: 高估风险警告（如果有）
        """
        details = rec.details
        overvaluation_risk = details.get('overvaluation_risk', {})
        risk_level = overvaluation_risk.get('risk_level', 'low')
        risk_score = overvaluation_risk.get('risk_score', 0.0)
        risk_factors = overvaluation_risk.get('factors', [])
        
        # 获取降分信息（如果有）
        score_adjustment = details.get('score_adjustment', {})
        penalty = score_adjustment.get('penalty', 0.0)
        
        # 根据总分和风险等级确定基础推荐（平衡风险控制与选股能力）
        # 适当降低推荐阈值，确保能选出正常能买的股票
        if rec.total_score >= 80 and risk_level == 'low':  # 从85降低到80
            base_recommendation = 'strong_buy'
        elif rec.total_score >= 70 and risk_level == 'low':  # 从75降低到70
            base_recommendation = 'buy'
        elif rec.total_score >= 75 and risk_level in ['low', 'medium']:  # 新增：75分以上且中风险也可以买入
            base_recommendation = 'buy'
        elif rec.total_score >= 65:
            # 65-70分：低风险买入，中风险持有（从只允许低风险改为允许中风险持有）
            base_recommendation = 'buy' if risk_level == 'low' else 'hold'
        elif rec.total_score >= 60:
            # 60-65分：低风险买入，中风险持有
            base_recommendation = 'buy' if risk_level == 'low' else 'hold'
        elif rec.total_score >= 55:
            # 55-60分：低风险持有，中风险持有（从卖出改为持有）
            base_recommendation = 'hold' if risk_level in ['low', 'medium'] else 'sell'
        elif rec.total_score >= 50:
            # 50-55分：低风险持有，中风险持有（从卖出改为持有）
            base_recommendation = 'hold' if risk_level in ['low', 'medium'] else 'sell'
        elif rec.total_score >= 40:
            # 40-50分：低风险持有，中风险持有，高风险卖出
            base_recommendation = 'hold' if risk_level in ['low', 'medium'] else 'sell'
        elif rec.total_score >= 30:
            # 30-40分：低风险持有，其他卖出
            base_recommendation = 'hold' if risk_level == 'low' else 'sell'
        elif rec.total_score >= 20:
            # 20-30分：卖出
            base_recommendation = 'sell'
        elif rec.total_score >= 10:
            # 10-20分：强烈卖出
            base_recommendation = 'strong_sell'
        else:
            # 低于10分：强烈卖出
            base_recommendation = 'strong_sell'
        
        # 根据高估风险调整推荐
        adjustment = overvaluation_risk.get('adjustment', 0)
        original_recommendation = base_recommendation
        if adjustment > 0:
            recommendation_levels = ['strong_sell', 'sell', 'hold', 'buy', 'strong_buy']
            try:
                current_index = recommendation_levels.index(base_recommendation)
                new_index = max(0, current_index - adjustment)
                base_recommendation = recommendation_levels[new_index]
            except ValueError:
                pass
        
        # 根据最终推荐等级生成相应的原因
        reasons = []
        overvaluation_warning = None
        
        # 如果是卖出或强烈卖出，重点说明卖出原因
        if base_recommendation in ['sell', 'strong_sell']:
            # 卖出原因：优先说明高估风险（更敏感的风险检测）
            if risk_level == 'high' and risk_score >= 35:  # 从50降到35
                # 高风险卖出：详细说明高估风险因素
                if risk_factors:
                    # 按重要性排序风险因素（估值相关优先）
                    priority_factors = []
                    other_factors = []
                    for factor in risk_factors:
                        if 'PE过高' in factor or 'PB过高' in factor or '估值' in factor:
                            priority_factors.append(factor)
                        elif '技术面与基本面背离' in factor:
                            priority_factors.append(factor)
                        elif '涨幅过大' in factor or '涨幅' in factor:
                            priority_factors.append(factor)
                        else:
                            other_factors.append(factor)
                    
                    # 优先显示最重要的风险因素
                    display_factors = priority_factors[:3] if priority_factors else other_factors[:3]
                    if display_factors:
                        risk_desc = f"⚠️ 高估风险高({risk_score:.0f}分)：{'; '.join(display_factors)}"
                        if penalty > 0:
                            risk_desc += f"（已降分{penalty:.1f}分）"
                        reasons.append(risk_desc)
                    else:
                        risk_desc = f"⚠️ 高估风险高({risk_score:.0f}分)，建议卖出"
                        if penalty > 0:
                            risk_desc += f"（已降分{penalty:.1f}分）"
                        reasons.append(risk_desc)
                else:
                    risk_desc = f"⚠️ 高估风险高({risk_score:.0f}分)，建议卖出"
                    if penalty > 0:
                        risk_desc += f"（已降分{penalty:.1f}分）"
                    reasons.append(risk_desc)
                
                overvaluation_warning = f"⚠️ 高估风险较高({risk_score:.0f}分)"
                if penalty > 0:
                    overvaluation_warning += f"，已降分{penalty:.1f}分"
            elif risk_level == 'medium' and risk_score >= 20:  # 从30降到20，更敏感
                # 中风险卖出
                if risk_factors:
                    main_factors = risk_factors[:2]
                    risk_desc = f"注意高估风险({risk_score:.0f}分)：{'; '.join(main_factors)}"
                    if penalty > 0:
                        risk_desc += f"（已降分{penalty:.1f}分）"
                    reasons.append(risk_desc)
                else:
                    risk_desc = f"存在高估风险({risk_score:.0f}分)，建议谨慎"
                    if penalty > 0:
                        risk_desc += f"（已降分{penalty:.1f}分）"
                    reasons.append(risk_desc)
                overvaluation_warning = f"注意：高估风险({risk_score:.0f}分)"
                if penalty > 0:
                    overvaluation_warning += f"，已降分{penalty:.1f}分"
            
            # 如果是因为评分低导致的卖出
            if rec.total_score < 30:
                reasons.append(f"综合评分偏低({rec.total_score:.1f}分)")
            
            # 基本面问题
            if rec.fundamental_score < 10:
                reasons.append("基本面评分较低")
                fundamental_details = details.get('fundamental', {})
                pe = fundamental_details.get('pe', {}).get('value')
                if pe and pe > 50:
                    reasons.append(f"估值偏高(PE={pe:.1f})")
            
            # 技术面问题
            if rec.technical_score < 15:
                reasons.append("技术面评分较低")
            
            # 如果没有具体原因，使用通用说明
            if not reasons:
                reasons.append(f"综合评分偏低({rec.total_score:.1f}分)，建议卖出")
        
        # 如果是持有，说明持有理由
        elif base_recommendation == 'hold':
            # 持有原因：平衡优势和风险
            if rec.total_score >= 50:
                reasons.append(f"综合评分中等({rec.total_score:.1f}分)")
            else:
                reasons.append(f"综合评分一般({rec.total_score:.1f}分)")
            
            # 如果有优势，说明优势
            if rec.fundamental_score >= 20:
                reasons.append("基本面良好")
            if rec.technical_score >= 25:
                reasons.append("技术面良好")
            
            # 如果有高估风险，提示注意
            if risk_level in ['high', 'medium'] and risk_score >= 20:  # 从30降到20
                if risk_factors:
                    main_factor = risk_factors[0] if risk_factors else ""
                    risk_desc = f"注意：{main_factor}"
                    if penalty > 0:
                        risk_desc += f"（已降分{penalty:.1f}分）"
                    reasons.append(risk_desc)
                overvaluation_warning = f"注意：高估风险({risk_score:.0f}分)"
                if penalty > 0:
                    overvaluation_warning += f"，已降分{penalty:.1f}分"
        
        # 如果是买入或强烈买入，说明买入理由
        else:  # buy, strong_buy
            # 买入原因：说明优势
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
            if rec.technical_score >= 30:
                reasons.append("技术面强势")
            elif rec.technical_score >= 20:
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
            if rec.capital_score >= 8:
                reasons.append("资金面活跃")
            
            # 市场原因
            if rec.market_score >= 20:
                reasons.append("市场环境有利")
            elif rec.market_score >= 15:
                reasons.append("市场环境良好")
            
            # 如果没有具体原因，使用通用说明
            if not reasons:
                if rec.total_score >= 80:
                    reasons.append("综合评分优秀")
                elif rec.total_score >= 70:
                    reasons.append("综合评分良好")
                elif rec.total_score >= 60:
                    reasons.append("综合评分中等")
            
            # 如果有高估风险，添加警告（但不影响买入推荐，但会更谨慎）
            if risk_level == 'high' and risk_score >= 35:  # 从50降到35
                if risk_factors:
                    main_factors = risk_factors[:2]
                    overvaluation_warning = f"⚠️ 高估风险较高({risk_score:.0f}分)：{'; '.join(main_factors)}"
                else:
                    overvaluation_warning = f"⚠️ 高估风险较高({risk_score:.0f}分)，建议谨慎"
            elif risk_level == 'medium' and risk_score >= 20:  # 从30降到20，更敏感
                if risk_factors:
                    main_factor = risk_factors[0] if risk_factors else ""
                    overvaluation_warning = f"注意：{main_factor}"
        
        # 如果因为高估风险导致推荐降级，在原因中说明
        if adjustment > 0 and original_recommendation != base_recommendation:
            original_cn = self._get_recommendation_cn(original_recommendation)
            final_cn = self._get_recommendation_cn(base_recommendation)
            if base_recommendation in ['sell', 'strong_sell']:
                reasons.insert(0, f"因高估风险，从{original_cn}调整为{final_cn}")
        
        recommendation_reason = "；".join(reasons[:6])  # 最多显示6个原因
        
        # 如果有高估风险警告且不是卖出推荐，添加到原因末尾
        if overvaluation_warning and base_recommendation not in ['sell', 'strong_sell']:
            recommendation_reason = f"{recommendation_reason}；{overvaluation_warning}"
        
        return {
            'recommendation': base_recommendation,
            'recommendation_cn': self._get_recommendation_cn(base_recommendation),
            'reason': recommendation_reason,
            'overvaluation_warning': overvaluation_warning,
            'overvaluation_risk_score': risk_score,
            'overvaluation_risk_level': risk_level
        }
    
    def _generate_recommendation_reason(self, rec: StockScore) -> str:
        """
        生成推荐原因说明（兼容旧方法，内部调用综合推荐）
        
        Args:
            rec: 股票评分结果
            
        Returns:
            str: 推荐原因说明
        """
        comprehensive = self._generate_comprehensive_recommendation(rec)
        return comprehensive.get('reason', '暂无推荐原因')
    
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

