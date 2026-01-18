# 股票追踪功能说明

## 功能概述

股票追踪功能允许用户追踪关注或持仓的股票，系统会每天自动分析这些股票并给出买点和卖点建议。

## 功能特性

1. **股票追踪管理**
   - 手动添加追踪股票
   - 从持仓自动导入
   - 支持设置优先级和备注
   - 支持激活/停用追踪

2. **每日分析**
   - 自动分析追踪股票
   - 生成买点、卖点、持有建议
   - 提供目标价、止损价等关键价格
   - 包含市场分析、基本面分析、情绪分析、新闻分析

3. **批量操作**
   - 批量分析多个股票
   - 批量管理追踪列表

## 数据库表结构

### stock_tracking (股票追踪表)
- `id`: 主键
- `user_id`: 用户ID
- `code`: 股票代码
- `name`: 股票名称
- `market_type`: 市场类型（A股/港股/美股）
- `tracking_type`: 追踪类型（manual/position/auto）
- `is_active`: 是否激活
- `priority`: 优先级
- `notes`: 备注
- `last_analysis_date`: 最后分析日期
- `next_analysis_date`: 下次分析日期

### stock_tracking_analysis (追踪分析结果表)
- `id`: 主键
- `tracking_id`: 追踪ID
- `user_id`: 用户ID
- `code`: 股票代码
- `analysis_date`: 分析日期
- `buy_signal`: 买入信号
- `sell_signal`: 卖出信号
- `hold_signal`: 持有信号
- `buy_price`: 建议买入价
- `sell_price`: 建议卖出价
- `target_price`: 目标价
- `stop_loss_price`: 止损价
- `confidence`: 置信度
- `risk_level`: 风险等级
- `decision`: 决策（buy/sell/hold）
- `reasoning`: 分析理由
- `market_report`: 市场分析报告
- `fundamentals_report`: 基本面分析报告
- `sentiment_report`: 情绪分析报告
- `news_report`: 新闻分析报告
- `full_analysis`: 完整分析结果（JSON）

## API接口

### 1. 获取追踪列表
```
GET /joestock/api/stock-tracking
参数:
  - code: 股票代码（可选）
  - is_active: 是否激活（可选，0/1）
  - include_positions: 是否包含持仓信息（可选，true/false）
```

### 2. 添加追踪
```
POST /joestock/api/stock-tracking
Body:
{
  "code": "000001",
  "name": "平安银行",
  "market_type": "A股",
  "tracking_type": "manual",
  "priority": 0,
  "notes": "备注信息"
}
```

### 3. 更新追踪
```
PUT /joestock/api/stock-tracking
Body:
{
  "id": 1,
  "name": "平安银行",
  "is_active": 1,
  "priority": 10,
  "notes": "更新备注"
}
```

### 4. 删除追踪
```
DELETE /joestock/api/stock-tracking?id=1
或
DELETE /joestock/api/stock-tracking?code=000001
```

### 5. 获取分析结果
```
GET /joestock/api/stock-tracking/analysis
参数:
  - tracking_id: 追踪ID（可选）
  - code: 股票代码（可选）
  - analysis_date: 分析日期（可选）
  - limit: 返回数量（可选，默认10）
```

### 6. 触发分析
```
POST /joestock/api/stock-tracking/analysis
Body:
{
  "tracking_id": 1,
  "code": "000001",
  "analysis_date": "2025-01-20"
}
```

## 使用步骤

### 1. 初始化数据库
执行数据库脚本创建表：
```sql
source database/stock_tracking_tables.sql
```

### 2. 添加追踪股票
- 方式1: 在前端页面手动添加
- 方式2: 从持仓导入（自动导入所有持仓股票）
- 方式3: 通过API添加

### 3. 执行分析
- 单个分析: 点击"分析"按钮
- 批量分析: 选择多个股票后点击"批量分析"

### 4. 查看结果
- 在追踪列表中查看最新分析日期
- 点击"查看"按钮查看详细分析结果
- 分析结果包含：
  - 买入/卖出/持有建议
  - 建议买入价、卖出价
  - 目标价、止损价
  - 置信度和风险等级
  - 详细的分析报告

## 定时任务（可选）

可以创建定时任务每天自动分析所有激活的追踪股票：

```python
# 示例：每天收盘后自动分析
def daily_tracking_analysis():
    db = mdb.DB()
    # 获取所有激活的追踪股票
    sql = "SELECT * FROM stock_tracking WHERE is_active = 1"
    trackings = db.query(sql)
    
    for tracking in trackings:
        # 调用分析API或直接调用分析函数
        # ...
```

## 注意事项

1. 分析任务在后台异步执行，不会阻塞请求
2. 分析结果会保存到数据库，可以查看历史分析记录
3. 建议在交易日收盘后执行分析，以获得更准确的数据
4. 分析结果仅供参考，不构成投资建议
