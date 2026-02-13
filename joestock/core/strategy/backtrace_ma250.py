#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：回踩年线
策略说明：筛选出股价在突破 250 日均线（年线）后，进行缩量回调并企稳回升的标的。

1. 在项目中的用途
- 中长期底部挖掘：识别中长期趋势走牛后的首次介入机会。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_backtrace_ma250。
- 模块集成：通过 tablestructure.py 注册，由 strategy_data_daily_job.py 统一调度。

2. 算法逻辑
- 趋势反转：股价必须在近期完成从年线下方到年线上方的突破。
- 回调缩量：在突破后的回调过程中，成交量需明显萎缩（最高量/最低量 > 2），且回调幅度适中（20%以内）。
- 企稳信号：回调后重新放量启动（调用 enter.check_volume 验证），确认买点。
"""

import numpy as np
import talib as tl
from datetime import datetime, timedelta

__author__ = 'joe '
__date__ = '2023/3/10 '


# 回踩年线
# 1.时间段：前段=最近60交易日最高收盘价之前交易日(长度>0)，后段=最高价当日及后面的交易日
# 2.前段由年线(250日)以下向上突破
# 3.后段必须在年线以上运行，且后段最低价日与最高价日相差必须在10-50日间
# 4.回踩伴随缩量：最高价日交易量/后段最低价日交易量>2,后段最低价/最高价<0.8
# 5.排除当日涨停股票（涨幅>=9.5%），风险极高
# 6.排除接近涨停股票（涨幅>=7%），风险很高
# 7.当日收盘价应该在年线附近或略上方（回踩年线买入点）
# 8.当日成交量应该合理（不能异常放量）
def check(code_name, data, date=None, threshold=60):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")

    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
    if len(data.index) < 250:
        return False

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data.loc[:, 'ma250'] = tl.MA(data['close'].values, timeperiod=250)
    data['ma250'].values[np.isnan(data['ma250'].values)] = 0.0

    data = data.tail(n=threshold)

    # 区间最低点
    lowest_row = [1000000, 0, '']
    # 区间最高点
    highest_row = [0, 0, '']
    # 近期低点
    recent_lowest_row = [1000000, 0, '']

    # 计算区间最高、最低价格
    for _close, _volume, _date in zip(data['close'].values, data['volume'].values, data['date'].values):
        if _close > highest_row[0]:
            highest_row[0] = _close
            highest_row[1] = _volume
            highest_row[2] = _date
        elif _close < lowest_row[0]:
            lowest_row[0] = _close
            lowest_row[1] = _volume
            lowest_row[2] = _date

    if lowest_row[1] == 0 or highest_row[1] == 0:
        return False

    data_front = data.loc[(data['date'] < highest_row[2])]
    data_end = data.loc[(data['date'] >= highest_row[2])]

    if data_front.empty:
        return False
    # 前半段由年线以下向上突破
    if not (data_front.iloc[0]['close'] < data_front.iloc[0]['ma250'] and
            data_front.iloc[-1]['close'] > data_front.iloc[-1]['ma250']):
        return False

    if not data_end.empty:
        # 后半段必须在年线以上运行（回踩年线）
        for _close, _volume, _date, _ma250 in zip(data_end['close'].values, data_end['volume'].values, data_end['date'].values, data_end['ma250'].values):
            if _close < _ma250:
                return False
            if _close < recent_lowest_row[0]:
                recent_lowest_row[0] = _close
                recent_lowest_row[1] = _volume
                recent_lowest_row[2] = _date

    date_diff = datetime.date(datetime.strptime(recent_lowest_row[2], '%Y-%m-%d')) - \
                datetime.date(datetime.strptime(highest_row[2], '%Y-%m-%d'))

    if not (timedelta(days=10) <= date_diff <= timedelta(days=50)):
        return False
    # 回踩伴随缩量
    vol_ratio = highest_row[1] / recent_lowest_row[1]
    back_ratio = recent_lowest_row[0] / highest_row[0]

    if not (vol_ratio > 2 and back_ratio < 0.8):
        return False

    # 检查当日收盘价与年线的关系（回踩年线买入点）
    last_close = data.iloc[-1]['close']
    last_ma250 = data.iloc[-1]['ma250']
    if last_ma250 > 0:
        # 收盘价应该在年线的0.98-1.08倍之间（回踩年线，不能偏离太远）
        price_ma_ratio = last_close / last_ma250
        if price_ma_ratio < 0.98 or price_ma_ratio > 1.08:
            return False  # 价格偏离年线太远，不是回踩买入点

    # 检查当日成交量（回踩时应该缩量）
    if len(data.index) >= 5:
        import talib as tl
        data.loc[:, 'vol_ma5'] = tl.MA(data['volume'].values, timeperiod=5)
        data['vol_ma5'].values[np.isnan(data['vol_ma5'].values)] = 0.0
        last_vol = data.iloc[-1]['volume']
        last_vol_ma5 = data.iloc[-1]['vol_ma5']
        if last_vol_ma5 > 0:
            vol_ratio = last_vol / last_vol_ma5
            # 回踩时成交量应该在0.3-1.5倍之间（应该缩量，不能异常放量）
            if vol_ratio < 0.3 or vol_ratio > 1.5:
                return False  # 成交量异常，不是回踩特征

    return True
