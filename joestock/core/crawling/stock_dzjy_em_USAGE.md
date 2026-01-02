# stock_dzjy_em.py 使用情况说明

## 文件位置
`joestock/core/crawling/stock_dzjy_em.py`

## 主要功能
从东方财富网获取大宗交易相关数据，包括：
- 市场统计
- 每日明细
- 每日统计
- 活跃A股统计
- 活跃营业部统计
- 营业部排行

---

## 使用位置

### 1. 主要使用：`joestock/core/stockfetch.py`

**导入方式**：
```python
import joestock.core.crawling.stock_dzjy_em as sde
```

**使用函数**：
- `fetch_stock_blocktrade_data(date)` - 获取大宗交易每日统计数据

**代码位置**：第 356-375 行

**具体实现**：
```python
def fetch_stock_blocktrade_data(date):
    date_str = date.strftime("%Y%m%d")
    try:
        data = sde.stock_dzjy_mrtj(start_date=date_str, end_date=date_str)
        if data is None or len(data.index) == 0:
            return None

        columns = list(tbs.TABLE_CN_STOCK_BLOCKTRADE['columns'])
        columns.insert(0, 'index')
        data.columns = columns
        data = data.loc[data['code'].apply(is_a_stock)]
        data.drop('index', axis=1, inplace=True)
        return data
    except TypeError:
        logging.error("处理异常：目前还没有大宗交易数据，请17:00点后再获取！")
        return None
    except Exception as e:
        logging.error(f"stockfetch.fetch_stock_blocktrade_data处理异常：{e}")
    return None
```

**功能说明**：
- 调用 `stock_dzjy_mrtj()` 获取指定日期的大宗交易每日统计
- 过滤出A股数据（通过 `is_a_stock()` 函数）
- 标准化数据列名以匹配数据库表结构
- 返回处理后的 DataFrame

---

### 2. 定时任务使用：`joestock/job/basic_data_other_daily_job.py`

**间接使用**：通过 `stockfetch.fetch_stock_blocktrade_data()` 调用

**使用函数**：
- `save_stock_blocktrade_data(date)` - 保存大宗交易数据到数据库

**代码位置**：第 46-64 行

**具体实现**：
```python
def save_stock_blocktrade_data(date):
    try:
        data = stf.fetch_stock_blocktrade_data(date)
        if data is None or len(data.index) == 0:
            return

        table_name = tbs.TABLE_CN_STOCK_BLOCKTRADE['name']
        # 删除老数据
        if mdb.checkTableIsExist(table_name):
            del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
            mdb.executeSql(del_sql)
            cols_type = None
        else:
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_BLOCKTRADE['columns'])

        mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
    except Exception as e:
        logging.error(f"basic_data_other_daily_job.save_stock_blocktrade_data处理异常：{e}")
```

**功能说明**：
- 调用 `stockfetch.fetch_stock_blocktrade_data()` 获取数据
- 删除该日期的旧数据（避免重复）
- 将新数据插入到数据库表 `TABLE_CN_STOCK_BLOCKTRADE`
- 使用 `date` 和 `code` 作为唯一键

**定时任务入口**：
```python
def main():
    runt.run_with_args(save_stock_blocktrade_data)  # 第 249 行
```

---

## 数据流程

```
stock_dzjy_em.py
    ↓
    stock_dzjy_mrtj()  # 获取大宗交易每日统计
    ↓
stockfetch.py
    ↓
    fetch_stock_blocktrade_data()  # 数据过滤和标准化
    ↓
basic_data_other_daily_job.py
    ↓
    save_stock_blocktrade_data()  # 保存到数据库
    ↓
数据库表: TABLE_CN_STOCK_BLOCKTRADE
```

---

## 数据库表结构

**表名**：`TABLE_CN_STOCK_BLOCKTRADE`（在 `joestock/core/tablestructure.py` 中定义）

**主要字段**（根据代码推断）：
- `date` - 交易日期
- `code` - 股票代码
- `name` - 股票名称
- `close_price` - 收盘价
- `pct_change` - 涨跌幅
- `deal_price` - 成交价
- `premium_ratio` - 折溢率
- `deal_num` - 成交笔数
- `volume` - 成交总量
- `deal_amt` - 成交总额
- `turnover_rate` - 成交总额/流通市值

---

## 使用场景

1. **每日数据更新**：
   - 通过定时任务 `basic_data_other_daily_job.py` 每日自动获取并保存大宗交易数据
   - 通常在交易日收盘后执行（17:00 后）

2. **数据查询**：
   - 从数据库表 `TABLE_CN_STOCK_BLOCKTRADE` 查询历史大宗交易数据
   - 用于分析、报表等功能

3. **数据分析**：
   - 分析大宗交易对股价的影响
   - 跟踪机构和大户的交易行为
   - 识别潜在的投资机会

---

## 注意事项

1. **数据获取时间**：
   - 大宗交易数据通常在交易日收盘后（17:00）才能获取
   - 如果过早获取，可能会抛出 `TypeError` 异常

2. **数据过滤**：
   - 只保存 A 股数据（通过 `is_a_stock()` 过滤）
   - 过滤掉 B 股、基金、债券等其他类型

3. **错误处理**：
   - 如果数据为空或获取失败，函数会返回 `None`
   - 异常会被捕获并记录到日志中

4. **数据去重**：
   - 保存数据前会先删除该日期的旧数据
   - 使用 `date` 和 `code` 作为唯一键

---

## 其他可用函数（未在项目中使用）

虽然 `stock_dzjy_em.py` 提供了多个函数，但项目中目前只使用了 `stock_dzjy_mrtj()`。

其他可用函数包括：
- `stock_dzjy_sctj()` - 市场统计
- `stock_dzjy_mrmx()` - 每日明细
- `stock_dzjy_hygtj()` - 活跃A股统计
- `stock_dzjy_hyyybtj()` - 活跃营业部统计
- `stock_dzjy_yybph()` - 营业部排行

这些函数可以在需要时直接调用，用于获取更详细的大宗交易分析数据。

---

## 相关文件

- `joestock/core/stockfetch.py` - 数据获取封装
- `joestock/job/basic_data_other_daily_job.py` - 定时任务
- `joestock/core/tablestructure.py` - 数据库表结构定义
- `joestock/lib/database.py` - 数据库操作工具

