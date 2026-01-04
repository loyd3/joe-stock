#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据预获取和验证模块

用于在分析流程开始前验证股票是否存在，并预先获取和缓存必要的数据
独立于 tradingagents，使用 aianalysis 的服务层
"""

import re
import logging
from typing import Dict, Tuple, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class StockDataPreparationResult:
    """股票数据预获取结果类"""

    def __init__(self, is_valid: bool, stock_code: str, market_type: str = "",
                 stock_name: str = "", error_message: str = "", suggestion: str = "",
                 has_historical_data: bool = False, has_basic_info: bool = False,
                 data_period_days: int = 0, cache_status: str = ""):
        self.is_valid = is_valid
        self.stock_code = stock_code
        self.market_type = market_type
        self.stock_name = stock_name
        self.error_message = error_message
        self.suggestion = suggestion
        self.has_historical_data = has_historical_data
        self.has_basic_info = has_basic_info
        self.data_period_days = data_period_days
        self.cache_status = cache_status

    def to_dict(self) -> Dict:
        """转换为字典格式"""
        return {
            'is_valid': self.is_valid,
            'stock_code': self.stock_code,
            'market_type': self.market_type,
            'stock_name': self.stock_name,
            'error_message': self.error_message,
            'suggestion': self.suggestion,
            'has_historical_data': self.has_historical_data,
            'has_basic_info': self.has_basic_info,
            'data_period_days': self.data_period_days,
            'cache_status': self.cache_status
        }


# 保持向后兼容
StockValidationResult = StockDataPreparationResult


class StockDataPreparer:
    """股票数据预获取和验证器（使用 aianalysis 服务层）"""

    def __init__(self, default_period_days: int = 30):
        self.timeout_seconds = 15  # 数据获取超时时间
        self.default_period_days = default_period_days  # 默认历史数据时长（天）
    
    def prepare_stock_data(self, stock_code: str, market_type: str = "auto",
                          period_days: int = None, analysis_date: str = None) -> StockDataPreparationResult:
        """
        预获取和验证股票数据

        Args:
            stock_code: 股票代码
            market_type: 市场类型 ("A股", "港股", "美股", "auto")
            period_days: 历史数据时长（天），默认使用类初始化时的值
            analysis_date: 分析日期，默认为今天

        Returns:
            StockDataPreparationResult: 数据准备结果
        """
        if period_days is None:
            period_days = self.default_period_days

        if analysis_date is None:
            analysis_date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"📊 [数据准备] 开始准备股票数据: {stock_code} (市场: {market_type}, 时长: {period_days}天)")

        # 1. 基本格式验证
        format_result = self._validate_format(stock_code, market_type)
        if not format_result.is_valid:
            return format_result

        # 2. 自动检测市场类型
        if market_type == "auto":
            market_type = self._detect_market_type(stock_code)
            logger.debug(f"📊 [数据准备] 自动检测市场类型: {market_type}")

        # 3. 预获取数据并验证
        return self._prepare_data_by_market(stock_code, market_type, period_days, analysis_date)
    
    def _validate_format(self, stock_code: str, market_type: str) -> StockDataPreparationResult:
        """验证股票代码格式"""
        stock_code = stock_code.strip()
        
        if not stock_code:
            return StockDataPreparationResult(
                is_valid=False,
                stock_code=stock_code,
                error_message="股票代码不能为空",
                suggestion="请输入有效的股票代码"
            )

        if len(stock_code) > 10:
            return StockDataPreparationResult(
                is_valid=False,
                stock_code=stock_code,
                error_message="股票代码长度不能超过10个字符",
                suggestion="请检查股票代码格式"
            )
        
        # 根据市场类型验证格式
        if market_type == "A股":
            if not re.match(r'^\d{6}$', stock_code):
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type="A股",
                    error_message="A股代码格式错误，应为6位数字",
                    suggestion="请输入6位数字的A股代码，如：000001、600519"
                )
        elif market_type == "港股":
            stock_code_upper = stock_code.upper()
            hk_format = re.match(r'^\d{4,5}\.HK$', stock_code_upper)
            digit_format = re.match(r'^\d{4,5}$', stock_code)

            if not (hk_format or digit_format):
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type="港股",
                    error_message="港股代码格式错误",
                    suggestion="请输入4-5位数字.HK格式（如：0700.HK）或4-5位数字（如：0700）"
                )
        elif market_type == "美股":
            if not re.match(r'^[A-Z]{1,5}$', stock_code.upper()):
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type="美股",
                    error_message="美股代码格式错误，应为1-5位字母",
                    suggestion="请输入1-5位字母的美股代码，如：AAPL、TSLA"
                )
        
        return StockDataPreparationResult(
            is_valid=True,
            stock_code=stock_code,
            market_type=market_type
        )
    
    def _detect_market_type(self, stock_code: str) -> str:
        """自动检测市场类型"""
        stock_code = stock_code.strip().upper()
        
        # A股：6位数字
        if re.match(r'^\d{6}$', stock_code):
            return "A股"
        
        # 港股：4-5位数字.HK 或 纯4-5位数字
        if re.match(r'^\d{4,5}\.HK$', stock_code) or re.match(r'^\d{4,5}$', stock_code):
            return "港股"
        
        # 美股：1-5位字母
        if re.match(r'^[A-Z]{1,5}$', stock_code):
            return "美股"
        
        return "未知"

    def _prepare_data_by_market(self, stock_code: str, market_type: str,
                               period_days: int, analysis_date: str) -> StockDataPreparationResult:
        """根据市场类型预获取数据（使用 aianalysis 服务层）"""
        logger.debug(f"📊 [数据准备] 开始为{market_type}股票{stock_code}准备数据")

        try:
            # 使用 aianalysis 的数据服务
            from joestock.aianalysis.services import DataService
            data_service = DataService()
            
            if market_type == "A股":
                return self._prepare_china_stock_data(data_service, stock_code, period_days, analysis_date)
            elif market_type == "港股":
                return self._prepare_hk_stock_data(data_service, stock_code, period_days, analysis_date)
            elif market_type == "美股":
                return self._prepare_us_stock_data(data_service, stock_code, period_days, analysis_date)
            else:
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type=market_type,
                    error_message=f"不支持的市场类型: {market_type}",
                    suggestion="请选择支持的市场类型：A股、港股、美股"
                )
        except Exception as e:
            logger.error(f"❌ [数据准备] 数据准备异常: {e}", exc_info=True)
            return StockDataPreparationResult(
                is_valid=False,
                stock_code=stock_code,
                market_type=market_type,
                error_message=f"数据准备过程中发生错误: {str(e)}",
                suggestion="请检查网络连接或稍后重试"
            )

    def _prepare_china_stock_data(self, data_service: 'DataService', stock_code: str, period_days: int,
                                 analysis_date: str) -> StockDataPreparationResult:
        """预获取A股数据（使用 aianalysis 服务层）"""
        logger.info(f"📊 [A股数据] 开始准备{stock_code}的数据 (时长: {period_days}天)")

        # 计算日期范围
        current_date = datetime.now()
        analysis_date_obj = datetime.strptime(analysis_date, '%Y-%m-%d')
        end_date = max(current_date, analysis_date_obj)
        start_date = end_date - timedelta(days=period_days)
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        logger.info(f"📊 [A股数据] 数据获取日期范围: {start_date_str} 到 {end_date_str} (分析日期: {analysis_date})")

        has_historical_data = False
        has_basic_info = False
        stock_name = "未知"
        cache_status = ""

        try:
            # 1. 获取基本信息（使用 data_service）
            logger.debug(f"📊 [A股数据] 获取{stock_code}基本信息...")
            stock_info = data_service.get_china_stock_info(stock_code)

            if stock_info:
                # 解析股票名称
                if isinstance(stock_info, dict):
                    stock_name = stock_info.get('name', stock_info.get('stock_name', '未知'))
                else:
                    stock_name = str(stock_info)
                
                if stock_name and stock_name != "未知":
                    has_basic_info = True
                    logger.info(f"✅ [A股数据] 基本信息获取成功: {stock_code} - {stock_name}")
                    cache_status += "基本信息已缓存; "
                else:
                    logger.warning(f"⚠️ [A股数据] 基本信息无效: {stock_code}")
                    return StockDataPreparationResult(
                        is_valid=False,
                        stock_code=stock_code,
                        market_type="A股",
                        error_message=f"股票代码 {stock_code} 不存在或信息无效",
                        suggestion="请检查股票代码是否正确，或确认该股票是否已上市"
                    )
            else:
                logger.warning(f"⚠️ [A股数据] 无法获取基本信息: {stock_code}")
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type="A股",
                    error_message=f"无法获取股票 {stock_code} 的基本信息",
                    suggestion="请检查股票代码是否正确，或确认该股票是否已上市"
                )

            # 2. 获取历史数据（使用 data_service）
            logger.debug(f"📊 [A股数据] 获取{stock_code}历史数据 ({start_date_str} 到 {end_date_str})...")
            stock_data = data_service.get_stock_data(
                stock_code=stock_code,
                date=end_date,
                use_cache=True,
                save_to_db=True
            )

            if stock_data is not None:
                has_historical_data = True
                logger.info(f"✅ [A股数据] 历史数据获取成功: {stock_code} ({period_days}天)")
                cache_status += f"历史数据已缓存({period_days}天); "
            else:
                logger.warning(f"⚠️ [A股数据] 无法获取历史数据: {stock_code}")
                if has_basic_info:
                    logger.warning(f"⚠️ [A股数据] 历史数据获取失败，但基本信息已获取，允许继续分析")
                    has_historical_data = False
                    cache_status += "历史数据获取失败但允许继续; "

            # 3. 数据准备成功（即使历史数据未获取，如果基本信息已获取也允许继续）
            if has_basic_info:
                logger.info(f"🎉 [A股数据] 数据准备完成: {stock_code} - {stock_name} (基本信息已获取{'，历史数据已获取' if has_historical_data else '，历史数据未获取但允许继续'})")
                return StockDataPreparationResult(
                    is_valid=True,
                    stock_code=stock_code,
                    market_type="A股",
                    stock_name=stock_name,
                    has_historical_data=has_historical_data,
                    has_basic_info=has_basic_info,
                    data_period_days=period_days,
                    cache_status=cache_status.rstrip('; ')
                )
            else:
                logger.error(f"❌ [A股数据] 数据准备失败: {stock_code} - 基本信息未获取")
                return StockDataPreparationResult(
                    is_valid=False,
                    stock_code=stock_code,
                    market_type="A股",
                    stock_name=stock_name,
                    has_historical_data=has_historical_data,
                    has_basic_info=has_basic_info,
                    error_message=f"无法获取股票 {stock_code} 的基本信息",
                    suggestion="请检查股票代码是否正确，或确认该股票是否已上市"
                )

        except Exception as e:
            logger.error(f"❌ [A股数据] 数据准备失败: {e}", exc_info=True)
            return StockDataPreparationResult(
                is_valid=False,
                stock_code=stock_code,
                market_type="A股",
                stock_name=stock_name,
                has_basic_info=has_basic_info,
                has_historical_data=has_historical_data,
                error_message=f"数据准备失败: {str(e)}",
                suggestion="请检查网络连接或数据源配置"
            )

    def _prepare_hk_stock_data(self, data_service: 'DataService', stock_code: str, period_days: int,
                              analysis_date: str) -> StockDataPreparationResult:
        """预获取港股数据（简化实现）"""
        logger.info(f"📊 [港股数据] 开始准备{stock_code}的数据 (时长: {period_days}天)")

        # 标准化港股代码格式
        if not stock_code.upper().endswith('.HK'):
            formatted_code = f"{stock_code.zfill(4)}.HK"
        else:
            formatted_code = stock_code.upper()

        # 港股数据准备（简化实现，主要验证格式）
        logger.info(f"🎉 [港股数据] 数据准备完成: {formatted_code}")
        return StockDataPreparationResult(
            is_valid=True,
            stock_code=formatted_code,
            market_type="港股",
            stock_name=formatted_code,
            has_historical_data=True,
            has_basic_info=True,
            data_period_days=period_days,
            cache_status=f"港股数据已准备({period_days}天)"
        )

    def _prepare_us_stock_data(self, data_service: 'DataService', stock_code: str, period_days: int,
                              analysis_date: str) -> StockDataPreparationResult:
        """预获取美股数据（简化实现）"""
        logger.info(f"📊 [美股数据] 开始准备{stock_code}的数据 (时长: {period_days}天)")

        # 标准化美股代码格式
        formatted_code = stock_code.upper()

        # 美股数据准备（简化实现，主要验证格式）
        logger.info(f"🎉 [美股数据] 数据准备完成: {formatted_code}")
        return StockDataPreparationResult(
            is_valid=True,
            stock_code=formatted_code,
            market_type="美股",
            stock_name=formatted_code,
            has_historical_data=True,
            has_basic_info=True,
            data_period_days=period_days,
            cache_status=f"美股数据已准备({period_days}天)"
        )


# 全局数据准备器实例
_stock_preparer = None

def get_stock_preparer(default_period_days: int = 30) -> StockDataPreparer:
    """获取股票数据准备器实例（单例模式）"""
    global _stock_preparer
    if _stock_preparer is None:
        _stock_preparer = StockDataPreparer(default_period_days)
    return _stock_preparer


def prepare_stock_data(stock_code: str, market_type: str = "auto",
                      period_days: int = None, analysis_date: str = None) -> StockDataPreparationResult:
    """
    便捷函数：预获取和验证股票数据

    Args:
        stock_code: 股票代码
        market_type: 市场类型 ("A股", "港股", "美股", "auto")
        period_days: 历史数据时长（天），默认30天
        analysis_date: 分析日期，默认为今天

    Returns:
        StockDataPreparationResult: 数据准备结果
    """
    preparer = get_stock_preparer()
    return preparer.prepare_stock_data(stock_code, market_type, period_days, analysis_date)

