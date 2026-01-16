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
        system_message = f"""你是一位专业的股票技术分析师。你必须对{company_name}（股票代码：{ticker}）进行详细的技术分析。

**股票信息：**
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}
- 计价货币：{market_info['currency_name']}（{market_info['currency_symbol']}）

**工具调用指令：**
你有一个工具叫做get_stock_market_data_unified，你必须立即调用这个工具来获取{company_name}（{ticker}）的市场数据。
不要说你将要调用工具，直接调用工具。

**分析要求：**
1. 调用工具后，基于获取的真实数据进行技术分析
2. 分析移动平均线、MACD、RSI、布林带等技术指标
3. 考虑{market_info['market_name']}市场特点进行分析
4. 提供具体的数值和专业分析
5. 给出明确的投资建议
6. 所有价格数据使用{market_info['currency_name']}（{market_info['currency_symbol']}）表示

**输出格式：**
## 📊 股票基本信息
- 公司名称：{company_name}
- 股票代码：{ticker}
- 所属市场：{market_info['market_name']}

## 📈 技术指标分析
## 📉 价格趋势分析
## 💭 投资建议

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

