#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：均线多头 (MA30 持续上涨)
策略说明：筛选出 30 日均线呈稳定上行趋势且股价回踩均线附近的标的，属于趋势跟踪策略。

1. 在项目中的用途
- 中线选股：识别处于上升通道中的优质标的，适合中线持仓。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_keep_increasing。
- 风险控制：通过均线斜率和价格偏离度（乖离率）控制追高风险。

2. 算法逻辑
- 均线多头：要求 30 日均线在过去 30 天内持续上行，且当前均线价格较 30 天前增长 20% 以上。
- 价格回归：收盘价应在 30 日均线的 0.95-1.15 倍之间，确保买入点在均线附近，避免过度追高。
- 成交量特征：当日成交量应在 5 日均量的 0.5-3 倍之间，排除异常缩量或异常放量的噪音。
"""

import numpy as np
import talib as tl

__author__ = 'joe '
__date__ = '2023/3/10 '


# 持续上涨（MA30向上）
# 均线多头
# 1.30日前的30日均线<20日前的30日均线<10日前的30日均线<当日的30日均线
# 2.(当日的30日均线/30日前的30日均线)>1.2
# 3.排除当日涨停股票（涨幅>=9.5%），风险极高
# 4.排除接近涨停股票（涨幅>=7%），风险很高
# 5.当日收盘价应该在30日均线附近或略上方（避免追高）
# 6.当日成交量应该合理（不能异常放量）
def check(code_name, data, date=None, threshold=30):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    if len(data.index) < threshold:
        return False

    data.loc[:, 'ma30'] = tl.MA(data['close'].values, timeperiod=30)
    data['ma30'].values[np.isnan(data['ma30'].values)] = 0.0

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data = data.tail(n=threshold)

    step1 = round(threshold / 3)
    step2 = round(threshold * 2 / 3)

    # 检查均线多头排列
    if not (data.iloc[0]['ma30'] < data.iloc[step1]['ma30'] < \
            data.iloc[step2]['ma30'] < data.iloc[-1]['ma30'] and data.iloc[-1]['ma30'] > 1.2 * data.iloc[0]['ma30']):
        return False

    # 检查当日收盘价与30日均线的关系（避免追高）
    last_close = data.iloc[-1]['close']
    last_ma30 = data.iloc[-1]['ma30']
    if last_ma30 > 0:
        # 收盘价应该在30日均线的0.95-1.15倍之间（避免追高，也避免偏离太远）
        price_ma_ratio = last_close / last_ma30
        if price_ma_ratio < 0.95 or price_ma_ratio > 1.15:
            return False  # 价格偏离均线太远，风险较高

    # 检查成交量（避免异常放量）
    if len(data.index) >= 5:
        data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
        data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
        last_vol = data.iloc[-1]['volume']
        last_vol_ma5 = data.iloc[-1]['vol_ma5']
        if last_vol_ma5 > 0:
            vol_ratio = last_vol / last_vol_ma5
            # 成交量应该在0.5-3倍之间（避免异常放量或缩量）
            if vol_ratio < 0.5 or vol_ratio > 3.0:
                return False  # 成交量异常，风险较高

    return True
