#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据验证工具模块
提供常用的数据验证函数
"""

from typing import Any, Optional, List, Dict, Union
import pandas as pd
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)


def validate_not_none(value: Any, name: str = "value") -> None:
    """
    验证值不为None
    
    Args:
        value: 要验证的值
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值为None
    """
    if value is None:
        raise ValueError(f"{name} 不能为 None")


def validate_not_empty(value: Any, name: str = "value") -> None:
    """
    验证值不为空（None、空字符串、空列表等）
    
    Args:
        value: 要验证的值
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值为空
    """
    if value is None:
        raise ValueError(f"{name} 不能为 None")
    if isinstance(value, str) and not value.strip():
        raise ValueError(f"{name} 不能为空字符串")
    if isinstance(value, (list, dict, tuple)) and len(value) == 0:
        raise ValueError(f"{name} 不能为空")


def validate_type(value: Any, expected_type: type, name: str = "value") -> None:
    """
    验证值的类型
    
    Args:
        value: 要验证的值
        expected_type: 期望的类型
        name: 值的名称（用于错误消息）
    
    Raises:
        TypeError: 如果类型不匹配
    """
    if not isinstance(value, expected_type):
        raise TypeError(
            f"{name} 的类型应该是 {expected_type.__name__}，"
            f"但实际是 {type(value).__name__}"
        )


def validate_in_range(
    value: Union[int, float],
    min_value: Optional[Union[int, float]] = None,
    max_value: Optional[Union[int, float]] = None,
    name: str = "value"
) -> None:
    """
    验证数值在指定范围内
    
    Args:
        value: 要验证的数值
        min_value: 最小值（可选）
        max_value: 最大值（可选）
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值不在范围内
    """
    if min_value is not None and value < min_value:
        raise ValueError(f"{name} ({value}) 小于最小值 {min_value}")
    if max_value is not None and value > max_value:
        raise ValueError(f"{name} ({value}) 大于最大值 {max_value}")


def validate_in_list(value: Any, allowed_values: List[Any], name: str = "value") -> None:
    """
    验证值在允许的列表中
    
    Args:
        value: 要验证的值
        allowed_values: 允许的值列表
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值不在允许列表中
    """
    if value not in allowed_values:
        raise ValueError(
            f"{name} ({value}) 不在允许的值列表中: {allowed_values}"
        )


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: Optional[List[str]] = None,
    min_rows: int = 1,
    name: str = "DataFrame"
) -> None:
    """
    验证DataFrame是否符合要求
    
    Args:
        df: 要验证的DataFrame
        required_columns: 必需的列名列表（可选）
        min_rows: 最小行数，默认1
        name: DataFrame的名称（用于错误消息）
    
    Raises:
        ValueError: 如果DataFrame不符合要求
    """
    if df is None:
        raise ValueError(f"{name} 不能为 None")
    
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"{name} 必须是 pandas.DataFrame 类型")
    
    if len(df) < min_rows:
        raise ValueError(f"{name} 的行数 ({len(df)}) 少于最小值 {min_rows}")
    
    if required_columns:
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                f"{name} 缺少必需的列: {missing_columns}。"
                f"现有列: {list(df.columns)}"
            )


def validate_date_string(date_str: str, format: str = "%Y-%m-%d", name: str = "date") -> None:
    """
    验证日期字符串格式
    
    Args:
        date_str: 日期字符串
        format: 期望的日期格式，默认 "%Y-%m-%d"
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果日期格式不正确
    """
    try:
        datetime.strptime(date_str, format)
    except ValueError:
        raise ValueError(
            f"{name} ({date_str}) 的格式不正确，期望格式: {format}"
        )


def validate_stock_code(code: str) -> None:
    """
    验证股票代码格式
    
    Args:
        code: 股票代码
    
    Raises:
        ValueError: 如果股票代码格式不正确
    """
    if not isinstance(code, str):
        raise TypeError(f"股票代码必须是字符串类型，实际类型: {type(code).__name__}")
    
    if not code.strip():
        raise ValueError("股票代码不能为空")
    
    # 基本格式验证：6位数字或带后缀（如 000001.SZ）
    if len(code) < 6:
        raise ValueError(f"股票代码长度不足: {code}")
    
    # 检查是否包含非数字字符（除了可能的点号和后缀）
    code_part = code.split('.')[0]
    if not code_part.isdigit():
        raise ValueError(f"股票代码包含非数字字符: {code}")


def validate_percentage(value: Union[int, float], name: str = "percentage") -> None:
    """
    验证百分比值（通常在0-100之间）
    
    Args:
        value: 百分比值
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果百分比值不在合理范围内
    """
    validate_type(value, (int, float), name)
    validate_in_range(value, min_value=0, max_value=100, name=name)


def validate_positive(value: Union[int, float], name: str = "value") -> None:
    """
    验证值为正数
    
    Args:
        value: 要验证的值
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值不是正数
    """
    validate_type(value, (int, float), name)
    if value <= 0:
        raise ValueError(f"{name} 必须是正数，实际值: {value}")


def validate_non_negative(value: Union[int, float], name: str = "value") -> None:
    """
    验证值为非负数
    
    Args:
        value: 要验证的值
        name: 值的名称（用于错误消息）
    
    Raises:
        ValueError: 如果值是负数
    """
    validate_type(value, (int, float), name)
    if value < 0:
        raise ValueError(f"{name} 必须是非负数，实际值: {value}")
