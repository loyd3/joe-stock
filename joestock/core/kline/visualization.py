#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
股票可视化引擎模块

功能描述:
1. 提供基于 Bokeh 的交互式 K 线图表生成 (get_plot_kline)，支持 60 多种形态识别标注和 30 多种技术指标切换。
2. 提供标准化的指标数据封装 (get_indicator_data)，用于为前端渲染提供计算后的结构化数据。

项目使用情况:
1. 核心地位：作为项目中的“历史/备用可视化引擎”，集成了指标计算 (calculate_indicator.py) 和形态识别 (pattern_recognitions.py)。
2. 前端集成：目前 Vue 前端主要使用 ECharts 方案实时绘图，本项目模块目前主要用于后端分析报告生成、离线查看或作为形态识别的可视化参考。
3. 扩展性：如果需要在前端展示完整的 K 线形态标注，建议调用此模块的 get_indicator_data 接口。
"""

import numpy as np
import logging
# 首映 bokeh 画图。
from bokeh.plotting import figure
from bokeh.embed import components
from bokeh.palettes import Spectral11
from bokeh.layouts import column, row, layout
from bokeh.models import ColumnDataSource, HoverTool, CheckboxGroup, LabelSet, Button, CustomJS, \
    CDSView, BooleanFilter, TabPanel, Tabs, Div, Styles, CrosshairTool, Span, BoxSelectTool, WheelZoomTool, PanTool, \
    BoxZoomTool, ZoomInTool, ZoomOutTool, RedoTool, ResetTool, SaveTool, UndoTool
import joestock.core.tablestructure as tbs
import joestock.core.indicator.calculate_indicator as idr
import joestock.core.pattern.pattern_recognitions as kpr
import joestock.core.kline.indicator_web_dic as iwd

__author__ = 'joe '
__date__ = '2023/4/6 '


def get_indicator_data(code, stock, date, stock_name, threshold=360, include_patterns=True):
    """
    获取指标原始数据，用于前端渲染
    返回包含 K 线数据和指标数据的字典
    
    参数:
        code: 股票代码
        stock: 股票历史数据（DataFrame）
        date: 日期
        stock_name: 股票名称
        threshold: 数据阈值，默认360天
        include_patterns: 是否包含K线形态识别，默认True
    
    返回:
        包含指标数据的字典，如果处理失败返回None
    """
    try:
        # 参数验证
        if not code:
            logging.warning("get_indicator_data: 股票代码为空")
            return None
        
        if stock is None or (hasattr(stock, 'empty') and stock.empty):
            logging.warning(f"get_indicator_data: 股票数据为空: code={code}")
            return None
        
        data_count = len(stock.index) if hasattr(stock, 'index') else 0
        if data_count == 0:
            logging.warning(f"get_indicator_data: 股票数据行数为0: code={code}")
            return None
        
        logging.info(f"get_indicator_data 开始处理: code={code}, date={date}, stock_name={stock_name}, 数据行数={data_count}")
        
        # 获取指标数据
        data = idr.get_indicators(stock, date, threshold=threshold)
        if data is None or (hasattr(data, 'empty') and data.empty):
            logging.warning(f"get_indicators 返回空数据: code={code}, date={date}")
            return None
        
        data_count_after = len(data.index) if hasattr(data, 'index') else 0
        logging.info(f"get_indicators 返回数据: code={code}, 数据行数={data_count_after}")
        
        # 获取形态识别数据（可选）
        if include_patterns:
            try:
                stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']
                data = kpr.get_pattern_recognitions(data, stock_column)
                if data is None or (hasattr(data, 'empty') and data.empty):
                    logging.warning(f"get_pattern_recognitions 返回空数据: code={code}，继续处理")
                    # 如果形态识别失败，使用原始数据继续处理
                    data = idr.get_indicators(stock, date, threshold=threshold)
                    if data is None:
                        return None
                else:
                    logging.info(f"get_pattern_recognitions 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")
            except Exception as e:
                logging.warning(f"形态识别处理异常，继续处理: code={code}, error={e}")
                # 如果形态识别失败，使用原始数据继续处理
                data = idr.get_indicators(stock, date, threshold=threshold)
                if data is None:
                    return None
        
        # 重置索引，使用数字索引
        data = data.reset_index(drop=True)
        
        # 转换为字典格式，便于 JSON 序列化
        # 确保日期转换为字符串格式
        dates_list = []
        if 'date' in data.columns:
            for d in data['date'].tolist():
                if d is None:
                    dates_list.append('')
                elif hasattr(d, 'strftime'):  # pandas Timestamp 或 datetime 对象
                    dates_list.append(str(d))
                else:
                    dates_list.append(str(d))
        
        # 辅助函数：将 pandas Series 转换为 Python 原生类型列表（优化版）
        def to_python_list(series, default_value=0.0):
            """
            将 pandas Series 转换为 Python 原生类型列表
            
            参数:
                series: pandas Series
                default_value: 默认值，用于处理 NaN 和 None，默认 0.0
            
            返回:
                Python 原生类型列表
            """
            if series is None:
                return []
            
            # 检查是否是 pandas Series
            if not hasattr(series, 'fillna'):
                # 如果不是 Series，尝试转换为列表
                if isinstance(series, (list, tuple)):
                    return [float(v) if isinstance(v, (int, float)) and not (isinstance(v, float) and np.isnan(v)) else default_value 
                            for v in series]
                return []
            
            if len(series) == 0:
                return []
            
            # 使用更高效的方式处理 NaN
            try:
                # 先尝试直接转换，如果失败再填充 NaN
                result = []
                for val in series:
                    if val is None:
                        result.append(default_value)
                    elif isinstance(val, float) and np.isnan(val):
                        result.append(default_value)
                    elif isinstance(val, (np.integer, np.int64, np.int32, np.int16, np.int8)):
                        result.append(int(val))
                    elif isinstance(val, (np.floating, np.float64, np.float32, np.float16)):
                        result.append(float(val))
                    elif isinstance(val, (int, float)):
                        result.append(float(val))
                    else:
                        # 尝试转换为数字
                        try:
                            result.append(float(val))
                        except (ValueError, TypeError):
                            result.append(default_value)
                return result
            except Exception as e:
                logging.warning(f"to_python_list 转换异常，使用备用方案: {e}")
                # 备用方案：填充 NaN 后转换
                filled = series.fillna(default_value)
                return [float(v) if isinstance(v, (int, float)) else default_value for v in filled]
        
        # 构建基础结果字典
        result = {
            'code': str(code),
            'name': str(stock_name) if stock_name else '',
            'date': str(date) if date else '',
            'dates': dates_list,
            'kline': {},
            'ma': {},
            'volume_ma': {},
            'indicators': []
        }
        
        # 安全地获取 K 线数据
        kline_fields = {
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount',
            'p_change': 'p_change'
        }
        
        for key, field in kline_fields.items():
            if field in data.columns:
                result['kline'][key] = to_python_list(data[field])
            else:
                result['kline'][key] = []
                logging.debug(f"K线字段 {field} 不存在于数据中: code={code}")
        
        # 安全地获取均线数据
        ma_fields = {
            'ma10': 'ma10',
            'ma20': 'ma20',
            'ma50': 'ma50',
            'ma200': 'ma200'
        }
        
        for key, field in ma_fields.items():
            if field in data.columns:
                result['ma'][key] = to_python_list(data[field])
            else:
                result['ma'][key] = []
        
        # 安全地获取成交量均线数据
        volume_ma_fields = {
            'vol_5': 'vol_5',
            'vol_10': 'vol_10'
        }
        
        for key, field in volume_ma_fields.items():
            if field in data.columns:
                result['volume_ma'][key] = to_python_list(data[field])
            else:
                result['volume_ma'][key] = []
        
        # 添加所有指标数据（只添加有数据的指标）
        indicators_count = 0
        for conf in iwd.indicators_dic:
            try:
                indicator_data = {}
                for field in conf.get('dic', []):
                    if field in data.columns:
                        field_data = to_python_list(data[field])
                        # 只添加非空数据
                        if field_data and any(v != 0.0 for v in field_data):
                            indicator_data[field] = field_data
                
                # 只有当指标有数据时才添加
                if indicator_data:
                    result['indicators'].append({
                        'title': str(conf.get('title', '')),
                        'desc': str(conf.get('desc', '')).strip(),  # 移除多余的空白字符
                        'fields': [str(f) for f in conf.get('dic', [])],
                        'data': indicator_data
                    })
                    indicators_count += 1
            except Exception as e:
                logging.warning(f"处理指标 {conf.get('title', 'Unknown')} 时出错: {e}")
                continue
        
        # 数据验证：确保关键字段存在
        if not result['dates'] or len(result['dates']) == 0:
            logging.warning(f"get_indicator_data: 日期列表为空: code={code}")
            return None
        
        if not result['kline'].get('close') or len(result['kline']['close']) == 0:
            logging.warning(f"get_indicator_data: 收盘价数据为空: code={code}")
            return None
        
        logging.info(f"get_indicator_data 成功生成数据: code={code}, 数据点数量={len(result['dates'])}, 指标数量={indicators_count}")
        return result
        
    except Exception as e:
        logging.error(f"visualization.get_indicator_data处理异常: code={code}, error={e}", exc_info=True)
        # 返回一个基本的错误结构，而不是 None，以便前端可以显示错误信息
        return {
            'code': str(code) if code else '',
            'name': str(stock_name) if stock_name else '',
            'date': str(date) if date else '',
            'dates': [],
            'kline': {},
            'ma': {},
            'volume_ma': {},
            'indicators': [],
            'error': str(e)
        }


def get_plot_kline(code, stock, date, stock_name, threshold=360, include_patterns=True):
    """
    生成Bokeh交互式K线图表（HTML格式）
    
    参数:
        code: 股票代码
        stock: 股票历史数据（DataFrame）
        date: 日期
        stock_name: 股票名称
        threshold: 数据阈值，默认360天
        include_patterns: 是否包含K线形态识别，默认True
    
    返回:
        包含 'script' 和 'div' 的字典，如果处理失败返回None
    """
    try:
        # 参数验证
        if not code:
            logging.warning("get_plot_kline: 股票代码为空")
            return None
        
        if stock is None or (hasattr(stock, 'empty') and stock.empty):
            logging.warning(f"get_plot_kline: 股票数据为空: code={code}")
            return None
        
        data_count = len(stock.index) if hasattr(stock, 'index') else 0
        if data_count == 0:
            logging.warning(f"get_plot_kline: 股票数据行数为0: code={code}")
            return None
        
        logging.info(f"get_plot_kline 开始处理: code={code}, date={date}, stock_name={stock_name}, 数据行数={data_count}")
        
        # 获取指标数据
        data = idr.get_indicators(stock, date, threshold=threshold)
        if data is None or (hasattr(data, 'empty') and data.empty):
            logging.warning(f"get_indicators 返回空数据: code={code}, date={date}")
            return None
        
        data_count_after = len(data.index) if hasattr(data, 'index') else 0
        logging.info(f"get_indicators 返回数据: code={code}, 数据行数={data_count_after}")

        # 获取形态识别数据（可选）
        if include_patterns:
            try:
                stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']
                data = kpr.get_pattern_recognitions(data, stock_column)
                if data is None or (hasattr(data, 'empty') and data.empty):
                    logging.warning(f"get_pattern_recognitions 返回空数据: code={code}，继续处理")
                    # 如果形态识别失败，使用原始数据继续处理
                    data = idr.get_indicators(stock, date, threshold=threshold)
                    if data is None:
                        return None
                else:
                    logging.info(f"get_pattern_recognitions 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")
            except Exception as e:
                logging.warning(f"形态识别处理异常，继续处理: code={code}, error={e}")
                # 如果形态识别失败，使用原始数据继续处理
                data = idr.get_indicators(stock, date, threshold=threshold)
                if data is None:
                    return None

        length = len(data.index)
        data['index'] = list(np.arange(length))

        source = ColumnDataSource(data)

        inc = data['close'] >= data['open']
        dec = data['open'] > data['close']
        inc_source = ColumnDataSource(data.loc[inc])
        dec_source = ColumnDataSource(data.loc[dec])

        # 工具条
        tools = pan, box_select, box_zoom, wheel_zoom, zoom_in, zoom_out, undo, redo, reset, save = \
            PanTool(description="平移"), BoxSelectTool(description="方框选取"), BoxZoomTool(description="方框缩放"), \
            WheelZoomTool(description="滚轮缩放"), ZoomInTool(description="放大"), ZoomOutTool(description="缩小"), \
            UndoTool(description="撤销"), RedoTool(description="重做"), ResetTool(description="重置"),\
            SaveTool(description="保存", filename=f"joestock_{code}({date})")
        # 悬停
        tooltips = [('日期', '@date'), ('开盘', '@open'),
                    ('最高', '@high'), ('最低', '@low'),
                    ('收盘', '@close'), ('涨跌', '@quote_change%'),
                    ('金额', '@amount{¥0}'), ('换手', '@turnover%')]

        hover = HoverTool(tooltips=tooltips, description="悬停")

        # 十字瞄准线
        crosshair = CrosshairTool(overlay=[Span(dimension="width", line_dash="dashed", line_width=2),
                                           Span(dimension="height", line_dash="dotted", line_width=2)],
                                  description="十字瞄准线")
        # K线图
        p_kline = figure(width=1000, height=300, x_range=(0, length + 1), min_border_left=80,
                         tools=tools, toolbar_location='above')
        # 均线
        sam_labels = ("close", "ma10", "ma20", "ma50", "ma200")
        for name, color in zip(sam_labels, Spectral11):
            p_kline.line(x='index', y=name, source=source, legend_label=tbs.get_field_cn(name, tbs.STOCK_STATS_DATA),
                         color=color, line_width=1.5, alpha=0.8)
        p_kline.legend.location = "top_left"
        p_kline.legend.click_policy = "hide"

        # 股价柱
        p_kline.segment(x0='index', y0='high', x1='index', y1='low', color='red', source=inc_source)
        p_kline.segment(x0='index', y0='high', x1='index', y1='low', color='green', source=dec_source)
        p_kline.vbar('index', 0.5, 'open', 'close', fill_color='red', line_color='red', source=inc_source,
                     hover_fill_alpha=0.5)
        p_kline.vbar('index', 0.5, 'open', 'close', fill_color='green', line_color='green', source=dec_source,
                     hover_fill_alpha=0.5)
        p_kline.add_tools(hover, crosshair)

        # 形态信息
        pattern_is_show = False # 形态缺省是否显示
        checkboxes_args = {}
        checkboxes_code = """let acts = cb_obj.active;"""
        pattern_labels = []
        i = 0
        for k in stock_column:
            label_cn = stock_column[k]['cn']
            label_mask_u = (data[k] > 0)
            label_data_u = data.loc[label_mask_u].copy()
            isHas = False
            if len(label_data_u.index) > 0:
                label_data_u.loc[:, 'label_cn'] = label_cn
                label_source_u = ColumnDataSource(label_data_u)
                locals()[f'pattern_labels_u_{str(i)}'] = LabelSet(x='index', y='high', text="label_cn",
                                                                  source=label_source_u, x_offset=7, y_offset=5,
                                                                  angle=90, angle_units='deg', text_color='red',
                                                                  text_font_style='bold', text_font_size="9pt", visible=pattern_is_show)
                p_kline.add_layout(locals()[f'pattern_labels_u_{str(i)}'])
                checkboxes_args[f'lsu{str(i)}'] = locals()[f'pattern_labels_u_{str(i)}']
                checkboxes_code = f"{checkboxes_code}lsu{i}.visible = acts.includes({i});"
                pattern_labels.append(label_cn)
                isHas = True

            label_mask_d = (data[k] < 0)
            label_data_d = data.loc[label_mask_d].copy()
            if len(label_data_d.index) > 0:
                label_data_d.loc[:, 'label_cn'] = label_cn
                label_source_d = ColumnDataSource(label_data_d)
                locals()[f'pattern_labels_d_{str(i)}'] = LabelSet(x='index', y='low', text='label_cn',
                                                                  source=label_source_d, x_offset=-7, y_offset=-5,
                                                                  angle=270, angle_units='deg',
                                                                  text_color='green',
                                                                  text_font_style='bold', text_font_size="9pt", visible=pattern_is_show)
                p_kline.add_layout(locals()[f'pattern_labels_d_{str(i)}'])
                checkboxes_args[f'lsd{str(i)}'] = locals()[f'pattern_labels_d_{str(i)}']
                checkboxes_code = f"{checkboxes_code}lsd{i}.visible = acts.includes({i});"
                if not isHas:
                    pattern_labels.append(label_cn)
                    isHas = True
            if isHas:
                i += 1
        p_kline.xaxis.visible = False
        p_kline.min_border_bottom = 0

        # 交易量柱
        p_volume = figure(width=p_kline.width, height=120, x_range=p_kline.x_range,
                          min_border_left=p_kline.min_border_left, tools=tools, toolbar_location=None)
        vol_labels = ("vol_5", "vol_10")
        for name, color in zip(vol_labels, Spectral11):
            p_volume.line(x=data['index'], y=data[name], legend_label=name, color=color, line_width=1.5, alpha=0.8)
        p_volume.legend.location = "top_left"
        p_volume.legend.click_policy = "hide"
        p_volume.vbar('index', 0.5, 0, 'volume', color='red', source=inc_source)
        p_volume.vbar('index', 0.5, 0, 'volume', color='green', source=dec_source)
        p_volume.add_tools(crosshair)
        p_volume.xaxis.major_label_overrides = {i: date for i, date in enumerate(data['date'])}
        # p_volume.xaxis.major_label_orientation = pi / 4

        # 形态复选框
        pattern_checkboxes = CheckboxGroup(labels=pattern_labels, active=list(range(len(pattern_labels))) if pattern_is_show else [])
        # pattern_checkboxes.inline = True
        pattern_checkboxes.height = p_kline.height + p_volume.height
        if checkboxes_args:
            pattern_checkboxes.js_on_change('active', CustomJS(args=checkboxes_args, code=checkboxes_code))
        ck = column(row(pattern_checkboxes))

        # 按钮
        select_all = Button(label="全选")
        select_none = Button(label='全弃')
        select_all.js_on_event("button_click", CustomJS(args={'pcs': pattern_checkboxes, 'pls': pattern_labels},
                                                        code="pcs.active = Array.from(pls, (x, i) => i);"))
        select_none.js_on_event("button_click", CustomJS(args={'pcs': pattern_checkboxes},
                                                         code="pcs.active = [];"))

        # 指标
        tabs = []
        for conf in iwd.indicators_dic:
            p_indicator = figure(width=p_kline.width, height=150, x_range=p_kline.x_range,
                                 min_border_left=p_kline.min_border_left, tools=tools, toolbar_location=None)
            for name, color in zip(conf["dic"], Spectral11):
                if name == 'macdh' or name == 'ppoh':
                    up = [True if val > 0 else False for val in source.data[name]]
                    down = [True if val < 0 else False for val in source.data[name]]
                    view_upper = CDSView(filter=BooleanFilter(up))
                    view_lower = CDSView(filter=BooleanFilter(down))
                    p_indicator.vbar('index', 0.1, 0, name, legend_label=tbs.get_field_cn(name, tbs.STOCK_STATS_DATA),
                                     color='green', source=source, view=view_lower)
                    p_indicator.vbar('index', 0.1, name, 0, legend_label=tbs.get_field_cn(name, tbs.STOCK_STATS_DATA),
                                     color='red', source=source, view=view_upper)
                else:
                    p_indicator.line(x='index', y=name, legend_label=tbs.get_field_cn(name, tbs.STOCK_STATS_DATA),
                                     color=color, source=source, line_width=1.5, alpha=0.8)
            p_indicator.legend.location = "top_left"
            p_indicator.legend.click_policy = "hide"
            p_indicator.add_tools(crosshair)
            p_indicator.xaxis.visible = False
            p_indicator.min_border_bottom = 0
            div_indicator = Div(text=f"""★★★★★指标详细解读：{conf["desc"]}""", width=p_kline.width)
            tabs.append(TabPanel(child=column(p_indicator, row(div_indicator)), title=conf["title"]))
        tabs_indicators = Tabs(tabs=tabs, tabs_location='below', width=p_kline.width, stylesheets=[
            {'.bk-tab': Styles(padding='1px 1.4px', font_size='xx-small'),
             '.bk-tab.bk-active': Styles(background_color='yellow', color='red')}])

        # 关注
        if code.startswith(('1', '5')):
            div_attention = Div()
        else:
            import joestock.lib.database as mdb
            table_name = tbs.TABLE_CN_STOCK_ATTENTION['name']
            _sql = f"SELECT EXISTS(SELECT 1 FROM `{table_name}` WHERE `code` = '{code}')"
            try:
                rc = mdb.executeSqlCount(_sql)
            except Exception as e:
                rc = 0
            if rc == 0:
                cvalue = "0"
                cname = "关注"
            else:
                cvalue = "1"
                cname = "取关"
            div_attention = Div(
                text=f"""<button id="attentionId" value="{cvalue}" onclick="attention('{code}',this);return false;">{cname}</button>""",
                width=47)

        # 东方财富股票页面
        if code.startswith("6"):
            code_name = f"SH{code}"
        else:
            code_name = f"SZ{code}"
        div_dfcf_hq = Div(
            text=f"""<a href="https://quote.eastmoney.com/{code_name}.html" target="_blank">{code}{stock_name}行情</a>""",
            width=150)
        if code.startswith(('1', '5')):
            div_dfcf_zl = Div()
        else:
            div_dfcf_zl = Div(
                text=f"""<a href="https://emweb.eastmoney.com/PC_HSF10/OperationsRequired/Index?code={code_name}" target="_blank">资料</a>""",
                width=40)
        div_dfcf_pr = Div(
            text=f"""形态""",
            width=40)

        # 组合图
        layouts = layout(row(
            column(
                row(children=[div_attention, div_dfcf_hq, div_dfcf_zl, div_dfcf_pr, select_all, select_none], align='end'),
                       p_kline,
                       p_volume, tabs_indicators), ck))
        script, div = components(layouts)
        
        # 验证返回的数据
        if not script or not div:
            logging.error(f"components 返回空数据: code={code}, script长度={len(script) if script else 0}, div长度={len(div) if div else 0}")
            return None
        
        logging.info(f"get_plot_kline 成功生成图形: code={code}, script长度={len(script)}, div长度={len(div)}")
        return {"script": script, "div": div}
    except Exception as e:
        logging.error(f"visualization.get_plot_kline处理异常: code={code}, error={e}", exc_info=True)
    return None


def validate_indicator_data(data):
    """
    验证指标数据的完整性和有效性
    
    参数:
        data: get_indicator_data 返回的数据字典
    
    返回:
        (is_valid, error_message) 元组
    """
    if not data:
        return False, "数据为空"
    
    if not isinstance(data, dict):
        return False, "数据格式错误：不是字典类型"
    
    # 检查必要字段
    required_fields = ['code', 'dates', 'kline', 'ma', 'volume_ma', 'indicators']
    for field in required_fields:
        if field not in data:
            return False, f"缺少必要字段: {field}"
    
    # 检查日期列表
    if not data.get('dates') or len(data['dates']) == 0:
        return False, "日期列表为空"
    
    # 检查K线数据
    kline = data.get('kline', {})
    if not kline.get('close') or len(kline['close']) == 0:
        return False, "收盘价数据为空"
    
    # 检查数据长度一致性
    dates_len = len(data['dates'])
    if kline.get('close') and len(kline['close']) != dates_len:
        return False, f"数据长度不一致: dates={dates_len}, close={len(kline['close'])}"
    
    return True, "数据验证通过"
