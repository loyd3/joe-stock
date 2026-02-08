#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动量三线买卖策略信号
VIP 分批买 + 动量三线卖出 的组合策略，命名为「动量三线买卖」。
"""

import pandas as pd

from .signals import _ensure_ohlc


def vip_retracement_signal(df: pd.DataFrame,
                           ma7_period: int = 7, ma13_period: int = 13, ma40_period: int = 40,
                           retrace_tolerance: float = 0.05) -> pd.DataFrame:
    """
    【动量三线买卖 - 买入】VIP 分批买策略：7/13/40 均线系统，回踩7日线买入。
    放宽判定：大致在相应位置即可（提高 retrace_tolerance）。
    - 买点1：金叉当日或近期，价格在40日线附近或上方
    - 买点2（权重最高）：金叉后首次回踩7日线附近
    - 买点3：再次回踩7日线附近
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    low = df['Low']
    ma7 = c.rolling(window=ma7_period).mean()
    ma13 = c.rolling(window=ma13_period).mean()
    ma40 = c.rolling(window=ma40_period).mean()
    df['vip_retracement_signal'] = 0

    golden_cross = (ma7 > ma13) & (ma7.shift(1) <= ma13.shift(1))
    # 回踩7日线（放宽）：价格在7日线附近即可，低点或收盘触及均可
    near_ma7 = (c >= ma7 * (1 - retrace_tolerance)) & (c <= ma7 * (1 + retrace_tolerance * 1.5))
    touch_ma7 = (low <= ma7 * (1 + retrace_tolerance)) | near_ma7
    retrace = (
        touch_ma7 &
        (c > ma40 * (1 - retrace_tolerance)) &  # 大致在40日线上方
        (ma7 > ma13)
    )
    group_id = golden_cross.cumsum()
    retrace_num = retrace.astype(int).groupby(group_id).cumsum()

    # 买点1：金叉当日或金叉后价格站上40日线附近
    buy1 = golden_cross & (c > ma40 * (1 - retrace_tolerance))
    # 买点2/3：回踩7日线附近
    buy2 = retrace & (retrace_num == 1)
    buy3 = retrace & (retrace_num == 2)

    df.loc[buy1, 'vip_retracement_signal'] = 1
    df.loc[buy2, 'vip_retracement_signal'] = 2   # 买点2权重最高
    df.loc[buy3, 'vip_retracement_signal'] = 1
    # 购买周期标识：买点1/2/3，用于图表清晰展示
    df['vip_buy_point'] = 0
    df.loc[buy1, 'vip_buy_point'] = 1
    df.loc[buy2, 'vip_buy_point'] = 2
    df.loc[buy3, 'vip_buy_point'] = 3
    return df


def momentum_three_line_sell_signal(df: pd.DataFrame,
                                    ma7_period: int = 7, ma13_period: int = 13,
                                    ma40_period: int = 40,
                                    sell_tolerance: float = 0.03) -> pd.DataFrame:
    """
    【动量三线买卖 - 卖出】动量三线卖出体系：分步骤卖出，最大限度保留利润又不放跑牛股。
    放宽判定：大致在相应位置即可。
    - 步骤1：7/13均线死叉 → 预防性卖出
    - 步骤2：跌破13日均线附近
    - 步骤3：跌破通道中线附近
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ma7 = c.rolling(window=ma7_period).mean()
    ma13 = c.rolling(window=ma13_period).mean()
    ma40 = c.rolling(window=ma40_period).mean()
    channel_mid = (ma13 + ma40) / 2
    df['momentum_sell_signal'] = 0

    death_cross = (ma7 < ma13) & (ma7.shift(1) >= ma13.shift(1))
    # 步骤1：死叉
    step1 = death_cross
    # 步骤2：收盘跌破13日线附近（放宽：允许在均线下方 3% 内）
    step2 = c < ma13 * (1 + sell_tolerance)
    # 步骤3：跌破通道中线附近
    step3 = c < channel_mid * (1 + sell_tolerance)

    # 按严重程度赋值，步骤3 > 步骤2 > 步骤1
    df.loc[step1 & ~step2, 'momentum_sell_signal'] = -1
    df.loc[step2 & ~step3, 'momentum_sell_signal'] = -2
    df.loc[step3, 'momentum_sell_signal'] = -3
    return df


def apply_cycle_logic(df: pd.DataFrame) -> pd.DataFrame:
    """
    卖点首次出现标记、买点序号（卖3 后买点从 1 重计）。不输出周期编号。
    """
    if 'vip_retracement_signal' not in df.columns or 'momentum_sell_signal' not in df.columns:
        return df
    df = df.copy()
    raw_buy = df.get('vip_buy_point', pd.Series(0, index=df.index))
    raw_sell = df.get('momentum_sell_signal', pd.Series(0, index=df.index))

    cycle_ended = True
    buy_count_in_cycle = 0
    seen_sell1 = seen_sell2 = seen_sell3 = False
    new_buy_point = pd.Series(0, index=df.index)
    new_sell_step = pd.Series(0, index=df.index)

    for i in range(len(df)):
        vb = int(raw_buy.iloc[i] or 0)
        vs = int(raw_sell.iloc[i] or 0)
        sell_val = abs(vs) if vs < 0 else 0

        if sell_val >= 1:
            if sell_val == 1 and not seen_sell1:
                new_sell_step.iloc[i] = 1
                seen_sell1 = True
            elif sell_val == 2 and not seen_sell2:
                new_sell_step.iloc[i] = 2
                seen_sell2 = True
            elif sell_val == 3:
                if not seen_sell3:
                    new_sell_step.iloc[i] = 3
                    seen_sell3 = True
                cycle_ended = True
                buy_count_in_cycle = 0
                seen_sell1 = seen_sell2 = seen_sell3 = False

        if vb >= 1:
            if cycle_ended:
                buy_count_in_cycle = 0
                cycle_ended = False
            buy_count_in_cycle += 1
            if buy_count_in_cycle == 1:
                new_buy_point.iloc[i] = 1
            elif buy_count_in_cycle == 2:
                new_buy_point.iloc[i] = 2
            elif buy_count_in_cycle == 3:
                new_buy_point.iloc[i] = 3

    df['vip_buy_point'] = new_buy_point
    df['momentum_sell_step'] = new_sell_step
    return df


def add_momentum_three_line_signals(df: pd.DataFrame,
                                    ma7_period: int = 7, ma13_period: int = 13,
                                    ma40_period: int = 40,
                                    retrace_tolerance: float = 0.02) -> pd.DataFrame:
    """
    叠加动量三线买卖 signals：VIP 分批买 + 动量三线卖出。
    """
    df = vip_retracement_signal(df, ma7_period, ma13_period, ma40_period, retrace_tolerance)
    df = momentum_three_line_sell_signal(df, ma7_period, ma13_period, ma40_period)
    df = apply_cycle_logic(df)
    return df
