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


def kdj_signal(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
    """
    KDJ 指标信号。
    1=K线向上穿过D线（金叉）且 D < 20；-1=K线向下穿过D线（死叉）且 D > 80。
    """
    df = _ensure_ohlc(df)
    low_list = df['Low'].rolling(window=n).min()
    high_list = df['High'].rolling(window=n).max()
    rsv = (df['Close'] - low_list) / (high_list - low_list) * 100
    df['K'] = rsv.ewm(com=m1 - 1, adjust=False).mean()
    df['D'] = df['K'].ewm(com=m2 - 1, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    
    df['kdj_signal'] = 0
    golden = (df['K'] > df['D']) & (df['K'].shift(1) <= df['D'].shift(1)) & (df['D'] < 30)
    death = (df['K'] < df['D']) & (df['K'].shift(1) >= df['D'].shift(1)) & (df['D'] > 70)
    df.loc[golden, 'kdj_signal'] = 1
    df.loc[death, 'kdj_signal'] = -1
    return df


def bollinger_signal(df: pd.DataFrame, n: int = 20, k: float = 2.0) -> pd.DataFrame:
    """
    布林带信号。
    1=收盘价由下向上穿过下轨；-1=收盘价由上向下穿过上轨。
    """
    df = _ensure_ohlc(df)
    ma = df['Close'].rolling(window=n).mean()
    std = df['Close'].rolling(window=n).std()
    df['BB_upper'] = ma + k * std
    df['BB_lower'] = ma - k * std
    
    df['bb_signal'] = 0
    buy = (df['Close'] > df['BB_lower']) & (df['Close'].shift(1) <= df['BB_lower'].shift(1))
    sell = (df['Close'] < df['BB_upper']) & (df['Close'].shift(1) >= df['BB_upper'].shift(1))
    df.loc[buy, 'bb_signal'] = 1
    df.loc[sell, 'bb_signal'] = -1
    return df


def volume_signal(df: pd.DataFrame, n: int = 5, multiplier: float = 2.0) -> pd.DataFrame:
    """
    成交量异常放大信号。
    1=今日成交量 > 过去n日平均成交量的 multiplier 倍 且收阳线。
    -1=今日成交量 > 过去n日平均成交量的 multiplier 倍 且收阴线。
    """
    vol_col = 'volume' if 'volume' in df.columns else ('Volume' if 'Volume' in df.columns else None)
    if not vol_col:
        return df
    
    df = _ensure_ohlc(df)
    ma_vol = df[vol_col].rolling(window=n).mean().shift(1)
    df['vol_signal'] = 0
    unusual_vol = df[vol_col] > (ma_vol * multiplier)
    df.loc[unusual_vol & (df['Close'] > df['Open']), 'vol_signal'] = 1
    df.loc[unusual_vol & (df['Close'] < df['Open']), 'vol_signal'] = -1
    return df


def morning_evening_star_signal(df: pd.DataFrame) -> pd.DataFrame:
    """
    早晨之星/黄昏之星形态。
    早晨之星=1，黄昏之星=-1。
    """
    df = _ensure_ohlc(df)
    df['star_signal'] = 0
    o, c = df['Open'], df['Close']
    o1, c1 = o.shift(2), c.shift(2)
    o2, c2 = o.shift(1), c.shift(1)
    
    # 早晨之星：第一根长阴，第二根小实体跳空，第三根长阳回升
    body = (c - o).abs()
    body1 = (c1 - o1).abs()
    body2 = (c2 - o2).abs()
    
    morning_star = (
        (c1 < o1) & (body1 > body.rolling(10).mean()) &  # 第一根长阴
        (body2 < body1 * 0.3) & (np.maximum(o2, c2) < np.minimum(o1, c1)) & # 第二根小实体且跳空
        (c > o) & (c > (o1 + c1) / 2) # 第三根收阳且回升至第一根实体一半以上
    )
    
    # 黄昏之星：第一根长阳，第二根小实体跳空，第三根长阴回落
    evening_star = (
        (c1 > o1) & (body1 > body.rolling(10).mean()) & # 第一根长阳
        (body2 < body1 * 0.3) & (np.minimum(o2, c2) > np.maximum(o1, c1)) & # 第二根小实体且跳空
        (c < o) & (c < (o1 + c1) / 2) # 第三根收阴且回落至第一根实体一半以上
    )
    
    df.loc[morning_star, 'star_signal'] = 1
    df.loc[evening_star, 'star_signal'] = -1
    return df


def soldiers_crows_signal(df: pd.DataFrame) -> pd.DataFrame:
    """
    红三兵/三只乌鸦。
    红三兵=1，三只乌鸦=-1。
    """
    df = _ensure_ohlc(df)
    df['soldiers_crows_signal'] = 0
    o, c = df['Open'], df['Close']
    o1, c1 = o.shift(1), c.shift(1)
    o2, c2 = o.shift(2), c.shift(2)
    
    # 红三兵：连续三根阳线，且每日收盘价递增
    red_soldiers = (c > o) & (c1 > o1) & (c2 > o2) & (c > c1) & (c1 > c2) & (o > o1) & (o1 > o2)
    
    # 三只乌鸦：连续三根阴线，且每日收盘价递减
    black_crows = (c < o) & (c1 < o1) & (c2 < o2) & (c < c1) & (c1 < c2) & (o < o1) & (o1 < o2)
    
    df.loc[red_soldiers, 'soldiers_crows_signal'] = 1
    df.loc[black_crows, 'soldiers_crows_signal'] = -1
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


def add_all_signals_chart_aligned(df: pd.DataFrame) -> pd.DataFrame:
    """
    与 K 线图上的 getBuySellSignals 保持基础一致，并增加了丰富的形态识别。
    包含：MA5/10 + MA20/60、RSI 30/70、MACD、吞没、锤子、十字星、
    KDJ、布林带、早晨/黄昏之星、红三兵/三只乌鸦。
    """
    df = ma_signal_fast_slow(df)
    df = rsi_signal(df, period=14, overbought=70, oversold=30)
    df = macd_signal(df, fast=12, slow=26, signal_period=9)
    df = engulfing_signal(df)
    df = hammer_signal(df, body_ratio=0.3, ma_period=20)
    df = doji_reversal_signal(df, body_threshold=0.01, ma_period=20)
    df = kdj_signal(df)
    df = bollinger_signal(df)
    df = morning_evening_star_signal(df)
    df = soldiers_crows_signal(df)
    df = volume_signal(df)
    return df


def add_basic_signals(df: pd.DataFrame,
                      platform_ma_period: int = 60) -> pd.DataFrame:
    """
    基本信号：6 类基础信号 + 中长期信号（平台突破、均线趋势）。
    不含 VIP 分批买 与 动量三线卖出。
    """
    df = add_all_signals_chart_aligned(df)
    df = platform_breakthrough_signal(df, ma_period=platform_ma_period)
    df = ma_trend_signal(df, ma5_period=5, ma10_period=10, ma20_period=20, ma60_period=60)
    return df


def add_all_signals(df: pd.DataFrame,
                    ma_short: int = 20, ma_long: int = 60,
                    rsi_period: int = 14, rsi_overbought: float = 70, rsi_oversold: float = 30,
                    atr_period: int = 10, atr_mult: float = 2.0,
                    relaxed: bool = False,
                    use_strategy_signals: bool = True) -> pd.DataFrame:
    """
    在 DataFrame 上依次添加各类信号列。
    relaxed=True 时使用更易触发的参数。
    """
    if relaxed:
        ma_short, ma_long = 5, 20
        rsi_oversold, rsi_overbought = 40, 60
        atr_mult = 1.5
    
    df = ma_signal(df, short=ma_short, long_period=ma_long)
    df = rsi_signal(df, period=rsi_period, overbought=rsi_overbought, oversold=rsi_oversold)
    df = engulfing_signal(df)
    df = double_trouble_signal(df, atr_period=atr_period, atr_mult=atr_mult)
    df = kdj_signal(df)
    df = bollinger_signal(df)
    df = morning_evening_star_signal(df)
    df = soldiers_crows_signal(df)
    df = volume_signal(df)
    
    if use_strategy_signals:
        df = platform_breakthrough_signal(df, ma_period=60)
        df = ma_trend_signal(df, ma5_period=5, ma10_period=10, ma20_period=20, ma60_period=60)
    return df


def _compute_rsi_if_missing(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """若 df 无 RSI 列则用收盘价计算 RSI，供陈小群等信号使用。"""
    if 'RSI' in df.columns and df['RSI'].notna().any():
        return df['RSI'].reindex(df.index).fillna(50.0)
    delta = df['Close'].diff(1)
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = np.where(avg_loss != 0, avg_gain / avg_loss, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return pd.Series(np.where(np.isfinite(rsi), rsi, 50.0), index=df.index)


def chen_xiaoqun_signal(df: pd.DataFrame, lookback: int = 10) -> pd.DataFrame:
    """
    陈小群龙头战法买卖信号（基于情绪龙头理论）- 优化版 v2

    优化目标：提高龙头辨识度、降低假买（危险度）、减少卖飞。
    买：增加趋势与 RSI 过滤（非涨停买需 MA5>MA10、站上 MA20、RSI 不追高）。
    卖：增加确认条件与 RSI 过滤（RSI 超卖时不卖，减少卖飞）。

    买入：强势涨停 / 回踩（lookback 内有过涨停）/ 二次启动 / 突破（真突破+1.5亿）。
    卖出：高位炸板（当日跌幅>2%）/ 破位（跌幅>3%或两日破MA10）/ 情绪转弱（跌幅>2%）/ 死叉（RSI>=35）/ 大跌。
    """
    df = _ensure_ohlc(df)

    # 确保必要的列存在
    vol_col = 'volume' if 'volume' in df.columns else ('Volume' if 'Volume' in df.columns else None)

    # 尝试多种涨跌幅列名
    pchange_col = None
    for col_name in ['p_change', 'pct_chg', 'change_pct', 'pct_change']:
        if col_name in df.columns:
            pchange_col = col_name
            break

    # 如果没有涨跌幅列，尝试计算
    if pchange_col is None:
        if 'Close' in df.columns:
            df['p_change'] = df['Close'].pct_change() * 100
            pchange_col = 'p_change'
            logger.info("陈小群信号：自动计算涨跌幅")
        else:
            logger.warning("陈小群信号：无法获取或计算涨跌幅数据")
            df['chen_xq_buy_signal'] = 0
            df['chen_xq_sell_signal'] = 0
            return df

    if not vol_col:
        logger.warning("陈小群信号：缺少成交量数据")
        df['chen_xq_buy_signal'] = 0
        df['chen_xq_sell_signal'] = 0
        return df

    amount_col = 'amount' if 'amount' in df.columns else None

    # 计算均线
    c = df['Close']
    ma5 = c.rolling(window=5).mean()
    ma10 = c.rolling(window=10).mean()
    ma20 = c.rolling(window=20).mean()

    # 计算成交量均线
    vol_ma5 = df[vol_col].rolling(window=5).mean()
    vol_ma10 = df[vol_col].rolling(window=10).mean()

    # 计算成交额（如果没有amount列，用close*volume估算）
    if amount_col:
        amount = df[amount_col]
    else:
        amount = df['Close'] * df[vol_col]

    # RSI（用于不追高、不杀跌）
    rsi = _compute_rsi_if_missing(df)

    # 初始化信号列
    df['chen_xq_buy_signal'] = 0
    df['chen_xq_sell_signal'] = 0

    # 识别涨停（放宽到9%，包含接近涨停的情况）
    is_limit_up = df[pchange_col] >= 9.0

    # 计算最近N天的涨停次数
    limit_up_count = is_limit_up.rolling(window=lookback).sum()

    # 计算连板高度（当前连续涨停天数）
    consecutive_limit_up = pd.Series(0, index=df.index)
    for i in range(1, len(df)):
        if is_limit_up.iloc[i]:
            consecutive_limit_up.iloc[i] = consecutive_limit_up.iloc[i-1] + 1
        else:
            consecutive_limit_up.iloc[i] = 0

    # === 买入信号（龙头战法优化：趋势+RSI 过滤，降低危险度）===

    # 1. 强势涨停：核心龙头信号，不做趋势过滤
    strong_limit_up = (
        is_limit_up
        & (amount >= 100000000)
        & (c >= ma5 * 0.98)
    )

    # 2. 回踩买点：要求 lookback 内有过涨停（真龙头回踩）+ 上升趋势 + RSI 不追高
    pullback_buy = (
        (limit_up_count.shift(1) >= 1)  # 近期有过涨停
        & (~is_limit_up)
        & (c >= ma10 * 0.95)
        & (c <= ma5 * 1.02)
        & (df[vol_col] >= vol_ma5 * 0.5)
        & (df[pchange_col] > -5)
        & (ma5 > ma10)  # 短期上升趋势
        & (c >= ma20 * 0.98)  # 在 MA20 上方或附近
        & (rsi <= 65)  # 不追高
    )

    # 3. 二次启动：前日大涨未涨停 + 今日站上 MA5 放量 + 趋势与 RSI 合格
    prev_strong = (
        (df[pchange_col].shift(1) >= 5) & (df[pchange_col].shift(1) < 9.5)
    )
    second_start = (
        prev_strong
        & (c > ma5)
        & (df[pchange_col] > 2)
        & (df[vol_col] > vol_ma10 * 1.0)
        & (amount >= 100000000)
        & (ma5 > ma10)
        & (c >= ma20 * 0.98)
        & (rsi <= 65)
    )

    # 4. 突破买点：真突破（昨日收盘在 5 日高之下）+ 提高成交额与量能
    high_5d = df['High'].rolling(window=5).max().shift(1)
    breakthrough = (
        (df['High'] > high_5d)
        & (c.shift(1) < high_5d * 0.998)  # 昨日收盘在 5 日高之下，今日真突破
        & (c > ma5)
        & (c > ma10)
        & (df[pchange_col] >= 3)
        & (df[pchange_col] < 9.5)
        & (df[vol_col] > vol_ma10 * 1.2)
        & (amount >= 150000000)  # 1.5 亿，提高龙头门槛
        & (ma5 > ma10)
        & (c >= ma20 * 0.98)
        & (rsi <= 65)
    )

    buy_signal = strong_limit_up | pullback_buy | second_start | breakthrough
    df.loc[buy_signal, 'chen_xq_buy_signal'] = 1
    # 非涨停买时 RSI 超买则取消
    df.loc[(df['chen_xq_buy_signal'] == 1) & (~strong_limit_up) & (rsi > 65), 'chen_xq_buy_signal'] = 0

    # === 卖出信号（增加确认、减少卖飞）===

    # 1. 高位炸板：连板后炸板且当日明显下跌（跌幅>2% 确认非假摔）
    high_failed_limit = (
        (consecutive_limit_up.shift(1) >= 2)
        & (df[pchange_col] < 9.0)
        & (c < df['Open'])
        & (c < ma5 * 0.98)
        & (df[pchange_col] < -2)  # 当日跌幅>2%，确认炸板
    )

    # 2. 破位卖出：跌破 MA10 且（放量或跌幅>3%），或连续两日收在 MA10 下
    breakdown_sell = (
        (c < ma10 * 0.98)
        & (
            ((c.shift(1) >= ma10 * 0.98) & ((df[vol_col] > vol_ma10 * 1.3) | (df[pchange_col] < -3)))
            | (c.shift(1) < ma10 * 0.98)  # 连续两日在 MA10 下
        )
    )

    # 3. 情绪转弱：连续阴线 + 跌破 MA5 + 当日跌幅>2%
    weak_sentiment = (
        (c < df['Open'])
        & (c.shift(1) < df['Open'].shift(1))
        & (c < ma5 * 0.98)
        & (df[pchange_col] < -2)
    )

    # 4. 均线死叉 + 价格跌破 MA10（RSI 超卖时不卖，减少卖飞）
    ma_death_cross = (
        (ma5 < ma10)
        & (ma5.shift(1) >= ma10.shift(1))
        & (c < ma10 * 0.98)
        & (rsi >= 35)
    )

    # 5. 大幅下跌
    sharp_drop = (df[pchange_col] < -6) & (c < ma5)

    sell_signal = high_failed_limit | breakdown_sell | weak_sentiment | ma_death_cross | sharp_drop
    df.loc[sell_signal, 'chen_xq_sell_signal'] = -1
    # RSI 超卖时不卖
    df.loc[(df['chen_xq_sell_signal'] == -1) & (rsi < 35), 'chen_xq_sell_signal'] = 0

    # 统计信号数量（用于调试）
    buy_count = (df['chen_xq_buy_signal'] == 1).sum()
    sell_count = (df['chen_xq_sell_signal'] == -1).sum()
    if buy_count > 0 or sell_count > 0:
        logger.info(f"陈小群信号统计：买入信号 {buy_count} 个，卖出信号 {sell_count} 个")

    return df
