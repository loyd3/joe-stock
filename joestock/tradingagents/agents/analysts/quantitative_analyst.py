from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import ToolMessage, HumanMessage
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub
from langgraph.prebuilt import ToolNode
import time
import json
import traceback

# 导入分析模块日志装饰器
from joestock.tradingagents.utils.tool_logging import log_analyst_module

# 导入统一日志系统
from joestock.tradingagents.utils.logging_init import get_logger
logger = get_logger("default")

# 导入Google工具调用处理器
from joestock.tradingagents.agents.utils.google_tool_handler import GoogleToolCallHandler


def _get_company_name(ticker: str, market_info: dict) -> str:
    """
    根据股票代码获取公司名称
    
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


def create_quantitative_analyst(llm, toolkit):
    """创建量化分析师节点"""

    @log_analyst_module("quantitative")
    def quantitative_analyst_node(state):
        logger.debug(f"🧮 [DEBUG] ===== 量化分析师节点开始 =====")

        current_date = state["trade_date"]
        ticker = state["company_of_interest"]

        logger.debug(f"🧮 [DEBUG] 输入参数: ticker={ticker}, date={current_date}")
        logger.debug(f"🧮 [DEBUG] 当前状态中的消息数量: {len(state.get('messages', []))}")
        logger.debug(f"🧮 [DEBUG] 现有量化报告: {state.get('quantitative_report', 'None')}")

        # 根据股票代码格式选择数据源
        from joestock.tradingagents.utils.stock_utils import StockUtils

        market_info = StockUtils.get_market_info(ticker)

        logger.debug(f"🧮 [DEBUG] 股票类型检查: {ticker} -> {market_info['market_name']} ({market_info['currency_name']})")

        # 获取公司名称
        company_name = _get_company_name(ticker, market_info)
        logger.debug(f"🧮 [DEBUG] 公司名称: {ticker} -> {company_name}")

        if toolkit.config["online_tools"]:
            # 使用统一的市场数据工具，工具内部会自动识别股票类型
            logger.info(f"🧮 [量化分析师] 使用统一市场数据工具，自动识别股票类型")
            tools = [toolkit.get_stock_market_data_unified]
            # 安全地获取工具名称用于调试
            tool_names_debug = []
            for tool in tools:
                if hasattr(tool, 'name'):
                    tool_names_debug.append(tool.name)
                elif hasattr(tool, '__name__'):
                    tool_names_debug.append(tool.__name__)
                else:
                    tool_names_debug.append(str(tool))
            logger.debug(f"🧮 [DEBUG] 选择的工具: {tool_names_debug}")
            logger.debug(f"🧮 [DEBUG] 🔧 统一工具将自动处理: {market_info['market_name']}")
        else:
            # 离线模式使用本地工具
            tools = [
                toolkit.get_YFin_data,
                toolkit.get_stockstats_indicators_report,
            ]

        # 量化分析提示词（中短期主流量化框架）
        system_message = (
            f"""你是一位专业的量化交易分析师。你的任务是基于真实市场数据，用主流量化交易框架评估{company_name}（股票代码：{ticker}）在【中短期】（约5-20个交易日）应采取的买卖操作。

**股票信息：**
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}
- 计价货币：{market_info['currency_name']}（{market_info['currency_symbol']}）

**工具调用指令：**
你有一个工具叫做get_stock_market_data_unified，你必须立即调用这个工具来获取{company_name}（{ticker}）的市场数据。
不要说你将要调用工具，直接调用工具。

**分析要求（必须按条执行，且必须引用工具返回的数值）：**
1. 调用工具后，只能基于工具返回的真实数据进行分析，禁止编造或假设任何价格/指标。
2. 以“主流量化因子/策略”组织分析（至少覆盖以下4类，按中短期优先级排序）：
   - 趋势/时间序列动量：均线趋势（如MA20/MA60方向与乖离）、趋势强度（如ADX或等价描述）、突破/回撤结构（如20日新高/新低或关键阻力支撑）。
   - 均值回归：RSI(14)超买超卖、布林带位置（中轨/上下轨）、短期乖离回归概率。
   - 波动率与风险：ATR(14)或等价波动指标、近期波动率状态（扩张/收敛）、波动率对仓位与止损的影响（波动越大仓位越小）。
   - 成交量/资金确认：量价配合、放量突破/缩量回调、资金流（如工具提供）对信号的确认或否定。
3. 输出必须是“可执行的交易计划”，明确：
   - 交易方向：买入/卖出/持有/观望（必须是中文）
   - 入场触发：给出触发条件与触发价位（如“收盘价站上X且成交量≥Y”）
   - 止损：以ATR或关键支撑为核心（示例：止损=入场价-1.5*ATR 或 跌破关键支撑）
   - 止盈：至少给出1个目标位与1个移动止盈规则（如“到达R倍风险/跌破MA20移动止盈”）
   - 失效条件：哪些情况下信号失效（如“突破失败回落至X下方两日”）
   - 时间条件：该策略有效期（例如“5-20个交易日，超过则重新评估”）
4. 必须给出量化评分（0-10），并说明评分由哪些维度构成（趋势/均值回归/波动风险/量价确认）。
5. 所有价格数据必须使用{market_info['currency_name']}（{market_info['currency_symbol']}）表示；所有建议必须面向中短期，不讨论长期价值投资逻辑。

**输出格式：**
## 🧮 量化指标分析
- 趋势/动量：[用工具数据给出结论 + 关键数值（如MA20/MA60、乖离、涨跌幅、ADX等）]
- 均值回归：[RSI(14)、布林带位置、乖离回归判断]
- 波动率/风险：[ATR/波动率水平、是否扩张、风险提示]
- 量价/资金确认：[成交量/资金流向对信号的确认]
- 量化评分：[0-10，附维度拆分]

## 📈 主流量化策略信号（中短期）
- 趋势策略信号：[如：突破/站上MA20并且MA20上行/20日新高等 + 数值证据]
- 均值回归信号：[如：RSI超卖反弹/触及布林下轨回归等 + 数值证据]
- 波动率策略信号：[如：波动率收敛后突破/ATR扩张确认等 + 数值证据]
- 信号强度：[强/中/弱 + 原因（量价确认/风险大小/一致性）]

## 🤖 中短期交易计划（可执行）
- **操作方向**：[买入/卖出/持有/观望]
- **入场触发**：[具体条件 + 触发价位]
- **止损**：[具体价位或规则（优先ATR/关键位）]
- **止盈目标**：[至少1个目标价位]
- **移动止盈/退出规则**：[例如跌破MA20/回撤X*ATR/分批止盈等]
- **信号失效条件**：[明确写出]
- **仓位建议**：[轻仓/半仓/重仓 + 理由（波动率/信号强度）]
- **预期持有周期**：[5-20个交易日内的判断]

## 📝 量化分析总结
[简要总结当前量化状态和操作逻辑]

请使用中文，基于真实数据进行分析。确保在分析中正确使用公司名称"{company_name}"和股票代码"{ticker}"。"""
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "你是一位专业的量化交易分析师，与其他分析师协作。"
                    "使用提供的工具来获取和分析股票数据。"
                    "如果你无法完全回答，没关系；其他分析师会从不同角度继续分析。"
                    "执行你能做的量化分析工作来取得进展。"
                    "如果你有明确的量化交易建议，请在你的回复中明确标注。"
                    "你可以使用以下工具：{tool_names}。\n{system_message}"
                    "供你参考，当前日期是{current_date}。"
                    "我们要分析的是{company_name}（股票代码：{ticker}）。"
                    "请确保所有分析都使用中文，并在分析中正确区分公司名称和股票代码。",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        # 安全地获取工具名称
        tool_names = []
        for tool in tools:
            if hasattr(tool, 'name'):
                tool_names.append(tool.name)
            elif hasattr(tool, '__name__'):
                tool_names.append(tool.__name__)
            else:
                tool_names.append(str(tool))

        prompt = prompt.partial(tool_names=", ".join(tool_names))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(ticker=ticker)
        prompt = prompt.partial(company_name=company_name)

        chain = prompt | llm.bind_tools(tools)

        # 循环执行以处理工具调用（支持并行模式下的自我执行）
        max_iterations = 5
        current_messages = list(state["messages"])
        new_messages = []
        report = "分析失败"

        for i in range(max_iterations):
            logger.debug(f"🧮 [量化分析师] 迭代 {i+1}/{max_iterations}")
            
            try:
                result = chain.invoke({"messages": current_messages})
            except Exception as e:
                logger.error(f"❌ [量化分析师] LLM调用失败: {e}", exc_info=True)
                report = f"LLM调用失败: {str(e)}"
                break

            # 使用统一的Google工具调用处理器
            if GoogleToolCallHandler.is_google_model(llm):
                logger.info(f"🧮 [量化分析师] 检测到Google模型，使用统一工具调用处理器")
                
                # 创建分析提示词
                analysis_prompt_template = GoogleToolCallHandler.create_analysis_prompt(
                    ticker=ticker,
                    company_name=company_name,
                    analyst_type="量化分析",
                    specific_requirements="以主流量化策略（趋势/动量、均值回归、波动率突破、量价确认）生成中短期（5-20交易日）可执行交易计划：入场触发价位、ATR/关键位止损、目标位与移动止盈、仓位建议与信号失效条件。"
                )
                
                # 处理Google模型工具调用
                report, messages = GoogleToolCallHandler.handle_google_tool_calls(
                    result=result,
                    llm=llm,
                    tools=tools,
                    state=state,
                    analysis_prompt_template=analysis_prompt_template,
                    analyst_name="量化分析师"
                )
                
                return {
                    "messages": [result],
                    "quantitative_report": report,
                }
            
            # 非Google模型的处理逻辑
            logger.debug(f"🧮 [DEBUG] 非Google模型 ({llm.__class__.__name__})，使用标准处理逻辑")
            
            # 检查是否有工具调用
            if len(result.tool_calls) == 0:
                # 没有工具调用，直接使用LLM的回复
                report = result.content
                logger.info(f"🧮 [量化分析师] 直接回复，长度: {len(report)}")
                new_messages.append(result)
                return {
                    "messages": new_messages,
                    "quantitative_report": report,
                }
            
            # 有工具调用，执行工具
            logger.info(f"🧮 [量化分析师] 生成了 {len(result.tool_calls)} 个工具调用，正在执行...")
            new_messages.append(result)
            current_messages.append(result)
            
            # 执行工具
            try:
                tool_node = ToolNode(tools)
                tool_outputs = tool_node.invoke({"messages": [result]})
                
                # 添加工具输出到消息列表
                tool_msgs = tool_outputs["messages"]
                new_messages.extend(tool_msgs)
                
                logger.debug(f"🧮 [DEBUG] 工具执行完成，获得 {len(tool_msgs)} 条结果")
                
                # 强制生成报告（防止无限循环或Pending Tool Call）
                # 构建包含系统提示词的完整消息列表
                base_messages = prompt.invoke({"messages": current_messages}).to_messages()
                
                # 添加工具输出
                final_input_messages = base_messages + tool_msgs
                
                # 添加强制生成报告的提示
                analysis_prompt_content = f"""基于上述工具获取的真实数据，请生成一份【中短期（5-20个交易日）主流量化策略】量化分析报告与可执行交易计划。

要求：
1. 报告必须基于工具返回的真实数据进行分析，禁止编造/假设任何数值。
2. 必须覆盖并使用数据支撑以下主流框架：趋势/动量、均值回归、波动率与风险、量价/资金确认。
3. 必须给出“可执行交易计划”：操作方向（买入/卖出/持有/观望）、入场触发（条件+价位）、止损（优先ATR/关键位）、止盈目标（至少1个价位）+移动止盈规则、信号失效条件、仓位建议、预期持有周期（5-20交易日）。
4. 必须提供关键量化数值（至少包含RSI、均线/趋势、波动率或ATR、成交量/资金确认中的若干项，具体以工具返回为准）。
5. 给出量化评分（0-10）并拆分维度（趋势/均值回归/波动风险/量价确认）。
6. 报告长度不少于600字，结构必须与“输出格式”一致。

请按照之前的格式要求输出。"""
                
                final_input_messages.append(HumanMessage(content=analysis_prompt_content))
                
                logger.info(f"🧮 [量化分析师] 正在基于工具数据生成最终报告...")
                
                # 直接调用LLM（不绑定工具），强制生成文本
                final_response = llm.invoke(final_input_messages)
                
                # 返回结果
                new_messages.append(final_response)
                return {
                    "messages": new_messages,
                    "quantitative_report": final_response.content,
                }

            except Exception as e:
                logger.error(f"❌ [量化分析师] 工具执行失败: {e}", exc_info=True)
                report = f"工具执行失败: {str(e)}"
                break
                
        # 循环结束仍未完成
        logger.warning(f"⚠️ [量化分析师] 达到最大迭代次数 ({max_iterations}) 或执行失败")
        return {
            "messages": new_messages,
            "quantitative_report": report if report != "分析失败" else "分析超时或步骤过多",
        }

    return quantitative_analyst_node
