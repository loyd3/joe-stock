#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略基类
提供统一的策略接口和公共功能，减少重复代码

1. 在项目中的用途
它是策略选股模块的“架构蓝图”，主要职能包括：
- 标准化开发：所有具体的选股策略（如回踩年线、平台突破等）均需遵循此基类定义的接口，确保输入输出一致。
- 插件化扩展：支持通过继承基类快速实现新策略，并无缝集成到 AI 筛选、自动交易等下游模块。
- 逻辑复用：内置了日期过滤、数据验证、涨停排除、日志记录等高频使用的通用方法。

2. 设计模式作用
- 模板方法模式 (Template Method)：在基类中定义算法的骨架（数据准备、风险过滤），将具体的数学/图形匹配逻辑留给子类实现。
- 多态调用：系统（如 StrategyScreeningHandler）可以通过 BaseStrategy 接口统一管理和调用所有注册策略，无需关注策略细节。
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple, Any
from datetime import datetime
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class BaseStrategy(ABC):
    """
    策略基类
    所有选股策略都应该继承此类并实现check方法
    """
    
    def __init__(self, name: str, description: str = ""):
        """
        初始化策略
        
        Args:
            name: 策略名称
            description: 策略描述
        """
        self.name = name
        self.description = description
        self.logger = logging.getLogger(f"strategy.{name}")
    
    @abstractmethod
    def check(
        self,
        code_name: Tuple[str, str],
        data: pd.DataFrame,
        date: Optional[datetime] = None,
        threshold: int = 60
    ) -> bool:
        """
        检查股票是否符合策略条件
        
        Args:
            code_name: 股票代码和名称的元组 (code, name)
            data: 股票历史数据DataFrame，必须包含date、close、open、volume等列
            date: 检查日期，如果为None则使用数据中的最新日期
            threshold: 需要的历史数据天数，默认60天
        
        Returns:
            bool: True表示符合策略条件，False表示不符合
        """
        pass
    
    def filter_data_by_date(
        self,
        data: pd.DataFrame,
        end_date: Optional[str],
        threshold: int
    ) -> pd.DataFrame:
        """
        根据日期过滤数据（公共方法）
        
        Args:
            data: 原始数据
            end_date: 结束日期（YYYY-MM-DD格式）
            threshold: 需要的数据天数
        
        Returns:
            过滤后的数据
        """
        if end_date is not None:
            mask = (data['date'] <= end_date)
            data = data.loc[mask].copy()
        
        if len(data.index) < threshold:
            return pd.DataFrame()
        
        return data
    
    def get_end_date(
        self,
        code_name: Tuple[str, str],
        date: Optional[datetime]
    ) -> Optional[str]:
        """
        获取结束日期字符串（公共方法）
        
        Args:
            code_name: 股票代码和名称
            date: 日期对象
        
        Returns:
            日期字符串（YYYY-MM-DD）或None
        """
        if date is None:
            return code_name[0] if isinstance(code_name[0], str) else None
        else:
            return date.strftime("%Y-%m-%d")
    
    def validate_data(
        self,
        data: pd.DataFrame,
        required_columns: list,
        min_length: int = 1
    ) -> bool:
        """
        验证数据是否满足基本要求（公共方法）
        
        Args:
            data: 数据DataFrame
            required_columns: 必需的列名列表
            min_length: 最小数据行数
        
        Returns:
            bool: 数据是否有效
        """
        if data is None or data.empty:
            return False
        
        if len(data) < min_length:
            return False
        
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            self.logger.warning(f"数据缺少必需的列: {missing_columns}")
            return False
        
        return True
    
    def exclude_limit_up(
        self,
        data: pd.DataFrame,
        max_p_change: float = 7.0
    ) -> bool:
        """
        排除涨停或接近涨停的股票（公共方法）
        
        Args:
            data: 数据DataFrame，必须包含p_change列
            max_p_change: 最大允许涨幅，默认7.0%（超过此值则排除）
        
        Returns:
            bool: True表示应该排除（涨幅过大），False表示可以继续
        """
        if data.empty or 'p_change' not in data.columns:
            return False
        
        last_p_change = data.iloc[-1]['p_change']
        
        # 排除涨停（>=9.5%）
        if last_p_change >= 9.5:
            return True
        
        # 排除接近涨停（>=max_p_change%）
        if last_p_change >= max_p_change:
            return True
        
        return False
    
    def log_strategy_result(
        self,
        code_name: Tuple[str, str],
        result: bool,
        reason: Optional[str] = None
    ) -> None:
        """
        记录策略检查结果（公共方法）
        
        Args:
            code_name: 股票代码和名称
            result: 检查结果
            reason: 结果原因（可选）
        """
        code, name = code_name
        status = "✅ 符合" if result else "❌ 不符合"
        msg = f"{self.name} - {code}({name}): {status}"
        if reason:
            msg += f" - {reason}"
        
        if result:
            self.logger.info(msg)
        else:
            self.logger.debug(msg)
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}')>"
    
    def __str__(self) -> str:
        return f"{self.name}: {self.description or '无描述'}"
