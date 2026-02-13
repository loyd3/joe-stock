#!/usr/local/bin/python
# -*- coding: utf-8 -*-

"""
策略名称：龙头战法 (Leading Dragon - 陈小群体系)
策略说明：基于陈小群情绪龙头理论，筛选市场中具有极高辨识度、合力强、处于主线地位的龙头标的。

1. 在项目中的用途
- 核心选股：用于捕捉市场中最强势的主线龙头和妖股。
- 情绪监控：作为市场情绪的风向标，识别当前资金最认可的进攻方向。
- 策略选股：作为每日定时任务（strategy_data_daily_job）的一部分，筛选结果存入数据库表 cn_stock_strategy_leading_dragon。

2. 算法逻辑
- 辨识度核心（涨停强度）：最近 5 个交易日内至少出现 2 次涨停（涨幅 > 9.5%），或者当前处于 2 连板及以上状态。
- 市场合力（流动性）：当日成交额不低于 5 亿元（龙头必须有足够的流动性承接大资金）。
- 趋势顺势：收盘价站稳 5 日、10 日均线，且 5 日均线向上。
- 排除杂毛：排除成交额过小（< 2亿）或涨幅过弱的干扰项。
- 容错与修复：关注炸板后能快速修复、始终维持在高位震荡或持续新高的标的。
"""

import numpy as np
import talib as tl

def check(code_name, data, date=None, threshold=20):
    if date is None:
        end_date = code_name[0]
    else:
        end_date = date.strftime("%Y-%m-%d")
        
    if end_date is not None:
        mask = (data['date'] <= end_date)
        data = data.loc[mask].copy()
        
    # 龙头分析至少需要 20 个交易日数据
    if len(data.index) < threshold:
        return False

    # 1. 市场合力验证：成交额 (Amount = Close * Volume)
    # 龙头股必须有足够的成交额，陈小群强调“你不买总有人买”，流动性是关键。
    last_close = data.iloc[-1]['close']
    last_vol = data.iloc[-1]['volume']
    amount = last_close * last_vol
    
    # 设定龙头门槛：成交额通常建议在 5 亿以上，最起码不低于 2 亿
    if amount < 500000000: 
        return False

    # 2. 辨识度验证：涨停基因
    # 提取最近 5 天的数据
    recent_5_days = data.tail(n=5)
    limit_up_count = 0
    consecutive_limit_up = 0
    
    p_changes = recent_5_days['p_change'].values
    
    # 计算最近 5 天涨停次数
    for pc in p_changes:
        if pc >= 9.5:
            limit_up_count += 1
            
    # 计算当前连板高度
    for i in range(len(p_changes) - 1, -1, -1):
        if p_changes[i] >= 9.5:
            consecutive_limit_up += 1
        else:
            break
            
    # 龙头特征：最近 5 天至少 2 块板，或者当前是连板状态
    if limit_up_count < 2 and consecutive_limit_up < 2:
        return False

    # 3. 趋势与顺势验证
    # 计算均线
    data.loc[:, 'ma5'] = tl.MA(data['close'].values, timeperiod=5)
    data.loc[:, 'ma10'] = tl.MA(data['close'].values, timeperiod=10)
    
    curr_ma5 = data.iloc[-1]['ma5']
    curr_ma10 = data.iloc[-1]['ma10']
    prev_ma5 = data.iloc[-2]['ma5']
    
    # 价格必须在均线之上（顺势）
    if last_close < curr_ma5 or last_close < curr_ma10:
        return False
        
    # MA5 必须向上（动能）
    if curr_ma5 <= prev_ma5:
        return False

    # 4. 情绪承接验证
    # 当日表现不能太差，如果是大阴线则排除（除非是陈小群提到的极少数翘板机会，但策略应偏向稳健主线）
    if data.iloc[-1]['p_change'] < -2:
        return False
        
    # 5. 振幅验证（可选）
    # 龙头股波动通常较大，但要有承接
    amplitude = data.iloc[-1]['amplitude']
    if amplitude < 3: # 波动太小可能不是活跃龙头
        return False

    return True
