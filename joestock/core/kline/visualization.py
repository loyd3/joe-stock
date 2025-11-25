#!/usr/bin/env python3
# -*- coding: utf-8 -*-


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


def get_indicator_data(code, stock, date, stock_name):
    """
    获取指标原始数据，用于前端渲染
    返回包含 K 线数据和指标数据的字典
    """
    threshold = 360
    try:
        logging.info(f"get_indicator_data 开始处理: code={code}, date={date}, stock_name={stock_name}, 数据行数={len(stock.index) if hasattr(stock, 'index') else 'N/A'}")
        
        # 获取指标数据
        data = idr.get_indicators(stock, date, threshold=threshold)
        if data is None:
            logging.warning(f"get_indicators 返回 None: code={code}, date={date}")
            return None
        logging.info(f"get_indicators 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")
        
        # 获取形态识别数据
        stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']
        data = kpr.get_pattern_recognitions(data, stock_column)
        if data is None:
            logging.warning(f"get_pattern_recognitions 返回 None: code={code}")
            return None
        logging.info(f"get_pattern_recognitions 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")
        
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
        
        # 辅助函数：将 pandas Series 转换为 Python 原生类型列表
        def to_python_list(series):
            """将 pandas Series 转换为 Python 原生类型列表"""
            if series is None or len(series) == 0:
                return []
            # 填充 NaN 为 0，然后转换为列表
            filled = series.fillna(0)
            # 转换为 Python 原生类型
            result = []
            for val in filled:
                if val is None or (isinstance(val, float) and np.isnan(val)):
                    result.append(0.0)
                elif isinstance(val, (np.integer, np.int64, np.int32)):
                    result.append(int(val))
                elif isinstance(val, (np.floating, np.float64, np.float32)):
                    result.append(float(val))
                else:
                    result.append(float(val) if isinstance(val, (int, float)) else 0.0)
            return result
        
        result = {
            'code': str(code),
            'name': str(stock_name) if stock_name else '',
            'date': str(date) if date else '',
            'dates': dates_list,
            'kline': {
                'open': to_python_list(data['open']) if 'open' in data.columns else [],
                'high': to_python_list(data['high']) if 'high' in data.columns else [],
                'low': to_python_list(data['low']) if 'low' in data.columns else [],
                'close': to_python_list(data['close']) if 'close' in data.columns else [],
                'volume': to_python_list(data['volume']) if 'volume' in data.columns else [],
                'amount': to_python_list(data['amount']) if 'amount' in data.columns else [],
                'p_change': to_python_list(data['p_change']) if 'p_change' in data.columns else [],
            },
            'ma': {
                'ma10': to_python_list(data['ma10']) if 'ma10' in data.columns else [],
                'ma20': to_python_list(data['ma20']) if 'ma20' in data.columns else [],
                'ma50': to_python_list(data['ma50']) if 'ma50' in data.columns else [],
                'ma200': to_python_list(data['ma200']) if 'ma200' in data.columns else [],
            },
            'volume_ma': {
                'vol_5': to_python_list(data['vol_5']) if 'vol_5' in data.columns else [],
                'vol_10': to_python_list(data['vol_10']) if 'vol_10' in data.columns else [],
            },
            'indicators': []
        }
        
        # 添加所有指标数据
        for conf in iwd.indicators_dic:
            indicator_data = {}
            for field in conf['dic']:
                if field in data.columns:
                    indicator_data[field] = to_python_list(data[field])
            if indicator_data:
                result['indicators'].append({
                    'title': str(conf['title']),
                    'desc': str(conf['desc']),
                    'fields': [str(f) for f in conf['dic']],  # 确保字段名是字符串
                    'data': indicator_data
                })
        
        logging.info(f"get_indicator_data 成功生成数据: code={code}, 数据点数量={len(result['dates'])}, 指标数量={len(result['indicators'])}")
        return result
        
    except Exception as e:
        logging.error(f"visualization.get_indicator_data处理异常：{e}", exc_info=True)
    return None


def get_plot_kline(code, stock, date, stock_name):
    plot_list = []
    threshold = 360
    try:
        logging.info(f"get_plot_kline 开始处理: code={code}, date={date}, stock_name={stock_name}, 数据行数={len(stock.index) if hasattr(stock, 'index') else 'N/A'}")
        data = idr.get_indicators(stock, date, threshold=threshold)
        if data is None:
            logging.warning(f"get_indicators 返回 None: code={code}, date={date}")
            return None
        logging.info(f"get_indicators 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")

        stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']
        data = kpr.get_pattern_recognitions(data, stock_column)
        if data is None:
            logging.warning(f"get_pattern_recognitions 返回 None: code={code}")
            return None
        logging.info(f"get_pattern_recognitions 返回数据: code={code}, 数据行数={len(data.index) if hasattr(data, 'index') else 'N/A'}")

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
            text=f"""<a href="https://www.ljjyy.com/archives/2023/04/100718.html" target="_blank">形态</a>""",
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
        logging.error(f"visualization.get_plot_kline处理异常：{e}", exc_info=True)
    return None
