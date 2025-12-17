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

        # 量化分析提示词
        system_message = (
            f"""你是一位专业的量化交易分析师。你必须对{company_name}（股票代码：{ticker}）进行详细的量化分析。

**股票信息：**
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}
- 计价货币：{market_info['currency_name']}（{market_info['currency_symbol']}）

**工具调用指令：**
你有一个工具叫做get_stock_market_data_unified，你必须立即调用这个工具来获取{company_name}（{ticker}）的市场数据。
不要说你将要调用工具，直接调用工具。

**分析要求：**
1. 调用工具后，基于获取的真实数据进行量化视角的分析
2. **量化操作角度**：重点分析价格动量、波动率、资金流向等量化因子
3. **后续买卖操作**：根据当前量化指标，给出具体的后续操作建议（如：突破XX价位买入，跌破XX价位止损，目标价位XX）
4. 分析是否存在统计套利、均值回归或趋势跟随的机会
5. 提供具体的数值支持你的判断（如RSI数值、乖离率、波动率百分比等）
6. 给出明确的量化评分（0-10分）
7. 所有价格数据使用{market_info['currency_name']}（{market_info['currency_symbol']}）表示

**输出格式：**
## 🧮 量化指标分析
- 趋势强度：[数值/描述]
- 波动率状态：[数值/描述]
- 资金流向：[数值/描述]
- 量化评分：[0-10]

## 📈 量化策略信号
- 触发信号：[如：均线金叉、RSI超卖、布林带突破等]
- 信号强度：[强/中/弱]

## 🤖 后续买卖操作建议
- **操作方向**：[买入/卖出/持有/观望]
- **买入条件**：[具体价格或条件]
- **卖出条件**：[具体价格或条件]
- **止损位**：[具体价格]
- **止盈位**：[具体价格]
- **仓位建议**：[轻仓/半仓/重仓]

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
                    specific_requirements="重点关注量化指标、后续买卖操作点位、止损止盈设置。"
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
                analysis_prompt_content = f"""基于上述工具获取的数据，请生成一份详细的量化分析报告。

要求：
1. 报告必须基于工具返回的真实数据进行分析
2. 重点分析价格动量、波动率、资金流向等量化因子
3. 给出具体的后续操作建议（买入/卖出/止损/止盈位）
4. 提供具体的数值支持（RSI、乖离率等）
5. 给出量化评分（0-10）
6. 报告长度不少于600字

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
