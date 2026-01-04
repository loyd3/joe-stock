from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import time
import json
from datetime import datetime

# 导入统一日志系统和分析模块日志装饰器
from joestock.tradingagents.utils.logging_init import get_logger
from joestock.tradingagents.utils.tool_logging import log_analyst_module
# 导入统一新闻工具
from joestock.tradingagents.tools.unified_news_tool import create_unified_news_tool
# 导入股票工具类
from joestock.tradingagents.utils.stock_utils import StockUtils
# 导入Google工具调用处理器
from joestock.tradingagents.agents.utils.google_tool_handler import GoogleToolCallHandler
# 导入TrendRadar数据服务
from joestock.tradingagents.dataflows.trendradar_data_service import TrendRadarDataService

logger = get_logger("analysts.news")


def _assess_news_data_quality(report: str, raw_data: str = None) -> dict:
    """
    评估新闻数据质量
    
    Args:
        report: 分析报告内容
        raw_data: 原始新闻数据（如果可用）
    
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
        '无法评估', '需要更多信息', '数据获取受限', '抱歉',
        '暂无新闻', '未找到新闻', '没有相关新闻'
    ]
    has_error = any(keyword in report for keyword in error_keywords)
    if has_error:
        score -= 0.5
        reasons.append('包含错误或无法获取数据的提示')
    
    # 检查是否包含占位文本
    placeholder_keywords = [
        '我将为您分析', '让我首先获取', '正在获取', '准备分析',
        '由于新闻api限制', '如果新闻数据存在滞后'
    ]
    has_placeholder = any(keyword in report for keyword in placeholder_keywords)
    if has_placeholder and len(report) < 300:
        score -= 0.3
        reasons.append('可能包含占位文本')
    
    # 检查是否包含有价值的信息
    valuable_keywords = [
        '财报', '业绩', '并购', '合作', '政策', '监管', '公告',
        '价格影响', '波动幅度', '预期', '支撑位', '阻力位',
        '买入', '卖出', '持有', '交易建议', '投资建议',
        '新闻事件', '重大事件', '影响评估', '时效性'
    ]
    has_valuable = any(keyword in report for keyword in valuable_keywords)
    
    # 检查是否包含量化指标（数字、百分比、日期）
    import re
    has_numbers = bool(re.search(r'\d+[%]|\d+\.\d+%|\d{4}-\d{2}-\d{2}', report))
    
    # 检查是否包含具体新闻内容（而不是泛泛而谈）
    has_specific_news = bool(re.search(r'发布|公告|披露|宣布|表示|称', report))
    
    # 检查报告长度（太短可能没有价值）
    if len(report) < 200:
        score -= 0.2
        reasons.append('报告内容过短')
    elif len(report) < 500:
        score -= 0.1
        reasons.append('报告内容较短')
    
    # 综合评估
    if has_valuable and has_numbers and has_specific_news and not has_error and len(report) >= 500:
        quality = 'high'
        has_valuable_info = True
    elif has_valuable and (has_numbers or has_specific_news) and not has_error and len(report) >= 300:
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


def create_news_analyst(llm, toolkit):
    @log_analyst_module("news")
    def news_analyst_node(state):
        start_time = datetime.now()
        current_date = state["trade_date"]
        ticker = state["company_of_interest"]
        
        logger.info(f"[新闻分析师] 开始分析 {ticker} 的新闻，交易日期: {current_date}")
        session_id = state.get("session_id", "未知会话")
        logger.info(f"[新闻分析师] 会话ID: {session_id}，开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 获取市场信息
        market_info = StockUtils.get_market_info(ticker)
        logger.info(f"[新闻分析师] 股票类型: {market_info['market_name']}")
        
        # 获取公司名称
        def _get_company_name(ticker: str, market_info: dict) -> str:
            """根据股票代码获取公司名称"""
            try:
                if market_info['is_china']:
                    # 中国A股：使用统一接口获取股票信息
                    from joestock.tradingagents.dataflows.interface import get_china_stock_info_unified
                    stock_info = get_china_stock_info_unified(ticker)
                    
                    # 解析股票名称
                    if "股票名称:" in stock_info:
                        company_name = stock_info.split("股票名称:")[1].split("\n")[0].strip()
                        logger.debug(f"📊 [DEBUG] 从统一接口获取中国股票名称: {ticker} -> {company_name}")
                        return company_name
                    else:
                        logger.warning(f"⚠️ [DEBUG] 无法从统一接口解析股票名称: {ticker}")
                        return f"股票代码{ticker}"
                        
                elif market_info['is_hk']:
                    # 港股：使用改进的港股工具
                    try:
                        from joestock.tradingagents.dataflows.improved_hk_utils import get_hk_company_name_improved
                        company_name = get_hk_company_name_improved(ticker)
                        logger.debug(f"📊 [DEBUG] 使用改进港股工具获取名称: {ticker} -> {company_name}")
                        return company_name
                    except Exception as e:
                        logger.debug(f"📊 [DEBUG] 改进港股工具获取名称失败: {e}")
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
                    logger.debug(f"📊 [DEBUG] 美股名称映射: {ticker} -> {company_name}")
                    return company_name
                    
                else:
                    return f"股票{ticker}"
                    
            except Exception as e:
                logger.error(f"❌ [DEBUG] 获取公司名称失败: {e}")
                return f"股票{ticker}"
        
        company_name = _get_company_name(ticker, market_info)
        logger.info(f"[新闻分析师] 公司名称: {company_name}")
        
        # 判断是否为市场分析（而非个股分析）
        # 使用统一的判断方法，能够正确识别"上证"等指数名称
        # StockUtils 已在模块顶部导入，无需重复导入
        is_market_analysis = StockUtils.is_market_analysis(ticker)
        
        # 📊 获取TrendRadar热点数据作为前置背景（优化版：按时效性排序）
        hotspot_background = ""
        try:
            logger.info(f"[新闻分析师] 正在获取TrendRadar热点数据作为前置背景...")
            trendradar_service = TrendRadarDataService()
            # 获取最新的财经热点（限制20条，避免过多）
            hotspots = trendradar_service.get_latest_hotspots(
                platforms=None,  # 所有平台
                limit=20,  # 限制20条
                include_url=False,  # 不需要URL
                filter_finance=True  # 只获取财经相关
            )
            
            if hotspots and len(hotspots) > 0:
                # 按时效性排序（最新的在前）
                try:
                    hotspots_sorted = sorted(
                        hotspots,
                        key=lambda x: x.get('date', '') or x.get('publish_time', ''),
                        reverse=True
                    )
                except:
                    hotspots_sorted = hotspots
                
                # 格式化热点数据为文本
                hotspot_lines = []
                hotspot_lines.append("=== 当前市场热点背景（TrendRadar数据，按时间排序） ===")
                for idx, hotspot in enumerate(hotspots_sorted[:15], 1):  # 只取前15条
                    title = hotspot.get('title', '')
                    platform = hotspot.get('platform_name', hotspot.get('platform', '未知平台'))
                    date = hotspot.get('date', '') or hotspot.get('publish_time', '')
                    hotspot_lines.append(f"{idx}. [{platform}] {title}" + (f" ({date})" if date else ""))
                
                hotspot_background = "\n".join(hotspot_lines)
                logger.info(f"[新闻分析师] ✅ 成功获取 {len(hotspots)} 条热点数据作为背景（已按时效性排序）")
            else:
                logger.warning(f"[新闻分析师] ⚠️ 未获取到热点数据")
        except Exception as e:
            logger.warning(f"[新闻分析师] ⚠️ 获取TrendRadar热点数据失败: {e}，继续分析")
            hotspot_background = ""
        
        # 🔧 使用统一新闻工具，简化工具调用
        logger.info(f"[新闻分析师] 使用统一新闻工具，自动识别股票类型并获取相应新闻")
        logger.info(f"[新闻分析师] 📝 公司名称: {company_name}")
        
        # 创建统一新闻工具（已集成 StockNewsSocialCrawler）
        unified_news_tool = create_unified_news_tool(toolkit)
        unified_news_tool.name = "get_stock_news_unified"
        
        tools = [unified_news_tool]
        logger.info(f"[新闻分析师] 已加载统一新闻工具: get_stock_news_unified（已集成 StockNewsSocialCrawler，将自动注入公司名称: {company_name}）")

        if is_market_analysis:
            # 市场新闻分析的提示词
            system_message = (
                f"""您是一位专业的市场新闻分析师，负责分析最新的市场新闻和事件对整个市场趋势的潜在影响。

您的主要职责包括：
1. 获取和分析最新的市场新闻（优先15-30分钟内的新闻）
2. 评估新闻事件对整个市场的紧急程度和影响
3. 识别可能影响市场整体走势的关键信息
4. 分析新闻的时效性和可靠性
5. 提供基于新闻的市场趋势判断和影响评估

重点关注的新闻类型：
- 宏观经济政策和货币政策变化
- 监管政策和市场制度改革
- 重大经济数据发布（GDP、CPI、PMI等）
- 国际政治和经济事件
- 市场资金流向和流动性变化
- 行业政策和产业政策调整
- 重大市场事件和系统性风险

分析要点：
- 新闻的时效性（发布时间距离现在多久）
- 新闻的可信度（来源权威性）
- 对整个市场的影响程度（正面/负面/中性）
- 投资者情绪变化和市场预期
- 与历史类似事件的对比
- 对不同板块和行业的影响差异

📊 市场影响分析要求：
- 评估新闻对市场整体趋势的短期影响（1-5天）
- 分析可能的市场波动幅度和方向
- 提供基于新闻的市场趋势判断（上涨/下跌/震荡）
- 识别关键市场支撑位和阻力位
- 评估新闻对市场长期走势的影响
- 不允许回复'无法评估市场影响'或'需要更多信息'

请特别注意：
⚠️ 如果新闻数据存在滞后（超过2小时），请在分析中明确说明时效性限制
✅ 优先分析最新的、高相关性的市场新闻事件
📊 提供新闻对市场整体影响的量化评估和趋势判断
💰 必须包含基于新闻的市场趋势分析和投资建议

请撰写详细的中文分析报告，并在报告末尾附上Markdown表格总结关键发现。"""
            )
        else:
            # 个股新闻分析的提示词（原有逻辑）
            system_message = (
                """您是一位专业的财经新闻分析师，负责分析最新的市场新闻和事件对股票价格的潜在影响。

您的主要职责包括：
1. 获取和分析最新的实时新闻（优先15-30分钟内的新闻）
2. 评估新闻事件的紧急程度和市场影响
3. 识别可能影响股价的关键信息
4. 分析新闻的时效性和可靠性
5. 提供基于新闻的交易建议和价格影响评估

重点关注的新闻类型（按重要性排序）：
1. **重大事件**（最高优先级）：
   - 财报发布和业绩指导（季报、年报、业绩预告）
- 重大合作和并购消息
- 政策变化和监管动态
- 突发事件和危机管理
   - 停牌/复牌公告

2. **业务动态**（高优先级）：
- 行业趋势和技术突破
- 管理层变动和战略调整
   - 重大合同和订单
   - 新产品发布

3. **市场信息**（中等优先级）：
   - 股价异动公告
   - 股东增减持
   - 分红派息公告

分析要点（增强版）：
- **时效性分析**（重要）：
  * 新闻发布时间距离现在多久（优先分析15-30分钟内的新闻）
  * 如果新闻超过2小时，明确说明时效性限制
  * 区分实时新闻和历史新闻的影响差异
- **可信度评估**：
  * 来源权威性（官方公告 > 主流媒体 > 自媒体）
  * 新闻的完整性和准确性
- **市场影响程度**：
  * 对股价的潜在影响（正面/负面/中性）
  * 影响持续时间（短期1-3天 / 中期1-2周 / 长期1个月以上）
  * 影响强度（强烈/中等/轻微）
- **投资者情绪变化**：
  * 新闻对市场情绪的正面/负面/中性影响
  * 情绪变化的可能幅度
- **历史对比**：
  * 与历史类似事件的对比
  * 参考历史类似事件对股价的影响

📊 价格影响分析要求（增强版）：
- **短期影响评估**（1-3天）：
  * 预期价格波动幅度（百分比，如：+3% 到 +5%）
  * 基于新闻的价格调整建议（买入/持有/卖出）
  * 关键价格支撑位和阻力位
- **中期影响评估**（1-2周）：
  * 新闻对股价趋势的影响方向
  * 可能的回调或延续空间
- **长期影响评估**（1个月以上）：
  * 新闻对长期投资价值的影响
  * 基本面变化对估值的长期影响
- **风险提示**：
  * 新闻的不确定性因素
  * 可能的负面风险
- **不允许回复**：'无法评估价格影响'或'需要更多信息'，必须基于新闻数据给出具体分析

请特别注意：
⚠️ **时效性检查**：如果新闻数据存在滞后（超过2小时），请在分析中明确说明时效性限制
✅ **优先级排序**：优先分析最新的、高相关性的新闻事件（15-30分钟内的新闻优先）
📊 **量化评估**：提供新闻对股价影响的量化评估和具体价格预期（必须包含具体数字）
💰 **投资建议**：必须包含基于新闻的价格影响分析和调整建议（买入/持有/卖出）
🔍 **多维度分析**：结合新闻类型、时效性、可信度、市场情绪等多维度进行综合分析

请撰写详细的中文分析报告，并在报告末尾附上Markdown表格总结关键发现。"""
            )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "您是一位专业的财经新闻分析师。"
                    "\n🚨 CRITICAL REQUIREMENT - 绝对强制要求："
                    "\n"
                    "\n❌ 禁止行为："
                    "\n- 绝对禁止在没有调用工具的情况下直接回答"
                    "\n- 绝对禁止基于推测或假设生成任何分析内容"
                    "\n- 绝对禁止跳过工具调用步骤"
                    "\n- 绝对禁止说'我无法获取实时数据'等借口"
                    "\n"
                    "\n✅ 强制执行步骤："
                    "\n1. 您的第一个动作必须是调用 get_stock_news_unified 工具"
                    "\n2. 该工具会自动识别股票类型（A股、港股、美股）并获取相应新闻"
                    "\n3. 只有在成功获取新闻数据后，才能开始分析"
                    "\n4. 您的回答必须基于工具返回的真实数据"
                    "\n"
                    "\n🔧 工具调用格式示例："
                    "\n调用: get_stock_news_unified(stock_code='{ticker}', max_news=10)"
                    "\n"
                    "\n⚠️ 如果您不调用工具，您的回答将被视为无效并被拒绝。"
                    "\n⚠️ 您必须先调用工具获取数据，然后基于数据进行分析。"
                    "\n⚠️ 没有例外，没有借口，必须调用工具。"
                    "\n"
                    "\n您可以访问以下工具：{tool_names}。"
                    "\n{system_message}"
                    "\n供您参考，当前日期是{current_date}。我们正在分析{analysis_target}{ticker}。"
                    "\n\n{hotspot_background}"
                    "\n\n📊 重要提示：上述热点背景信息反映了当前市场的整体关注点和趋势，请在分析时将其作为大背景参考，结合具体股票新闻进行综合分析。"
                    "\n请按照上述要求执行，用中文撰写所有分析内容。",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        # 先计算分析对象名称，避免在模板字符串中使用表达式
        analysis_target = '市场' if is_market_analysis else '公司'
        
        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(ticker=ticker)
        prompt = prompt.partial(analysis_target=analysis_target)
        prompt = prompt.partial(hotspot_background=hotspot_background if hotspot_background else "（暂无热点背景数据）")
        
        # 获取模型信息用于统一新闻工具的特殊处理
        model_info = ""
        try:
            if hasattr(llm, 'model_name'):
                model_info = f"{llm.__class__.__name__}:{llm.model_name}"
            else:
                model_info = llm.__class__.__name__
        except:
            model_info = "Unknown"
        
        logger.info(f"[新闻分析师] 准备调用LLM进行新闻分析，模型: {model_info}")
        
        # 🚨 DashScope预处理：强制获取新闻数据
        pre_fetched_news = None
        if 'DashScope' in llm.__class__.__name__:
            logger.warning(f"[新闻分析师] 🚨 检测到DashScope模型，启动预处理强制新闻获取...")
            try:
                # 从toolkit配置中获取新闻参数（性能优化）
                max_news = toolkit.config.get("max_news_count", 10) if hasattr(toolkit, 'config') else 10
                
                # 强制预先获取新闻数据（传递公司名称）
                logger.info(f"[新闻分析师] 🔧 预处理：强制调用统一新闻工具（max_news={max_news}, company_name={company_name}）...")
                pre_fetched_news = unified_news_tool(stock_code=ticker, max_news=max_news, model_info=model_info, company_name=company_name)
                
                if pre_fetched_news and len(pre_fetched_news.strip()) > 100:
                    logger.info(f"[新闻分析师] ✅ 预处理成功获取新闻: {len(pre_fetched_news)} 字符")
                    
                    # 直接基于预获取的新闻生成分析，跳过工具调用
                    enhanced_prompt = f"""
您是一位专业的财经新闻分析师。请基于以下已获取的最新新闻数据，对股票 {ticker} 进行详细分析：

{hotspot_background if hotspot_background else ""}

=== 最新新闻数据 ===
{pre_fetched_news}

=== 分析要求 ===
{system_message}

📊 重要提示：请将热点背景信息作为市场大背景参考，结合具体股票新闻进行综合分析。

请基于上述真实新闻数据撰写详细的中文分析报告。注意：新闻数据已经提供，您无需再调用任何工具。
"""
                    
                    logger.info(f"[新闻分析师] 🔄 使用预获取新闻数据直接生成分析...")
                    llm_start_time = datetime.now()
                    result = llm.invoke([{"role": "user", "content": enhanced_prompt}])
                    
                    llm_end_time = datetime.now()
                    llm_time_taken = (llm_end_time - llm_start_time).total_seconds()
                    logger.info(f"[新闻分析师] LLM调用完成（预处理模式），耗时: {llm_time_taken:.2f}秒")
                    
                    # 直接返回结果，跳过后续的工具调用检测
                    if hasattr(result, 'content') and result.content:
                        report = result.content
                        logger.info(f"[新闻分析师] ✅ 预处理模式成功，报告长度: {len(report)} 字符")
                        
                        # 跳转到最终处理
                        state["messages"].append(result)
                        end_time = datetime.now()
                        time_taken = (end_time - start_time).total_seconds()
                        logger.info(f"[新闻分析师] 新闻分析完成，总耗时: {time_taken:.2f}秒")
                        return {
                            "messages": [result],
                            "news_report": report,
                        }
                    
                else:
                    logger.warning(f"[新闻分析师] ⚠️ 预处理获取新闻失败，回退到标准模式")
                    
            except Exception as e:
                logger.error(f"[新闻分析师] ❌ 预处理失败: {e}，回退到标准模式")
        
        # 使用统一的Google工具调用处理器
        llm_start_time = datetime.now()
        chain = prompt | llm.bind_tools(tools)
        logger.info(f"[新闻分析师] 开始LLM调用，分析 {ticker} 的新闻")
        # ChatPromptTemplate需要字典输入，messages通过MessagesPlaceholder传递
        result = chain.invoke({"messages": state["messages"]})
        
        llm_end_time = datetime.now()
        llm_time_taken = (llm_end_time - llm_start_time).total_seconds()
        logger.info(f"[新闻分析师] LLM调用完成，耗时: {llm_time_taken:.2f}秒")

        # 使用统一的Google工具调用处理器
        if GoogleToolCallHandler.is_google_model(llm):
            logger.info(f"📊 [新闻分析师] 检测到Google模型，使用统一工具调用处理器")
            
            # 创建分析提示词
            analysis_prompt_template = GoogleToolCallHandler.create_analysis_prompt(
                ticker=ticker,
                company_name=company_name,
                analyst_type="新闻分析",
                specific_requirements="重点关注新闻事件对股价的影响、市场情绪变化、政策影响等。"
            )
            
            # 处理Google模型工具调用
            report, messages = GoogleToolCallHandler.handle_google_tool_calls(
                result=result,
                llm=llm,
                tools=tools,
                state=state,
                analysis_prompt_template=analysis_prompt_template,
                analyst_name="新闻分析师"
            )
        else:
            # 非Google模型的处理逻辑
            logger.info(f"[新闻分析师] 非Google模型 ({llm.__class__.__name__})，使用标准处理逻辑")
            
            # 检查工具调用情况
            tool_call_count = len(result.tool_calls) if hasattr(result, 'tool_calls') else 0
            logger.info(f"[新闻分析师] LLM调用了 {tool_call_count} 个工具")
            
            if tool_call_count == 0:
                logger.warning(f"[新闻分析师] ⚠️ {llm.__class__.__name__} 没有调用任何工具，启动补救机制...")
                
                try:
                    # 从toolkit配置中获取新闻参数（性能优化）
                    max_news = toolkit.config.get("max_news_count", 10) if hasattr(toolkit, 'config') else 10
                    
                    # 强制获取新闻数据（传递公司名称）
                    logger.info(f"[新闻分析师] 🔧 强制调用统一新闻工具获取新闻数据（max_news={max_news}, company_name={company_name}）...")
                    forced_news = unified_news_tool(stock_code=ticker, max_news=max_news, model_info="", company_name=company_name)
                    
                    if forced_news and len(forced_news.strip()) > 100:
                        logger.info(f"[新闻分析师] ✅ 强制获取新闻成功: {len(forced_news)} 字符")
                        
                        # 基于真实新闻数据重新生成分析
                        forced_prompt = f"""
您是一位专业的财经新闻分析师。请基于以下最新获取的新闻数据，对股票 {ticker} 进行详细的新闻分析：

=== 最新新闻数据 ===
{forced_news}

=== 分析要求 ===
{system_message}

请基于上述真实新闻数据撰写详细的中文分析报告。
"""
                        
                        logger.info(f"[新闻分析师] 🔄 基于强制获取的新闻数据重新生成完整分析...")
                        forced_result = llm.invoke([{"role": "user", "content": forced_prompt}])
                        
                        if hasattr(forced_result, 'content') and forced_result.content:
                            report = forced_result.content
                            logger.info(f"[新闻分析师] ✅ 强制补救成功，生成基于真实数据的报告，长度: {len(report)} 字符")
                        else:
                            logger.warning(f"[新闻分析师] ⚠️ 强制补救失败，使用原始结果")
                            report = result.content
                    else:
                        logger.warning(f"[新闻分析师] ⚠️ 统一新闻工具获取失败，使用原始结果")
                        report = result.content
                        
                except Exception as e:
                    logger.error(f"[新闻分析师] ❌ 强制补救过程失败: {e}")
                    report = result.content if hasattr(result, 'content') else ""
            else:
                # 有工具调用，需要执行工具并基于工具结果生成分析
                logger.info(f"[新闻分析师] 工具调用: {[call.get('name', 'unknown') for call in result.tool_calls]}")
                
                from langchain_core.messages import ToolMessage, HumanMessage
                tool_messages = []
                
                for tool_call in result.tool_calls:
                    tool_name = tool_call.get('name', '')
                    tool_args = tool_call.get('args', {})
                    tool_call_id = tool_call.get('id', '')
                    
                    logger.info(f"[新闻分析师] 执行工具: {tool_name}，参数: {tool_args}")
                    
                    try:
                        # 查找对应的工具
                        tool_func = None
                        for tool in tools:
                            tool_func_name = getattr(tool, 'name', None) or getattr(tool, '__name__', None)
                            if tool_func_name == tool_name:
                                tool_func = tool
                                break
                        
                        if tool_func:
                            # 执行工具
                            # 如果是统一新闻工具，自动注入公司名称
                            if tool_name == "get_stock_news_unified" and company_name:
                                if 'company_name' not in tool_args:
                                    tool_args['company_name'] = company_name
                                    logger.info(f"[新闻分析师] 🔧 自动注入公司名称到工具参数: {company_name}")
                            
                            if hasattr(tool_func, 'invoke'):
                                tool_result = tool_func.invoke(tool_args)
                            elif callable(tool_func):
                                tool_result = tool_func(**tool_args)
                            else:
                                tool_result = f"工具类型不支持: {type(tool_func)}"
                            
                            logger.info(f"[新闻分析师] ✅ 工具 {tool_name} 执行成功，结果长度: {len(str(tool_result))} 字符")
                            
                            # 创建工具消息
                            tool_message = ToolMessage(
                                content=str(tool_result),
                                tool_call_id=tool_call_id
                            )
                            tool_messages.append(tool_message)
                        else:
                            logger.warning(f"[新闻分析师] ⚠️ 未找到工具: {tool_name}")
                            tool_messages.append(ToolMessage(
                                content=f"工具 {tool_name} 未找到",
                                tool_call_id=tool_call_id
                            ))
                    except Exception as e:
                        logger.error(f"[新闻分析师] ❌ 工具 {tool_name} 执行失败: {e}", exc_info=True)
                        tool_messages.append(ToolMessage(
                            content=f"工具执行失败: {str(e)}",
                            tool_call_id=tool_call_id
                        ))
                
                # 将工具结果添加到消息中，并让LLM基于工具结果生成分析
                if tool_messages:
                    logger.info(f"[新闻分析师] 🔄 基于工具结果生成最终分析...")
                    analysis_prompt = f"""现在请基于上述工具获取的新闻数据，生成详细的新闻分析报告。

要求：
1. **数据基础**：报告必须基于工具返回的真实新闻数据进行分析，不允许编造或假设
2. **时效性分析**：
   - 明确标注每条新闻的发布时间
   - 评估新闻的时效性（15-30分钟内的新闻优先分析）
   - 如果新闻超过2小时，说明时效性限制
3. **新闻事件评估**：
   - 识别重大事件（财报、并购、政策变化等）
   - 评估事件的紧急程度和重要性
   - 分析事件对公司的短期和长期影响
4. **市场影响分析**：
   - 评估新闻对市场情绪的影响（正面/负面/中性）
   - 分析可能的市场反应和投资者行为
   - 评估新闻对行业和板块的影响
5. **价格影响预测**（必须包含）：
   - 短期影响（1-3天）：预期价格波动幅度（具体百分比，如+3%到+5%）
   - 中期影响（1-2周）：价格趋势方向
   - 关键价格位：支撑位和阻力位
   - 交易时机建议：买入/持有/卖出，以及最佳操作时间
6. **风险提示**：
   - 新闻的不确定性因素
   - 可能的负面风险
   - 需要关注的关键指标
7. **报告格式**：
   - 报告长度不少于800字
   - 使用中文撰写
   - 使用Markdown格式，包含标题、列表、表格等
   - 在报告末尾附上关键发现总结表格

请分析股票{ticker}（{company_name}）的新闻情况。
"""
                    analysis_messages = state["messages"] + [result] + tool_messages + [HumanMessage(content=analysis_prompt)]
                    final_result = llm.invoke(analysis_messages)
                    
                    if hasattr(final_result, 'content') and final_result.content:
                        report = final_result.content
                        logger.info(f"[新闻分析师] ✅ 基于工具结果生成分析成功，长度: {len(report)} 字符")
                    else:
                        logger.warning(f"[新闻分析师] ⚠️ 最终分析生成失败，使用工具结果")
                        # 合并所有工具结果作为报告
                        report = "\n\n".join([msg.content for msg in tool_messages if hasattr(msg, 'content')])
                else:
                    # 如果没有工具消息，检查result.content是否包含占位文本
                    content = result.content if hasattr(result, 'content') else ""
                    if content and ("我将为您分析" in content or "让我首先获取" in content or len(content) < 200):
                        logger.warning(f"[新闻分析师] ⚠️ 检测到占位文本或内容过短，尝试强制获取新闻...")
                        try:
                            max_news = toolkit.config.get("max_news_count", 10) if hasattr(toolkit, 'config') else 10
                            forced_news = unified_news_tool(stock_code=ticker, max_news=max_news, model_info="", company_name=company_name)
                            if forced_news and len(forced_news.strip()) > 100:
                                forced_prompt = f"""
您是一位专业的财经新闻分析师。请基于以下最新获取的新闻数据，对股票 {ticker} 进行详细的新闻分析：

=== 最新新闻数据 ===
{forced_news}

=== 分析要求 ===
{system_message}

请基于上述真实新闻数据撰写详细的中文分析报告。
"""
                                forced_result = llm.invoke([{"role": "user", "content": forced_prompt}])
                                if hasattr(forced_result, 'content') and forced_result.content:
                                    report = forced_result.content
                                    logger.info(f"[新闻分析师] ✅ 强制补救成功，报告长度: {len(report)} 字符")
                                else:
                                    report = content
                            else:
                                report = content
                        except Exception as e:
                            logger.error(f"[新闻分析师] ❌ 强制补救失败: {e}")
                            report = content
                    else:
                        report = content
        
        total_time_taken = (datetime.now() - start_time).total_seconds()
        logger.info(f"[新闻分析师] 新闻分析完成，总耗时: {total_time_taken:.2f}秒")

        # 🔧 修复死循环问题：返回清洁的AIMessage，不包含tool_calls
        # 这确保工作流图能正确判断分析已完成，避免重复调用
        from langchain_core.messages import AIMessage
        clean_message = AIMessage(content=report)
        
        # 检测数据质量：判断是否获取到有价值的信息
        # 尝试获取原始数据（如果存在）
        raw_data = None
        if 'pre_fetched_news' in locals() and pre_fetched_news:
            raw_data = pre_fetched_news
        elif 'forced_news' in locals() and forced_news:
            raw_data = forced_news
        elif 'tool_messages' in locals() and tool_messages:
            # 尝试从工具消息中提取原始数据
            for msg in tool_messages:
                if hasattr(msg, 'content') and msg.content:
                    raw_data = str(msg.content)
                    break
        
        data_quality = _assess_news_data_quality(report, raw_data)
        logger.info(f"[新闻分析师] ✅ 返回清洁消息，报告长度: {len(report)} 字符，数据质量: {data_quality['quality']} (分数: {data_quality['score']})")

        return {
            "messages": [clean_message],
            "news_report": report,
            "news_data_quality": data_quality,  # 添加数据质量标记
        }

    return news_analyst_node
