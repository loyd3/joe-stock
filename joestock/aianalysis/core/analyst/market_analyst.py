#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场分析师

使用 aianalysis 的服务层进行市场分析
"""

import logging
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from joestock.aianalysis.core.tools import Toolkit
from joestock.aianalysis.services import AIService

logger = logging.getLogger(__name__)


def _get_company_name(ticker: str, data_service) -> str:
    """
    根据股票代码获取公司名称
    
    Args:
        ticker: 股票代码
        data_service: DataService 实例
        
    Returns:
        str: 公司名称
    """
    try:
        # 使用 DataService 获取股票信息
        stock_info = data_service.get_china_stock_info(ticker)
        
        if stock_info and isinstance(stock_info, dict):
            company_name = stock_info.get('name', stock_info.get('stock_name', f"股票{ticker}"))
            logger.debug(f"📊 [市场分析师] 获取公司名称: {ticker} -> {company_name}")
            return company_name
        
        return f"股票{ticker}"
    except Exception as e:
        logger.warning(f"⚠️ [市场分析师] 获取公司名称失败: {e}")
        return f"股票{ticker}"


def _get_market_info(ticker: str) -> Dict[str, Any]:
    """获取市场信息"""
    import re
    
    ticker = str(ticker).strip().upper()
    
    # 规范化股票代码（移除后缀）
    normalized_ticker = ticker
    suffixes = ['.SH', '.SZ', '.BJ', '.SS', '.XSHE', '.XSHG']
    for suffix in suffixes:
        if ticker.endswith(suffix):
            normalized_ticker = ticker[:-len(suffix)]
            break
    
    # A股：6位数字（包括带.SH/.SZ/.BJ后缀的格式）
    if re.match(r'^\d{6}$', normalized_ticker) or re.match(r'^\d{6}\.(SH|SZ|BJ|SS|XSHE|XSHG)$', ticker):
        return {
            'market_name': 'A股',
            'is_china': True,
            'is_hk': False,
            'is_us': False,
            'currency_name': '人民币',
            'currency_symbol': '¥'
        }
    
    # 港股：4-5位数字.HK 或 纯4-5位数字
    if re.match(r'^\d{4,5}\.HK$', ticker) or re.match(r'^\d{4,5}$', normalized_ticker):
        return {
            'market_name': '港股',
            'is_china': False,
            'is_hk': True,
            'is_us': False,
            'currency_name': '港币',
            'currency_symbol': 'HK$'
        }
    
    # 美股：1-5位字母（可能带.US后缀）
    if re.match(r'^[A-Z]{1,5}(\.US)?$', ticker):
        return {
            'market_name': '美股',
            'is_china': False,
            'is_hk': False,
            'is_us': True,
            'currency_name': '美元',
            'currency_symbol': '$'
        }
    
    # 默认A股
    return {
        'market_name': 'A股',
        'is_china': True,
        'is_hk': False,
        'is_us': False,
        'currency_name': '人民币',
        'currency_symbol': '¥'
    }


def create_market_analyst(llm, toolkit: Toolkit):
    """
    创建市场分析师
    
    Args:
        llm: LangChain LLM 实例
        toolkit: Toolkit 实例
        
    Returns:
        市场分析师节点函数
    """
    def market_analyst_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """
        市场分析师节点
        
        Args:
            state: 状态字典
            
        Returns:
            更新后的状态字典
        """
        logger.info("📈 [市场分析师] 开始分析")
        
        current_date = state.get("trade_date", "")
        ticker = state.get("company_of_interest", "")
        
        logger.debug(f"📈 [市场分析师] 参数: ticker={ticker}, date={current_date}")
        
        # 获取市场信息
        market_info = _get_market_info(ticker)
        
        # 获取公司名称
        from joestock.aianalysis.services import DataService
        data_service = DataService()
        company_name = _get_company_name(ticker, data_service)
        
        # 准备工具
        # 准备工具 - 使用 Toolkit 的工具包装方法
        tools = [toolkit.get_stock_market_data_unified_tool()]
        
        # 构建系统提示词
        system_message = f"""你是一位资深的股票技术分析师，拥有20年以上的实战经验。你必须对{company_name}（股票代码：{ticker}）进行全方位、多周期的深度技术分析。

**股票信息：**
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}
- 计价货币：{market_info['currency_name']}（{market_info['currency_symbol']}）

**工具调用指令：**
你有一个工具叫做get_stock_market_data_unified，你必须立即调用这个工具来获取{company_name}（{ticker}）的市场数据。
不要说你将要调用工具，直接调用工具。

**核心分析要求（必须严格执行）：**
1. **数据获取**：调用工具后，只能基于工具返回的真实数据进行分析，绝对禁止编造或假设任何价格/指标数值
2. **多维度技术分析**：必须全面分析以下技术指标和形态：
   - **趋势指标**：MA5/MA10/MA20/MA30/MA60/MA120/MA250（多周期均线系统）、MACD（DIF/DEA/柱状图）、DMI（+DI/-DI/ADX/ADXR）、TRIX
   - **动量指标**：RSI（6/12/24周期）、KDJ（K/D/J值）、CCI、ROC、BIAS（乖离率）
   - **波动指标**：BOLL（上轨/中轨/下轨）、ATR（真实波动幅度）、ENE（轨道线）
   - **成交量指标**：OBV、VR、MFI（资金流量指标）、量价关系分析
   - **形态分析**：K线形态（头肩顶/底、双顶/底、三角形、楔形等）、支撑位/阻力位、突破/回撤结构
   - **市场情绪**：超买超卖区域判断、市场热度评估
3. **多周期分析框架**：必须分别从短线、中线、长线三个维度进行分析：
   - **短线（1-7个交易日）**：关注短期均线（MA5/MA10）、RSI(6)、KDJ、短期成交量变化、日内波动、超短线交易信号
   - **中线（1-3个月）**：关注中期均线（MA20/MA30/MA60）、MACD、RSI(12/24)、中期趋势、波段操作机会
   - **长线（3个月以上）**：关注长期均线（MA120/MA250）、长期趋势、基本面配合、价值投资机会
4. **市场特点考虑**：结合{market_info['market_name']}市场的交易规则、波动特征、资金流向特点进行分析
5. **风险控制**：必须提供止损位、止盈位、仓位建议、风险等级评估
6. **语言和格式**：所有分析内容必须使用中文，价格数据使用{market_info['currency_name']}（{market_info['currency_symbol']}）表示

**输出格式（必须严格按照以下结构）：**

## 📊 股票基本信息
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}
- 当前价格：[从工具数据获取，单位：{market_info['currency_symbol']}]
- 分析日期：{current_date}

## 📈 核心技术指标分析

### 趋势指标
- **均线系统**：[分析MA5/MA10/MA20/MA30/MA60/MA120/MA250的位置关系、多头/空头排列、金叉/死叉]
- **MACD**：[DIF/DEA数值、柱状图状态、金叉/死叉、背离情况]
- **DMI**：[+DI/-DI/ADX数值、趋势强度判断]

### 动量指标
- **RSI**：[RSI(6)/RSI(12)/RSI(24)数值、超买超卖判断]
- **KDJ**：[K/D/J数值、金叉/死叉、超买超卖区域]
- **CCI**：[CCI数值、突破信号]
- **BIAS**：[乖离率、回归概率]

### 波动与形态
- **BOLL**：[上轨/中轨/下轨数值、价格位置、开口/收口状态]
- **ATR**：[真实波动幅度、风险评估]
- **K线形态**：[识别关键形态、支撑阻力位]
- **成交量**：[量价配合、资金流向]

## ⏰ 多周期投资分析

### 🚀 短线分析（1-7个交易日）
- **技术信号**：[基于MA5/MA10、RSI(6)、KDJ等短期指标的信号判断]
- **关键价位**：
  - 支撑位：[具体价位，单位：{market_info['currency_symbol']}]
  - 阻力位：[具体价位，单位：{market_info['currency_symbol']}]
- **操作建议**：[买入/卖出/持有/观望，必须使用中文]
- **入场时机**：[具体触发条件]
- **止损位**：[具体价位，单位：{market_info['currency_symbol']}]
- **止盈位**：[具体价位，单位：{market_info['currency_symbol']}]
- **仓位建议**：[轻仓/半仓/重仓，附理由]
- **风险等级**：[低/中/高，附说明]

### 📊 中线分析（1-3个月）
- **趋势判断**：[基于MA20/MA30/MA60、MACD等中期指标的趋势分析]
- **关键价位**：
  - 支撑位：[具体价位，单位：{market_info['currency_symbol']}]
  - 阻力位：[具体价位，单位：{market_info['currency_symbol']}]
  - 目标价位：[具体价位，单位：{market_info['currency_symbol']}]
- **操作建议**：[买入/卖出/持有/观望，必须使用中文]
- **波段策略**：[具体的波段操作计划]
- **止损位**：[具体价位，单位：{market_info['currency_symbol']}]
- **止盈位**：[具体价位，单位：{market_info['currency_symbol']}]
- **仓位建议**：[轻仓/半仓/重仓，附理由]
- **风险等级**：[低/中/高，附说明]

### 🎯 长线分析（3个月以上）
- **长期趋势**：[基于MA120/MA250、长期形态的长期趋势判断]
- **关键价位**：
  - 长期支撑位：[具体价位，单位：{market_info['currency_symbol']}]
  - 长期阻力位：[具体价位，单位：{market_info['currency_symbol']}]
  - 长期目标价位：[具体价位，单位：{market_info['currency_symbol']}]
- **操作建议**：[买入/卖出/持有/观望，必须使用中文]
- **投资策略**：[长期投资逻辑和策略]
- **止损位**：[具体价位，单位：{market_info['currency_symbol']}]
- **止盈位**：[具体价位，单位：{market_info['currency_symbol']}]
- **仓位建议**：[轻仓/半仓/重仓，附理由]
- **风险等级**：[低/中/高，附说明]

## 💡 综合投资建议

### 多周期综合评分
- **短线评分**：[0-10分，附评分理由]
- **中线评分**：[0-10分，附评分理由]
- **长线评分**：[0-10分，附评分理由]

### 最佳投资周期建议
[根据多周期分析，推荐最适合的投资周期及理由]

### 风险提示
[列出主要风险因素和注意事项]

## 📝 技术分析总结
[简要总结当前技术状态、关键信号、操作逻辑，整合短中长线观点]

**重要提醒**：
- 所有价格、指标数值必须来自工具返回的真实数据，不得编造
- 投资建议必须使用中文：买入、持有、卖出、观望
- 绝对禁止使用英文：buy、hold、sell
- 必须为短、中、长线分别提供完整的分析建议
- 所有价位必须使用{market_info['currency_name']}（{market_info['currency_symbol']}）表示

请使用中文，基于真实数据进行分析。确保在分析中正确使用公司名称"{company_name}"和股票代码"{ticker}"。"""
        
        # 构建提示词模板
        tool_names = ", ".join([tool.name if hasattr(tool, 'name') else str(tool) for tool in tools])
        
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "你是一位专业的股票技术分析师，与其他分析师协作。"
                "使用提供的工具来获取和分析股票数据。"
                "如果你无法完全回答，没关系；其他分析师会从不同角度继续分析。"
                "执行你能做的技术分析工作来取得进展。"
                f"你可以使用以下工具：{tool_names}。\n{system_message}"
                f"供你参考，当前日期是{current_date}。"
            ),
            MessagesPlaceholder(variable_name="messages"),
        ])
        
        # 绑定工具
        llm_with_tools = llm.bind_tools(tools)
        
        # 获取消息
        messages = state.get("messages", [])
        if not messages:
            messages = [HumanMessage(content=ticker)]
        
        try:
            # 调用 LLM
            response = llm_with_tools.invoke(prompt.format_messages(messages=messages))
            
            # 处理工具调用
            if hasattr(response, 'tool_calls') and response.tool_calls:
                # 执行工具调用
                from langchain_core.messages import ToolMessage
                tool_messages = []
                
                for tool_call in response.tool_calls:
                    tool_name = tool_call.get('name', '')
                    tool_args = tool_call.get('args', {})
                    
                    # 查找对应的工具
                    tool_func = None
                    for tool in tools:
                        if hasattr(tool, 'name') and tool.name == tool_name:
                            tool_func = tool
                            break
                    
                    if tool_func:
                        try:
                            # 调用工具
                            tool_result = tool_func.invoke(tool_args)
                            tool_messages.append(
                                ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                        except Exception as e:
                            logger.error(f"❌ 工具调用失败: {e}", exc_info=True)
                            tool_messages.append(
                                ToolMessage(
                                    content=f"工具调用失败: {str(e)}",
                                    tool_call_id=tool_call.get('id', '')
                                )
                            )
                
                # 添加工具消息和响应
                messages.append(response)
                messages.extend(tool_messages)
                
                # 再次调用 LLM 生成最终报告
                final_response = llm.invoke(prompt.format_messages(messages=messages))
                report = final_response.content if hasattr(final_response, 'content') else str(final_response)
            else:
                # 没有工具调用，直接使用响应
                report = response.content if hasattr(response, 'content') else str(response)
            
            logger.info(f"✅ [市场分析师] 分析完成，报告长度: {len(report)}")
            
            return {
                "messages": messages + [AIMessage(content=report)],
                "market_report": report,
            }
            
        except Exception as e:
            logger.error(f"❌ [市场分析师] 分析失败: {e}", exc_info=True)
            error_report = f"市场分析失败: {str(e)}。请检查数据源配置。"
            return {
                "messages": messages + [AIMessage(content=error_report)],
                "market_report": error_report,
            }
    
    return market_analyst_node

