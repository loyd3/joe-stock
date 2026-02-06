#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
技术指标与K线形态信号函数
用于信号组合回测：MA金叉/死叉、RSI超买超卖、吞没形态、双重麻烦（ATR）；
并融合系统策略（平台突破、均线多头/空头）与选股评分逻辑。
"""

import logging
from typing import Optional

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

# 兼容项目内 OHLC 列名（open_price / new_price）与标准 Open/Close
OHLC_MAP = {
    'Open': ['open_price', 'open', 'Open'],
    'High': ['high_price', 'high', 'High'],
    'Low': ['low_price', 'low', 'Low'],
    'Close': ['new_price', 'close', 'Close', 'close_price'],
}


def _ensure_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    """确保 DataFrame 含有 Open/High/Low/Close 列（复制自兼容列），不修改原列。"""
    out = df.copy()
    for std_name, aliases in OHLC_MAP.items():
        if std_name in out.columns:
            continue
        for alt in aliases:
            if alt in out.columns:
                out[std_name] = out[alt]
                break
        if std_name not in out.columns:
            raise ValueError(f"缺少价格列: 需要 {std_name} 或 {aliases} 之一")
    return out


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """计算 ATR（平均真实波幅），用于止损与双重麻烦模式。"""
    df = _ensure_ohlc(df)
    prev = df['Close'].shift(1)
    tr1 = df['High'] - df['Low']
    tr2 = (df['High'] - prev).abs()
    tr3 = (df['Low'] - prev).abs()
    df['tr'] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['atr'] = df['tr'].rolling(window=period).mean()
    return df


def ma_signal(df: pd.DataFrame, short: int = 20, long_period: int = 60) -> pd.DataFrame:
    """
    移动平均线金叉/死叉信号。
    1=买入（金叉），-1=卖出（死叉），0=观望。
    """
    df = _ensure_ohlc(df)
    df['MA_short'] = df['Close'].rolling(window=short).mean()
    df['MA_long'] = df['Close'].rolling(window=long_period).mean()
    df['ma_signal'] = 0
    golden = (df['MA_short'] > df['MA_long']) & (df['MA_short'].shift(1) <= df['MA_long'].shift(1))
    death = (df['MA_short'] < df['MA_long']) & (df['MA_short'].shift(1) >= df['MA_long'].shift(1))
    df.loc[golden, 'ma_signal'] = 1
    df.loc[death, 'ma_signal'] = -1
    return df


def ma_signal_fast_slow(df: pd.DataFrame) -> pd.DataFrame:
    """
    与图表一致：MA5/MA10 金叉死叉 + MA20/MA60 金叉死叉，两组合并为一列（任一触发即计）。
    ma_fast_signal: 5/10 金叉=1 死叉=-1；ma_slow_signal: 20/60 金叉=1 死叉=-1。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ma5 = c.rolling(window=5).mean()
    ma10 = c.rolling(window=10).mean()
    ma20 = c.rolling(window=20).mean()
    ma60 = c.rolling(window=60).mean()
    df['ma_fast_signal'] = 0
    df['ma_slow_signal'] = 0
    golden_fast = (ma5 > ma10) & (ma5.shift(1) <= ma10.shift(1))
    death_fast = (ma5 < ma10) & (ma5.shift(1) >= ma10.shift(1))
    golden_slow = (ma20 > ma60) & (ma20.shift(1) <= ma60.shift(1))
    death_slow = (ma20 < ma60) & (ma20.shift(1) >= ma60.shift(1))
    df.loc[golden_fast, 'ma_fast_signal'] = 1
    df.loc[death_fast, 'ma_fast_signal'] = -1
    df.loc[golden_slow, 'ma_slow_signal'] = 1
    df.loc[death_slow, 'ma_slow_signal'] = -1
    return df


def rsi_signal(df: pd.DataFrame, period: int = 14,
               overbought: float = 70, oversold: float = 30) -> pd.DataFrame:
    """
    RSI 超买超卖信号。
    1=买入（RSI 从超卖区回升），-1=卖出（RSI 从超买区回落），0=观望。
    """
    df = _ensure_ohlc(df)
    delta = df['Close'].diff(1)
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = np.where(avg_loss != 0, avg_gain / avg_loss, np.nan)
    df['RSI'] = 100 - (100 / (1 + rs))
    df['rsi_signal'] = 0
    buy = (df['RSI'] < oversold) & (df['RSI'].shift(1) >= oversold)
    sell = (df['RSI'] > overbought) & (df['RSI'].shift(1) <= overbought)
    df.loc[buy, 'rsi_signal'] = 1
    df.loc[sell, 'rsi_signal'] = -1
    return df


def macd_signal(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal_period: int = 9) -> pd.DataFrame:
    """
    MACD 金叉/死叉（与图表一致：fast=12, slow=26, signal=9）。
    1=金叉买，-1=死叉卖，0=观望。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ema_fast = c.ewm(span=fast, adjust=False).mean()
    ema_slow = c.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    df['macd_signal'] = 0
    golden = (macd_line > signal_line) & (macd_line.shift(1) <= signal_line.shift(1))
    death = (macd_line < signal_line) & (macd_line.shift(1) >= signal_line.shift(1))
    df.loc[golden, 'macd_signal'] = 1
    df.loc[death, 'macd_signal'] = -1
    return df


def hammer_signal(df: pd.DataFrame, body_ratio: float = 0.3, ma_period: int = 20) -> pd.DataFrame:
    """
    锤子线(买)/上吊线(卖)，与图表一致。
    锤子：小实体、长下影、短上影，且处于下跌趋势(收盘<MA20) → 1；
    上吊：同上形态，处于上涨趋势(收盘>MA20) → -1。
    """
    df = _ensure_ohlc(df)
    o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
    range_ = h - l
    body = (c - o).abs()
    upper_shadow = h - np.maximum(o, c)
    lower_shadow = np.minimum(o, c) - l
    ma20 = c.rolling(window=ma_period).mean().shift(1)
    df['hammer_signal'] = 0
    small_body = (range_ > 0) & (body / range_.replace(0, np.nan) < body_ratio)
    long_lower = (body > 0) & (lower_shadow >= 2 * body)
    short_upper = (body > 0) & (upper_shadow <= body)
    downtrend = c < ma20
    uptrend = c > ma20
    hammer = small_body & long_lower & short_upper & downtrend
    hanging = small_body & long_lower & short_upper & uptrend
    df.loc[hammer, 'hammer_signal'] = 1
    df.loc[hanging, 'hammer_signal'] = -1
    return df


def doji_reversal_signal(df: pd.DataFrame, body_threshold: float = 0.01, ma_period: int = 20) -> pd.DataFrame:
    """
    十字星反转：蜻蜓(买)/墓碑(卖)，与图表一致。
    蜻蜓：实体极小、下影长，下跌趋势 → 1；墓碑：实体极小、上影长，上涨趋势 → -1。
    """
    df = _ensure_ohlc(df)
    o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
    range_ = h - l
    body = (c - o).abs()
    upper_shadow = h - np.maximum(o, c)
    lower_shadow = np.minimum(o, c) - l
    ma20 = c.rolling(window=ma_period).mean().shift(1)
    df['doji_signal'] = 0
    doji = (range_ > 0) & (body / range_.replace(0, np.nan) < body_threshold)
    dragonfly = doji & (np.abs(c - h) < 1e-6) & (body > 0) & (lower_shadow >= 2 * body) & (c < ma20)
    gravestone = doji & (np.abs(c - l) < 1e-6) & (body > 0) & (upper_shadow >= 2 * body) & (c > ma20)
    df.loc[dragonfly, 'doji_signal'] = 1
    df.loc[gravestone, 'doji_signal'] = -1
    return df


def engulfing_signal(df: pd.DataFrame) -> pd.DataFrame:
    """
    吞没形态：看涨吞没=1，看跌吞没=-1，否则 0。
    """
    df = _ensure_ohlc(df)
    df['engulfing_signal'] = 0
    prev_open, prev_close = df['Open'].shift(1), df['Close'].shift(1)
    bullish = (
        (prev_close < prev_open) &
        (df['Close'] > df['Open']) &
        (df['Open'] < prev_close) &
        (df['Close'] > prev_open)
    )
    bearish = (
        (prev_close > prev_open) &
        (df['Close'] < df['Open']) &
        (df['Open'] > prev_close) &
        (df['Close'] < prev_open)
    )
    df.loc[bullish, 'engulfing_signal'] = 1
    df.loc[bearish, 'engulfing_signal'] = -1
    return df


def double_trouble_signal(df: pd.DataFrame, atr_period: int = 10, atr_mult: float = 2.0) -> pd.DataFrame:
    """
    双重麻烦模式：连续两根同向K线，且第二根振幅（High-Low）>= atr_mult*ATR。
    1=看涨，-1=看跌，0=无信号。atr_mult 默认 2.0，放宽可用 1.5。
    """
    df = calculate_atr(df, atr_period)
    df = _ensure_ohlc(df)
    df['dt_signal'] = 0
    atr_shift = df['atr'].shift(1)
    range_curr = df['High'] - df['Low']
    thresh = atr_mult * atr_shift
    bullish = (
        (df['Close'] > df['Open']) &
        (df['Close'].shift(1) > df['Open'].shift(1)) &
        (range_curr >= thresh)
    )
    bearish = (
        (df['Close'] < df['Open']) &
        (df['Close'].shift(1) < df['Open'].shift(1)) &
        (range_curr >= thresh)
    )
    df.loc[bullish, 'dt_signal'] = 1
    df.loc[bearish, 'dt_signal'] = -1
    return df


def platform_breakthrough_signal(df: pd.DataFrame, ma_period: int = 60) -> pd.DataFrame:
    """
    平台突破信号（来自系统策略 breakthrough_platform）。
    当日 开盘 < MA <= 收盘：向上突破 = 1；当日 收盘 < MA 且 前日 收盘 >= MA：向下跌破 = -1。
    """
    df = _ensure_ohlc(df)
    ma = df['Close'].rolling(window=ma_period).mean()
    df['platform_signal'] = 0
    # 向上突破：开盘在MA下、收盘在MA上
    breakthrough = (df['Open'] < ma) & (ma <= df['Close'])
    df.loc[breakthrough, 'platform_signal'] = 1
    # 向下跌破：当日收盘跌破MA且前日收盘在MA上
    breakdown = (df['Close'] < ma) & (df['Close'].shift(1) >= ma.shift(1))
    df.loc[breakdown, 'platform_signal'] = -1
    return df


def ma_trend_signal(df: pd.DataFrame,
                    ma5_period: int = 5, ma10_period: int = 10,
                    ma20_period: int = 20, ma60_period: int = 60) -> pd.DataFrame:
    """
    均线多头/空头趋势信号（对齐选股评分引擎的均线趋势逻辑）。
    多头：MA5 > MA10 > MA20 且 收盘 > MA20，或 MA20 > MA60 且 收盘 > MA60 → 1；
    空头：MA5 < MA10 < MA20 且 收盘 < MA20，或 MA20 < MA60 且 收盘 < MA60 → -1。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ma5 = c.rolling(window=ma5_period).mean()
    ma10 = c.rolling(window=ma10_period).mean()
    ma20 = c.rolling(window=ma20_period).mean()
    ma60 = c.rolling(window=ma60_period).mean()
    df['ma_trend_signal'] = 0
    # 多头：短周期在上且价格在均线之上
    bull = ((ma5 > ma10) & (ma10 > ma20) & (c > ma20)) | ((ma20 > ma60) & (c > ma60))
    bear = ((ma5 < ma10) & (ma10 < ma20) & (c < ma20)) | ((ma20 < ma60) & (c < ma60))
    df.loc[bull & ~bear, 'ma_trend_signal'] = 1
    df.loc[bear & ~bull, 'ma_trend_signal'] = -1
    return df


def vip_retracement_signal(df: pd.DataFrame,
                           ma7_period: int = 7, ma13_period: int = 13, ma40_period: int = 40,
                           retrace_tolerance: float = 0.02) -> pd.DataFrame:
    """
    【VIP观点】分批买策略：7/13/40 均线系统，回踩7日线买入。
    - 买点1：价格站上40日线，7/13金叉后首次入场
    - 买点2（权重最高）：金叉后首次回踩7日线，成功率最高，建议大仓位
    - 买点3：再次回踩7日线加仓
    前两次回踩安全度较高，后续回踩不再加仓。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    low = df['Low']
    ma7 = c.rolling(window=ma7_period).mean()
    ma13 = c.rolling(window=ma13_period).mean()
    ma40 = c.rolling(window=ma40_period).mean()
    df['vip_retracement_signal'] = 0

    golden_cross = (ma7 > ma13) & (ma7.shift(1) <= ma13.shift(1))
    # 回踩7日线：最低价触及7日线附近，收盘在7日线附近或之上，价格在40日线上方
    retrace = (
        (low <= ma7 * (1 + retrace_tolerance)) &
        (c >= ma7 * (1 - retrace_tolerance)) &
        (c > ma40) &
        (ma7 > ma13)  # 三线已形成（金叉后）
    )
    # 按金叉分组，统计每组内回踩次数（cumsum 在回踩日递增：1,2,3...）
    group_id = golden_cross.cumsum()
    retrace_num = retrace.astype(int).groupby(group_id).cumsum()

    # 买点1：金叉当日，价格在40日线上方
    buy1 = golden_cross & (c > ma40)
    # 买点2：首次回踩7日线（权重最高）
    buy2 = retrace & (retrace_num == 1)
    # 买点3：第二次回踩7日线
    buy3 = retrace & (retrace_num == 2)

    df.loc[buy1, 'vip_retracement_signal'] = 1
    df.loc[buy2, 'vip_retracement_signal'] = 2   # 买点2权重最高
    df.loc[buy3, 'vip_retracement_signal'] = 1
    return df


def momentum_three_line_sell_signal(df: pd.DataFrame,
                                    ma7_period: int = 7, ma13_period: int = 13,
                                    ma40_period: int = 40) -> pd.DataFrame:
    """
    【动量三线卖出体系】分步骤卖出，最大限度保留利润又不放跑牛股。
    - 步骤1：7/13均线死叉（日线级别，30分钟死叉的近似）→ 预防性卖出部分
    - 步骤2：跌破13日均线 → 回抽时再卖出一部分
    - 步骤3：跌破13日线与40日线通道的二分之一（黑线）→ 清仓
    步骤3权重最高（-3），步骤2次之（-2），步骤1（-1）。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    ma7 = c.rolling(window=ma7_period).mean()
    ma13 = c.rolling(window=ma13_period).mean()
    ma40 = c.rolling(window=ma40_period).mean()
    channel_mid = (ma13 + ma40) / 2  # 13日线与40日线通道的二分之一
    df['momentum_sell_signal'] = 0

    death_cross = (ma7 < ma13) & (ma7.shift(1) >= ma13.shift(1))
    # 步骤1：死叉
    step1 = death_cross
    # 步骤2：收盘跌破13日线
    step2 = c < ma13
    # 步骤3：跌破通道中线（清仓信号，最强）
    step3 = c < channel_mid

    # 按严重程度赋值，步骤3 > 步骤2 > 步骤1
    df.loc[step1 & ~step2, 'momentum_sell_signal'] = -1
    df.loc[step2 & ~step3, 'momentum_sell_signal'] = -2
    df.loc[step3, 'momentum_sell_signal'] = -3
    return df


def add_all_signals_chart_aligned(df: pd.DataFrame) -> pd.DataFrame:
    """
    与 K 线图上的 getBuySellSignals 完全一致：MA5/10 + MA20/60、RSI 30/70、
    MACD 金叉死叉、吞没、锤子/上吊、十字星反转。用于信号回测与图表显示同一套逻辑。
    """
    df = ma_signal_fast_slow(df)
    df = rsi_signal(df, period=14, overbought=70, oversold=30)
    df = macd_signal(df, fast=12, slow=26, signal_period=9)
    df = engulfing_signal(df)
    df = hammer_signal(df, body_ratio=0.3, ma_period=20)
    df = doji_reversal_signal(df, body_threshold=0.01, ma_period=20)
    return df


def add_all_signals(df: pd.DataFrame,
                    ma_short: int = 20, ma_long: int = 60,
                    rsi_period: int = 14, rsi_overbought: float = 70, rsi_oversold: float = 30,
                    atr_period: int = 10, atr_mult: float = 2.0,
                    relaxed: bool = False,
                    use_strategy_signals: bool = True) -> pd.DataFrame:
    """
    在 DataFrame 上依次添加 MA、RSI、吞没、双重麻烦 信号列（原地计算，返回 df）。
    relaxed=True 时使用更易触发的参数（短周期 MA、放宽 RSI 区间、降低 ATR 倍数），便于回测产生交易。
    use_strategy_signals=True 时叠加系统策略与选股逻辑：平台突破、均线多头/空头趋势。
    """
    if relaxed:
        ma_short, ma_long = 5, 20
        rsi_oversold, rsi_overbought = 40, 60
        atr_mult = 1.5
    df = ma_signal(df, short=ma_short, long_period=ma_long)
    df = rsi_signal(df, period=rsi_period, overbought=rsi_overbought, oversold=rsi_oversold)
    df = engulfing_signal(df)
    df = double_trouble_signal(df, atr_period=atr_period, atr_mult=atr_mult)
    if use_strategy_signals:
        df = platform_breakthrough_signal(df, ma_period=60)
        df = ma_trend_signal(df, ma5_period=5, ma10_period=10, ma20_period=20, ma60_period=60)
    return df
