#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动量三线买卖策略信号
VIP 分批买 + 动量三线卖出 的组合策略，命名为「动量三线买卖」。
"""

from typing import Optional
import pandas as pd

from .signals import _ensure_ohlc


def vip_retracement_signal(df: pd.DataFrame,
                           ma7_period: int = 7, ma13_period: int = 13, ma40_period: int = 40,
                           retrace_tolerance: float = 0.05) -> pd.DataFrame:
    """
    【动量三线买卖 - 买入】VIP 分批买策略：7/13/40 均线系统，回踩7日线买入。优化版。
    - 买点1：金叉当日且价格在40日线附近或上方，且 MA13>MA40 或 MA13 向上（减少下跌中假金叉）。
    - 买点2/3：金叉后回踩7日线附近，且回踩日非大跌（跌幅>-3%）、趋势多头。
    """
    df = _ensure_ohlc(df)
    c = df['Close']
    low = df['Low']
    ma7 = c.rolling(window=ma7_period).mean()
    ma13 = c.rolling(window=ma13_period).mean()
    ma40 = c.rolling(window=ma40_period).mean()
    df['vip_retracement_signal'] = 0

    ma13_up = ma13 > ma13.shift(1)
    trend_ok = (ma13 > ma40) | ma13_up

    golden_cross = (ma7 > ma13) & (ma7.shift(1) <= ma13.shift(1))
    near_ma7 = (c >= ma7 * (1 - retrace_tolerance)) & (c <= ma7 * (1 + retrace_tolerance * 1.5))
    touch_ma7 = (low <= ma7 * (1 + retrace_tolerance)) | near_ma7
    retrace = (
        touch_ma7
        & (c > ma40 * (1 - retrace_tolerance))
        & (ma7 > ma13)
        & trend_ok
    )
    pct_chg = c.pct_change() * 100
    not_big_down = (pct_chg > -3.0) | (pct_chg.isna())
    retrace = retrace & not_big_down

    group_id = golden_cross.cumsum()
    retrace_num = retrace.astype(int).groupby(group_id).cumsum()

    buy1 = golden_cross & (c > ma40 * (1 - retrace_tolerance)) & trend_ok
    buy2 = retrace & (retrace_num == 1)
    buy3 = retrace & (retrace_num == 2)

    df.loc[buy1, 'vip_retracement_signal'] = 1
    df.loc[buy2, 'vip_retracement_signal'] = 2
    df.loc[buy3, 'vip_retracement_signal'] = 1
    df['vip_buy_point'] = 0
    df.loc[buy1, 'vip_buy_point'] = 1
    df.loc[buy2, 'vip_buy_point'] = 2
    df.loc[buy3, 'vip_buy_point'] = 3
    return df


def momentum_three_line_sell_signal(df: pd.DataFrame,
                                   df_30m: Optional[pd.DataFrame] = None,
                                   ma7_period: int = 7, ma13_period: int = 13,
                                   ma40_period: int = 40) -> pd.DataFrame:
    """
    计算动量三线卖出信号（分三步）。优化版：增加确认，减少假破位卖飞。
    1. 第一步：30分钟死叉且日线收盘已低于MA7（已实现）。
    2. 第二步：收盘跌破 MA13，且（昨日已破 MA13 或 当日跌幅>0.5%），确认有效跌破。
    3. 第三步：收盘跌破通道中线，且明显低于（< 中线×0.998）或当日收阴，确认清仓。
    """
    if 'ma7' not in df.columns:
        df['ma7'] = df['Close'].rolling(window=ma7_period).mean()
    if 'ma13' not in df.columns:
        df['ma13'] = df['Close'].rolling(window=ma13_period).mean()
    if 'ma40' not in df.columns:
        df['ma40'] = df['Close'].rolling(window=ma40_period).mean()

    # 通道中线（黑线）
    df['ma_mid_channel'] = (df['ma13'] + df['ma40']) / 2

    df['momentum_sell_signal'] = 0

    # --- 第一步：30分钟 7/13 死叉 ---
    if df_30m is not None and not df_30m.empty:
        # 计算 30 分钟均线
        df_30m = df_30m.copy()
        df_30m['ma7_30m'] = df_30m['close'].rolling(window=7).mean()
        df_30m['ma13_30m'] = df_30m['close'].rolling(window=13).mean()
        df_30m['death_cross_30m'] = (df_30m['ma7_30m'] < df_30m['ma13_30m']) & \
                                    (df_30m['ma7_30m'].shift(1) >= df_30m['ma13_30m'].shift(1))
        
        # 将 30 分钟死叉信号同步到日线
        # 逻辑：如果当日内任一 30 分钟 K 线触发了死叉，则该日触发卖点1
        # 检查 df_30m 是否包含 'date' 字段
        date_col = 'date' if 'date' in df_30m.columns else ('时间' if '时间' in df_30m.columns else None)
        if date_col:
            # 记录日志以便调试
            # logging.info(f"DEBUG: df_30m columns: {df_30m.columns.tolist()}")
            df_30m['date_only'] = pd.to_datetime(df_30m[date_col]).dt.strftime('%Y-%m-%d')
            daily_30m_signal = df_30m.groupby('date_only')['death_cross_30m'].any()
            
            # 映射到日线 df
            # 尝试匹配日线中的日期列名
            df_date_col = 'Date' if 'Date' in df.columns else ('date' if 'date' in df.columns else None)
            if df_date_col:
                # 使用 str[:10] 确保只比较日期部分 (YYYY-MM-DD)
                df['death_cross_30m'] = df[df_date_col].astype(str).str[:10].map(daily_30m_signal).fillna(False)
            else:
                # logging.warning(f"DEBUG: df does not have 'Date' or 'date' column. columns: {df.columns.tolist()}")
                df['death_cross_30m'] = False
        else:
            # logging.warning(f"DEBUG: df_30m does not have 'date' or '时间' column. columns: {df_30m.columns.tolist()}")
            df['death_cross_30m'] = False
        
        # 条件：30分钟死叉 且 日线收盘已低于 MA7 才出 step1（降低卖飞：不因单日死叉就卖，需价格已破7日线）
        close_below_ma7 = df['Close'] < df['ma7']
        step1 = df['death_cross_30m'] & close_below_ma7
    else:
        # 降级：日线级别 7/13 死叉，且收盘已低于 MA7 才出 step1（减少卖飞）
        death_cross_d = (df['ma7'] < df['ma13']) & (df['ma7'].shift(1) >= df['ma13'].shift(1))
        step1 = death_cross_d & (df['Close'] < df['ma7'])

    # --- 第二步：跌破 13 日均线，仅首次确认日或连续第二日跌破时触发 ---
    close_below_ma13 = df['Close'] < df['ma13']
    prev_below_ma13 = df['Close'].shift(1) < df['ma13'].shift(1)
    prev_above_ma13 = df['Close'].shift(1) >= df['ma13'].shift(1)
    two_days_ago_above = df['Close'].shift(2) >= df['ma13'].shift(2)
    pct_chg = df['Close'].pct_change() * 100
    step2 = close_below_ma13 & (
        (prev_above_ma13 & ((df['Close'] < df['Open']) | (pct_chg < -0.5)))  # 昨日在上、今日跌破且收阴或跌>0.5%
        | (prev_below_ma13 & two_days_ago_above)  # 连续第二日在 MA13 下（昨日已破、前日在上）
    )

    # --- 第三步：跌破通道中线，增加确认（明显低于或收阴）---
    below_mid = df['Close'] < df['ma_mid_channel']
    step3 = below_mid & (
        (df['Close'].shift(1) >= df['ma_mid_channel'].shift(1))
        & (
            (df['Close'] < df['ma_mid_channel'] * 0.998)  # 明显低于中线
            | (df['Close'] < df['Open'])  # 或当日收阴
        )
    )

    # 标记信号：卖出步骤 1, 2, 3
    # 注意：为了兼容 apply_cycle_logic，这里仍使用负数标记
    df.loc[step1, 'momentum_sell_signal'] = -1
    df.loc[step2, 'momentum_sell_signal'] = -2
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
                                    df_30m: Optional[pd.DataFrame] = None,
                                    ma7_period: int = 7, ma13_period: int = 13,
                                    ma40_period: int = 40,
                                    retrace_tolerance: float = 0.015) -> pd.DataFrame:
    """
    叠加动量三线买卖 signals：VIP 分批买 + 动量三线卖出。优化版。
    - 买：金叉/回踩均加趋势过滤（MA13>MA40 或 MA13 向上），回踩日非大跌（>-3%）。
    - 卖 step1：30 分钟死叉且日线收盘已破 MA7。
    - 卖 step2：跌破 MA13 且（首次跌破日收阴或跌>0.5%，或连续第二日跌破）才触发。
    - 卖 step3：跌破通道中线且（明显低于中线或收阴）才触发。
    """
    df = vip_retracement_signal(df, ma7_period, ma13_period, ma40_period, retrace_tolerance)
    df = momentum_three_line_sell_signal(df, df_30m, ma7_period, ma13_period, ma40_period)
    df = apply_cycle_logic(df)
    return df
