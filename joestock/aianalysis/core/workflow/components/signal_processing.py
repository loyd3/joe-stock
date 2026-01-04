#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信号处理组件

处理交易信号，提取结构化决策信息
使用 aianalysis 的 AIService
"""

import json
import re
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class SignalProcessor:
    """处理交易信号，提取结构化决策信息"""

    def __init__(self, ai_service):
        """
        初始化信号处理器
        
        Args:
            ai_service: AIService 实例
        """
        self.ai_service = ai_service

    def process_signal(self, full_signal: str, stock_symbol: str = None) -> dict:
        """
        处理完整的交易信号，提取结构化决策信息

        Args:
            full_signal: 完整的交易信号文本
            stock_symbol: 股票代码，用于确定货币类型

        Returns:
            包含提取的决策信息的字典
        """
        # 验证输入参数
        if not full_signal or not isinstance(full_signal, str) or len(full_signal.strip()) == 0:
            logger.error(f"❌ [SignalProcessor] 输入信号为空或无效: {repr(full_signal)}")
            return self._get_default_decision()

        # 清理和验证信号内容
        full_signal = full_signal.strip()
        if len(full_signal) == 0:
            logger.error(f"❌ [SignalProcessor] 信号内容为空")
            return self._get_default_decision()

        # 检测股票类型和货币
        market_info = self._get_market_info(stock_symbol)
        currency = market_info['currency_name']
        currency_symbol = market_info['currency_symbol']
        is_china = market_info['is_china']

        logger.info(
            f"🔍 [SignalProcessor] 处理信号: 股票={stock_symbol}, "
            f"市场={market_info['market_name']}, 货币={currency}"
        )

        messages = [
            {
                "role": "system",
                "content": f"""您是一位专业的金融分析助手，负责从交易员的分析报告中提取结构化的投资决策信息。

请从提供的分析报告中提取以下信息，并以JSON格式返回：

{{
    "action": "买入/持有/卖出",
    "target_price": 数字({currency}价格，**必须提供具体数值，不能为null**),
    "confidence": 数字(0-1之间，如果没有明确提及则为0.7),
    "risk_score": 数字(0-1之间，如果没有明确提及则为0.5),
    "reasoning": "决策的主要理由摘要"
}}

请确保：
1. action字段必须是"买入"、"持有"或"卖出"之一（绝对不允许使用英文buy/hold/sell）
2. target_price必须是具体的数字,target_price应该是合理的{currency}价格数字（使用{currency_symbol}符号）
3. confidence和risk_score应该在0-1之间
4. reasoning应该是简洁的中文摘要
5. 所有内容必须使用中文，不允许任何英文投资建议

特别注意：
- 股票代码 {stock_symbol or '未知'} 是{market_info['market_name']}，使用{currency}计价
- 目标价格必须与股票的交易货币一致（{currency_symbol}）

如果某些信息在报告中没有明确提及，请使用合理的默认值。""",
            },
            {"role": "user", "content": full_signal},
        ]

        try:
            response = self.ai_service.chat_completion(messages=messages)
            
            # 处理响应
            if isinstance(response, dict) and "choices" in response:
                content = response["choices"][0]["message"]["content"]
            elif isinstance(response, str):
                content = response
            else:
                logger.warning(f"⚠️ LLM响应格式异常: {type(response)}")
                return self._extract_simple_decision(full_signal)

            logger.debug(f"🔍 [SignalProcessor] LLM响应: {content[:200]}...")

            # 尝试解析JSON响应
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                json_text = json_match.group()
                logger.debug(f"🔍 [SignalProcessor] 提取的JSON: {json_text}")
                decision_data = json.loads(json_text)

                # 验证和标准化数据
                action = decision_data.get('action', '持有')
                if action not in ['买入', '持有', '卖出']:
                    # 尝试映射英文和其他变体
                    action_map = {
                        'buy': '买入', 'hold': '持有', 'sell': '卖出',
                        'BUY': '买入', 'HOLD': '持有', 'SELL': '卖出',
                        '购买': '买入', '保持': '持有', '出售': '卖出',
                        'purchase': '买入', 'keep': '持有', 'dispose': '卖出'
                    }
                    action = action_map.get(action, '持有')
                    if action != decision_data.get('action', '持有'):
                        logger.debug(f"🔍 [SignalProcessor] 投资建议映射: {decision_data.get('action')} -> {action}")

                # 处理目标价格
                target_price = self._extract_target_price(
                    decision_data, full_signal, action, is_china
                )

                result = {
                    'action': action,
                    'target_price': target_price,
                    'confidence': float(decision_data.get('confidence', 0.7)),
                    'risk_score': float(decision_data.get('risk_score', 0.5)),
                    'reasoning': decision_data.get('reasoning', '基于综合分析的投资建议')
                }
                
                logger.info(
                    f"✅ [SignalProcessor] 处理结果: action={result['action']}, "
                    f"target_price={result['target_price']}, confidence={result['confidence']}"
                )
                return result
            else:
                # 如果无法解析JSON，使用简单的文本提取
                return self._extract_simple_decision(full_signal)

        except Exception as e:
            logger.error(f"❌ 信号处理错误: {e}", exc_info=True)
            # 回退到简单提取
            return self._extract_simple_decision(full_signal)

    def _get_market_info(self, stock_symbol: Optional[str]) -> Dict[str, Any]:
        """获取市场信息"""
        if not stock_symbol:
            return {
                'market_name': '未知',
                'is_china': True,
                'is_hk': False,
                'currency_name': '人民币',
                'currency_symbol': '¥'
            }
        
        stock_symbol = str(stock_symbol).strip().upper()
        
        # A股：6位数字
        if re.match(r'^\d{6}$', stock_symbol):
            return {
                'market_name': 'A股',
                'is_china': True,
                'is_hk': False,
                'currency_name': '人民币',
                'currency_symbol': '¥'
            }
        
        # 港股：4-5位数字.HK 或 纯4-5位数字
        if re.match(r'^\d{4,5}\.HK$', stock_symbol) or re.match(r'^\d{4,5}$', stock_symbol):
            return {
                'market_name': '港股',
                'is_china': False,
                'is_hk': True,
                'currency_name': '港币',
                'currency_symbol': 'HK$'
            }
        
        # 美股：1-5位字母
        if re.match(r'^[A-Z]{1,5}$', stock_symbol):
            return {
                'market_name': '美股',
                'is_china': False,
                'is_hk': False,
                'currency_name': '美元',
                'currency_symbol': '$'
            }
        
        # 默认A股
        return {
            'market_name': 'A股',
            'is_china': True,
            'is_hk': False,
            'currency_name': '人民币',
            'currency_symbol': '¥'
        }

    def _extract_target_price(
        self, decision_data: Dict, full_signal: str, action: str, is_china: bool
    ) -> Optional[float]:
        """提取目标价格"""
        target_price = decision_data.get('target_price')
        
        if target_price is None or target_price == "null" or target_price == "":
            # 如果JSON中没有目标价格，尝试从文本中提取
            reasoning = decision_data.get('reasoning', '')
            full_text = f"{reasoning} {full_signal}"
            
            # 增强的价格匹配模式
            price_patterns = [
                r'目标价[位格]?[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'目标[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'价格[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'价位[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'合理[价位格]?[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'估值[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
                r'[¥\$](\d+(?:\.\d+)?)',
                r'(\d+(?:\.\d+)?)元',
                r'(\d+(?:\.\d+)?)美元',
            ]
            
            for pattern in price_patterns:
                price_match = re.search(pattern, full_text, re.IGNORECASE)
                if price_match:
                    try:
                        target_price = float(price_match.group(1))
                        logger.debug(f"🔍 [SignalProcessor] 从文本中提取到目标价格: {target_price}")
                        break
                    except (ValueError, IndexError):
                        continue
            
            # 如果仍然没有找到价格，尝试智能推算
            if target_price is None or target_price == "null" or target_price == "":
                target_price = self._smart_price_estimation(full_text, action, is_china)
        
        # 确保价格是数值类型
        if target_price is not None:
            try:
                if isinstance(target_price, str):
                    clean_price = target_price.replace('$', '').replace('¥', '').replace('￥', '').replace('元', '').replace('美元', '').strip()
                    target_price = float(clean_price) if clean_price and clean_price.lower() not in ['none', 'null', ''] else None
                elif isinstance(target_price, (int, float)):
                    target_price = float(target_price)
            except (ValueError, TypeError):
                target_price = None
        
        return target_price

    def _smart_price_estimation(self, text: str, action: str, is_china: bool) -> Optional[float]:
        """智能价格推算方法"""
        current_price = None
        percentage_change = None
        
        # 提取当前价格
        current_price_patterns = [
            r'当前价[格位]?[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
            r'现价[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
            r'股价[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
        ]
        
        for pattern in current_price_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    current_price = float(match.group(1))
                    break
                except ValueError:
                    continue
        
        # 提取涨跌幅信息
        percentage_patterns = [
            r'上涨\s*(\d+(?:\.\d+)?)%',
            r'涨幅\s*(\d+(?:\.\d+)?)%',
            r'(\d+(?:\.\d+)?)%\s*的?上涨',
        ]
        
        for pattern in percentage_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    percentage_change = float(match.group(1)) / 100
                    break
                except ValueError:
                    continue
        
        # 基于动作和信息推算目标价
        if current_price and percentage_change:
            if action == '买入':
                return round(current_price * (1 + percentage_change), 2)
            elif action == '卖出':
                return round(current_price * (1 - percentage_change), 2)
        
        # 如果有当前价格但没有涨跌幅，使用默认估算
        if current_price:
            if action == '买入':
                multiplier = 1.15 if is_china else 1.12
                return round(current_price * multiplier, 2)
            elif action == '卖出':
                multiplier = 0.95 if is_china else 0.92
                return round(current_price * multiplier, 2)
            else:  # 持有
                return current_price
        
        return None

    def _extract_simple_decision(self, text: str) -> dict:
        """简单的决策提取方法作为备用"""
        # 提取动作
        action = '持有'  # 默认
        if re.search(r'买入|BUY', text, re.IGNORECASE):
            action = '买入'
        elif re.search(r'卖出|SELL', text, re.IGNORECASE):
            action = '卖出'
        elif re.search(r'持有|HOLD', text, re.IGNORECASE):
            action = '持有'

        # 尝试提取目标价格
        target_price = None
        price_patterns = [
            r'目标价[位格]?[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
            r'目标[：:]?\s*[¥\$]?(\d+(?:\.\d+)?)',
            r'[¥\$](\d+(?:\.\d+)?)',
        ]

        for pattern in price_patterns:
            price_match = re.search(pattern, text)
            if price_match:
                try:
                    target_price = float(price_match.group(1))
                    break
                except ValueError:
                    continue

        return {
            'action': action,
            'target_price': target_price,
            'confidence': 0.7,
            'risk_score': 0.5,
            'reasoning': '基于综合分析的投资建议'
        }

    def _get_default_decision(self) -> dict:
        """返回默认的投资决策"""
        return {
            'action': '持有',
            'target_price': None,
            'confidence': 0.5,
            'risk_score': 0.5,
            'reasoning': '输入数据无效，默认持有建议'
        }

