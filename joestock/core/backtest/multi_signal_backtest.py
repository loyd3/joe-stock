#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多信号组合回测核心模块：
1. 信号融合：整合基础技术指标 (MA/RSI/MACD)、K线形态识别、中长期信号 (平台突破/均线趋势) 以及 AI 建议。
2. 策略调度：支持基础模式 (Basic) 和动量三线模式 (Momentum Three Line)，后者支持 30 分钟线精细化卖出。
3. 智能过滤：基于 MA20 趋势、RSI 超买超卖以及 K 线形态冲突（如看跌形态日不买入）进行信号过滤。
4. 仓位管理：基于 ATR 波动率和信号强度动态计算建议仓位，支持核心买点 (VIP 买点2) 的大仓位配置。
5. 性能评估：计算胜率、盈亏比、总收益、最大回撤及信号构成明细，为策略优化提供数据支持。
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any

import pandas as pd
import numpy as np

from .signals import (
    add_basic_signals,
    calculate_atr,
    _ensure_ohlc,
    chen_xiaoqun_signal,
)
from .momentum_three_line_signals import (
    vip_retracement_signal,
    momentum_three_line_sell_signal,
    add_momentum_three_line_signals,
)
from .ai_signal import get_ai_signal_series, clamp_ai_signal_weight

logger = logging.getLogger(__name__)

# 胜率过滤默认参数（顺势+RSI，提高胜率）
WIN_RATE_RSI_BUY_MAX = 58
WIN_RATE_RSI_SELL_MIN = 42

# 策略模式：basic=基本信号，momentum_three_line=动量三线买卖，chen_xiaoqun=陈小群龙头战法
STRATEGY_BASIC = 'basic'
STRATEGY_MOMENTUM_THREE_LINE = 'momentum_three_line'
STRATEGY_CHEN_XIAOQUN = 'chen_xiaoqun'

# 基本信号（纯技术指标，不含陈小群信号）：6 类基础信号 + 中长期信号（平台突破、均线趋势）
BASIC_SIGNAL_COLS_PURE = [
    'ma_fast_signal', 'ma_slow_signal', 'rsi_signal', 'macd_signal',
    'engulfing_signal', 'hammer_signal', 'doji_signal',
    'platform_signal', 'ma_trend_signal',
]
BASIC_SIGNAL_WEIGHTS_PURE = {col: 1 for col in BASIC_SIGNAL_COLS_PURE}

# 陈小群龙头战法信号（独立测试）
CHEN_XIAOQUN_SIGNAL_COLS = ['chen_xq_buy_signal', 'chen_xq_sell_signal']
CHEN_XIAOQUN_SIGNAL_WEIGHTS = {
    'chen_xq_buy_signal': 3,
    'chen_xq_sell_signal': 3,
}

# 基本信号（含陈小群）：用于动量三线模式
BASIC_SIGNAL_COLS = BASIC_SIGNAL_COLS_PURE + CHEN_XIAOQUN_SIGNAL_COLS
BASIC_SIGNAL_WEIGHTS = {**BASIC_SIGNAL_WEIGHTS_PURE, **CHEN_XIAOQUN_SIGNAL_WEIGHTS}

# 动量三线买卖：基本信号 + VIP 分批买 + 动量三线卖出
MOMENTUM_SIGNAL_COLS = BASIC_SIGNAL_COLS + ['vip_retracement_signal', 'momentum_sell_signal']
MOMENTUM_SIGNAL_WEIGHTS = {
    **BASIC_SIGNAL_WEIGHTS,
    'vip_retracement_signal': 6,   # 为主：VIP 观点回踩7日线，买点2成功率最高
    'momentum_sell_signal': 6,     # 为主：动量三线卖出体系（死叉/破13日线/破通道中线）
}

# K 线形态与买卖融合：看涨形态日不轻易出卖信号，看跌形态日不轻易出买信号（与 scoring_engine 一致）
PATTERN_BULLISH_KEYS = frozenset([
    'three_white_soldiers', 'morning_star', 'morning_doji_star', 'engulfing_pattern', 'abandoned_baby', 'piercing_pattern',
    'hammer', 'inverted_hammer', 'dragonfly_doji', 'three_inside_up_down', 'three_outside_up_down', 'breakaway',
    'belt_hold', 'three_stars_in_the_south', 'ladder_bottom', 'matching_low', 'homing_pigeon', 'concealing_baby_swallow',
    'harami_pattern', 'harami_cross_pattern', 'takuri', 'long_line_candle', 'mat_hold', 'counterattack',
])
PATTERN_BEARISH_KEYS = frozenset([
    'three_black_crows', 'evening_star', 'evening_doji_star', 'dark_cloud_cover', 'three_line_strike',
    'hanging_man', 'shooting_star', 'gravestone_doji', 'tow_crows', 'upside_gap_two_crows', 'identical_three_crows',
    'hikkake_pattern', 'modified_hikkake_pattern', 'in_neck_pattern', 'on_neck_pattern', 'thrusting_pattern',
    'stalled_pattern', 'advance_block', 'high_wave_candle',
])


# AI 建议 -1/0/1 映射到 ±10，与 technical 同量级
AI_SIGNAL_SCALE = 10.0


def _get_signal_config(strategy_mode: str):
    """根据策略模式返回信号列和权重。"""
    if strategy_mode == STRATEGY_MOMENTUM_THREE_LINE:
        return MOMENTUM_SIGNAL_COLS, MOMENTUM_SIGNAL_WEIGHTS
    elif strategy_mode == STRATEGY_CHEN_XIAOQUN:
        return CHEN_XIAOQUN_SIGNAL_COLS, CHEN_XIAOQUN_SIGNAL_WEIGHTS
    elif strategy_mode == STRATEGY_BASIC:
        return BASIC_SIGNAL_COLS_PURE, BASIC_SIGNAL_WEIGHTS_PURE
    # 默认返回基本信号（纯技术指标）
    return BASIC_SIGNAL_COLS_PURE, BASIC_SIGNAL_WEIGHTS_PURE


def _add_pattern_filter(df: pd.DataFrame) -> pd.DataFrame:
    """
    对 OHLC 做 K 线形态识别，写回 pattern_adj：1=当日有看涨形态，-1=看跌形态，0=无。
    用于与买卖信号融合：看跌形态日不给出买信号，看涨形态日不给出卖信号。
    """
    df = _ensure_ohlc(df)
    if len(df) < 3:
        df['pattern_adj'] = 0
        return df
    try:
        import joestock.core.pattern.pattern_recognitions as kpr
        from joestock.core.tablestructure import STOCK_KLINE_PATTERN_DATA
        stock_column = STOCK_KLINE_PATTERN_DATA.get('columns') or {}
        pat_df = pd.DataFrame({
            'date': pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d'),
            'open': df['Open'].astype(float),
            'high': df['High'].astype(float),
            'low': df['Low'].astype(float),
            'close': df['Close'].astype(float),
        }, index=df.index)
        data = kpr.get_pattern_recognitions(pat_df, stock_column, threshold=None)
        if data is None or data.empty:
            df['pattern_adj'] = 0
            return df
        pattern_adj = pd.Series(0, index=df.index)
        for idx in data.index:
            if idx not in df.index:
                continue
            row = data.loc[idx]
            for k in PATTERN_BULLISH_KEYS:
                if k in row and row[k] is not None and row[k] != 0:
                    pattern_adj.loc[idx] = 1
                    break
            if pattern_adj.loc[idx] == 0:
                for k in PATTERN_BEARISH_KEYS:
                    if k in row and row[k] is not None and row[k] != 0:
                        pattern_adj.loc[idx] = -1
                        break
        df['pattern_adj'] = pattern_adj.reindex(df.index).fillna(0)
    except Exception as e:
        logger.debug("形态识别未启用或失败，跳过 pattern_adj: %s", e)
        df['pattern_adj'] = 0
    return df


def _apply_trade_signal_and_filter(
    df: pd.DataFrame,
    signal_threshold: int,
    strategy_mode: str = STRATEGY_MOMENTUM_THREE_LINE,
    use_win_rate_filter: bool = True,
    use_ai_signal: bool = True,
    ai_signal_weight: float = 0.15,
    code: Optional[str] = None,
) -> pd.DataFrame:
    """
    统一：根据 strategy_mode 选择基本信号或动量三线买卖，加权计算 total_signal、trade_signal。
    默认顺势+RSI 过滤。若 use_ai_signal=True，则融入 AI 建议。
    动量三线模式下，VIP 回踩买点不因 MA20 过滤。
    技术形态融合：看跌形态日不给出买信号，看涨形态日不给出卖信号。
    """
    signal_cols, signal_weights = _get_signal_config(strategy_mode)
    for col in signal_cols:
        if col not in df.columns:
            df[col] = 0
    filled = df[signal_cols].fillna(0).astype(float)
    technical_signal = sum(
        filled[col] * signal_weights.get(col, 1) for col in signal_cols
    )
    if use_ai_signal:
        w = clamp_ai_signal_weight(ai_signal_weight)
        ai_series = get_ai_signal_series(df, code=code, use_llm=False)
        ai_scaled = ai_series.reindex(df.index).fillna(0) * AI_SIGNAL_SCALE
        df['total_signal'] = (1.0 - w) * technical_signal + w * ai_scaled
    else:
        df['total_signal'] = technical_signal
    df['trade_signal'] = 0
    df.loc[df['total_signal'] >= signal_threshold, 'trade_signal'] = 1
    df.loc[df['total_signal'] <= -signal_threshold, 'trade_signal'] = -1
    if use_win_rate_filter:
        ma20 = df['Close'].rolling(window=20).mean()
        rsi = df.get('RSI', pd.Series(50.0, index=df.index)).fillna(50.0)
        vip_buy = (df.get('vip_retracement_signal', 0) > 0) if 'vip_retracement_signal' in df.columns else False
        # 动量三线：VIP 回踩买点不因 MA20 过滤（回踩7日线可低于20日线）
        buy_drop = (df['trade_signal'] == 1) & ~vip_buy & ((df['Close'] < ma20) | (rsi > WIN_RATE_RSI_BUY_MAX))
        df.loc[buy_drop, 'trade_signal'] = 0
        sell_drop = (df['trade_signal'] == -1) & ((df['Close'] > ma20) | (rsi < WIN_RATE_RSI_SELL_MIN))
        df.loc[sell_drop, 'trade_signal'] = 0
    # 技术形态融合：看跌形态日（两只乌鸦、三胞胎乌鸦等）不给出                             买信号；看涨形态日（晨星、吞噬等）不给出卖信号
    if 'pattern_adj' in df.columns:
        buy_drop_pat = (df['trade_signal'] == 1) & (df['pattern_adj'] == -1)
        sell_drop_pat = (df['trade_signal'] == -1) & (df['pattern_adj'] == 1)
        df.loc[buy_drop_pat, 'trade_signal'] = 0
        df.loc[sell_drop_pat, 'trade_signal'] = 0
    return df


def _compute_suggested_weight(
    df: pd.DataFrame,
    base_weight: float = 0.2,
    atr_cap_pct: float = 0.2,
    weight_min: float = 0.05,
    weight_max: float = 0.3,
    vip_buy2_weight: float = 0.28,  # 动量三线：买点2 大仓位
) -> pd.Series:
    """
    在有交易信号的 K 线上计算建议仓位权重（买入量建议）。
    基于 ATR 波动率：波动大时减仓；结合信号强度微调。
    动量三线模式下，买点2（回踩7日线首次）按策略给大仓位。
    仅在有 trade_signal 的 bar 上赋值，其余为 0。
    """
    out = pd.Series(0.0, index=df.index)
    signal_mask = (df['trade_signal'] != 0)
    if not signal_mask.any():
        return out
    if 'atr' not in df.columns:
        df = calculate_atr(df, period=14)
    close = df['Close']
    atr = df['atr'].reindex(close.index).fillna(0)
    atr_pct = np.where(close > 0, atr / close, 0)
    vol_factor = 1.0 - 0.5 * np.minimum(atr_pct, atr_cap_pct)
    total_signal = df.get('total_signal', pd.Series(0.0, index=df.index)).fillna(0).abs()
    strength = np.minimum(total_signal / 4.0, 1.0)
    strength_factor = 0.8 + 0.2 * strength

    # 动量三线专用仓位逻辑
    vip_ret = df.get('vip_retracement_signal', pd.Series(0, index=df.index))
    mom_sell = df.get('momentum_sell_signal', pd.Series(0, index=df.index))
    
    # 初始化基础权重和上限
    base = np.full(len(df), base_weight)
    cap = np.full(len(df), weight_max)
    
    # 动量买入点权重
    # 买点1, 3 使用 base_weight
    # 买点2 使用 vip_buy2_weight
    base = np.where(vip_ret == 2, vip_buy2_weight, base)
    cap = np.where(vip_ret == 2, 0.35, cap)
    
    # 动量卖出点权重建议 (反映减仓力度)
    # 卖点1: 建议卖出 1/3 -> 0.33
    # 卖点2: 建议卖出 2/3 -> 0.66
    # 卖点3: 建议清仓 -> 1.0
    sell_step = df.get('momentum_sell_step', pd.Series(0, index=df.index))
    base = np.where(sell_step == 1, 0.33, base)
    base = np.where(sell_step == 2, 0.66, base)
    base = np.where(sell_step == 3, 1.0, base)
    
    # 对于卖出信号，cap 设为 1.0
    cap = np.where(df['trade_signal'] == -1, 1.0, cap)

    w = base * vol_factor * strength_factor
    w = np.clip(w, weight_min, cap)
    out.loc[signal_mask] = w[signal_mask]
    return out


def _entry_weight_series(suggested_weight: pd.Series, position: pd.Series) -> pd.Series:
    """根据建议权重和持仓方向，得到每根 K 线实际使用的仓位（入场时确定的权重延续到平仓）。"""
    entry = suggested_weight.shift(1)
    entry = entry.where(position != 0, np.nan)
    entry = entry.ffill().fillna(0)
    return entry


def _add_signals_by_strategy(df: pd.DataFrame, strategy_mode: str, code: Optional[str] = None) -> pd.DataFrame:
    """按策略模式叠加信号。"""
    df = add_basic_signals(df)

    # 添加陈小群信号（所有策略模式都可用）
    df = chen_xiaoqun_signal(df)

    if strategy_mode == STRATEGY_MOMENTUM_THREE_LINE:
        df_30m = None
        if code:
            try:
                from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
                fetcher = DataFetcherService()
                # 获取 30 分钟 K 线数据，范围与日线一致
                start_date = str(df['Date'].min())[:10]
                end_date = str(df['Date'].max())[:10]
                df_30m = fetcher.get_stock_history(code=code, start_date=start_date, end_date=end_date, period='30')
                if df_30m is not None and not df_30m.empty:
                    logger.info(f"✅ [策略] 成功获取 {code} 的 30 分钟数据用于卖出参考")
            except Exception as e:
                logger.warning(f"⚠️ [策略] 获取 30 分钟数据失败，将降级使用日线信号: {e}")

        df = add_momentum_three_line_signals(df, df_30m=df_30m)

    elif strategy_mode == STRATEGY_CHEN_XIAOQUN:
        # 陈小群模式：主要使用陈小群信号，辅以基本信号
        logger.info(f"✅ [策略] 使用陈小群龙头战法信号")

    return df


def get_signal_points(
    df: Optional[pd.DataFrame] = None,
    code: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    signal_threshold: int = 2,
    strategy_mode: str = STRATEGY_MOMENTUM_THREE_LINE,
    use_fetcher: bool = True,
    use_win_rate_filter: bool = True,
    use_ai_signal: bool = True,
    ai_signal_weight: float = 0.15,
) -> Tuple[list, list]:
    """
    统一信号函数：与回测同一套算法，返回买卖点列表。
    strategy_mode: basic=基本信号，momentum_three_line=动量三线买卖（默认）。
    :return: (buy_points, sell_points)，每点为 dict: date(str), value(float), name(str)
    """
    if df is None:
        if not code or not use_fetcher:
            raise ValueError("未提供 df 时需提供 code 且 use_fetcher=True")
        try:
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
        except ImportError:
            raise ImportError("需要 joestock.core.data_fetcher 以按 code 获取数据")
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365 * 2)).strftime('%Y-%m-%d')
        fetcher = DataFetcherService()
        df = fetcher.get_stock_history(code=code, start_date=start_date, end_date=end_date,
                                       use_cache=True, save_to_db=False)
        if df is None or df.empty:
            return [], []
        df = _prepare_ohlc_df(df)
    else:
        df = _prepare_ohlc_df(df)
        code = code or getattr(df, 'attrs', {}).get('code', '')

    df = _add_signals_by_strategy(df, strategy_mode, code=code)
    df = _add_pattern_filter(df)
    df = _apply_trade_signal_and_filter(
        df, signal_threshold, strategy_mode, use_win_rate_filter,
        use_ai_signal=use_ai_signal,
        ai_signal_weight=clamp_ai_signal_weight(ai_signal_weight),
        code=code,
    )
    if 'atr' not in df.columns:
        df = calculate_atr(df, period=14)
    suggested = _compute_suggested_weight(df)

    buy_points = []
    sell_points = []
    dates = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
    vip_col = df.get('vip_retracement_signal', pd.Series(0, index=df.index))
    buy_point_col = df.get('vip_buy_point', pd.Series(0, index=df.index))
    mom_col = df.get('momentum_sell_signal', pd.Series(0, index=df.index))
    sell_step_col = df.get('momentum_sell_step', pd.Series(0, index=df.index))
    plat_col = df.get('platform_signal', pd.Series(0, index=df.index))
    ma_trend_col = df.get('ma_trend_signal', pd.Series(0, index=df.index))
    chen_xq_buy_col = df.get('chen_xq_buy_signal', pd.Series(0, index=df.index))
    chen_xq_sell_col = df.get('chen_xq_sell_signal', pd.Series(0, index=df.index))

    for i in range(len(df)):
        ts = df['trade_signal'].iloc[i]
        weight = float(suggested.iloc[i]) if suggested.iloc[i] > 0 else None

        # 检查是否有陈小群信号
        has_chen_xq_buy = int(chen_xq_buy_col.iloc[i] or 0) > 0
        has_chen_xq_sell = int(chen_xq_sell_col.iloc[i] or 0) < 0

        if ts == 1:
            is_momentum = int(vip_col.iloc[i] or 0) > 0
            plat_val = int(plat_col.iloc[i] or 0)
            ma_tr_val = int(ma_trend_col.iloc[i] or 0)
            is_medium = not is_momentum and (plat_val > 0 or ma_tr_val > 0)

            # 优先判断陈小群信号
            if has_chen_xq_buy:
                stype = 'chen_xiaoqun'
            elif is_momentum:
                stype = 'momentum'
            elif is_medium:
                stype = 'medium_term'
            else:
                stype = 'basic'

            bp = int(buy_point_col.iloc[i] or 0)
            name = '买'
            buy_points.append({
                'date': str(dates.iloc[i]),
                'value': float(df['Low'].iloc[i]),
                'name': name,
                'suggested_weight': round(weight, 4) if weight is not None else None,
                'signal_type': stype,
                'buy_point': bp if (is_momentum and 1 <= bp <= 3) else None,
            })
        elif ts == -1:
            is_momentum = int(mom_col.iloc[i] or 0) < 0
            plat_val = int(plat_col.iloc[i] or 0)
            ma_tr_val = int(ma_trend_col.iloc[i] or 0)
            is_medium = not is_momentum and (plat_val < 0 or ma_tr_val < 0)

            # 优先判断陈小群信号
            if has_chen_xq_sell:
                stype = 'chen_xiaoqun'
            elif is_momentum:
                stype = 'momentum'
            elif is_medium:
                stype = 'medium_term'
            else:
                stype = 'basic'

            ss = int(sell_step_col.iloc[i] or 0)
            sell_step = ss if (ss and 1 <= ss <= 3) else None
            name = '卖'
            sell_points.append({
                'date': str(dates.iloc[i]),
                'value': float(df['High'].iloc[i]),
                'name': name,
                'suggested_weight': round(weight, 4) if weight is not None else None,
                'signal_type': stype,
                'sell_step': sell_step,
            })
    return buy_points, sell_points


def _prepare_ohlc_df(df: pd.DataFrame) -> pd.DataFrame:
    """统一 OHLC 列名并按日期排序，复制不修改原表。"""
    out = _ensure_ohlc(df.copy())
    if 'Date' not in out.columns:
        if 'date' in out.columns:
            out['Date'] = pd.to_datetime(out['date'])
        elif 'datetime' in out.columns:
            out['Date'] = pd.to_datetime(out['datetime'])
    if 'Date' in out.columns:
        out = out.sort_values('Date').reset_index(drop=True)
    return out


def _compute_performance(df: pd.DataFrame, initial_capital: float) -> Dict[str, Any]:
    """根据回测 DataFrame 计算胜率、盈亏比、总收益率、最大回撤、信号构成等。"""
    signal_mask = (df['trade_signal'] != 0)
    next_return = df['strategy_returns'].shift(-1)
    valid = signal_mask & next_return.notna()
    total_trades = int(valid.sum())

    # 信号构成：反映 VIP 分批买 + 动量三线卖出 的占比
    buy_mask = (df['trade_signal'] == 1) & valid
    sell_mask = (df['trade_signal'] == -1) & valid
    vip_buy = int((buy_mask & (df.get('vip_retracement_signal', 0) > 0)).sum())
    vip_buy2 = int((buy_mask & (df.get('vip_retracement_signal', 0) == 2)).sum())
    momentum_sell = int((sell_mask & (df.get('momentum_sell_signal', 0) < 0)).sum())
    momentum_sell_step3 = int((sell_mask & (df.get('momentum_sell_signal', 0) == -3)).sum())

    if total_trades == 0:
        return {
            'total_trades': 0,
            'win_rate_pct': 0.0,
            'risk_reward_ratio': 0.0,
            'total_return_pct': 0.0,
            'max_drawdown_pct': 0.0,
            'final_capital': initial_capital,
            'signal_breakdown': {
                'vip_buy_count': 0,
                'vip_buy2_count': 0,
                'momentum_sell_count': 0,
                'momentum_sell_step3_count': 0,
            },
        }
    profitable_returns = next_return[valid & (next_return > 0)]
    losing_returns = next_return[valid & (next_return < 0)]
    win_count = len(profitable_returns)
    win_rate_pct = 100.0 * win_count / total_trades if total_trades else 0.0
    avg_profit = float(profitable_returns.mean()) if len(profitable_returns) else 0.0
    avg_loss = float(losing_returns.mean()) if len(losing_returns) else 0.0
    risk_reward_ratio = abs(avg_profit / avg_loss) if avg_loss and not np.isnan(avg_loss) else 0.0
    if np.isnan(risk_reward_ratio):
        risk_reward_ratio = 0.0

    capital = df['capital'].dropna()
    if capital.empty:
        total_return_pct = 0.0
        max_drawdown_pct = 0.0
        final_capital = initial_capital
    else:
        final_capital = float(capital.iloc[-1])
        total_return_pct = 100.0 * (final_capital / initial_capital - 1.0)
        rolling_max = capital.cummax()
        drawdown_pct = 100.0 * (capital / rolling_max - 1.0)
        max_drawdown_pct = float(drawdown_pct.min())

    return {
        'total_trades': total_trades,
        'win_rate_pct': round(win_rate_pct, 2),
        'risk_reward_ratio': round(risk_reward_ratio, 2),
        'total_return_pct': round(total_return_pct, 2),
        'max_drawdown_pct': round(max_drawdown_pct, 2),
        'final_capital': round(final_capital, 2),
        'signal_breakdown': {
            'vip_buy_count': vip_buy,
            'vip_buy2_count': vip_buy2,
            'momentum_sell_count': momentum_sell,
            'momentum_sell_step3_count': momentum_sell_step3,
        },
    }


def multi_signal_backtest(
    df: Optional[pd.DataFrame] = None,
    code: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    initial_capital: float = 100000.0,
    signal_threshold: int = 2,
    strategy_mode: str = STRATEGY_MOMENTUM_THREE_LINE,
    use_fetcher: bool = True,
    use_win_rate_filter: bool = True,
    use_position_size: bool = True,
    use_ai_signal: bool = True,
    ai_signal_weight: float = 0.15,
) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """
    多信号组合回测（含中长期信号加权 + 顺势/RSI 过滤 + AI 建议，提高胜率）。

    :param df: 可选，OHLC DataFrame（需含 open/open_price, high, low, close/new_price, date）。
    :param code: 股票代码，当 df 为 None 时用 DataFetcherService 拉取数据。
    :param start_date: 开始日期 YYYY-MM-DD，与 code 配合使用。
    :param end_date: 结束日期 YYYY-MM-DD，与 code 配合使用。
    :param initial_capital: 初始资金。
    :param signal_threshold: 至少多少个信号一致才交易（≥threshold 买，≤-threshold 卖）。
    :param strategy_mode: basic=基本信号，momentum_three_line=动量三线买卖（默认）。
    :param use_fetcher: 当提供 code 时是否使用 DataFetcherService（否则需自行传入 df）。
    :param use_position_size: 是否按建议仓位权重计算收益（True 时用 ATR+信号强度给出的买入量建议参与收益率计算）。
    :param use_ai_signal: 是否在信号中融入 AI 建议（权重 10%-20%）。
    :param ai_signal_weight: AI 建议权重，将被限制在 0.1~0.2。
    :return: (performance_dict, backtest_df)
    """
    if df is None:
        if not code or not use_fetcher:
            raise ValueError("未提供 df 时需提供 code 且 use_fetcher=True，或直接传入 df")
        try:
            from joestock.core.data_fetcher.data_fetcher_service import DataFetcherService
        except ImportError:
            raise ImportError("需要 joestock.core.data_fetcher 以按 code 获取数据")
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365 * 4)).strftime('%Y-%m-%d')
        fetcher = DataFetcherService()
        df = fetcher.get_stock_history(code=code, start_date=start_date, end_date=end_date,
                                       use_cache=True, save_to_db=False)
        if df is None or df.empty:
            logger.warning("get_stock_history 未返回数据")
            return (
                {
                    'code': code,
                    'total_trades': 0,
                    'win_rate_pct': 0.0,
                    'risk_reward_ratio': 0.0,
                    'total_return_pct': 0.0,
                    'max_drawdown_pct': 0.0,
                    'final_capital': initial_capital,
                    'error': '无历史数据',
                },
                pd.DataFrame(),
            )
        df = _prepare_ohlc_df(df)
    else:
        df = _prepare_ohlc_df(df)
        code = code or getattr(df, 'attrs', {}).get('code', '')

    df = _add_signals_by_strategy(df, strategy_mode, code=code)
    df = _add_pattern_filter(df)
    df = _apply_trade_signal_and_filter(
        df, signal_threshold, strategy_mode, use_win_rate_filter,
        use_ai_signal=use_ai_signal,
        ai_signal_weight=clamp_ai_signal_weight(ai_signal_weight),
        code=code,
    )

    # 次日执行：position = trade_signal.shift(1)，当日收盘信号→次日持仓
    df['position'] = df['trade_signal'].shift(1).fillna(0).astype(int)
    df['returns'] = df['Close'].pct_change()
    # 买入量建议：有信号时按 ATR+信号强度给出仓位权重，回测时用该权重参与收益率
    if use_position_size:
        if 'atr' not in df.columns:
            df = calculate_atr(df, period=14)
        df['suggested_weight'] = _compute_suggested_weight(df)
        df['entry_weight'] = _entry_weight_series(df['suggested_weight'], df['position'])
        df['strategy_returns'] = (df['position'] * df['entry_weight'] * df['returns']).fillna(0)
    else:
        df['suggested_weight'] = 0.0
        df['entry_weight'] = 1.0
        df['strategy_returns'] = (df['position'] * df['returns']).fillna(0)
    df['cumulative_returns'] = (1 + df['strategy_returns']).cumprod()
    df['capital'] = initial_capital * df['cumulative_returns']

    perf = _compute_performance(df, initial_capital)
    perf['code'] = code
    perf['start_date'] = str(df['Date'].min())[:10] if 'Date' in df.columns and len(df) else ''
    perf['end_date'] = str(df['Date'].max())[:10] if 'Date' in df.columns and len(df) else ''

    return perf, df
