# pattern_recognitions.py 功能说明

## 文件位置
`joestock/core/pattern/pattern_recognitions.py`

## 主要功能
**K线形态识别模块** - 使用 TA-Lib 库识别股票K线图中的经典技术形态，帮助判断市场趋势和交易信号。

---

## 核心函数

### 1. `get_pattern_recognitions(data, stock_column, end_date=None, threshold=120, calc_threshold=None)`

**功能**：批量识别K线形态，为历史数据添加形态识别结果

**参数**：
- `data`: 包含K线数据的 DataFrame（必须有 open, high, low, close 列）
- `stock_column`: 形态识别配置字典（从 `tbs.STOCK_KLINE_PATTERN_DATA['columns']` 获取）
- `end_date`: 截止日期（可选），只处理该日期之前的数据
- `threshold`: 返回的数据行数（默认120），取最近的N条数据
- `calc_threshold`: 计算时使用的数据行数（可选），用于限制计算范围

**返回**：
- 包含形态识别结果的 DataFrame，每个形态字段的值：
  - `> 0`: 看涨信号（买入信号）
  - `< 0`: 看跌信号（卖出信号）
  - `0`: 无该形态

**处理流程**：
1. 根据 `end_date` 过滤数据（如果提供）
2. 根据 `calc_threshold` 限制计算范围（如果提供）
3. 遍历所有形态识别函数，为每行数据计算形态
4. 根据 `threshold` 返回最近N条数据

**示例**：
```python
import joestock.core.pattern.pattern_recognitions as kpr
import joestock.core.tablestructure as tbs

# 获取形态识别配置
stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']

# 识别形态（处理最近120天的数据）
data_with_patterns = kpr.get_pattern_recognitions(
    stock_data, 
    stock_column,
    threshold=120
)
```

---

### 2. `get_pattern_recognition(code_name, data, stock_column, date=None, calc_threshold=12)`

**功能**：识别单个股票在指定日期的K线形态

**参数**：
- `code_name`: 元组 `(date, code)`，包含日期和股票代码
- `data`: 包含K线数据的 DataFrame
- `stock_column`: 形态识别配置字典
- `date`: 指定日期（可选），如果不提供则使用 `code_name[0]`
- `calc_threshold`: 计算时使用的数据行数（默认12）

**返回**：
- 如果识别到形态：返回包含形态识别结果的 Series（包含 code 和所有形态字段）
- 如果没有识别到形态：返回 `None`

**处理流程**：
1. 确定截止日期
2. 调用 `get_pattern_recognitions()` 获取形态识别结果
3. 检查是否有非零的形态值
4. 如果有形态，返回最后一条数据（包含 code 字段）

**示例**：
```python
import joestock.core.pattern.pattern_recognitions as kpr
import joestock.core.tablestructure as tbs

# 获取形态识别配置
stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']

# 识别单个股票的形态
code_name = ('2024-01-01', '000001')
pattern_result = kpr.get_pattern_recognition(
    code_name,
    stock_data,
    stock_column,
    date=None,
    calc_threshold=12
)

if pattern_result is not None:
    print(f"股票 {pattern_result['code']} 识别到形态")
    # 检查具体形态
    if pattern_result['three_black_crows'] < 0:
        print("识别到三只乌鸦（看跌信号）")
```

---

## 支持的K线形态

系统支持 **61种** K线形态识别，基于 TA-Lib 库实现。形态分为两类：

### 看涨形态（值为正数）
- **晨星** (`morning_star`): 早晨之星，预示上涨
- **锤头** (`hammer`): 锤头线，底部反转信号
- **倒锤头** (`inverted_hammer`): 倒锤头线，可能反转
- **三线打击** (`three_line_strike`): 三线打击，看涨信号
- **吞噬模式** (`engulfing_pattern`): 看涨吞噬，强势买入信号
- **弃婴** (`abandoned_baby`): 弃婴形态，强烈看涨
- 等等...

### 看跌形态（值为负数）
- **三只乌鸦** (`three_black_crows`): 三只乌鸦，强烈看跌
- **两只乌鸦** (`tow_crows`): 两只乌鸦，看跌信号
- **乌云压顶** (`dark_cloud_cover`): 乌云压顶，看跌反转
- **暮星** (`evening_star`): 暮星，顶部反转信号
- **上吊线** (`hanging_man`): 上吊线，看跌信号
- **射击之星** (`shooting_star`): 射击之星，看跌信号
- 等等...

### 中性形态（值为0表示无该形态）
- **十字星** (`doji`): 十字星，表示市场犹豫
- **长脚十字** (`long_legged_doji`): 长脚十字，市场不确定
- 等等...

**完整形态列表**请参考 `joestock/core/tablestructure.py` 中的 `STOCK_KLINE_PATTERN_DATA` 定义。

---

## 使用位置

### 1. K线可视化 (`joestock/core/kline/visualization.py`)

**使用函数**：`get_pattern_recognitions()`

**用途**：
- 在生成K线图表时识别形态
- 在图表上标注形态位置（如三只乌鸦、晨星等）
- 支持用户切换显示/隐藏形态标注

**代码位置**：
```python
import joestock.core.pattern.pattern_recognitions as kpr

# 获取形态识别数据
stock_column = tbs.STOCK_KLINE_PATTERN_DATA['columns']
data = kpr.get_pattern_recognitions(data, stock_column)
```

---

### 2. 每日形态识别任务 (`joestock/job/klinepattern_data_daily_job.py`)

**使用函数**：`get_pattern_recognition()`

**用途**：
- 每日定时任务，批量识别所有股票的K线形态
- 将识别结果保存到数据库 `cn_stock_pattern_recognitions` 表
- 用于后续的形态分析和选股

**代码位置**：
```python
import joestock.core.pattern.pattern_recognitions as kpr

# 批量识别形态
future_to_data = {
    executor.submit(
        kpr.get_pattern_recognition, 
        k, stocks[k], data_column, date=date
    ): k 
    for k in stocks
}
```

---

## 数据流程

```
股票历史数据 (DataFrame)
  ↓
get_pattern_recognitions()
  ├─ 过滤数据（按日期、数量）
  ├─ 遍历形态识别函数
  │   ├─ tl.CDL2CROWS (两只乌鸦)
  │   ├─ tl.CDL3BLACKCROWS (三只乌鸦)
  │   ├─ tl.CDLMORNINGSTAR (晨星)
  │   └─ ... (其他58种形态)
  └─ 返回带形态识别结果的 DataFrame
      ↓
保存到数据库或用于图表展示
```

---

## 形态识别原理

### TA-Lib 库
系统使用 **TA-Lib (Technical Analysis Library)** 进行形态识别。

### 识别方法
每个形态都有对应的识别函数（如 `tl.CDL3BLACKCROWS`），函数接收：
- `open`: 开盘价数组
- `high`: 最高价数组
- `low`: 最低价数组
- `close`: 收盘价数组

函数返回：
- `> 0`: 识别到看涨形态
- `< 0`: 识别到看跌形态
- `0`: 未识别到该形态

### 形态判断标准
每种形态都有严格的技术标准，例如：

**三只乌鸦**：
- 连续三根阴线
- 每根阴线的收盘价都低于前一根
- 每根阴线的开盘价都在前一根的实体范围内
- 表示强烈的看跌信号

**晨星**：
- 第一根：大阴线
- 第二根：小实体（可以是阳线或阴线），与第一根有跳空
- 第三根：大阳线，收盘价深入第一根阴线实体
- 表示底部反转，看涨信号

---

## 使用场景

### 1. **技术分析**
- 识别关键反转点
- 判断趋势变化
- 寻找买卖时机

### 2. **选股策略**
- 基于形态筛选股票
- 结合其他指标进行综合分析
- 自动化交易信号生成

### 3. **图表展示**
- 在K线图上标注形态
- 帮助用户理解市场走势
- 提供视觉化的交易信号

### 4. **数据存储**
- 每日批量识别并保存
- 用于历史形态分析
- 支持形态统计和回测

---

## 注意事项

### 1. **数据要求**
- 需要完整的OHLC（开盘、最高、最低、收盘）数据
- 数据必须按时间顺序排列
- 建议至少提供12-20天的历史数据（某些形态需要多根K线）

### 2. **形态识别限制**
- 形态识别不是100%准确，需要结合其他指标
- 某些形态可能同时出现，需要综合分析
- 形态信号需要结合市场环境判断

### 3. **性能考虑**
- 批量识别时使用线程池并行处理
- 大量数据时建议限制计算范围（`calc_threshold`）
- 形态识别结果可以缓存，避免重复计算

### 4. **错误处理**
- 如果数据不足，函数会返回 `None`
- 单个形态识别失败不会影响其他形态
- 建议在生产环境中添加异常处理

---

## 相关文件

- `joestock/core/tablestructure.py` - 形态识别配置定义
- `joestock/core/kline/visualization.py` - K线图表生成（使用形态识别）
- `joestock/job/klinepattern_data_daily_job.py` - 每日形态识别任务
- `joestock/core/indicator/calculate_indicator.py` - 技术指标计算（配合使用）

---

## 总结

`pattern_recognitions.py` 是**K线形态识别**的核心模块，它：

1. **识别61种经典K线形态**，帮助判断市场趋势
2. **提供批量识别功能**，支持历史数据分析
3. **提供单股票识别功能**，用于实时分析
4. **集成到K线图表**，可视化展示形态
5. **支持定时任务**，每日批量识别并保存

形态识别是技术分析的重要组成部分，结合技术指标、基本面分析等，可以更全面地评估股票的投资价值。

