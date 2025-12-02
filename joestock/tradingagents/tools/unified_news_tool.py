#!/usr/bin/env python3
"""
统一新闻分析工具
整合A股、港股、美股等不同市场的新闻获取逻辑到一个工具函数中
让大模型只需要调用一个工具就能获取所有类型股票的新闻数据
"""

import logging
from datetime import datetime
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

class UnifiedNewsAnalyzer:
    """统一新闻分析器，整合所有新闻获取逻辑"""
    
    def __init__(self, toolkit):
        """初始化统一新闻分析器
        
        Args:
            toolkit: 包含各种新闻获取工具的工具包
        """
        self.toolkit = toolkit
        
    def get_stock_news_unified(self, stock_code: str, max_news: int = 10, model_info: str = "") -> str:
        """
        统一新闻获取接口
        根据股票代码自动识别股票类型并获取相应新闻
        
        Args:
            stock_code: 股票代码
            max_news: 最大新闻数量
            model_info: 当前使用的模型信息，用于特殊处理
            
        Returns:
            str: 格式化的新闻内容
        """
        logger.info(f"[统一新闻工具] 开始获取 {stock_code} 的新闻，模型: {model_info}")
        logger.info(f"[统一新闻工具] 🤖 当前模型信息: {model_info}")
        
        # 识别股票类型
        stock_type = self._identify_stock_type(stock_code)
        logger.info(f"[统一新闻工具] 股票类型: {stock_type}")
        
        # 根据股票类型调用相应的获取方法
        if stock_type == "A股":
            result = self._get_a_share_news(stock_code, max_news, model_info)
        elif stock_type == "港股":
            result = self._get_hk_share_news(stock_code, max_news, model_info)
        elif stock_type == "美股":
            result = self._get_us_share_news(stock_code, max_news, model_info)
        else:
            # 默认使用A股逻辑
            result = self._get_a_share_news(stock_code, max_news, model_info)
        
        # 🔍 添加详细的结果调试日志
        logger.info(f"[统一新闻工具] 📊 新闻获取完成，结果长度: {len(result)} 字符")
        logger.info(f"[统一新闻工具] 📋 返回结果预览 (前1000字符): {result[:1000]}")
        
        # 如果结果为空或过短，记录警告
        if not result or len(result.strip()) < 50:
            logger.warning(f"[统一新闻工具] ⚠️ 返回结果异常短或为空！")
            logger.warning(f"[统一新闻工具] 📝 完整结果内容: '{result}'")
        
        return result
    
    def _identify_stock_type(self, stock_code: str) -> str:
        """识别股票类型"""
        stock_code = stock_code.upper().strip()
        
        # A股判断
        if re.match(r'^(00|30|60|68)\d{4}$', stock_code):
            return "A股"
        elif re.match(r'^(SZ|SH)\d{6}$', stock_code):
            return "A股"
        
        # 港股判断
        elif re.match(r'^\d{4,5}\.HK$', stock_code):
            return "港股"
        elif re.match(r'^\d{4,5}$', stock_code) and len(stock_code) <= 5:
            return "港股"
        
        # 美股判断
        elif re.match(r'^[A-Z]{1,5}$', stock_code):
            return "美股"
        elif '.' in stock_code and not stock_code.endswith('.HK'):
            return "美股"
        
        # 默认按A股处理
        else:
            return "A股"
    
    def _get_a_share_news(self, stock_code: str, max_news: int, model_info: str = "") -> str:
        """获取A股新闻（优先使用TrendRadar，备用国内新闻源）"""
        logger.info(f"[统一新闻工具] 获取A股 {stock_code} 新闻")
        
        # 优先尝试从TrendRadar获取
        trendradar_result = self._get_trendradar_news(stock_code, max_news)
        if trendradar_result:
            logger.info(f"[统一新闻工具] ✅ TrendRadar新闻获取成功: {len(trendradar_result)} 字符")
            return self._format_news_result(trendradar_result, "TrendRadar热点", model_info)
        
        # 如果TrendRadar不可用，使用国内新闻源
        try:
            # 获取新闻源配置
            news_sources = self._get_news_sources_config()
            logger.info(f"[统一新闻工具] 配置的新闻源: {news_sources}")
            
            # 导入国内新闻工具
            from joestock.tradingagents.dataflows.china_news_utils import get_china_stock_news
            
            # 调用国内新闻获取函数
            result = get_china_stock_news(stock_code, max_news=max_news, sources=news_sources)
            
            if result and len(result.strip()) > 100:
                logger.info(f"[统一新闻工具] ✅ 国内新闻获取成功: {len(result)} 字符")
                return self._format_news_result(result, "国内新闻源", model_info)
            else:
                logger.warning(f"[统一新闻工具] ⚠️ 国内新闻返回结果过短或为空")
                return f"❌ 无法获取A股 {stock_code} 的新闻数据，国内新闻源暂时不可用"
                
        except Exception as e:
            logger.error(f"[统一新闻工具] ❌ 国内新闻获取失败: {e}", exc_info=True)
            return f"❌ 无法获取A股 {stock_code} 的新闻数据，错误: {str(e)}"
    
    def _get_trendradar_news(self, stock_code: str, max_news: int) -> str:
        """
        从TrendRadar获取新闻
        
        Args:
            stock_code: 股票代码
            max_news: 最大新闻数量
            
        Returns:
            str: 格式化的新闻内容，如果TrendRadar不可用则返回空字符串
        """
        try:
            from joestock.tradingagents.dataflows.trendradar_data_service import get_trendradar_service
            
            trendradar_service = get_trendradar_service()
            if not trendradar_service.is_available():
                logger.debug(f"[统一新闻工具] TrendRadar服务不可用，跳过")
                return ""
            
            # 获取股票名称（用于搜索）
            stock_name = self._get_stock_name(stock_code)
            
            # 从TrendRadar搜索相关新闻
            news_list = trendradar_service.get_news_for_stock(
                stock_code=stock_code,
                stock_name=stock_name,
                days=7,
                limit=max_news
            )
            
            if not news_list:
                logger.debug(f"[统一新闻工具] TrendRadar未找到 {stock_code} 相关新闻")
                return ""
            
            # 格式化新闻内容
            result_lines = [f"📰 TrendRadar热点新闻（共 {len(news_list)} 条）:\n"]
            for i, news in enumerate(news_list, 1):
                title = news.get('title', '')
                platform = news.get('platform_name', news.get('platform', '未知平台'))
                rank = news.get('rank', 0)
                date = news.get('date', '')
                url = news.get('url', '')
                
                result_lines.append(f"\n{i}. 【{platform}】排名#{rank}")
                result_lines.append(f"   {title}")
                if date:
                    result_lines.append(f"   日期: {date}")
                if url:
                    result_lines.append(f"   链接: {url}")
            
            result = "\n".join(result_lines)
            logger.info(f"[统一新闻工具] ✅ TrendRadar获取到 {len(news_list)} 条新闻")
            return result
            
        except Exception as e:
            logger.warning(f"[统一新闻工具] TrendRadar获取新闻失败: {e}")
            return ""
    
    def _get_stock_name(self, stock_code: str) -> str:
        """获取股票名称"""
        try:
            from joestock.tradingagents.utils.stock_utils import StockUtils
            market_info = StockUtils.get_market_info(stock_code)
            
            if market_info['is_china']:
                from joestock.tradingagents.dataflows.interface import get_china_stock_info_unified
                stock_info = get_china_stock_info_unified(stock_code)
                if "股票名称:" in stock_info:
                    return stock_info.split("股票名称:")[1].split("\n")[0].strip()
        except:
            pass
        return stock_code
    
    def _get_news_sources_config(self) -> list:
        """
        获取新闻源配置
        
        Returns:
            list: 新闻源列表，如 ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
        """
        try:
            # 优先从数据库配置获取
            try:
                import joestock.lib.database as mdb
                db = mdb.DB()
                
                # 获取当前用户ID（如果可用）
                user_id = None
                try:
                    from joestock.web.user_utils import get_user_id_from_session
                    # 这里无法直接获取session，需要通过其他方式
                    # 暂时使用user_id=1作为默认值，实际使用时需要传入
                except:
                    pass
                
                # 查询新闻源配置
                sql = "SELECT config_value FROM ai_config WHERE config_key = 'news_sources'"
                if user_id:
                    sql += f" AND user_id = {user_id}"
                sql += " ORDER BY user_id DESC LIMIT 1"
                
                result = db.query(sql)
                if result and result[0].get('config_value'):
                    config_value = result[0]['config_value']
                    sources = [s.strip() for s in config_value.split(',') if s.strip()]
                    if sources:
                        logger.info(f"[统一新闻工具] 从数据库获取新闻源配置: {sources}")
                        return sources
            except Exception as db_e:
                logger.debug(f"[统一新闻工具] 从数据库获取配置失败: {db_e}")
            
            # 其次从环境变量获取
            import os
            config_sources = os.getenv('NEWS_SOURCES', '')
            if config_sources:
                sources = [s.strip() for s in config_sources.split(',') if s.strip()]
                if sources:
                    logger.info(f"[统一新闻工具] 从环境变量获取新闻源配置: {sources}")
                    return sources
            
            # 使用默认配置
            default_sources = ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
            logger.info(f"[统一新闻工具] 使用默认新闻源配置: {default_sources}")
            return default_sources
            
        except Exception as e:
            logger.warning(f"[统一新闻工具] 获取新闻源配置失败，使用默认配置: {e}")
            return ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
    
    def _get_hk_share_news(self, stock_code: str, max_news: int, model_info: str = "") -> str:
        """获取港股新闻（使用国内新闻源）"""
        logger.info(f"[统一新闻工具] 获取港股 {stock_code} 新闻（使用国内新闻源）")
        
        try:
            # 港股代码转换为A股格式（移除.HK后缀）
            clean_code = stock_code.replace('.HK', '').strip()
            
            # 获取新闻源配置
            news_sources = self._get_news_sources_config()
            logger.info(f"[统一新闻工具] 配置的新闻源: {news_sources}")
            
            # 导入国内新闻工具
            from joestock.tradingagents.dataflows.china_news_utils import get_china_stock_news
            
            # 调用国内新闻获取函数（港股也可以使用国内新闻源）
            result = get_china_stock_news(clean_code, max_news=max_news, sources=news_sources)
            
            if result and len(result.strip()) > 100:
                logger.info(f"[统一新闻工具] ✅ 港股国内新闻获取成功: {len(result)} 字符")
                return self._format_news_result(result, "国内新闻源（港股）", model_info)
            else:
                logger.warning(f"[统一新闻工具] ⚠️ 港股国内新闻返回结果过短或为空")
                return f"❌ 无法获取港股 {stock_code} 的新闻数据，国内新闻源暂时不可用"
                
        except Exception as e:
            logger.error(f"[统一新闻工具] ❌ 港股国内新闻获取失败: {e}", exc_info=True)
            return f"❌ 无法获取港股 {stock_code} 的新闻数据，错误: {str(e)}"
    
    def _get_us_share_news(self, stock_code: str, max_news: int, model_info: str = "") -> str:
        """获取美股新闻（暂不支持，返回提示）"""
        logger.info(f"[统一新闻工具] 获取美股 {stock_code} 新闻（暂不支持美股）")
        
        # 美股暂不支持国内新闻源，返回提示信息
        return f"❌ 暂不支持美股 {stock_code} 的新闻获取。\n\n💡 提示：\n  1. 当前系统仅支持A股和港股的国内新闻源\n  2. 如需获取美股新闻，请使用其他工具或API"
    
    def _format_news_result(self, news_content: str, source: str, model_info: str = "") -> str:
        """格式化新闻结果"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 🔍 添加调试日志：打印原始新闻内容
        logger.info(f"[统一新闻工具] 📋 原始新闻内容预览 (前500字符): {news_content[:500]}")
        logger.info(f"[统一新闻工具] 📊 原始内容长度: {len(news_content)} 字符")
        
        # 检测是否为Google/Gemini模型
        is_google_model = any(keyword in model_info.lower() for keyword in ['google', 'gemini', 'gemma'])
        original_length = len(news_content)
        google_control_applied = False
        
        # 🔍 添加Google模型检测日志
        if is_google_model:
            logger.info(f"[统一新闻工具] 🤖 检测到Google模型，启用特殊处理")
        
        # 对Google模型进行特殊的长度控制
        if is_google_model and len(news_content) > 5000:  # 降低阈值到5000字符
            logger.warning(f"[统一新闻工具] 🔧 检测到Google模型，新闻内容过长({len(news_content)}字符)，进行长度控制...")
            
            # 更严格的长度控制策略
            lines = news_content.split('\n')
            important_lines = []
            char_count = 0
            target_length = 3000  # 目标长度设为3000字符
            
            # 第一轮：优先保留包含关键词的重要行
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # 检查是否包含重要关键词
                important_keywords = ['股票', '公司', '财报', '业绩', '涨跌', '价格', '市值', '营收', '利润', 
                                    '增长', '下跌', '上涨', '盈利', '亏损', '投资', '分析', '预期', '公告']
                
                is_important = any(keyword in line for keyword in important_keywords)
                
                if is_important and char_count + len(line) < target_length:
                    important_lines.append(line)
                    char_count += len(line)
                elif not is_important and char_count + len(line) < target_length * 0.7:  # 非重要内容更严格限制
                    important_lines.append(line)
                    char_count += len(line)
                
                # 如果已达到目标长度，停止添加
                if char_count >= target_length:
                    break
            
            # 如果提取的重要内容仍然过长，进行进一步截断
            if important_lines:
                processed_content = '\n'.join(important_lines)
                if len(processed_content) > target_length:
                    processed_content = processed_content[:target_length] + "...(内容已智能截断)"
                
                news_content = processed_content
                google_control_applied = True
                logger.info(f"[统一新闻工具] ✅ Google模型智能长度控制完成，从{original_length}字符压缩至{len(news_content)}字符")
            else:
                # 如果没有重要行，直接截断到目标长度
                news_content = news_content[:target_length] + "...(内容已强制截断)"
                google_control_applied = True
                logger.info(f"[统一新闻工具] ⚠️ Google模型强制截断至{target_length}字符")
        
        # 计算最终的格式化结果长度，确保总长度合理
        base_format_length = 300  # 格式化模板的大概长度
        if is_google_model and (len(news_content) + base_format_length) > 4000:
            # 如果加上格式化后仍然过长，进一步压缩新闻内容
            max_content_length = 3500
            if len(news_content) > max_content_length:
                news_content = news_content[:max_content_length] + "...(已优化长度)"
                google_control_applied = True
                logger.info(f"[统一新闻工具] 🔧 Google模型最终长度优化，内容长度: {len(news_content)}字符")
        
        formatted_result = f"""
=== 📰 新闻数据来源: {source} ===
获取时间: {timestamp}
数据长度: {len(news_content)} 字符
{f"模型类型: {model_info}" if model_info else ""}
{f"🔧 Google模型长度控制已应用 (原长度: {original_length} 字符)" if google_control_applied else ""}

=== 📋 新闻内容 ===
{news_content}

=== ✅ 数据状态 ===
状态: 成功获取
来源: {source}
时间戳: {timestamp}
"""
        return formatted_result.strip()


def create_unified_news_tool(toolkit):
    """创建统一新闻工具函数"""
    analyzer = UnifiedNewsAnalyzer(toolkit)
    
    def get_stock_news_unified(stock_code: str, max_news: int = 100, model_info: str = ""):
        """
        统一新闻获取工具
        
        Args:
            stock_code (str): 股票代码 (支持A股如000001、港股如0700.HK、美股如AAPL)
            max_news (int): 最大新闻数量，默认100
            model_info (str): 当前使用的模型信息，用于特殊处理
        
        Returns:
            str: 格式化的新闻内容
        """
        if not stock_code:
            return "❌ 错误: 未提供股票代码"
        
        return analyzer.get_stock_news_unified(stock_code, max_news, model_info)
    
    # 设置工具属性
    get_stock_news_unified.name = "get_stock_news_unified"
    get_stock_news_unified.description = """
统一新闻获取工具 - 根据股票代码自动获取相应市场的新闻

功能:
- 自动识别股票类型（A股/港股/美股）
- 使用国内新闻源获取新闻（财联社、新浪财经、同花顺、雪球、和讯网）
- A股: 使用国内新闻源（财联社、新浪财经、同花顺、雪球、和讯网）
- 港股: 使用国内新闻源（支持港股代码）
- 美股: 暂不支持
- 返回格式化的新闻内容
- 支持Google模型的特殊长度控制
- 可通过配置系统自定义新闻源
"""
    
    return get_stock_news_unified


def create_unified_social_tool(toolkit):
    """
    创建统一社交媒体情绪工具
    
    Args:
        toolkit: 包含各种工具的工具包
        
    Returns:
        统一社交媒体情绪工具函数
    """
    analyzer = UnifiedNewsAnalyzer(toolkit)
    
    def get_social_sentiment_unified(ticker: str, curr_date: str = "") -> str:
        """
        统一社交媒体情绪获取工具
        
        Args:
            ticker: 股票代码
            curr_date: 当前日期
            
        Returns:
            str: 格式化的社交媒体情绪内容
        """
        if not ticker:
            return "❌ 错误: 未提供股票代码"
        
        return analyzer.get_social_sentiment_unified(ticker, curr_date, "")
    
    # 设置工具属性
    get_social_sentiment_unified.name = "get_social_sentiment_unified"
    get_social_sentiment_unified.description = """
统一社交媒体情绪获取工具 - 优先使用TrendRadar热点数据

功能:
- 优先使用TrendRadar热点新闻数据（反映社交媒体关注度）
- 备用中国社交媒体工具（get_chinese_social_sentiment）
- 自动识别股票类型并获取相应数据
- 返回格式化的社交媒体情绪内容
- 包含平台分布、热点关注等信息
"""
    
    return get_social_sentiment_unified