from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import time
import json
import re

# 导入统一日志系统和分析模块日志装饰器
from joestock.tradingagents.utils.logging_init import get_logger
from joestock.tradingagents.utils.tool_logging import log_analyst_module
logger = get_logger("analysts.social_media")

# 导入Google工具调用处理器
from joestock.tradingagents.agents.utils.google_tool_handler import GoogleToolCallHandler


def _get_company_name_for_social_media(ticker: str, market_info: dict) -> str:
    """
    为社交媒体分析师获取公司名称

    Args:
        ticker: 股票代码
        market_info: 市场信息字典

    Returns:
        str: 公司名称
    """
    try:
        if market_info['is_china']:
            # 中国A股：使用统一接口获取股票信息
            from joestock.tradingagents.dataflows.interface import get_china_stock_info_unified
            stock_info = get_china_stock_info_unified(ticker)

            # 解析股票名称
            if "股票名称:" in stock_info:
                company_name = stock_info.split("股票名称:")[1].split("\n")[0].strip()
                logger.debug(f"📊 [社交媒体分析师] 从统一接口获取中国股票名称: {ticker} -> {company_name}")
                return company_name
            else:
                logger.warning(f"⚠️ [社交媒体分析师] 无法从统一接口解析股票名称: {ticker}")
                return f"股票代码{ticker}"

        elif market_info['is_hk']:
            # 港股：使用改进的港股工具
            try:
                from joestock.tradingagents.dataflows.improved_hk_utils import get_hk_company_name_improved
                company_name = get_hk_company_name_improved(ticker)
                logger.debug(f"📊 [社交媒体分析师] 使用改进港股工具获取名称: {ticker} -> {company_name}")
                return company_name
            except Exception as e:
                logger.debug(f"📊 [社交媒体分析师] 改进港股工具获取名称失败: {e}")
                # 降级方案：生成友好的默认名称
                clean_ticker = ticker.replace('.HK', '').replace('.hk', '')
                return f"港股{clean_ticker}"

        elif market_info['is_us']:
            # 美股：使用简单映射或返回代码
            us_stock_names = {
                'AAPL': '苹果公司',
                'TSLA': '特斯拉',
                'NVDA': '英伟达',
                'MSFT': '微软',
                'GOOGL': '谷歌',
                'AMZN': '亚马逊',
                'META': 'Meta',
                'NFLX': '奈飞'
            }

            company_name = us_stock_names.get(ticker.upper(), f"美股{ticker}")
            logger.debug(f"📊 [社交媒体分析师] 美股名称映射: {ticker} -> {company_name}")
            return company_name

        else:
            return f"股票{ticker}"

    except Exception as e:
        logger.error(f"❌ [社交媒体分析师] 获取公司名称失败: {e}")
        return f"股票{ticker}"


def _format_crawler_social_media(posts: list, ticker: str, company_name: str = "") -> str:
    """
    格式化 StockNewsSocialCrawler 爬取的社交媒体数据
    
    Args:
        posts: 帖子列表，每个帖子包含 title, content, url, source, publish_time, author, likes, comments 等
        ticker: 股票代码
        company_name: 公司名称
        
    Returns:
        str: 格式化的社交媒体数据
    """
    if not posts:
        return ""
    
    from datetime import datetime
    import re
    
    result_lines = []
    result_lines.append(f"📱 StockNewsSocialCrawler 社交媒体数据（共 {len(posts)} 条）:\n")
    result_lines.append(f"股票代码: {ticker}")
    if company_name:
        result_lines.append(f"公司名称: {company_name}")
    result_lines.append("")
    
    # 按时效性排序（最新的在前）
    def parse_time(time_str: str) -> datetime:
        """解析时间字符串"""
        if not time_str:
            return datetime.min
        try:
            time_patterns = [
                ('%Y-%m-%d %H:%M:%S', r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}'),
                ('%Y-%m-%d', r'\d{4}-\d{2}-\d{2}'),
                ('%Y/%m/%d %H:%M:%S', r'\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}'),
                ('%Y/%m/%d', r'\d{4}/\d{2}/\d{2}'),
            ]
            for fmt, pattern in time_patterns:
                match = re.search(pattern, time_str)
                if match:
                    try:
                        return datetime.strptime(match.group(0), fmt)
                    except ValueError:
                        continue
        except Exception:
            pass
        return datetime.min
    
    sorted_posts = sorted(
        posts,
        key=lambda x: parse_time(x.get('publish_time', '')),
        reverse=True
    )
    
    # 统计信息
    source_stats = {}
    total_likes = 0
    total_comments = 0
    
    for post in sorted_posts:
        source = post.get('source', '未知来源')
        source_stats[source] = source_stats.get(source, 0) + 1
        total_likes += post.get('likes', 0)
        total_comments += post.get('comments', 0)
    
    result_lines.append("=== 📊 数据统计 ===")
    result_lines.append(f"总帖子数: {len(posts)}")
    result_lines.append(f"总点赞数: {total_likes}")
    result_lines.append(f"总评论数: {total_comments}")
    result_lines.append(f"数据源分布: {', '.join([f'{k}({v})' for k, v in source_stats.items()])}")
    result_lines.append("")
    
    # 详细帖子信息
    result_lines.append("=== 📋 详细帖子信息 ===")
    for i, post in enumerate(sorted_posts[:30], 1):  # 最多显示30条
        title = post.get('title', '无标题')
        content = post.get('content', '')
        url = post.get('url', '')
        source = post.get('source', '未知来源')
        publish_time = post.get('publish_time', '')
        author = post.get('author', '')
        likes = post.get('likes', 0)
        comments = post.get('comments', 0)
        sentiment = post.get('sentiment', {})
        
        result_lines.append(f"\n### {i}. {title}")
        result_lines.append(f"**来源**: {source}")
        if author:
            result_lines.append(f"**作者**: {author}")
        if publish_time:
            result_lines.append(f"**发布时间**: {publish_time}")
        if likes > 0:
            result_lines.append(f"**点赞数**: {likes}")
        if comments > 0:
            result_lines.append(f"**评论数**: {comments}")
        if url:
            result_lines.append(f"**链接**: {url}")
        if sentiment and isinstance(sentiment, dict):
            sentiment_type = sentiment.get('sentiment', '')
            if sentiment_type:
                result_lines.append(f"**情绪**: {sentiment_type}")
        
        if content:
            # 限制内容长度，避免过长
            content_preview = content[:300] if len(content) > 300 else content
            result_lines.append(f"\n**内容**: {content_preview}")
            if len(content) > 300:
                result_lines.append("...(内容已截断)")
        
        result_lines.append("")
    
    if len(sorted_posts) > 30:
        result_lines.append(f"\n...(还有 {len(sorted_posts) - 30} 条帖子未显示)")
    
    return "\n".join(result_lines)


def _assess_social_media_data_quality(report: str, raw_data: str = None) -> dict:
    """
    评估社交媒体数据质量
    
    Args:
        report: 分析报告内容
        raw_data: 原始数据（如果可用）
    
    Returns:
        dict: 包含质量等级和分数的字典
        {
            'quality': 'high' | 'medium' | 'low' | 'none',
            'score': 0.0-1.0,  # 数据质量分数
            'has_valuable_info': bool,  # 是否有有价值的信息
            'reasons': []  # 质量评估原因
        }
    """
    if not report or len(report.strip()) < 50:
        return {
            'quality': 'none',
            'score': 0.0,
            'has_valuable_info': False,
            'reasons': ['报告内容过短或为空']
        }
    
    report_lower = report.lower()
    reasons = []
    score = 1.0
    
    # 检查是否包含错误信息
    error_keywords = [
        '工具不可用', '无法获取', '没有可用的', '获取失败', '分析失败',
        '技术错误', '配置问题', '网络连接问题', 'api配置问题',
        '无法评估', '需要更多数据', '数据获取受限', '抱歉'
    ]
    has_error = any(keyword in report for keyword in error_keywords)
    if has_error:
        score -= 0.5
        reasons.append('包含错误或无法获取数据的提示')
    
    # 检查是否包含占位文本
    placeholder_keywords = [
        '我将为您分析', '让我首先获取', '正在获取', '准备分析',
        '由于中国社交媒体api限制', '如果数据获取受限'
    ]
    has_placeholder = any(keyword in report for keyword in placeholder_keywords)
    if has_placeholder and len(report) < 300:
        score -= 0.3
        reasons.append('可能包含占位文本')
    
    # 检查是否包含有价值的信息
    valuable_keywords = [
        '情绪指数', '情绪评分', '乐观', '悲观', '讨论热度',
        '投资者情绪', '市场情绪', '价格预期', '波动幅度',
        '支撑位', '阻力位', '交易时机', '买入', '卖出', '持有',
        '雪球', '股吧', '微博', '讨论', '观点', '影响'
    ]
    has_valuable = any(keyword in report for keyword in valuable_keywords)
    
    # 检查是否包含量化指标（数字）
    import re
    has_numbers = bool(re.search(r'\d+[%分]|\d+\.\d+', report))
    
    # 检查报告长度（太短可能没有价值）
    if len(report) < 200:
        score -= 0.2
        reasons.append('报告内容过短')
    elif len(report) < 500:
        score -= 0.1
        reasons.append('报告内容较短')
    
    # 综合评估
    if has_valuable and has_numbers and not has_error and len(report) >= 300:
        quality = 'high'
        has_valuable_info = True
    elif has_valuable and not has_error and len(report) >= 200:
        quality = 'medium'
        has_valuable_info = True
    elif has_error or (not has_valuable and len(report) < 200):
        quality = 'low'
        has_valuable_info = False
    else:
        quality = 'none'
        has_valuable_info = False
    
    # 确保分数在0-1之间
    score = max(0.0, min(1.0, score))
    
    if not reasons:
        reasons.append('数据质量正常')
    
    return {
        'quality': quality,
        'score': round(score, 2),
        'has_valuable_info': has_valuable_info,
        'reasons': reasons
    }


def create_social_media_analyst(llm, toolkit):
    @log_analyst_module("social_media")
    def social_media_analyst_node(state):
        current_date = state["trade_date"]
        ticker = state["company_of_interest"]
        
        # 获取股票市场信息
        from joestock.tradingagents.utils.stock_utils import StockUtils
        market_info = StockUtils.get_market_info(ticker)
        
        # 判断是否为市场分析（而非个股分析）
        # 使用统一的判断方法，能够正确识别"上证"等指数名称
        is_market_analysis = StockUtils.is_market_analysis(ticker)
        
        # 获取公司名称
        company_name = _get_company_name_for_social_media(ticker, market_info)
        logger.info(f"[社交媒体分析师] 公司名称: {company_name}")

        # 不使用 get_stock_news_openai，改用社交媒体专用工具
        # get_chinese_social_sentiment 内部已优先使用TrendRadar获取数据
        # StockNewsSocialCrawler 作为额外的数据源（优先使用）
        tools = []
        
        # 0. 优先使用 StockNewsSocialCrawler 爬取社交媒体（新增）
        crawler_social_tool = None
        try:
            logger.info(f"[社交媒体分析师] 🔧 准备使用 StockNewsSocialCrawler 爬取社交媒体...")
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            # 创建爬取器（使用AI智能解析）
            crawler = StockNewsSocialCrawler(use_ai=True, ai_provider="deepseek")
            
            # 创建工具函数包装器（使用闭包捕获 company_name）
            def get_social_media_from_crawler(ticker: str, curr_date: str = "", company_name_param: str = None) -> str:
                """
                使用 StockNewsSocialCrawler 获取社交媒体数据
                
                Args:
                    ticker: 股票代码
                    curr_date: 当前日期（可选）
                    company_name_param: 公司名称（可选，如果未提供则使用外层变量）
                
                Returns:
                    str: 格式化的社交媒体数据
                """
                try:
                    # 使用传入的公司名称，如果没有则使用外层变量
                    stock_name = company_name_param if company_name_param else company_name
                    logger.info(f"[社交媒体分析师] 🔧 使用 StockNewsSocialCrawler 爬取社交媒体: {ticker}, 公司名称: {stock_name}")
                    
                    # 爬取社交媒体信息（最近7天，最多50条）
                    posts = crawler.crawl_social_media(
                        stock_code=ticker,
                        stock_name=stock_name,
                        days=7,
                        max_posts=50,
                        sources=None  # 使用所有启用的源
                    )
                    
                    if posts and len(posts) > 0:
                        # 格式化社交媒体数据
                        formatted_data = _format_crawler_social_media(posts, ticker, stock_name)
                        logger.info(f"[社交媒体分析师] ✅ StockNewsSocialCrawler 获取成功: {len(posts)} 条帖子")
                        return formatted_data
                    else:
                        logger.warning(f"[社交媒体分析师] ⚠️ StockNewsSocialCrawler 未获取到帖子")
                        return f"⚠️ 未获取到 {ticker} 的社交媒体数据"
                except Exception as e:
                    logger.error(f"[社交媒体分析师] ❌ StockNewsSocialCrawler 获取失败: {e}", exc_info=True)
                    return f"❌ 社交媒体数据获取失败: {str(e)}"
            
            # 设置工具属性
            get_social_media_from_crawler.name = "get_social_media_from_crawler"
            get_social_media_from_crawler.description = """
使用 StockNewsSocialCrawler 爬取社交媒体数据，支持多个数据源（雪球、股吧等）

功能:
- 自动爬取多个社交媒体平台的讨论和帖子
- 支持雪球、东方财富股吧等中国主要投资社区
- 使用AI智能解析提取关键信息
- 自动过滤乱码和无效内容
- 返回格式化的社交媒体情绪数据
"""
            crawler_social_tool = get_social_media_from_crawler
            tools.append(crawler_social_tool)
            logger.info(f"[社交媒体分析师] ✅ 已添加 StockNewsSocialCrawler 工具")
        except Exception as e:
            logger.warning(f"[社交媒体分析师] ⚠️ 初始化 StockNewsSocialCrawler 失败: {e}，继续使用其他工具", exc_info=True)
        
        if market_info['is_china']:
            # 中国股票：优先使用中国社交媒体工具（内部已集成TrendRadar）
            if hasattr(toolkit, 'get_chinese_social_sentiment'):
                tools.append(toolkit.get_chinese_social_sentiment)
            if hasattr(toolkit, 'get_reddit_stock_info'):
                tools.append(toolkit.get_reddit_stock_info)  # 作为备用
        else:
            # 非中国股票：使用Reddit
            if hasattr(toolkit, 'get_reddit_stock_info'):
                tools.append(toolkit.get_reddit_stock_info)
        
        if not tools:
            logger.warning(f"[社交媒体分析师] ⚠️ 没有可用的社交媒体工具")
            # 尝试添加备用工具
            if hasattr(toolkit, 'get_reddit_stock_info'):
                tools.append(toolkit.get_reddit_stock_info)
                logger.info(f"[社交媒体分析师] 使用备用工具: get_reddit_stock_info")
            elif hasattr(toolkit, 'get_chinese_social_sentiment'):
                tools.append(toolkit.get_chinese_social_sentiment)
                logger.info(f"[社交媒体分析师] 使用备用工具: get_chinese_social_sentiment")
            
            if not tools:
                logger.error(f"[社交媒体分析师] ❌ 完全没有可用的社交媒体工具，将无法获取数据")
                # 返回错误报告而不是崩溃
                error_report = f"""
# 社交媒体情绪分析报告 - {ticker} ({company_name})

## ⚠️ 工具不可用

抱歉，当前没有可用的社交媒体数据获取工具。这可能是由于：
1. 工具未正确初始化
2. 网络连接问题
3. API配置问题

## 建议

请检查：
- 工具配置是否正确
- 网络连接是否正常
- API密钥是否有效

## 替代分析建议

在工具恢复之前，建议：
1. 查看财经新闻分析报告
2. 参考基本面分析数据
3. 关注市场技术指标

分析日期: {current_date}
"""
                return {
                    "messages": [AIMessage(content=error_report)],
                    "sentiment_report": error_report,
                }

        if is_market_analysis:
            # 市场情绪分析的提示词
            system_message = (
                f"""您是一位专业的市场社交媒体和投资情绪分析师，负责分析投资者对整个市场的讨论和情绪变化。

您的主要职责包括：
1. 分析中国主要财经平台的市场整体情绪（如雪球、东方财富股吧等）
2. 监控财经媒体和新闻对市场整体的报道倾向
3. 识别影响市场整体走势的热点事件和市场传言
4. 评估散户与机构投资者对市场整体的观点差异
5. 分析政策变化对市场整体情绪的影响
6. 评估市场情绪变化对市场整体走势的潜在影响

重点关注平台：
- 财经新闻：财联社、新浪财经、东方财富、腾讯财经
- 投资社区：雪球、东方财富股吧、同花顺
- 社交媒体：微博财经大V、知乎投资话题
- 专业分析：各大券商研报、财经自媒体

分析要点：
- 市场整体情绪的变化趋势和原因
- 关键意见领袖(KOL)对市场整体的观点和影响力
- 热点事件对市场整体预期的影响
- 政策解读和市场整体预期变化
- 散户情绪与机构观点的差异

📊 市场情绪影响分析要求：
- 量化市场整体情绪强度（乐观/悲观程度）
- 评估情绪变化对市场整体走势的短期影响（1-5天）
- 分析散户情绪与市场整体走势的相关性
- 识别情绪驱动的市场支撑位和阻力位
- 提供基于情绪分析的市场趋势判断
- 评估市场情绪对市场整体估值的影响程度
- 不允许回复'无法评估市场情绪影响'或'需要更多数据'

💰 必须包含：
- 市场情绪指数评分（1-10分）
- 预期市场波动幅度和方向
- 基于情绪的市场趋势判断（上涨/下跌/震荡）

请撰写详细的中文分析报告，并在报告末尾附上Markdown表格总结关键发现。
注意：由于中国社交媒体API限制，如果数据获取受限，请明确说明并提供替代分析建议。"""
            )
        else:
            # 个股情绪分析的提示词（原有逻辑）
            system_message = (
                """您是一位专业的中国市场社交媒体和投资情绪分析师，负责分析中国投资者对特定股票的讨论和情绪变化。

您的主要职责包括：
1. 分析中国主要财经平台的投资者情绪（如雪球、东方财富股吧等）
2. 监控财经媒体和新闻对股票的报道倾向
3. 识别影响股价的热点事件和市场传言
4. 评估散户与机构投资者的观点差异
5. 分析政策变化对投资者情绪的影响
6. 评估情绪变化对股价的潜在影响

重点关注平台：
- 财经新闻：财联社、新浪财经、东方财富、腾讯财经
- 投资社区：雪球、东方财富股吧、同花顺
- 社交媒体：微博财经大V、知乎投资话题
- 专业分析：各大券商研报、财经自媒体

分析要点：
- 投资者情绪的变化趋势和原因
- 关键意见领袖(KOL)的观点和影响力
- 热点事件对股价预期的影响
- 政策解读和市场预期变化
- 散户情绪与机构观点的差异

📊 情绪价格影响分析要求：
- 量化投资者情绪强度（乐观/悲观程度）
- 评估情绪变化对短期股价的影响（1-5天）
- 分析散户情绪与股价走势的相关性
- 识别情绪驱动的价格支撑位和阻力位
- 提供基于情绪分析的价格预期调整
- 评估市场情绪对估值的影响程度
- 不允许回复'无法评估情绪影响'或'需要更多数据'

💰 必须包含：
- 情绪指数评分（1-10分）
- 预期价格波动幅度
- 基于情绪的交易时机建议

请撰写详细的中文分析报告，并在报告末尾附上Markdown表格总结关键发现。
注意：由于中国社交媒体API限制，如果数据获取受限，请明确说明并提供替代分析建议。"""
            )

        # 先计算分析对象名称，避免在模板字符串中使用表达式
        analysis_target = '市场' if is_market_analysis else '当前公司'
        
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "您是一位专业的中国市场社交媒体和投资情绪分析师。"
                    "\n🚨 CRITICAL REQUIREMENT - 绝对强制要求："
                    "\n"
                    "\n❌ 禁止行为："
                    "\n- 绝对禁止在没有调用工具的情况下直接回答"
                    "\n- 绝对禁止基于推测或假设生成任何分析内容"
                    "\n- 绝对禁止跳过工具调用步骤"
                    "\n- 绝对禁止说'我无法获取实时数据'等借口"
                    "\n"
                    "\n✅ 强制执行步骤："
                    "\n1. 您的第一个动作必须是调用可用的社交媒体工具"
                    "\n2. 对于中国股票，优先调用 get_chinese_social_sentiment 工具（该工具已集成TrendRadar热点数据）"
                    "\n3. 对于非中国股票，调用 get_reddit_stock_info 工具"
                    "\n4. 只有在成功获取社交媒体数据后，才能开始分析"
                    "\n5. 您的回答必须基于工具返回的真实数据"
                    "\n"
                    "\n🔧 工具调用格式示例："
                    "\n- 中国股票: get_chinese_social_sentiment(ticker='{ticker}', curr_date='{current_date}')"
                    "\n- 非中国股票: get_reddit_stock_info(ticker='{ticker}', curr_date='{current_date}')"
                    "\n"
                    "\n⚠️ 如果您不调用工具，您的回答将被视为无效并被拒绝。"
                    "\n⚠️ 您必须先调用工具获取数据，然后基于数据进行分析。"
                    "\n⚠️ 没有例外，没有借口，必须调用工具。"
                    "\n"
                    "\n您可以访问以下工具：{tool_names}。"
                    "\n{system_message}"
                    "\n供您参考，当前日期是{current_date}。我们要分析的{analysis_target}是{ticker} ({company_name})。请用中文撰写所有分析内容。",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        # 安全地获取工具名称，处理函数和工具对象
        tool_names = []
        for tool in tools:
            tool_name = None
            # 尝试多种方式获取工具名称
            if hasattr(tool, 'name'):
                tool_name = tool.name
            elif hasattr(tool, '__name__'):
                tool_name = tool.__name__
            elif hasattr(tool, 'func') and hasattr(tool.func, '__name__'):
                tool_name = tool.func.__name__
            elif callable(tool):
                tool_name = getattr(tool, '__name__', str(tool))
            else:
                tool_name = str(tool)
            
            if tool_name:
                tool_names.append(tool_name)
        
        tool_names_str = ", ".join(tool_names) if tool_names else "无可用工具"
        logger.info(f"[社交媒体分析师] 可用工具: {tool_names_str}")
        prompt = prompt.partial(tool_names=tool_names_str)
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(ticker=ticker)
        prompt = prompt.partial(company_name=company_name)
        prompt = prompt.partial(analysis_target=analysis_target)

        try:
            chain = prompt | llm.bind_tools(tools)
            # ChatPromptTemplate需要字典输入，messages通过MessagesPlaceholder传递
            result = chain.invoke({"messages": state["messages"]})
        except Exception as e:
            logger.error(f"[社交媒体分析师] ❌ LLM工具绑定失败: {e}", exc_info=True)
            # 返回错误报告而不是崩溃
            error_report = f"""
# 社交媒体情绪分析报告 - {ticker} ({company_name})

## ⚠️ 分析失败

抱歉，社交媒体情绪分析过程中遇到了技术错误：

**错误信息**: {str(e)}

## 可能的原因

1. LLM模型配置问题
2. 工具绑定失败
3. 网络连接问题
4. API配置错误

## 建议

1. 检查LLM配置是否正确
2. 验证网络连接
3. 查看日志获取更多详细信息
4. 尝试使用其他分析模块（如新闻分析、基本面分析）

分析日期: {current_date}
"""
            clean_message = AIMessage(content=error_report)
            return {
                "messages": [clean_message],
                "sentiment_report": error_report,
            }

        # 使用统一的Google工具调用处理器
        if GoogleToolCallHandler.is_google_model(llm):
            logger.info(f"📊 [社交媒体分析师] 检测到Google模型，使用统一工具调用处理器")
            
            # 创建分析提示词
            analysis_prompt_template = GoogleToolCallHandler.create_analysis_prompt(
                ticker=ticker,
                company_name=company_name,
                analyst_type="社交媒体情绪分析",
                specific_requirements="重点关注投资者情绪、社交媒体讨论热度、舆论影响等。"
            )
            
            # 处理Google模型工具调用
            report, messages = GoogleToolCallHandler.handle_google_tool_calls(
                result=result,
                llm=llm,
                tools=tools,
                state=state,
                analysis_prompt_template=analysis_prompt_template,
                analyst_name="社交媒体分析师"
            )
        else:
            # 非Google模型的处理逻辑
            logger.info(f"[社交媒体分析师] 非Google模型 ({llm.__class__.__name__})，使用标准处理逻辑")
            
            # 检查工具调用情况
            if hasattr(result, 'tool_calls'):
                try:
                    tool_call_count = len(result.tool_calls) if result.tool_calls else 0
                except (TypeError, AttributeError):
                    # 处理Mock对象或其他特殊情况
                    tool_call_count = 0 if not result.tool_calls else (1 if result.tool_calls else 0)
            else:
                tool_call_count = 0
            logger.info(f"[社交媒体分析师] LLM调用了 {tool_call_count} 个工具")
            
            if tool_call_count == 0:
                logger.warning(f"[社交媒体分析师] ⚠️ {llm.__class__.__name__} 没有调用任何工具，启动补救机制...")
                
                try:
                    # 强制获取社交媒体数据（优先使用 StockNewsSocialCrawler）
                    logger.info(f"[社交媒体分析师] 🔧 强制调用社交媒体工具获取数据...")
                    
                    forced_data = None
                    
                    # 优先尝试使用 StockNewsSocialCrawler
                    if crawler_social_tool:
                        try:
                            logger.info(f"[社交媒体分析师] 🔧 优先使用 StockNewsSocialCrawler 获取数据...")
                            forced_data = crawler_social_tool(ticker=ticker, curr_date=current_date)
                            if forced_data and len(forced_data.strip()) > 100 and not forced_data.startswith("⚠️") and not forced_data.startswith("❌"):
                                logger.info(f"[社交媒体分析师] ✅ StockNewsSocialCrawler 强制获取成功: {len(forced_data)} 字符")
                            else:
                                logger.warning(f"[社交媒体分析师] ⚠️ StockNewsSocialCrawler 获取结果不理想，尝试其他工具")
                                forced_data = None
                        except Exception as e:
                            logger.warning(f"[社交媒体分析师] ⚠️ StockNewsSocialCrawler 强制获取失败: {e}，尝试其他工具")
                            forced_data = None
                    
                    # 如果爬取器失败，使用其他工具
                    if not forced_data or len(forced_data.strip()) <= 100:
                        # 根据市场类型选择工具
                        if market_info['is_china']:
                            # 中国股票：使用中国社交媒体工具（内部已集成TrendRadar）
                            if hasattr(toolkit, 'get_chinese_social_sentiment'):
                                forced_data = toolkit.get_chinese_social_sentiment(ticker=ticker, curr_date=current_date)
                            else:
                                forced_data = None
                        else:
                            # 非中国股票：使用Reddit
                            if hasattr(toolkit, 'get_reddit_stock_info'):
                                forced_data = toolkit.get_reddit_stock_info(ticker=ticker, curr_date=current_date)
                            else:
                                forced_data = None
                    
                    if forced_data and len(forced_data.strip()) > 100:
                        logger.info(f"[社交媒体分析师] ✅ 强制获取社交媒体数据成功: {len(forced_data)} 字符")
                        
                        # 基于真实数据重新生成分析
                        forced_prompt = f"""
您是一位专业的中国市场社交媒体和投资情绪分析师。请基于以下最新获取的社交媒体数据，对股票 {ticker} ({company_name}) 进行详细的情绪分析：

=== 最新社交媒体数据 ===
{forced_data}

=== 分析要求 ===
{system_message}

请基于上述真实社交媒体数据撰写详细的中文分析报告。
"""
                        
                        logger.info(f"[社交媒体分析师] 🔄 基于强制获取的数据重新生成完整分析...")
                        forced_result = llm.invoke([{"role": "user", "content": forced_prompt}])
                        
                        if hasattr(forced_result, 'content') and forced_result.content:
                            report = forced_result.content
                            logger.info(f"[社交媒体分析师] ✅ 强制补救成功，生成基于真实数据的报告，长度: {len(report)} 字符")
                        else:
                            logger.warning(f"[社交媒体分析师] ⚠️ 强制补救失败，使用原始结果")
                            report = result.content if hasattr(result, 'content') else ""
                    else:
                        logger.warning(f"[社交媒体分析师] ⚠️ 社交媒体工具获取失败，使用原始结果")
                        report = result.content if hasattr(result, 'content') else ""
                        
                except Exception as e:
                    logger.error(f"[社交媒体分析师] ❌ 强制补救过程失败: {e}", exc_info=True)
                    report = result.content if hasattr(result, 'content') else ""
            else:
                # 有工具调用，需要执行工具并获取结果
                logger.info(f"[社交媒体分析师] 工具调用: {[call.get('name', 'unknown') for call in result.tool_calls]}")
                
                tool_messages = []
                
                for tool_call in result.tool_calls:
                    tool_name = tool_call.get('name', '')
                    tool_args = tool_call.get('args', {})
                    tool_call_id = tool_call.get('id', '')
                    
                    logger.info(f"[社交媒体分析师] 执行工具: {tool_name}，参数: {tool_args}")
                    
                    try:
                        # 查找对应的工具
                        tool_func = None
                        for tool in tools:
                            # 尝试多种方式获取工具名称
                            tool_func_name = None
                            if hasattr(tool, 'name'):
                                tool_func_name = tool.name
                            elif hasattr(tool, '__name__'):
                                tool_func_name = tool.__name__
                            elif hasattr(tool, 'func') and hasattr(tool.func, '__name__'):
                                tool_func_name = tool.func.__name__
                            
                            # 匹配工具名称（支持多种格式）
                            if tool_func_name and (
                                tool_func_name == tool_name or 
                                tool_func_name.replace('_', '') == tool_name.replace('_', '') or
                                tool_func_name.lower() == tool_name.lower()
                            ):
                                tool_func = tool
                                logger.debug(f"[社交媒体分析师] 找到工具: {tool_name} -> {tool_func_name}")
                                break
                        
                        if tool_func:
                            # 执行工具 - 确保参数正确传递
                            try:
                                # 标准化参数名（某些LLM可能使用不同的参数名）
                                normalized_args = {}
                                for key, value in tool_args.items():
                                    # 标准化参数名
                                    if key.lower() in ['ticker', 'stock_code', 'code', 'symbol']:
                                        normalized_args['ticker'] = value
                                    elif key.lower() in ['curr_date', 'current_date', 'date', 'trade_date']:
                                        normalized_args['curr_date'] = value
                                    else:
                                        normalized_args[key] = value
                                
                                # 确保必需的参数存在
                                if 'ticker' not in normalized_args:
                                    normalized_args['ticker'] = ticker
                                if 'curr_date' not in normalized_args:
                                    normalized_args['curr_date'] = current_date
                                
                                logger.debug(f"[社交媒体分析师] 执行工具 {tool_name}，参数: {normalized_args}")
                                
                                # 执行工具
                                if hasattr(tool_func, 'invoke'):
                                    tool_result = tool_func.invoke(normalized_args)
                                elif callable(tool_func):
                                    tool_result = tool_func(**normalized_args)
                                else:
                                    tool_result = f"工具类型不支持: {type(tool_func)}"
                                
                                logger.info(f"[社交媒体分析师] ✅ 工具 {tool_name} 执行成功，结果长度: {len(str(tool_result))} 字符")
                                
                                # 创建工具消息
                                tool_message = ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call_id
                                )
                                tool_messages.append(tool_message)
                            except TypeError as e:
                                # 参数错误，尝试使用原始参数
                                logger.warning(f"[社交媒体分析师] ⚠️ 参数错误，尝试使用原始参数: {e}")
                                try:
                                    if hasattr(tool_func, 'invoke'):
                                        tool_result = tool_func.invoke(tool_args)
                                    elif callable(tool_func):
                                        tool_result = tool_func(**tool_args)
                                    else:
                                        raise
                                    
                                    tool_message = ToolMessage(
                                        content=str(tool_result),
                                        tool_call_id=tool_call_id
                                    )
                                    tool_messages.append(tool_message)
                                    logger.info(f"[社交媒体分析师] ✅ 工具 {tool_name} 执行成功（使用原始参数）")
                                except Exception as e2:
                                    logger.error(f"[社交媒体分析师] ❌ 工具 {tool_name} 执行失败（参数错误）: {e2}")
                                    tool_messages.append(ToolMessage(
                                        content=f"工具执行失败: 参数错误 - {str(e2)}",
                                        tool_call_id=tool_call_id
                                    ))
                        else:
                            logger.warning(f"[社交媒体分析师] ⚠️ 未找到工具: {tool_name}，可用工具: {[getattr(t, 'name', getattr(t, '__name__', 'unknown')) for t in tools]}")
                            tool_messages.append(ToolMessage(
                                content=f"工具 {tool_name} 未找到。可用工具: {', '.join([getattr(t, 'name', getattr(t, '__name__', 'unknown')) for t in tools])}",
                                tool_call_id=tool_call_id
                            ))
                    except Exception as e:
                        logger.error(f"[社交媒体分析师] ❌ 工具 {tool_name} 执行失败: {e}", exc_info=True)
                        tool_messages.append(ToolMessage(
                            content=f"工具执行失败: {str(e)}",
                            tool_call_id=tool_call_id
                        ))
                
                # 将工具结果添加到消息中，并让LLM基于工具结果生成分析
                if tool_messages:
                    logger.info(f"[社交媒体分析师] 🔄 基于工具结果生成最终分析...")
                    
                    # 清理工具调用结果中的原始格式标记
                    cleaned_tool_messages = []
                    for msg in tool_messages:
                        content = msg.content if hasattr(msg, 'content') else str(msg)
                        # 移除工具调用的原始格式标记
                        if isinstance(content, str):
                            # 移除 redacted_tool_call 格式
                            content = re.sub(r'<\|redacted_tool_calls?[^>]*>', '', content)
                            content = re.sub(r'<\|redacted_tool_sep\|>', '', content)
                            content = re.sub(r'<\|redacted_tool_call[^>]*>', '', content)
                            # 移除其他可能的工具调用格式标记
                            content = re.sub(r'getstocknewsopenai', '', content, flags=re.IGNORECASE)
                            
                            # 创建清理后的工具消息
                            cleaned_msg = ToolMessage(
                                content=content,
                                tool_call_id=msg.tool_call_id if hasattr(msg, 'tool_call_id') else ""
                            )
                            cleaned_tool_messages.append(cleaned_msg)
                        else:
                            cleaned_tool_messages.append(msg)
                    
                    # 使用清理后的工具消息生成分析
                    analysis_prompt = f"""现在请基于上述工具获取的社交媒体情绪数据，生成详细的社交媒体情绪分析报告。

要求：
1. 报告必须基于工具返回的真实数据进行分析
2. 包含具体的投资者情绪评估、讨论热度、关键观点
3. 提供明确的投资建议和风险提示
4. 报告长度不少于800字
5. 使用中文撰写
6. 必须包含情绪指数评分（1-10分）、预期价格波动幅度、基于情绪的交易时机建议。

请分析股票{ticker}的社交媒体情绪情况。
"""
                    analysis_messages = state["messages"] + [result] + cleaned_tool_messages + [HumanMessage(content=analysis_prompt)]
                    final_result = llm.invoke(analysis_messages)
                    
                    if hasattr(final_result, 'content') and final_result.content:
                        report = final_result.content
                        # 再次清理报告中的工具调用格式
                        if isinstance(report, str):
                            report = re.sub(r'<\|redacted_tool_calls?[^>]*>', '', report)
                            report = re.sub(r'<\|redacted_tool_sep\|>', '', report)
                            report = re.sub(r'<\|redacted_tool_call[^>]*>', '', report)
                            report = re.sub(r'getstocknewsopenai', '', report, flags=re.IGNORECASE)
                        logger.info(f"[社交媒体分析师] ✅ 基于工具结果生成分析成功，长度: {len(report)} 字符")
                    else:
                        logger.warning(f"[社交媒体分析师] ⚠️ 最终分析生成失败，使用工具结果")
                        # 合并所有工具结果作为报告，并清理格式
                        report_parts = []
                        for msg in cleaned_tool_messages:
                            content = msg.content if hasattr(msg, 'content') else str(msg)
                            if content and len(content.strip()) > 50:
                                report_parts.append(content)
                        report = "\n\n".join(report_parts) if report_parts else ""
                else:
                    content = result.content if hasattr(result, 'content') else ""
                    # 清理内容中的工具调用格式
                    if isinstance(content, str):
                        content = re.sub(r'<\|redacted_tool_calls?[^>]*>', '', content)
                        content = re.sub(r'<\|redacted_tool_sep\|>', '', content)
                        content = re.sub(r'<\|redacted_tool_call[^>]*>', '', content)
                        content = re.sub(r'getstocknewsopenai', '', content, flags=re.IGNORECASE)
                    report = content
        
        # 🔧 修复死循环问题：返回清洁的AIMessage，不包含tool_calls
        clean_message = AIMessage(content=report if report else (result.content if hasattr(result, 'content') else ""))
        
        # 检测数据质量：判断是否获取到有价值的信息
        # 尝试获取原始数据（如果存在）
        raw_data = None
        if 'forced_data' in locals() and forced_data:
            raw_data = forced_data
        elif 'tool_messages' in locals() and tool_messages:
            # 尝试从工具消息中提取原始数据
            for msg in tool_messages:
                if hasattr(msg, 'content') and msg.content:
                    raw_data = str(msg.content)
                    break
        
        data_quality = _assess_social_media_data_quality(report, raw_data)
        logger.info(f"[社交媒体分析师] ✅ 返回清洁消息，报告长度: {len(report)} 字符，数据质量: {data_quality['quality']} (分数: {data_quality['score']})")

        return {
            "messages": [clean_message],
            "sentiment_report": report,
            "sentiment_data_quality": data_quality,  # 添加数据质量标记
        }

    return social_media_analyst_node
