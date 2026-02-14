#!/usr/bin/env python3
# -*- coding: utf-8 -*-

__author__ = 'joe '
__date__ = '2023/3/13 '

from .signals import (
    calculate_atr,
    ma_signal,
    ma_signal_fast_slow,
    rsi_signal,
    macd_signal,
    engulfing_signal,
    hammer_signal,
    doji_reversal_signal,
    double_trouble_signal,
    platform_breakthrough_signal,
    ma_trend_signal,
    add_all_signals,
    add_all_signals_chart_aligned,
    add_basic_signals,
    chen_xiaoqun_signal,
)
from .momentum_three_line_signals import (
    vip_retracement_signal,
    momentum_three_line_sell_signal,
    add_momentum_three_line_signals,
)
from .multi_signal_backtest import (
    multi_signal_backtest,
    get_signal_points,
    STRATEGY_BASIC,
    STRATEGY_MOMENTUM_THREE_LINE,
    STRATEGY_CHEN_XIAOQUN,
)

__all__ = [
    'calculate_atr',
    'ma_signal',
    'ma_signal_fast_slow',
    'rsi_signal',
    'macd_signal',
    'engulfing_signal',
    'hammer_signal',
    'doji_reversal_signal',
    'double_trouble_signal',
    'platform_breakthrough_signal',
    'ma_trend_signal',
    'add_all_signals',
    'add_all_signals_chart_aligned',
    'add_basic_signals',
    'chen_xiaoqun_signal',
    'vip_retracement_signal',
    'momentum_three_line_sell_signal',
    'add_momentum_three_line_signals',
    'multi_signal_backtest',
    'get_signal_points',
    'STRATEGY_BASIC',
    'STRATEGY_MOMENTUM_THREE_LINE',
    'STRATEGY_CHEN_XIAOQUN',
]
