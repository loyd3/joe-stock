#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
技术指标计算模块。
主要功能：
1. 提供 get_indicators 函数，基于 TA-Lib 计算常用的几十种技术指标（MACD, KDJ, BOLL, RSI, ATR, Supertrend 等）。
2. 提供 get_indicator 函数，用于获取指定股票在特定日期的所有指标值。
3. 适配了不同库（如 stockstats）的计算习惯，确保数据一致性。

用法示例：
    from joestock.core.indicator.calculate_indicator import get_indicators
    df_with_indicators = get_indicators(df_kline)
"""

import logging
import pandas as pd
import numpy as np
import talib as tl

__author__ = 'joe '
__date__ = '2023/3/10 '


def get_indicators(data, end_date=None, threshold=120, calc_threshold=None):
    """
    计算并返回包含所有技术指标的 DataFrame。

    Args:
        data (pd.DataFrame): 原始 K 线数据，需包含 date, open, high, low, close, volume, amount 等列。
        end_date (str, optional): 截止日期 (YYYY-MM-DD)。如果提供，则只计算该日期之前的数据。
        threshold (int, optional): 最小数据阈值，默认为 120。
        calc_threshold (int, optional): 计算时使用的最近数据行数。

    Returns:
        pd.DataFrame: 包含原始数据和新增指标列的 DataFrame。
    """
    if data is None or data.empty:
        logging.warning("get_indicators: 输入数据为空")
        return None

    # 检查必要列
    required_cols = ['date', 'open', 'high', 'low', 'close', 'volume', 'amount']
    missing_cols = [col for col in required_cols if col not in data.columns]
    if missing_cols:
        logging.error(f"get_indicators: 缺少必要列: {missing_cols}")
        return None

    try:
        # 预处理：按日期排序确保计算正确
        data = data.sort_values('date')

        isCopy = False
        if end_date is not None:
            mask = (data['date'] <= end_date)
            data = data.loc[mask]
            isCopy = True
        
        if calc_threshold is not None:
            data = data.tail(n=calc_threshold)
            isCopy = True

        if isCopy:
            data = data.copy()

        # 如果数据量太少，无法计算某些长周期指标
        if len(data) < 2:
            return data

        with np.errstate(divide='ignore', invalid='ignore'):
            # 提取常用 values 减少重复访问
            close_vals = data['close'].values.astype(float)
            high_vals = data['high'].values.astype(float)
            low_vals = data['low'].values.astype(float)
            vol_vals = data['volume'].values.astype(float)
            amt_vals = data['amount'].values.astype(float)

            # macd
            data.loc[:, 'macd'], data.loc[:, 'macds'], data.loc[:, 'macdh'] = tl.MACD(
                close_vals, fastperiod=12, slowperiod=26, signalperiod=9)
            
            # kdjk
            data.loc[:, 'kdjk'], data.loc[:, 'kdjd'] = tl.STOCH(
                high_vals, low_vals, close_vals, fastk_period=9,
                slowk_period=5, slowk_matype=1, slowd_period=5, slowd_matype=1)
            data.loc[:, 'kdjj'] = 3 * data['kdjk'].values - 2 * data['kdjd'].values

            # boll
            data.loc[:, 'boll_ub'], data.loc[:, 'boll'], data.loc[:, 'boll_lb'] = tl.BBANDS(
                close_vals, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)

            # trix
            data.loc[:, 'trix'] = tl.TRIX(close_vals, timeperiod=12)
            data.loc[:, 'trix_20_sma'] = tl.MA(data['trix'].fillna(0).values, timeperiod=20)

            # cr
            # 避免除以 0
            safe_vol = np.where(vol_vals == 0, 1e-9, vol_vals)
            data.loc[:, 'm_price'] = amt_vals / safe_vol
            data.loc[:, 'm_price_sf1'] = data['m_price'].shift(1, fill_value=0.0).values
            data.loc[:, 'h_m'] = high_vals - np.minimum(data['m_price_sf1'].values, high_vals)
            data.loc[:, 'm_l'] = data['m_price_sf1'].values - np.minimum(data['m_price_sf1'].values, low_vals)
            data.loc[:, 'h_m_sum'] = tl.SUM(data['h_m'].values, timeperiod=26)
            data.loc[:, 'm_l_sum'] = tl.SUM(data['m_l'].values, timeperiod=26)
            
            # 避免除以 0
            safe_m_l_sum = np.where(data['m_l_sum'].values == 0, 1e-9, data['m_l_sum'].values)
            data.loc[:, 'cr'] = (data['h_m_sum'].values / safe_m_l_sum) * 100
            
            data.loc[:, 'cr-ma1'] = tl.MA(data['cr'].fillna(0).values, timeperiod=5)
            data.loc[:, 'cr-ma2'] = tl.MA(data['cr'].fillna(0).values, timeperiod=10)
            data.loc[:, 'cr-ma3'] = tl.MA(data['cr'].fillna(0).values, timeperiod=20)

            # rsi
            data.loc[:, 'rsi'] = tl.RSI(close_vals, timeperiod=14)
            data.loc[:, 'rsi_6'] = tl.RSI(close_vals, timeperiod=6)
            data.loc[:, 'rsi_12'] = tl.RSI(close_vals, timeperiod=12)
            data.loc[:, 'rsi_24'] = tl.RSI(close_vals, timeperiod=24)

            # vr
            # 确保 p_change 存在
            p_change = data['p_change'].values if 'p_change' in data.columns else np.zeros(len(data))
            data.loc[:, 'av'] = np.where(p_change > 0, vol_vals, 0)
            data.loc[:, 'avs'] = tl.SUM(data['av'].values, timeperiod=26)
            data.loc[:, 'bv'] = np.where(p_change < 0, vol_vals, 0)
            data.loc[:, 'bvs'] = tl.SUM(data['bv'].values, timeperiod=26)
            data.loc[:, 'cv'] = np.where(p_change == 0, vol_vals, 0)
            data.loc[:, 'cvs'] = tl.SUM(data['cv'].values, timeperiod=26)
            
            denom = data['bvs'].values + data['cvs'].values / 2
            safe_denom = np.where(denom == 0, 1e-9, denom)
            data.loc[:, 'vr'] = ((data['avs'].values + data['cvs'].values / 2) / safe_denom) * 100
            data.loc[:, 'vr_6_sma'] = tl.MA(data['vr'].fillna(0).values, timeperiod=6)

            # atr
            data.loc[:, 'prev_close'] = data['close'].shift(1, fill_value=0.0).values
            data.loc[:, 'h_l'] = high_vals - low_vals
            data.loc[:, 'h_cy'] = high_vals - data['prev_close'].values
            data.loc[:, 'cy_l'] = data['prev_close'].values - low_vals
            data.loc[:, 'tr'] = np.max([data['h_l'].values, np.abs(data['h_cy'].values), np.abs(data['cy_l'].values)], axis=0)
            data.loc[:, 'atr'] = tl.ATR(high_vals, low_vals, close_vals, timeperiod=14)

            # DMI (stockstats formula)
            data.loc[:, 'high_delta'] = np.insert(np.diff(high_vals), 0, 0.0)
            data.loc[:, 'high_m'] = (data['high_delta'].values + np.abs(data['high_delta'].values)) / 2
            data.loc[:, 'low_delta'] = np.insert(-np.diff(low_vals), 0, 0.0)
            data.loc[:, 'low_m'] = (data['low_delta'].values + np.abs(data['low_delta'].values)) / 2
            
            pdm_raw = np.where(data['high_m'].values > data['low_m'].values, data['high_m'].values, 0)
            data.loc[:, 'pdm'] = tl.EMA(pdm_raw, timeperiod=14)
            
            safe_atr = np.where(data['atr'].values == 0, 1e-9, data['atr'].values)
            data.loc[:, 'pdi'] = (data['pdm'].values / safe_atr) * 100
            
            mdm_raw = np.where(data['low_m'].values > data['high_m'].values, data['low_m'].values, 0)
            data.loc[:, 'mdm'] = tl.EMA(mdm_raw, timeperiod=14)
            data.loc[:, 'mdi'] = (data['mdm'].values / safe_atr) * 100
            
            di_sum = data['pdi'].values + data['mdi'].values
            safe_di_sum = np.where(di_sum == 0, 1e-9, di_sum)
            data.loc[:, 'dx'] = (np.abs(data['pdi'].values - data['mdi'].values) / safe_di_sum) * 100
            data.loc[:, 'adx'] = tl.EMA(data['dx'].fillna(0).values, timeperiod=6)
            data.loc[:, 'adxr'] = tl.EMA(data['adx'].fillna(0).values, timeperiod=6)

            # wr
            data.loc[:, 'wr_6'] = tl.WILLR(high_vals, low_vals, close_vals, timeperiod=6)
            data.loc[:, 'wr_10'] = tl.WILLR(high_vals, low_vals, close_vals, timeperiod=10)
            data.loc[:, 'wr_14'] = tl.WILLR(high_vals, low_vals, close_vals, timeperiod=14)

            # cci
            data.loc[:, 'cci'] = tl.CCI(high_vals, low_vals, close_vals, timeperiod=14)
            data.loc[:, 'cci_84'] = tl.CCI(high_vals, low_vals, close_vals, timeperiod=84)

            # dma
            data.loc[:, 'ma10'] = tl.MA(close_vals, timeperiod=10)
            data.loc[:, 'ma50'] = tl.MA(close_vals, timeperiod=50)
            data.loc[:, 'dma'] = data['ma10'].values - data['ma50'].values
            data.loc[:, 'dma_10_sma'] = tl.MA(data['dma'].fillna(0).values, timeperiod=10)

            # tema
            data.loc[:, 'tema'] = tl.TEMA(close_vals, timeperiod=14)

            # mfi
            data.loc[:, 'mfi'] = tl.MFI(high_vals, low_vals, close_vals, vol_vals, timeperiod=14)
            data.loc[:, 'mfisma'] = tl.MA(data['mfi'].fillna(0).values, timeperiod=6)

            # vwma
            data.loc[:, 'tpv_14'] = tl.SUM(amt_vals, timeperiod=14)
            data.loc[:, 'vol_14'] = tl.SUM(vol_vals, timeperiod=14)
            safe_vol_14 = np.where(data['vol_14'].values == 0, 1e-9, data['vol_14'].values)
            data.loc[:, 'vwma'] = data['tpv_14'].values / safe_vol_14
            data.loc[:, 'mvwma'] = tl.MA(data['vwma'].fillna(0).values, timeperiod=6)

            # ppo
            data.loc[:, 'ppo'] = tl.PPO(close_vals, fastperiod=12, slowperiod=26, matype=1)
            data.loc[:, 'ppos'] = tl.EMA(data['ppo'].fillna(0).values, timeperiod=9)
            data.loc[:, 'ppoh'] = data['ppo'].values - data['ppos'].values

            # stochrsi
            data.loc[:, 'rsi_min'] = tl.MIN(data['rsi'].values, timeperiod=14)
            data.loc[:, 'rsi_max'] = tl.MAX(data['rsi'].values, timeperiod=14)
            rsi_range = data['rsi_max'].values - data['rsi_min'].values
            safe_rsi_range = np.where(rsi_range == 0, 1e-9, rsi_range)
            data.loc[:, 'stochrsi_k'] = ((data['rsi'].values - data['rsi_min'].values) / safe_rsi_range) * 100
            data.loc[:, 'stochrsi_d'] = tl.MA(data['stochrsi_k'].fillna(0).values, timeperiod=3)

            # wt
            data.loc[:, 'esa'] = tl.EMA(data['m_price'].fillna(0).values, timeperiod=10)
            data.loc[:, 'esa_d'] = tl.EMA(np.abs(data['m_price'].values - data['esa'].values), timeperiod=10)
            safe_esa_d = np.where(data['esa_d'].values == 0, 1e-9, data['esa_d'].values)
            data.loc[:, 'esa_ci'] = (data['m_price'].values - data['esa'].values) / (0.015 * safe_esa_d)
            data.loc[:, 'wt1'] = tl.EMA(data['esa_ci'].fillna(0).values, timeperiod=21)
            data.loc[:, 'wt2'] = tl.MA(data['wt1'].fillna(0).values, timeperiod=4)

            # Supertrend
            data.loc[:, 'm_atr'] = data['atr'].values * 3
            data.loc[:, 'hl_avg'] = (high_vals + low_vals) / 2.0
            data.loc[:, 'b_ub'] = data['hl_avg'].values + data['m_atr'].values
            data.loc[:, 'b_lb'] = data['hl_avg'].values - data['m_atr'].values
            
            size = len(data)
            ub = np.zeros(size)
            lb = np.zeros(size)
            st = np.zeros(size)
            
            # 优化循环中的 iloc 访问
            b_ub_vals = data['b_ub'].values
            b_lb_vals = data['b_lb'].values
            
            for i in range(size):
                if i == 0:
                    ub[i] = b_ub_vals[i]
                    lb[i] = b_lb_vals[i]
                    st[i] = ub[i] if close_vals[i] <= ub[i] else lb[i]
                    continue

                last_close = close_vals[i - 1]
                curr_close = close_vals[i]
                last_ub = ub[i - 1]
                last_lb = lb[i - 1]
                last_st = st[i - 1]
                curr_b_ub = b_ub_vals[i]
                curr_b_lb = b_lb_vals[i]

                ub[i] = curr_b_ub if (curr_b_ub < last_ub or last_close > last_ub) else last_ub
                lb[i] = curr_b_lb if (curr_b_lb > last_lb or last_close < last_lb) else last_lb

                if last_st == last_ub:
                    st[i] = ub[i] if curr_close <= ub[i] else lb[i]
                else:
                    st[i] = lb[i] if curr_close > lb[i] else ub[i]

            data.loc[:, 'supertrend_ub'] = ub
            data.loc[:, 'supertrend_lb'] = lb
            data.loc[:, 'supertrend'] = st
            
            # roc
            data.loc[:, 'roc'] = tl.ROC(close_vals, timeperiod=12)
            data.loc[:, 'rocma'] = tl.MA(data['roc'].fillna(0).values, timeperiod=6)
            data.loc[:, 'rocema'] = tl.EMA(data['roc'].fillna(0).values, timeperiod=9)

            # obv
            data.loc[:, 'obv'] = tl.OBV(close_vals, vol_vals)

            # sar
            data.loc[:, 'sar'] = tl.SAR(high_vals, low_vals)

            # psy
            data.loc[:, 'price_up'] = np.where(close_vals > data['prev_close'].values, 1.0, 0.0)
            data.loc[:, 'price_up_sum'] = tl.SUM(data['price_up'].values, timeperiod=12)
            data.loc[:, 'psy'] = (data['price_up_sum'].values / 12.0) * 100
            data.loc[:, 'psyma'] = tl.MA(data['psy'].fillna(0).values, timeperiod=6)

            # BRAR
            data.loc[:, 'h_o'] = high_vals - data['open'].values
            data.loc[:, 'o_l'] = data['open'].values - low_vals
            data.loc[:, 'h_o_sum'] = tl.SUM(data['h_o'].values, timeperiod=26)
            data.loc[:, 'o_l_sum'] = tl.SUM(data['o_l'].values, timeperiod=26)
            safe_o_l_sum = np.where(data['o_l_sum'].values == 0, 1e-9, data['o_l_sum'].values)
            data.loc[:, 'ar'] = (data['h_o_sum'].values / safe_o_l_sum) * 100
            
            data.loc[:, 'h_cy_sum'] = tl.SUM(data['h_cy'].values, timeperiod=26)
            data.loc[:, 'cy_l_sum'] = tl.SUM(data['cy_l'].values, timeperiod=26)
            safe_cy_l_sum = np.where(data['cy_l_sum'].values == 0, 1e-9, data['cy_l_sum'].values)
            data.loc[:, 'br'] = (data['h_cy_sum'].values / safe_cy_l_sum) * 100

            # EMV
            data.loc[:, 'prev_high'] = data['high'].shift(1, fill_value=0.0).values
            data.loc[:, 'prev_low'] = data['low'].shift(1, fill_value=0.0).values
            data.loc[:, 'phl_avg'] = (data['prev_high'].values + data['prev_low'].values) / 2.0
            safe_amt = np.where(amt_vals == 0, 1e-9, amt_vals)
            data.loc[:, 'emva_em'] = (data['hl_avg'].values - data['phl_avg'].values) * data['h_l'].values / safe_amt
            data.loc[:, 'emv'] = tl.SUM(data['emva_em'].fillna(0).values, timeperiod=14)
            data.loc[:, 'emva'] = tl.MA(data['emv'].fillna(0).values, timeperiod=9)

            # BIAS
            data.loc[:, 'ma6'] = tl.MA(close_vals, timeperiod=6)
            data.loc[:, 'ma12'] = tl.MA(close_vals, timeperiod=12)
            data.loc[:, 'ma24'] = tl.MA(close_vals, timeperiod=24)
            
            safe_ma6 = np.where(data['ma6'].values == 0, 1e-9, data['ma6'].values)
            data.loc[:, 'bias'] = ((close_vals - data['ma6'].values) / safe_ma6) * 100
            
            safe_ma12 = np.where(data['ma12'].values == 0, 1e-9, data['ma12'].values)
            data.loc[:, 'bias_12'] = ((close_vals - data['ma12'].values) / safe_ma12) * 100
            
            safe_ma24 = np.where(data['ma24'].values == 0, 1e-9, data['ma24'].values)
            data.loc[:, 'bias_24'] = ((close_vals - data['ma24'].values) / safe_ma24) * 100

            # DPO
            data.loc[:, 'c_m_11'] = tl.MA(close_vals, timeperiod=11)
            data.loc[:, 'dpo'] = close_vals - data['c_m_11'].shift(1, fill_value=0.0).values
            data.loc[:, 'madpo'] = tl.MA(data['dpo'].fillna(0).values, timeperiod=6)

            # VHF
            data.loc[:, 'hcp_lcp'] = tl.MAX(close_vals, timeperiod=28) - tl.MIN(close_vals, timeperiod=28)
            move_sum = tl.SUM(np.abs(close_vals - data['prev_close'].values), timeperiod=28)
            safe_move_sum = np.where(move_sum == 0, 1e-9, move_sum)
            data.loc[:, 'vhf'] = data['hcp_lcp'].values / safe_move_sum

            # RVI
            prev_open = data['open'].shift(1, fill_value=0.0).values
            open_sf2 = data['open'].shift(2, fill_value=0.0).values
            close_sf2 = data['close'].shift(2, fill_value=0.0).values
            open_sf3 = data['open'].shift(3, fill_value=0.0).values
            close_sf3 = data['close'].shift(3, fill_value=0.0).values
            
            data.loc[:, 'rvi_x'] = ((close_vals - data['open'].values) +
                                    2 * (data['prev_close'].values - prev_open) +
                                    2 * (close_sf2 - open_sf2) +
                                    (close_sf3 - open_sf3)) / 6
            
            high_sf2 = data['high'].shift(2, fill_value=0.0).values
            low_sf2 = data['low'].shift(2, fill_value=0.0).values
            high_sf3 = data['high'].shift(3, fill_value=0.0).values
            low_sf3 = data['low'].shift(3, fill_value=0.0).values
            
            data.loc[:, 'rvi_y'] = ((high_vals - low_vals) +
                                    2 * (data['prev_high'].values - data['prev_low'].values) +
                                    2 * (high_sf2 - low_sf2) +
                                    (high_sf3 - low_sf3)) / 6
            
            rvi_y_ma = tl.MA(data['rvi_y'].values, timeperiod=10)
            safe_rvi_y_ma = np.where(rvi_y_ma == 0, 1e-9, rvi_y_ma)
            data.loc[:, 'rvi'] = tl.MA(data['rvi_x'].values, timeperiod=10) / safe_rvi_y_ma
            
            data.loc[:, 'rvis'] = (data['rvi'].fillna(0).values +
                                   2 * data['rvi'].shift(1, fill_value=0.0).values +
                                   2 * data['rvi'].shift(2, fill_value=0.0).values +
                                   data['rvi'].shift(3, fill_value=0.0).values) / 6

            # FI
            data.loc[:, 'fi'] = np.insert(np.diff(close_vals), 0, 0.0) * vol_vals
            data.loc[:, 'force_2'] = tl.EMA(data['fi'].fillna(0).values, timeperiod=2)
            data.loc[:, 'force_13'] = tl.EMA(data['fi'].fillna(0).values, timeperiod=13)

            # ENE
            data.loc[:, 'ene_ue'] = (1 + 11 / 100) * data['ma10'].values
            data.loc[:, 'ene_le'] = (1 - 9 / 100) * data['ma10'].values
            data.loc[:, 'ene'] = (data['ene_ue'].values + data['ene_le'].values) / 2

            # VOL
            data.loc[:, 'vol_5'] = tl.MA(vol_vals, timeperiod=5)
            data.loc[:, 'vol_10'] = tl.MA(vol_vals, timeperiod=10)

            # MA
            data.loc[:, 'ma20'] = tl.MA(close_vals, timeperiod=20)
            data.loc[:, 'ma200'] = tl.MA(close_vals, timeperiod=200)

        # 统一清理 NaN 和 Inf
        # 排除日期和代码列
        cols_to_fix = data.columns.difference(['date', 'code'])
        for col in cols_to_fix:
            data.loc[:, col] = np.nan_to_num(data[col].values, nan=0.0, posinf=0.0, neginf=0.0)

        if threshold is not None:
            data = data.tail(n=threshold).copy()
        return data
    except Exception as e:
        stock_code = data['code'].iloc[0] if 'code' in data.columns and len(data) > 0 else "unknown"
        logging.error(f"calculate_indicator.get_indicators处理异常：{stock_code} 代码 {e}", exc_info=True)
    return None


def get_indicator(code_name, data, stock_column, date=None, calc_threshold=90):
    """
    获取单只股票在特定日期的指标值序列。

    Args:
        code_name (tuple): (日期, 股票代码) 格式。
        data (pd.DataFrame): K 线数据。
        stock_column (list): 需要返回的列名列表。
        date (datetime, optional): 目标日期。
        calc_threshold (int, optional): 计算阈值，默认 90。

    Returns:
        pd.Series: 包含日期、代码及各指标值的 Series。
    """
    end_date = None
    code = "unknown"
    try:
        if date is None:
            end_date = code_name[0]
        else:
            end_date = date.strftime("%Y-%m-%d")

        code = code_name[1]
        
        # 预先构建基础 Series
        stock_data_dict = {
            stock_column[0]: end_date,
            stock_column[1]: code
        }
        
        # 默认值初始化
        for col in stock_column[2:]:
            stock_data_dict[col] = 0.0

        # 数据校验
        if data is None or data.empty or len(data.index) < 1:
            return pd.Series(stock_data_dict, index=stock_column)

        # 计算指标
        idr_data = get_indicators(data, end_date=end_date, threshold=1, calc_threshold=calc_threshold)

        if idr_data is None or idr_data.empty:
            return pd.Series(stock_data_dict, index=stock_column)

        # 提取数据
        last_row = idr_data.iloc[-1]
        for col in stock_column[2:]:
            if col in last_row:
                val = last_row[col]
                # get_indicators 已经处理过 NaN/Inf，但这里做最后一道防线
                stock_data_dict[col] = val if np.isfinite(val) else 0.0

        return pd.Series(stock_data_dict, index=stock_column)
    except Exception as e:
        logging.error(f"calculate_indicator.get_indicator处理异常：{code} 代码 {e}", exc_info=True)
        # 发生异常时尝试返回一个全 0 的 Series 避免上层调用崩溃
        try:
            fallback_dict = {col: 0 for col in stock_column}
            fallback_dict[stock_column[0]] = end_date
            fallback_dict[stock_column[1]] = code
            return pd.Series(fallback_dict, index=stock_column)
        except:
            return None
    return None
