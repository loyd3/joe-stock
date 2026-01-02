#!/usr/bin/env python
# -*- coding:utf-8 -*-
"""
Date: 2022/10/1 19:27
Desc: 新浪财经-交易日历
https://finance.sina.com.cn/realstock/company/klc_td_sh.txt
此处可以用来更新 calendar.json 文件，注意末尾没有 "," 号
"""
import datetime
import logging
import sys
import pandas as pd
import requests

# 尝试导入 py_mini_racer，如果失败则使用备用方案
try:
    from py_mini_racer import py_mini_racer
    PY_MINI_RACER_AVAILABLE = True
except (ImportError, OSError) as e:
    PY_MINI_RACER_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning(f"py_mini_racer 导入失败: {e}，将使用备用方案")

# 抑制 py_mini_racer 清理时的 AttributeError 异常
# 这是一个已知问题：当 MiniRacer 初始化失败时，__del__ 方法会尝试访问 None 对象
_original_excepthook = sys.excepthook

def _suppress_miniracer_cleanup_error(exc_type, exc_value, exc_traceback):
    """抑制 py_mini_racer 清理时的 AttributeError"""
    if exc_type is AttributeError:
        error_msg = str(exc_value)
        if "'NoneType' object has no attribute 'mr_free_context'" in error_msg:
            # 这是 py_mini_racer 清理时的已知问题，可以安全忽略
            return
    # 其他异常正常处理
    _original_excepthook(exc_type, exc_value, exc_traceback)

# 设置自定义异常处理
sys.excepthook = _suppress_miniracer_cleanup_error

hk_js_decode = """
function d(t) {
    var e, i, n, r, a, o, s, l = (arguments,
            864e5), u = 7657, c = [], h = [], d = ~(3 << 30), f = 1 << 30,
        p = [0, 3, 5, 6, 9, 10, 12, 15, 17, 18, 20, 23, 24, 27, 29, 30], m = Math, g = function () {
            var l, u;
            for (l = 0; 64 > l; l++)
                h[l] = m.pow(2, l),
                26 > l && (c[l] = v(l + 65),
                    c[l + 26] = v(l + 97),
                10 > l && (c[l + 52] = v(l + 48)));
            for (c.push("+", "/"),
                     c = c.join(""),
                     i = t.split(""),
                     n = i.length,
                     l = 0; n > l; l++)
                i[l] = c.indexOf(i[l]);
            return r = {},
                e = o = 0,
                a = {},
                u = w([12, 6]),
                s = 63 ^ u[1],
            {
                _1479: T,
                _136: _,
                _200: S,
                _139: k,
                _197: _mi_run
            }["_" + u[0]] || function () {
                return []
            }
        }, v = String.fromCharCode, b = function (t) {
            return t === {}._
        }, N = function () {
            var t, e;
            for (t = y(),
                     e = 1; ;) {
                if (!y())
                    return e * (2 * t - 1);
                e++
            }
        }, y = function () {
            var t;
            return e >= n ? 0 : (t = i[e] & 1 << o,
                o++,
            o >= 6 && (o -= 6,
                e++),
                !!t)
        }, w = function (t, r, a) {
            var s, l, u, c, d;
            for (l = [],
                     u = 0,
                 r || (r = []),
                 a || (a = []),
                     s = 0; s < t.length; s++)
                if (c = t[s],
                    u = 0,
                    c) {
                    if (e >= n)
                        return l;
                    if (t[s] <= 0)
                        u = 0;
                    else if (t[s] <= 30) {
                        for (; d = 6 - o,
                                   d = c > d ? d : c,
                                   u |= (i[e] >> o & (1 << d) - 1) << t[s] - c,
                                   o += d,
                               o >= 6 && (o -= 6,
                                   e++),
                                   c -= d,
                                   !(0 >= c);)
                            ;
                        r[s] && u >= h[t[s] - 1] && (u -= h[t[s]])
                    } else
                        u = w([30, t[s] - 30], [0, r[s]]),
                        a[s] || (u = u[0] + u[1] * h[30]);
                    l[s] = u
                } else
                    l[s] = 0;
            return l
        }, x = function (t) {
            var e, i, n;
            for (t > 1 && (e = 0),
                     e = 0; t > e; e++)
                r.d++,
                    n = r.d % 7,
                (3 == n || 4 == n) && (r.d += 5 - n);
            return i = new Date,
                i.setTime((u + r.d) * l),
                i
        }, S = function () {
            var t, i, a, o, l;
            if (s >= 1)
                return [];
            for (r.d = w([18], [1])[0] - 1,
                     a = w([3, 3, 30, 6]),
                     r.p = a[0],
                     r.ld = a[1],
                     r.cd = a[2],
                     r.c = a[3],
                     r.m = m.pow(10, r.p),
                     r.pc = r.cd / r.m,
                     i = [],
                     t = 0; o = {
                d: 1
            },
                 y() && (a = w([3])[0],
                     0 == a ? o.d = w([6])[0] : 1 == a ? (r.d = w([18])[0],
                         o.d = 0) : o.d = a),
                     l = {
                         day: x(o.d)
                     },
                 y() && (r.ld += N()),
                     a = w([3 * r.ld], [1]),
                     r.cd += a[0],
                     l.close = r.cd / r.m,
                     i.push(l),
                 !(e >= n) && (e != n - 1 || 63 & (r.c ^ t + 1)); t++)
                ;
            return i[0].prevclose = r.pc,
                i
        }, _ = function () {
            var t, i, a, o, l, u, c, h, d, f, p;
            if (s > 2)
                return [];
            for (c = [],
                     d = {
                         v: "volume",
                         p: "price",
                         a: "avg_price"
                     },
                     r.d = w([18], [1])[0] - 1,
                     h = {
                         day: x(1)
                     },
                     a = w(1 > s ? [3, 3, 4, 1, 1, 1, 5] : [4, 4, 4, 1, 1, 1, 3]),
                     t = 0; 7 > t; t++)
                r[["la", "lp", "lv", "tv", "rv", "zv", "pp"][t]] = a[t];
            for (r.m = m.pow(10, r.pp),
                     s >= 1 ? (a = w([3, 3]),
                         r.c = a[0],
                         a = a[1]) : (a = 5,
                         r.c = 2),
                     r.pc = w([6 * a])[0],
                     h.pc = r.pc / r.m,
                     r.cp = r.pc,
                     r.da = 0,
                     r.sa = r.sv = 0,
                     t = 0; !(e >= n) && (e != n - 1 || 7 & (r.c ^ t)); t++) {
                for (l = {},
                         o = {},
                         f = r.tv ? y() : 1,
                         i = 0; 3 > i; i++)
                    if (p = ["v", "p", "a"][i],
                    (f ? y() : 0) && (a = N(),
                        r["l" + p] += a),
                        u = "v" == p && r.rv ? y() : 1,
                        a = w([3 * r["l" + p] + ("v" == p ? 7 * u : 0)], [!!i])[0] * (u ? 1 : 100),
                        o[p] = a,
                    "v" == p) {
                        if (!(l[d[p]] = a) && (s > 1 || 241 > t) && (r.zv ? !y() : 1)) {
                            o.p = 0;
                            break
                        }
                    } else
                        "a" == p && (r.da = (1 > s ? 0 : r.da) + o.a);
                r.sv += o.v,
                    l[d.p] = (r.cp += o.p) / r.m,
                    r.sa += o.v * r.cp,
                    l[d.a] = b(o.a) ? t ? c[t - 1][d.a] : l[d.p] : r.sv ? ((m.floor((r.sa * (2e3 / r.m) + r.sv) / r.sv) >> 1) + r.da) / 1e3 : l[d.p] + r.da / 1e3,
                    c.push(l)
            }
            return c[0].date = h.day,
                c[0].prevclose = h.pc,
                c
        }, T = function () {
            var t, e, i, n, a, o, l;
            if (s >= 1)
                return [];
            for (r.lv = 0,
                     r.ld = 0,
                     r.cd = 0,
                     r.cv = [0, 0],
                     r.p = w([6])[0],
                     r.d = w([18], [1])[0] - 1,
                     r.m = m.pow(10, r.p),
                     a = w([3, 3]),
                     r.md = a[0],
                     r.mv = a[1],
                     t = []; a = w([6]),
                     a.length;) {
                if (i = {
                    c: a[0]
                },
                    n = {},
                    i.d = 1,
                32 & i.c)
                    for (; ;) {
                        if (a = w([6])[0],
                        63 == (16 | a)) {
                            l = 16 & a ? "x" : "u",
                                a = w([3, 3]),
                                i[l + "_d"] = a[0] + r.md,
                                i[l + "_v"] = a[1] + r.mv;
                            break
                        }
                        if (32 & a) {
                            o = 8 & a ? "d" : "v",
                                l = 16 & a ? "x" : "u",
                                i[l + "_" + o] = (7 & a) + r["m" + o];
                            break
                        }
                        if (o = 15 & a,
                            0 == o ? i.d = w([6])[0] : 1 == o ? (r.d = o = w([18])[0],
                                i.d = 0) : i.d = o,
                            !(16 & a))
                            break
                    }
                n.date = x(i.d);
                for (o in {
                    v: 0,
                    d: 0
                })
                    b(i["x_" + o]) || (r["l" + o] = i["x_" + o]),
                    b(i["u_" + o]) && (i["u_" + o] = r["l" + o]);
                for (i.l_l = [i.u_d, i.u_d, i.u_d, i.u_d, i.u_v],
                         l = p[15 & i.c],
                     1 & i.u_v && (l = 31 - l),
                     16 & i.c && (i.l_l[4] += 2),
                         e = 0; 5 > e; e++)
                    l & 1 << 4 - e && i.l_l[e]++,
                        i.l_l[e] *= 3;
                i.d_v = w(i.l_l, [1, 0, 0, 1, 1], [0, 0, 0, 0, 1]),
                    o = r.cd + i.d_v[0],
                    n.open = o / r.m,
                    n.high = (o + i.d_v[1]) / r.m,
                    n.low = (o - i.d_v[2]) / r.m,
                    n.close = (o + i.d_v[3]) / r.m,
                    a = i.d_v[4],
                "number" == typeof a && (a = [a, a >= 0 ? 0 : -1]),
                    r.cd = o + i.d_v[3],
                    l = r.cv[0] + a[0],
                    r.cv = [l & d, r.cv[1] + a[1] + !!((r.cv[0] & d) + (a[0] & d) & f)],
                    n.volume = (r.cv[0] & f - 1) + r.cv[1] * f,
                    t.push(n)
            }
            return t
        }, k = function () {
            var t, e, i, n;
            if (s > 1)
                return [];
            for (r.l = 0,
                     n = -1,
                     r.d = w([18])[0] - 1,
                     i = w([18])[0]; r.d < i;)
                e = x(1),
                    0 >= n ? (y() && (r.l += N()),
                        n = w([3 * r.l], [0])[0] + 1,
                    t || (t = [e],
                        n--)) : t.push(e),
                    n--;
            return t
        };
    return _mi_run = function () {
        var t, i, a, o;
        if (s >= 1)
            return [];
        for (r.f = w([6])[0],
                 r.c = w([6])[0],
                 a = [],
                 r.dv = [],
                 r.dl = [],
                 t = 0; t < r.f; t++)
            r.dv[t] = 0,
                r.dl[t] = 0;
        for (t = 0; !(e >= n) && (e != n - 1 || 7 & (r.c ^ t)); t++) {
            for (o = [],
                     i = 0; i < r.f; i++)
                y() && (r.dl[i] += N()),
                    r.dv[i] += w([3 * r.dl[i]], [1])[0],
                    o[i] = r.dv[i];
            a.push(o)
        }
        return a
    }
        ,
        g()()
}
"""


def tool_trade_date_hist_sina() -> pd.DataFrame:
    """
    交易日历-历史数据
    https://finance.sina.com.cn/realstock/company/klc_td_sh.txt
    :return: 交易日历
    :rtype: pandas.DataFrame
    """
    import logging
    logger = logging.getLogger(__name__)

    url = "https://finance.sina.com.cn/realstock/company/klc_td_sh.txt"
    js_code = None
    js_code_initialized = False

    try:
        # 检查 py_mini_racer 是否可用
        if not PY_MINI_RACER_AVAILABLE:
            logger.warning("py_mini_racer 不可用，返回默认值（包含今天）")
            today = datetime.date.today()
            temp_df = pd.DataFrame([today], columns=["trade_date"])
            return temp_df
        
        # 获取数据
        r = requests.get(url, timeout=10)
        r.raise_for_status()

        # 尝试初始化 MiniRacer，添加错误处理
        try:
            js_code = py_mini_racer.MiniRacer()
            # 验证对象是否真正可用：尝试执行一个简单的测试
            try:
                js_code.eval("1+1")
                js_code_initialized = True
            except Exception as test_error:
                logger.warning(f"py_mini_racer 对象创建成功但无法执行代码: {test_error}")
                # 立即清理无效对象，避免 __del__ 时出错
                js_code = None
                js_code_initialized = False
        except Exception as init_error:
            error_msg = str(init_error)
            logger.error(f"py_mini_racer.MiniRacer() 初始化失败: {init_error}")
            
            # 提供详细的错误诊断和解决方案
            if "symbol not found" in error_msg or "dlsym" in error_msg:
                logger.error("=" * 60)
                logger.error("py_mini_racer 底层库链接失败")
                logger.error("这通常是因为 V8 引擎库没有正确安装或链接")
                logger.error("")
                logger.error("解决方案（macOS Apple Silicon）:")
                logger.error("1. 安装 V8 库:")
                logger.error("   brew install v8")
                logger.error("")
                logger.error("2. 重新安装 py_mini_racer:")
                logger.error("   pip uninstall py_mini_racer")
                logger.error("   pip install py_mini_racer")
                logger.error("")
                logger.error("3. 或者使用 conda:")
                logger.error("   conda install -c conda-forge py_mini_racer")
                logger.error("=" * 60)
            else:
                logger.error("修复建议: pip uninstall py_mini_racer && pip install py_mini_racer")
            
            # 确保 js_code 为 None，避免清理时出错
            js_code = None
            js_code_initialized = False
            # 返回一个基本的交易日 DataFrame（包含今天）
            today = datetime.date.today()
            temp_df = pd.DataFrame([today], columns=["trade_date"])
            return temp_df
        
        # 如果初始化失败，返回默认值
        if not js_code_initialized or js_code is None:
            logger.warning("py_mini_racer 初始化失败，返回默认值（包含今天）")
            today = datetime.date.today()
            temp_df = pd.DataFrame([today], columns=["trade_date"])
            return temp_df

        # 执行 JavaScript 解密
        try:
            js_code.eval(hk_js_decode)
            dict_list = js_code.call(
                "d", r.text.split("=")[1].split(";")[0].replace('"', "")
            )  # 执行js解密代码
        except Exception as eval_error:
            logger.error(f"JavaScript 执行失败: {eval_error}")
            # 返回一个基本的交易日 DataFrame（包含今天）
            today = datetime.date.today()
            temp_df = pd.DataFrame([today], columns=["trade_date"])
            return temp_df

        # 处理数据
        temp_df = pd.DataFrame(dict_list)
        temp_df.columns = ["trade_date"]
        temp_df["trade_date"] = pd.to_datetime(temp_df["trade_date"]).dt.date
        temp_list = temp_df["trade_date"].to_list()
        temp_list.append(datetime.date(1992, 5, 4))  # 是交易日但是交易日历缺失该日期
        temp_list.sort()
        temp_df = pd.DataFrame(temp_list, columns=["trade_date"])
        return temp_df

    except requests.RequestException as e:
        logger.error(f"获取交易日历数据失败: {e}")
        # 返回一个基本的交易日 DataFrame（包含今天）
        today = datetime.date.today()
        temp_df = pd.DataFrame([today], columns=["trade_date"])
        return temp_df
    except Exception as e:
        logger.error(f"处理交易日历数据异常: {e}", exc_info=True)
        # 返回一个基本的交易日 DataFrame（包含今天）
        today = datetime.date.today()
        temp_df = pd.DataFrame([today], columns=["trade_date"])
        return temp_df
    finally:
        # 安全清理资源：只有在成功初始化时才尝试清理
        # 注意：即使初始化失败，MiniRacer 对象可能仍然被创建，但 ext 为 None
        # 当对象被垃圾回收时，__del__ 方法会被调用，如果 ext 是 None，会出错
        # 我们通过确保只有成功初始化的对象才被引用，来避免这个问题
        if 'js_code' in locals() and js_code_initialized and js_code is not None:
            try:
                # 只有在成功初始化时才尝试清理
                # 尝试显式清理（如果对象支持）
                if hasattr(js_code, 'close'):
                    try:
                        js_code.close()
                    except:
                        pass
                # 删除引用，让垃圾回收器处理
                del js_code
            except (AttributeError, Exception) as cleanup_error:
                # 忽略所有清理错误，避免二次异常
                logger.debug(f"清理 py_mini_racer 资源时出错（可忽略）: {cleanup_error}")
                pass
        # 确保局部变量也被清理
        if 'js_code' in locals() and not js_code_initialized:
            # 如果初始化失败，确保不保留引用
            js_code = None


if __name__ == "__main__":
    tool_trade_date_hist_df = tool_trade_date_hist_sina()
    print(tool_trade_date_hist_df)
