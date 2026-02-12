#!/usr/bin/env python3
# -*- coding: utf-8 -*-

__author__ = 'joe '
__date__ = '2023/4/6 '

# 全部指标数据汇总
# 该文件用于定义前端 K 线图表展示时，各类技术指标的元数据配置。
# 
# 用法说明:
# 1. 该配置被 visualization.py 调用，用于动态生成前端图表的指标切换面板。
# 2. 如果需要增加新指标显示：
#    a. 在 calculate_indicator.py 中实现指标计算逻辑。
#    b. 在下方 indicators_dic 中添加配置项。
# 
# 字段定义:
# - title: 指标在网页上的显示名称。
# - desc: 指标的简要描述（鼠标悬停或说明中使用）。
# - dic: 对应指标计算结果 DataFrame 中的字段名（tuple 格式）。
indicators_dic = [
    {"title": "MACD", "desc": "平滑异同移动平均指标(MACD)", "dic": ("macd", "macds", "macdh")},
    {"title": "PPO", "desc": "价格震荡百分比指标(PPO)", "dic": ("ppo", "ppos", "ppoh")},
    {"title": "KDJ", "desc": "随机指标(KDJ)", "dic": ("kdjk", "kdjd", "kdjj")},
    {"title": "W&R", "desc": "威廉指数(W&R)", "dic": ("wr_6", "wr_10", "wr_14")},
    {"title": "BOLL", "desc": "布林线指标(BOLL)", "dic": ("close", "boll_ub", "boll", "boll_lb")},
    {"title": "ENE", "desc": "轨道线(ENE)", "dic": ("close", "ene_ue", "ene", "ene_le")},
    {"title": "TRIX", "desc": "三重指数平滑移动平均指标(TRIX)", "dic": ("trix", "trix_20_sma")},
    {"title": "TEMA", "desc": "三重指数移动平均指标(TEMA)", "dic": ("close", "tema")},
    {"title": "CR", "desc": "价格动量指标(CR)", "dic": ("cr", "cr-ma1", "cr-ma2", "cr-ma3")},
    {"title": "RSI", "desc": "相对强弱指标(RSI)", "dic": ("rsi_6", "rsi_12", "rsi", "rsi_24")},
    {"title": "STOCHRSI", "desc": "随机相对强弱指标(STOCHRSI)", "dic": ("stochrsi_k", "stochrsi_d")},
    {"title": "RVI", "desc": "相对离散指数(RVI)", "dic": ("rvi", "rvis")},
    {"title": "WT", "desc": "LazyBear's Wave Trend指标(WT)", "dic": ("wt1", "wt2")},
    {"title": "VR", "desc": "成交量比率(VR)", "dic": ("vr", "vr_6_sma")},
    {"title": "ROC", "desc": "变动率(ROC)", "dic": ("roc", "rocma", "rocema")},
    {"title": "DMI", "desc": "动向指数(DMI/ADX/DXR)", "dic": ("pdi", "mdi", "dx", "adx", "adxr")},
    {"title": "VHF", "desc": "十字过滤线(VHF)", "dic": ("vhf",)},
    {"title": "CCI", "desc": "顺势指标(CCI)", "dic": ("cci", "cci_84")},
    {"title": "ATR", "desc": "均幅指标(ATR)", "dic": ("tr", "atr")},
    {"title": "DMA", "desc": "平行线差指标(DMA)", "dic": ("dma", "dma_10_sma")},
    {"title": "OBV", "desc": "能量潮指标(OBV)", "dic": ("obv",)},
    {"title": "SAR", "desc": "抛物线转向指标(SAR)", "dic": ("close", "sar")},
    {"title": "PSY", "desc": "心理线指标(PSY)", "dic": ("psy", "psyma")},
    {"title": "BRAR", "desc": "人气意愿指标(BRAR)", "dic": ("br", "ar")},
    {"title": "EMV", "desc": "简易波动指标(EMV)", "dic": ("emv", "emva")},
    {"title": "BIAS", "desc": "乖离率指标(BIAS)", "dic": ("bias", "bias_12", "bias_24")},
    {"title": "MFI", "desc": "资金流量指标(MFI)", "dic": ("mfi", "mfisma")},
    {"title": "VWMA", "desc": "成交量加权平均指标(VWMA)", "dic": ("close", "vwma", "mvwma")},
    {"title": "SUPERTREND", "desc": "超级趋势指标(SUPERTREND)", "dic": ("close", "supertrend_ub", "supertrend", "supertrend_lb")},
    {"title": "DPO", "desc": "区间震荡线(DPO)", "dic": ("dpo", "madpo")},
    {"title": "FI", "desc": "劲道指数(FI)", "dic": ("fi", "force_2", "force_13")}
]
