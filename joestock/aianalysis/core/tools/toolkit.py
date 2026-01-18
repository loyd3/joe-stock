#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具集

提供工作流所需的各种工具函数
使用 aianalysis 的服务层（DataService）
"""

import logging
from typing import Annotated, Dict, Any
from datetime import datetime, timedelta
from langchain_core.tools import tool

from joestock.aianalysis.services import DataService
from joestock.aianalysis.default_config import DEFAULT_CONFIG

logger = logging.getLogger(__name__)


def create_msg_delete():
    """创建消息删除函数（用于清理消息）"""
    from langchain_core.messages import HumanMessage, RemoveMessage
    
    def delete_messages(state):
        """清理消息并添加占位符（用于兼容性）"""
        messages = state.get("messages", [])
        
        # 移除所有消息
        removal_operations = [RemoveMessage(id=m.id) for m in messages]
        
        # 添加最小占位符消息
        placeholder = HumanMessage(content="Continue")
        
        return {"messages": removal_operations + [placeholder]}
    
    return delete_messages


class Toolkit:
    """工具集类，提供各种数据获取工具"""
    
    _config = DEFAULT_CONFIG.copy()
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化工具集
        
        Args:
            config: 配置字典
        """
        if config:
            self._config.update(config)
        self.data_service = DataService()
    
    @property
    def config(self) -> Dict[str, Any]:
        """获取配置"""
        return self._config
    
    @classmethod
    def update_config(cls, config: Dict[str, Any]):
        """更新类级别配置"""
        cls._config.update(config)
    
    def get_stock_market_data_unified(
        self,
        ticker: Annotated[str, "股票代码，如 000001, 600519, AAPL, 0700.HK, 603535.SH"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """
        获取股票市场数据（统一接口）
        
        支持A股、港股、美股，自动识别市场类型并使用最佳数据源
        支持历史数据范围查询
        
        Args:
            ticker: 股票代码（支持 603535.SH 格式，会自动规范化）
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            格式化的股票数据报告
        """
        try:
            logger.info(f"📊 [Toolkit] 获取股票市场数据: {ticker}, {start_date} 到 {end_date}")
            
            # 规范化股票代码（移除 .SH, .SZ, .BJ 等后缀）
            normalized_ticker = self._normalize_stock_code(ticker)
            logger.debug(f"📊 [Toolkit] 股票代码规范化: {ticker} -> {normalized_ticker}")
            
            # 使用 DataService 获取历史数据（而不是单日数据）
            history_data = self.data_service.get_stock_history(
                stock_code=normalized_ticker,
                start_date=start_date,
                end_date=end_date,
                use_cache=True,
                save_to_db=True
            )
            
            if history_data is None or (hasattr(history_data, 'empty') and history_data.empty):
                # 如果历史数据获取失败，尝试获取单日数据作为备选
                logger.warning(f"⚠️ [Toolkit] 历史数据获取失败，尝试获取单日数据: {normalized_ticker}")
                try:
                    stock_data = self.data_service.get_stock_data(
                        stock_code=normalized_ticker,
                        date=datetime.strptime(end_date, "%Y-%m-%d"),
                        use_cache=True,
                        save_to_db=True
                    )
                    if stock_data is not None:
                        return self._format_single_day_data(stock_data, normalized_ticker, end_date)
                except Exception as e2:
                    logger.debug(f"单日数据获取也失败: {e2}")
                
                return f"无法获取股票 {normalized_ticker} ({ticker}) 在 {start_date} 到 {end_date} 期间的市场数据。请检查股票代码是否正确或数据源是否可用。"
            
            # 格式化历史数据
            return self._format_history_data(history_data, normalized_ticker, start_date, end_date)
                
        except Exception as e:
            logger.error(f"❌ [Toolkit] 获取股票市场数据失败: {e}", exc_info=True)
            return f"股票市场数据获取失败: {str(e)}"
    
    def _normalize_stock_code(self, ticker: str) -> str:
        """
        规范化股票代码，移除后缀
        
        Args:
            ticker: 原始股票代码（如 "603535.SH", "000001.SZ"）
            
        Returns:
            规范化后的股票代码（如 "603535", "000001"）
        """
        if not ticker:
            return ticker
        
        ticker = str(ticker).strip().upper()
        
        # 移除常见的后缀
        suffixes = ['.SH', '.SZ', '.BJ', '.SS', '.XSHE', '.XSHG', '.HK', '.US']
        for suffix in suffixes:
            if ticker.endswith(suffix):
                ticker = ticker[:-len(suffix)]
                break
        
        return ticker
    
    def _format_history_data(self, history_data, ticker: str, start_date: str, end_date: str) -> str:
        """
        格式化历史数据为可读的报告
        
        Args:
            history_data: 历史数据（DataFrame）
            ticker: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            格式化的数据报告
        """
        try:
            import pandas as pd
            
            if history_data is None or (hasattr(history_data, 'empty') and history_data.empty):
                return f"股票 {ticker} 在 {start_date} 到 {end_date} 期间没有数据。"
            
            # 转换为 DataFrame（如果还不是）
            if not isinstance(history_data, pd.DataFrame):
                history_data = pd.DataFrame(history_data)
            
            if history_data.empty:
                return f"股票 {ticker} 在 {start_date} 到 {end_date} 期间没有数据。"
            
            # 构建报告
            report = f"# {ticker} 股票市场数据报告\n\n"
            report += f"**数据期间**: {start_date} 至 {end_date}\n"
            report += f"**数据条数**: {len(history_data)} 条\n\n"
            
            # 显示关键字段
            key_columns = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount']
            available_columns = [col for col in key_columns if col in history_data.columns]
            
            if available_columns:
                # 显示最新几条数据
                recent_data = history_data[available_columns].tail(10)
                report += "## 最近数据\n\n"
                report += recent_data.to_string(index=False)
                report += "\n\n"
                
                # 显示统计信息
                if 'close' in history_data.columns:
                    close_prices = pd.to_numeric(history_data['close'], errors='coerce')
                    if not close_prices.isna().all():
                        report += "## 价格统计\n\n"
                        report += f"- **最高价**: {close_prices.max():.2f}\n"
                        report += f"- **最低价**: {close_prices.min():.2f}\n"
                        report += f"- **平均价**: {close_prices.mean():.2f}\n"
                        report += f"- **最新价**: {close_prices.iloc[-1]:.2f}\n"
                        if len(close_prices) > 1:
                            change = close_prices.iloc[-1] - close_prices.iloc[0]
                            change_pct = (change / close_prices.iloc[0]) * 100 if close_prices.iloc[0] != 0 else 0
                            report += f"- **期间涨跌**: {change:+.2f} ({change_pct:+.2f}%)\n"
                        report += "\n"
                
                if 'volume' in history_data.columns:
                    volumes = pd.to_numeric(history_data['volume'], errors='coerce')
                    if not volumes.isna().all():
                        report += "## 成交量统计\n\n"
                        report += f"- **最大成交量**: {volumes.max():,.0f}\n"
                        report += f"- **平均成交量**: {volumes.mean():,.0f}\n"
                        report += f"- **最新成交量**: {volumes.iloc[-1]:,.0f}\n"
                        report += "\n"
            else:
                # 如果没有标准字段，显示所有数据的前几行
                report += "## 数据预览\n\n"
                report += history_data.head(20).to_string(index=False)
                report += "\n\n"
            
            report += f"*数据来源: aianalysis DataService*\n"
            
            return report
            
        except Exception as e:
            logger.error(f"❌ [Toolkit] 格式化历史数据失败: {e}", exc_info=True)
            # 如果格式化失败，返回原始数据的字符串表示
            return f"股票 {ticker} 历史数据（{len(history_data)} 条记录）:\n\n{str(history_data)[:2000]}"
    
    def _format_single_day_data(self, stock_data, ticker: str, date: str) -> str:
        """
        格式化单日数据
        
        Args:
            stock_data: 单日股票数据
            ticker: 股票代码
            date: 日期
            
        Returns:
            格式化的数据报告
        """
        try:
            import pandas as pd
            
            if stock_data is None:
                return f"无法获取股票 {ticker} 在 {date} 的数据。"
            
            # 转换为 DataFrame（如果还不是）
            if not isinstance(stock_data, pd.DataFrame):
                if isinstance(stock_data, dict):
                    stock_data = pd.DataFrame([stock_data])
                else:
                    stock_data = pd.DataFrame([{'data': str(stock_data)}])
            
            report = f"# {ticker} 股票数据（{date}）\n\n"
            report += stock_data.to_string(index=False)
            report += "\n\n"
            report += f"*数据来源: aianalysis DataService*\n"
            
            return report
            
        except Exception as e:
            logger.error(f"❌ [Toolkit] 格式化单日数据失败: {e}", exc_info=True)
            return f"股票 {ticker} 在 {date} 的数据:\n\n{str(stock_data)[:1000]}"
    
    def get_stock_news_unified(
        self,
        ticker: Annotated[str, "股票代码或公司名称"],
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
        days: Annotated[int, "获取最近N天的新闻"] = 30,
    ) -> str:
        """
        获取股票新闻（统一接口）
        
        使用 aianalysis 的 DataService 获取新闻
        
        Args:
            ticker: 股票代码或公司名称
            curr_date: 当前日期
            days: 获取最近N天的新闻
            
        Returns:
            格式化的新闻报告
        """
        try:
            logger.info(f"📰 [Toolkit] 开始获取股票新闻: ticker={ticker}, curr_date={curr_date}, days={days}")
            
            # 规范化股票代码
            normalized_ticker = self._normalize_stock_code(ticker)
            if normalized_ticker != ticker:
                logger.debug(f"📰 [Toolkit] 股票代码规范化: {ticker} -> {normalized_ticker}")
            
            # 使用 DataService 获取新闻
            news_items = self.data_service.get_stock_news(
                stock_code=normalized_ticker,
                days=days,
                max_news=50
            )
            
            # 详细分析结果
            if not news_items:
                logger.warning(f"⚠️ [Toolkit] 未获取到新闻: ticker={ticker} (normalized={normalized_ticker})")
                logger.warning(f"⚠️ [Toolkit] 可能原因分析:")
                logger.warning(f"   1. 股票代码或名称不正确: {ticker}")
                logger.warning(f"   2. 数据库中没有该股票在最近 {days} 天的新闻数据")
                logger.warning(f"   3. 爬虫未能成功获取新闻（网络问题、反爬虫限制、数据源配置问题）")
                logger.warning(f"   4. 所有新闻都被过滤（社交媒体/论坛类型被排除）")
                return f"未找到股票 {ticker} 的新闻。可能原因：1) 股票代码不正确 2) 该时间段内没有相关新闻 3) 数据源配置问题。"
            
            # 检查新闻质量
            valid_news = [n for n in news_items if n.get('title') and n.get('title').strip()]
            if len(valid_news) < len(news_items):
                logger.warning(f"⚠️ [Toolkit] 部分新闻无效: ticker={ticker}, 有效: {len(valid_news)}/{len(news_items)}")
            
            # 统计新闻来源
            sources = {}
            for news in news_items:
                source = news.get('source', '未知')
                sources[source] = sources.get(source, 0) + 1
            
            logger.info(f"✅ [Toolkit] 获取新闻成功: ticker={ticker}, 共 {len(news_items)} 条，来源分布: {dict(sources)}")
            
            # 格式化新闻
            news_report = f"# {ticker} 新闻报告（最近{days}天，共{len(news_items)}条）\n\n"
            
            # 添加来源统计
            if sources:
                news_report += "## 新闻来源统计\n"
                for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True):
                    news_report += f"- {source}: {count} 条\n"
                news_report += "\n"
            
            for i, news in enumerate(news_items[:20], 1):  # 最多显示20条
                title = news.get('title', '无标题')
                source = news.get('source', '未知来源')
                publish_time = news.get('publish_time', '未知时间')
                url = news.get('url', '')
                
                news_report += f"## {i}. {title}\n"
                news_report += f"- 来源: {source}\n"
                news_report += f"- 时间: {publish_time}\n"
                if url:
                    news_report += f"- 链接: {url}\n"
                news_report += "\n"
            
            return news_report
            
        except Exception as e:
            logger.error(f"❌ [Toolkit] 获取股票新闻失败: ticker={ticker}, 错误: {e}", exc_info=True)
            logger.error(f"❌ [Toolkit] 失败原因分析:")
            logger.error(f"   1. 异常类型: {type(e).__name__}")
            logger.error(f"   2. 异常信息: {str(e)}")
            logger.error(f"   3. 可能原因: DataService 初始化失败、数据库连接问题、爬虫模块问题")
            return f"股票新闻获取失败: {str(e)}。请检查日志获取详细信息。"
    
    def get_stock_news_unified_tool(self):
        """
        获取股票新闻工具（LangChain 工具包装）
        
        Returns:
            LangChain 工具对象
        """
        # 保存 self 引用，避免闭包问题
        toolkit_instance = self
        
        @tool
        def get_stock_news_unified(
            ticker: Annotated[str, "股票代码或公司名称"],
            curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
            days: Annotated[int, "获取最近N天的新闻"] = 30,
        ) -> str:
            """获取股票新闻（统一接口）"""
            return toolkit_instance.get_stock_news_unified(
                ticker=ticker, 
                curr_date=curr_date, 
                days=days
            )
        
        return get_stock_news_unified
    
    def get_social_media_unified_tool(self):
        """
        获取社交媒体工具（LangChain 工具包装）
        
        Returns:
            LangChain 工具对象
        """
        # 保存 self 引用，避免闭包问题
        toolkit_instance = self
        
        @tool
        def get_social_media_unified(
            ticker: Annotated[str, "股票代码或公司名称"],
            curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
            days: Annotated[int, "获取最近N天的信息"] = 7,
        ) -> str:
            """获取社交媒体信息（统一接口）"""
            return toolkit_instance.get_social_media_unified(
                ticker=ticker, 
                curr_date=curr_date, 
                days=days
            )
        
        return get_social_media_unified
    
    def get_stock_market_data_unified_tool(self):
        """
        获取股票市场数据工具（LangChain 工具包装）
        
        Returns:
            LangChain 工具对象
        """
        # 保存 self 引用，避免闭包问题
        toolkit_instance = self
        
        @tool
        def get_stock_market_data_unified(
            ticker: Annotated[str, "股票代码，如 000001, 600519, AAPL, 0700.HK"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取股票市场数据（统一接口）"""
            return toolkit_instance.get_stock_market_data_unified(
                ticker=ticker,
                start_date=start_date,
                end_date=end_date
            )
        
        return get_stock_market_data_unified
    
    def get_stock_fundamentals_unified_tool(self):
        """
        获取股票基本面数据工具（LangChain 工具包装）
        
        Returns:
            LangChain 工具对象
        """
        # 保存 self 引用，避免闭包问题
        toolkit_instance = self
        
        @tool
        def get_stock_fundamentals_unified(
            ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
            start_date: Annotated[str, "开始日期，格式：YYYY-MM-DD"] = None,
            end_date: Annotated[str, "结束日期，格式：YYYY-MM-DD"] = None,
            curr_date: Annotated[str, "当前日期，格式：YYYY-MM-DD"] = None
        ) -> str:
            """获取股票基本面数据（统一接口）"""
            return toolkit_instance.get_stock_fundamentals_unified(
                ticker=ticker,
                start_date=start_date,
                end_date=end_date,
                curr_date=curr_date
            )
        
        return get_stock_fundamentals_unified
    
    def get_social_media_unified(
        self,
        ticker: Annotated[str, "股票代码或公司名称"],
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
        days: Annotated[int, "获取最近N天的社交媒体信息"] = 7,
    ) -> str:
        """
        获取社交媒体信息（统一接口）
        
        使用 aianalysis 的 DataService 获取社交媒体数据
        
        Args:
            ticker: 股票代码或公司名称
            curr_date: 当前日期
            days: 获取最近N天的信息
            
        Returns:
            格式化的社交媒体报告
        """
        try:
            logger.info(f"💬 [Toolkit] 获取社交媒体信息: {ticker}, 最近{days}天")
            
            # 使用 DataService 获取社交媒体数据
            posts = self.data_service.get_social_media(
                stock_code=ticker,
                days=days,
                max_posts=50
            )
            
            if not posts:
                return f"未找到股票 {ticker} 的社交媒体讨论。"
            
            # 格式化社交媒体信息
            social_report = f"# {ticker} 社交媒体报告（最近{days}天，共{len(posts)}条）\n\n"
            for i, post in enumerate(posts[:20], 1):  # 最多显示20条
                title = post.get('title', '无标题')
                source = post.get('source', '未知来源')
                publish_time = post.get('publish_time', '未知时间')
                author = post.get('author', '未知作者')
                url = post.get('url', '')
                
                social_report += f"## {i}. {title}\n"
                social_report += f"- 来源: {source}\n"
                social_report += f"- 作者: {author}\n"
                social_report += f"- 时间: {publish_time}\n"
                if url:
                    social_report += f"- 链接: {url}\n"
                social_report += "\n"
            
            return social_report
            
        except Exception as e:
            logger.error(f"❌ [Toolkit] 获取社交媒体信息失败: {e}", exc_info=True)
            return f"社交媒体信息获取失败: {str(e)}"
    
    # 为了兼容性，保留一些原有工具接口（简化实现）
    # 注意：这些方法移除了 @tool 装饰器，因为它们需要访问 self.data_service
    # 在 graph.py 中会为它们创建包装函数
    def get_reddit_news(
        self,
        curr_date: Annotated[str, "日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Reddit 全球新闻（简化实现）"""
        logger.warning("⚠️ get_reddit_news 为简化实现，建议使用 get_stock_news_unified")
        return "Reddit 新闻功能正在迁移中，请使用 get_stock_news_unified"
    
    def get_finnhub_news(
        self,
        ticker: Annotated[str, "股票代码"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Finnhub 新闻（简化实现）"""
        logger.warning("⚠️ get_finnhub_news 为简化实现，建议使用 get_stock_news_unified")
        # 使用统一接口
        return self.get_stock_news_unified(ticker, end_date, 7)
    
    def get_reddit_stock_info(
        self,
        ticker: Annotated[str, "股票代码"],
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Reddit 股票信息（简化实现）"""
        logger.warning("⚠️ get_reddit_stock_info 为简化实现，建议使用 get_social_media_unified")
        # 使用统一接口
        return self.get_social_media_unified(ticker, curr_date, 7)
    
    def get_chinese_social_sentiment(
        self,
        ticker: Annotated[str, "股票代码"],
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取中国社交媒体情绪（使用统一接口）"""
        # 使用统一接口
        return self.get_social_media_unified(ticker, curr_date, 7)
    
    def get_YFin_data(
        self,
        symbol: Annotated[str, "股票代码"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Yahoo Finance 数据（使用统一接口）"""
        # 使用统一接口
        return self.get_stock_market_data_unified(symbol, start_date, end_date)
    
    def get_YFin_data_online(
        self,
        symbol: Annotated[str, "股票代码"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Yahoo Finance 在线数据（使用统一接口）"""
        # 使用统一接口
        return self.get_stock_market_data_unified(symbol, start_date, end_date)
    
    def get_stockstats_indicators_report(
        self,
        symbol: Annotated[str, "股票代码"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取技术指标报告（简化实现）"""
        logger.warning("⚠️ get_stockstats_indicators_report 为简化实现")
        # 使用统一接口获取数据，然后可以添加技术指标分析
        data = self.get_stock_market_data_unified(symbol, start_date, end_date)
        return f"技术指标报告（基于市场数据）:\n\n{data}\n\n注意：详细技术指标分析功能正在完善中。"
    
    def get_stockstats_indicators_report_online(
        self,
        symbol: Annotated[str, "股票代码"],
        start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
        end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取在线技术指标报告（使用统一接口）"""
        return self.get_stockstats_indicators_report(symbol, start_date, end_date)
    
    def get_google_news(
        self,
        query: Annotated[str, "搜索查询"],
        curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
    ) -> str:
        """获取 Google 新闻（简化实现）"""
        logger.warning("⚠️ get_google_news 为简化实现，建议使用 get_stock_news_unified")
        # 使用统一接口
        return self.get_stock_news_unified(query, curr_date, 7)
    
    # 为这些方法创建工具包装函数
    def _create_tool_wrappers(self):
        """创建所有工具方法的包装函数"""
        toolkit_instance = self
        
        @tool
        def get_reddit_news_tool(curr_date: Annotated[str, "日期，格式 yyyy-mm-dd"]) -> str:
            """获取 Reddit 全球新闻（简化实现）"""
            return toolkit_instance.get_reddit_news(curr_date)
        
        @tool
        def get_finnhub_news_tool(
            ticker: Annotated[str, "股票代码"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取 Finnhub 新闻（简化实现）"""
            return toolkit_instance.get_finnhub_news(ticker, start_date, end_date)
        
        @tool
        def get_reddit_stock_info_tool(
            ticker: Annotated[str, "股票代码"],
            curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取 Reddit 股票信息（简化实现）"""
            return toolkit_instance.get_reddit_stock_info(ticker, curr_date)
        
        @tool
        def get_chinese_social_sentiment_tool(
            ticker: Annotated[str, "股票代码"],
            curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取中国社交媒体情绪（使用统一接口）"""
            return toolkit_instance.get_chinese_social_sentiment(ticker, curr_date)
        
        @tool
        def get_YFin_data_tool(
            symbol: Annotated[str, "股票代码"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取 Yahoo Finance 数据（使用统一接口）"""
            return toolkit_instance.get_YFin_data(symbol, start_date, end_date)
        
        @tool
        def get_YFin_data_online_tool(
            symbol: Annotated[str, "股票代码"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取 Yahoo Finance 在线数据（使用统一接口）"""
            return toolkit_instance.get_YFin_data_online(symbol, start_date, end_date)
        
        @tool
        def get_stockstats_indicators_report_tool(
            symbol: Annotated[str, "股票代码"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取技术指标报告（简化实现）"""
            return toolkit_instance.get_stockstats_indicators_report(symbol, start_date, end_date)
        
        @tool
        def get_stockstats_indicators_report_online_tool(
            symbol: Annotated[str, "股票代码"],
            start_date: Annotated[str, "开始日期，格式 yyyy-mm-dd"],
            end_date: Annotated[str, "结束日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取在线技术指标报告（使用统一接口）"""
            return toolkit_instance.get_stockstats_indicators_report_online(symbol, start_date, end_date)
        
        @tool
        def get_google_news_tool(
            query: Annotated[str, "搜索查询"],
            curr_date: Annotated[str, "当前日期，格式 yyyy-mm-dd"],
        ) -> str:
            """获取 Google 新闻（简化实现）"""
            return toolkit_instance.get_google_news(query, curr_date)
        
        return {
            'get_reddit_news': get_reddit_news_tool,
            'get_finnhub_news': get_finnhub_news_tool,
            'get_reddit_stock_info': get_reddit_stock_info_tool,
            'get_chinese_social_sentiment': get_chinese_social_sentiment_tool,
            'get_YFin_data': get_YFin_data_tool,
            'get_YFin_data_online': get_YFin_data_online_tool,
            'get_stockstats_indicators_report': get_stockstats_indicators_report_tool,
            'get_stockstats_indicators_report_online': get_stockstats_indicators_report_online_tool,
            'get_google_news': get_google_news_tool,
        }
    
    # 基本面分析工具
    def get_stock_fundamentals_unified(
        self,
        ticker: Annotated[str, "股票代码（支持A股、港股、美股）"],
        start_date: Annotated[str, "开始日期，格式：YYYY-MM-DD"] = None,
        end_date: Annotated[str, "结束日期，格式：YYYY-MM-DD"] = None,
        curr_date: Annotated[str, "当前日期，格式：YYYY-MM-DD"] = None
    ) -> str:
        """
        统一的股票基本面分析工具
        自动识别股票类型（A股、港股、美股）并调用相应的数据源
        
        Args:
            ticker: 股票代码（如：000001、0700.HK、AAPL）
            start_date: 开始日期（可选，格式：YYYY-MM-DD）
            end_date: 结束日期（可选，格式：YYYY-MM-DD）
            curr_date: 当前日期（可选，格式：YYYY-MM-DD）
            
        Returns:
            str: 基本面分析数据和报告
        """
        try:
            from joestock.aianalysis.utils.stock_utils import StockUtils
            from datetime import datetime, timedelta
            
            logger.info(f"📊 [统一基本面工具] 分析股票: {ticker}")
            
            # 自动识别股票类型
            market_info = StockUtils.get_market_info(ticker)
            is_china = market_info['is_china']
            is_hk = market_info['is_hk']
            is_us = market_info['is_us']
            
            logger.info(f"📊 [统一基本面工具] 股票类型: {market_info['market_name']}")
            logger.info(f"📊 [统一基本面工具] 货币: {market_info['currency_name']} ({market_info['currency_symbol']})")
            
            # 设置默认日期
            if not curr_date:
                curr_date = datetime.now().strftime('%Y-%m-%d')
            if not start_date:
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            if not end_date:
                end_date = curr_date
            
            result_data = []
            
            if is_china:
                # 中国A股：获取完整的财务数据
                logger.info(f"🇨🇳 [统一基本面工具] 处理A股数据...")
                
                try:
                    # 获取完整的财务数据（包含价格、估值、财务指标等）
                    fundamentals = self.data_service.get_china_stock_fundamentals(
                        stock_code=ticker,
                        date=datetime.strptime(end_date, "%Y-%m-%d")
                    )
                    
                    if fundamentals:
                        # 格式化输出完整的财务数据
                        info_text = f"## A股完整财务数据\n\n"
                        
                        # 基本信息
                        info_text += f"### 基本信息\n"
                        info_text += f"- **股票代码**: {fundamentals.get('code', ticker)}\n"
                        info_text += f"- **股票名称**: {fundamentals.get('name', '未知')}\n"
                        info_text += f"- **行业分类**: {fundamentals.get('industry', '未知')}\n"
                        info_text += f"- **上市日期**: {fundamentals.get('listing_date', '未知')}\n"
                        info_text += f"- **数据日期**: {fundamentals.get('date', end_date)}\n\n"
                        
                        # 价格数据
                        info_text += f"### 价格数据\n"
                        if fundamentals.get('close'):
                            info_text += f"- **收盘价**: {fundamentals.get('close'):.2f} 元\n"
                        if fundamentals.get('open'):
                            info_text += f"- **开盘价**: {fundamentals.get('open'):.2f} 元\n"
                        if fundamentals.get('high'):
                            info_text += f"- **最高价**: {fundamentals.get('high'):.2f} 元\n"
                        if fundamentals.get('low'):
                            info_text += f"- **最低价**: {fundamentals.get('low'):.2f} 元\n"
                        if fundamentals.get('pre_close'):
                            info_text += f"- **昨收**: {fundamentals.get('pre_close'):.2f} 元\n"
                        if fundamentals.get('change_rate') is not None:
                            info_text += f"- **涨跌幅**: {fundamentals.get('change_rate'):.2f}%\n"
                        if fundamentals.get('ups_downs') is not None:
                            info_text += f"- **涨跌额**: {fundamentals.get('ups_downs'):.2f} 元\n"
                        if fundamentals.get('amplitude') is not None:
                            info_text += f"- **振幅**: {fundamentals.get('amplitude'):.2f}%\n\n"
                        
                        # 成交数据
                        info_text += f"### 成交数据\n"
                        if fundamentals.get('volume'):
                            info_text += f"- **成交量**: {fundamentals.get('volume'):,} 手\n"
                        if fundamentals.get('amount'):
                            info_text += f"- **成交额**: {fundamentals.get('amount'):,} 元\n"
                        if fundamentals.get('turnoverrate') is not None:
                            info_text += f"- **换手率**: {fundamentals.get('turnoverrate'):.2f}%\n"
                        if fundamentals.get('volume_ratio') is not None:
                            info_text += f"- **量比**: {fundamentals.get('volume_ratio'):.2f}\n\n"
                        
                        # 估值指标
                        info_text += f"### 估值指标\n"
                        if fundamentals.get('pe9') is not None:
                            info_text += f"- **市盈率TTM (PE9)**: {fundamentals.get('pe9'):.2f} 倍\n"
                        if fundamentals.get('pe') is not None:
                            info_text += f"- **市盈率 (PE)**: {fundamentals.get('pe'):.2f} 倍\n"
                        if fundamentals.get('pb') is not None:
                            info_text += f"- **市净率 (PB)**: {fundamentals.get('pb'):.2f} 倍\n"
                        if fundamentals.get('dtsyl') is not None:
                            info_text += f"- **静态市盈率**: {fundamentals.get('dtsyl'):.2f} 倍\n"
                        if fundamentals.get('peg') is not None:
                            info_text += f"- **PEG比率**: {fundamentals.get('peg'):.2f}\n\n"
                        
                        # 财务指标
                        info_text += f"### 财务指标\n"
                        if fundamentals.get('roe') is not None:
                            info_text += f"- **净资产收益率 (ROE)**: {fundamentals.get('roe'):.2f}%\n"
                        if fundamentals.get('eps') is not None:
                            info_text += f"- **每股收益 (EPS)**: {fundamentals.get('eps'):.4f} 元\n"
                        if fundamentals.get('bvps') is not None:
                            info_text += f"- **每股净资产 (BVPS)**: {fundamentals.get('bvps'):.2f} 元\n"
                        if fundamentals.get('gross_margin') is not None:
                            info_text += f"- **毛利率**: {fundamentals.get('gross_margin'):.2f}%\n"
                        if fundamentals.get('debt_ratio') is not None:
                            info_text += f"- **资产负债率**: {fundamentals.get('debt_ratio'):.2f}%\n\n"
                        
                        # 营收利润
                        info_text += f"### 营收利润\n"
                        if fundamentals.get('revenue'):
                            revenue_yuan = fundamentals.get('revenue') / 10000  # 转换为万元
                            info_text += f"- **营业收入**: {revenue_yuan:,.0f} 万元\n"
                        if fundamentals.get('revenue_yoy') is not None:
                            info_text += f"- **营收同比增长**: {fundamentals.get('revenue_yoy'):.2f}%\n"
                        if fundamentals.get('net_profit'):
                            profit_yuan = fundamentals.get('net_profit') / 10000  # 转换为万元
                            info_text += f"- **净利润**: {profit_yuan:,.0f} 万元\n"
                        if fundamentals.get('profit_yoy') is not None:
                            info_text += f"- **净利润同比增长**: {fundamentals.get('profit_yoy'):.2f}%\n"
                        if fundamentals.get('report_date'):
                            info_text += f"- **报告期**: {fundamentals.get('report_date')}\n\n"
                        
                        # 市值数据
                        info_text += f"### 市值数据\n"
                        if fundamentals.get('total_market_cap'):
                            market_cap_yi = fundamentals.get('total_market_cap') / 100000000  # 转换为亿元
                            info_text += f"- **总市值**: {market_cap_yi:.2f} 亿元\n"
                        if fundamentals.get('free_market_cap'):
                            free_cap_yi = fundamentals.get('free_market_cap') / 100000000  # 转换为亿元
                            info_text += f"- **流通市值**: {free_cap_yi:.2f} 亿元\n"
                        if fundamentals.get('total_shares'):
                            shares_yi = fundamentals.get('total_shares') / 100000000  # 转换为亿股
                            info_text += f"- **总股本**: {shares_yi:.2f} 亿股\n"
                        if fundamentals.get('free_shares'):
                            free_shares_yi = fundamentals.get('free_shares') / 100000000  # 转换为亿股
                            info_text += f"- **流通股本**: {free_shares_yi:.2f} 亿股\n"
                        
                        result_data.append(info_text)
                    else:
                        result_data.append(f"## A股财务数据\n数据获取失败或为空，请检查股票代码是否正确或数据源是否可用")
                except Exception as e:
                    logger.error(f"❌ [统一基本面工具] A股财务数据获取失败: {e}", exc_info=True)
                    result_data.append(f"## A股财务数据\n获取失败: {str(e)}")
            
            elif is_hk:
                # 港股：使用市场数据
                logger.info(f"🇭🇰 [统一基本面工具] 处理港股数据...")
                
                try:
                    stock_data = self.data_service.get_stock_data(
                        stock_code=ticker,
                        date=datetime.strptime(end_date, "%Y-%m-%d"),
                        use_cache=True,
                        save_to_db=True
                    )
                    
                    if stock_data is not None:
                        result_data.append(f"## 港股数据\n{str(stock_data)[:2000]}")
                    else:
                        result_data.append(f"## 港股数据\n数据获取失败或为空")
                except Exception as e:
                    logger.error(f"❌ [统一基本面工具] 港股数据获取失败: {e}")
                    result_data.append(f"## 港股数据\n获取失败: {e}")
            
            else:
                # 美股：使用市场数据
                logger.info(f"🇺🇸 [统一基本面工具] 处理美股数据...")
                
                try:
                    stock_data = self.data_service.get_stock_data(
                        stock_code=ticker,
                        date=datetime.strptime(end_date, "%Y-%m-%d"),
                        use_cache=True,
                        save_to_db=True
                    )
                    
                    if stock_data is not None:
                        result_data.append(f"## 美股基本面数据\n{str(stock_data)[:2000]}")
                    else:
                        result_data.append(f"## 美股基本面数据\n数据获取失败或为空")
                except Exception as e:
                    logger.error(f"❌ [统一基本面工具] 美股数据获取失败: {e}")
                    result_data.append(f"## 美股基本面数据\n获取失败: {e}")
            
            # 组合所有数据
            combined_result = f"""# {ticker} 基本面分析数据

**股票类型**: {market_info['market_name']}
**货币**: {market_info['currency_name']} ({market_info['currency_symbol']})
**分析日期**: {curr_date}

{chr(10).join(result_data)}

---
*数据来源: 使用 aianalysis 数据服务*
"""
            
            logger.info(f"📊 [统一基本面工具] 数据获取完成，总长度: {len(combined_result)}")
            return combined_result
            
        except Exception as e:
            error_msg = f"统一基本面分析工具执行失败: {str(e)}"
            logger.error(f"❌ [统一基本面工具] {error_msg}", exc_info=True)
            return error_msg
    
    # 其他工具（占位符，待完善）
    # 注意：这些方法不使用 @tool 装饰器，因为它们是实例方法
    # 如果需要作为工具使用，应该创建包装函数（参考其他工具的实现方式）
    def get_finnhub_company_insider_sentiment(
        self,
        ticker: Annotated[str, "股票代码"],
    ) -> str:
        """获取公司内部人情绪（简化实现）"""
        return f"股票 {ticker} 的内部人情绪数据获取功能正在完善中。"
    
    def get_finnhub_company_insider_transactions(
        self,
        ticker: Annotated[str, "股票代码"],
    ) -> str:
        """获取公司内部人交易（简化实现）"""
        return f"股票 {ticker} 的内部人交易数据获取功能正在完善中。"
    
    def get_simfin_balance_sheet(
        self,
        ticker: Annotated[str, "股票代码"],
    ) -> str:
        """获取资产负债表（简化实现）"""
        return f"股票 {ticker} 的资产负债表数据获取功能正在完善中。"
    
    def get_simfin_cashflow(
        self,
        ticker: Annotated[str, "股票代码"],
    ) -> str:
        """获取现金流量表（简化实现）"""
        return f"股票 {ticker} 的现金流量表数据获取功能正在完善中。"
    
    def get_simfin_income_stmt(
        self,
        ticker: Annotated[str, "股票代码"],
    ) -> str:
        """获取利润表（简化实现）"""
        return f"股票 {ticker} 的利润表数据获取功能正在完善中。"

