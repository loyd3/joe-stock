#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：无大幅回撤 (稳健增长)
策略说明：筛选出在 60 个交易日内表现强劲且回撤极小的个股，体现出主力控盘程度高或基本面极佳。

1. 在项目中的用途
- 绩优股挖掘：识别出处于良性上升通道中的个股。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_low_backtrace_increase。
- 风险控制：通过严格的单日及累计跌幅限制，剔除掉出现筹码松动迹象的个股。

2. 算法逻辑
- 长期表现：60 个交易日内的累计涨幅必须超过 60%。
- 回撤限制：在 60 日观察期内，严禁出现单日跌幅 > 7%、单日高开低走 > 7%、两日累计跌幅 > 10% 等剧烈波动。
- 趋势维持：最近 10 个交易日的收盘价之和不能出现明显下滑（回撤限制在 5% 以内）。
"""

import numpy as np
import talib as tl
__date__ = '2023/3/10 '


# 无大幅回撤
# 1.当日收盘价比60日前的收盘价的涨幅小于0.6
# 2.最近60日，不能有单日跌幅超7%、高开低走7%、两日累计跌幅10%、两日高开低走累计10%
# 3.排除当日涨停股票（涨幅>=9.5%），风险极高
# 4.排除接近涨停股票（涨幅>=7%），风险很高
# 5.当日成交量应该合理（不能异常放量）
# 6.检查趋势是否仍然向上（避免买入下跌趋势）
def check(code_name, data, date=None, threshold=60):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask]
    if len(data.index) < threshold:
        return False

    # 排除当日涨停和接近涨停的股票，风险极高
    if len(data.index) > 0:
        last_p_change = data.iloc[-1]['p_change']
        if last_p_change >= 9.5:
            return False  # 当日涨停，风险极高
        if last_p_change >= 7.0:
            return False  # 接近涨停，风险很高

    data = data.tail(n=threshold)

    ratio_increase = (data.iloc[-1]['close'] - data.iloc[0]['close']) / data.iloc[0]['close']
    if ratio_increase < 0.6:
        return False

    # 允许有一次"洗盘"
    previous_p_change = 100.0
    previous_open = -1000000.0
    for _p_change, _close, _open in zip(data['p_change'].values, data['close'].values, data['open'].values):
        # 单日跌幅超7%；高开低走7%；两日累计跌幅10%；两日高开低走累计10%
        if _p_change < -7 or (_close - _open) / _open * 100 < -7 \
                or previous_p_change + _p_change < -10 \
                or (_close - previous_open)/previous_open * 100 < -10:
            return False
        previous_p_change = _p_change
        previous_open = _open

    # 检查趋势是否仍然向上（最近10日应该整体向上）
    if len(data.index) >= 10:
        recent_10_data = data.tail(n=10)
        recent_start_close = recent_10_data.iloc[0]['close']
        recent_end_close = recent_10_data.iloc[-1]['close']
        if recent_end_close < recent_start_close * 0.95:
            return False  # 最近10日下跌超过5%，趋势可能转弱

    # 检查当日成交量（不能异常放量）
    if len(data.index) >= 5:
        import talib as tl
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
