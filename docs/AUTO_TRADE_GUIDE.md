# 自动化交易系统配置和使用指南

## 目录

1. [系统概述](#系统概述)
2. [快速开始](#快速开始)
3. [详细配置](#详细配置)
4. [交易策略](#交易策略)
5. [使用方法](#使用方法)
6. [监控和维护](#监控和维护)
7. [故障排除](#故障排除)
8. [最佳实践](#最佳实践)

---

## 系统概述

### 1.1 系统架构

自动化交易系统由以下核心组件构成：

```
┌─────────────────────────────────────────────────────────┐
│                    自动交易系统                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │  策略选股    │  │  信号生成    │  │  AI分析      │ │
│  │  模块        │  │  模块        │  │  模块        │ │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘ │
│         │                  │                  │          │
│         └──────────────────┼──────────────────┘          │
│                            │                             │
│                   ┌────────▼────────┐                    │
│                   │  自动交易引擎   │                    │
│                   │  - 风险控制     │                    │
│                   │  - 订单管理     │                    │
│                   │  - 持仓管理     │                    │
│                   └────────┬────────┘                    │
│                            │                             │
│                   ┌────────▼────────┐                    │
│                   │  券商客户端     │                    │
│                   │  (easytrader)   │                    │
│                   └─────────────────┘                    │
└─────────────────────────────────────────────────────────┘
```

### 1.2 核心功能

- **多策略支持**：龙头战法、动量三线、均线多头、海龟交易等13+种策略
- **智能买卖**：自动识别买入信号，分步卖出控制风险
- **风险控制**：仓位管理、止盈止损、最大持仓限制
- **多用户支持**：每个用户独立配置，互不干扰
- **实时监控**：订单状态同步、持仓更新、每日统计

### 1.3 支持的券商

- 同花顺客户端（ths）
- 国金客户端（gj_client）
- 华泰客户端（ht_client）
- 海通客户端（htzq_client）
- 通用同花顺客户端（universal_client）
- 雪球（xq）
- 广发客户端（gf_client）
- 东方财富（eastmoney）

---

## 快速开始

### 2.1 前置条件

1. **安装依赖**
```bash
pip install easytrader
pip install pandas numpy talib
```

2. **数据库准备**
```bash
# 执行数据库初始化脚本
mysql -u root -p stock < database/init_all.sql
```

3. **券商客户端**
   - 下载并安装对应券商的交易客户端
   - 记录客户端的 xiadan.exe 路径

### 2.2 5分钟快速配置

#### 步骤1：创建配置文件

创建 `config/trade_config.json`：

```json
{
  "strategy_name": "我的自动交易",
  "strategy_type": "strategy",
  "broker": "ths",
  "client_config": {
    "exe_path": "C:/gfzqrzrq/xiadan.exe"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

#### 步骤2：运行策略选股

```bash
# 运行策略数据定时任务，生成选股结果
python joestock/job/strategy_data_daily_job.py
```

#### 步骤3：启动自动交易

```bash
# 启动自动交易策略
python joestock/trade/strategies/auto_strategy_trade.py
```

---

## 详细配置

### 3.1 配置参数说明

#### 基本配置

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| strategy_name | string | 是 | 策略名称 |
| strategy_type | string | 是 | 策略类型：strategy/ai/manual |
| broker | string | 是 | 券商类型 |
| client_config | object | 是 | 客户端配置 |
| is_enabled | boolean | 否 | 是否启用（默认true） |

#### 风险控制参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| max_position_count | int | 10 | 最大持仓数量 |
| max_single_position_ratio | float | 20.0 | 单只股票最大仓位比例(%) |
| max_total_position_ratio | float | 80.0 | 总仓位最大比例(%) |
| min_trade_amount | float | 1000.0 | 最小交易金额(元) |
| max_trade_amount | float | 100000.0 | 最大交易金额(元) |
| stop_loss_ratio | float | 5.0 | 止损比例(%) |
| take_profit_ratio | float | 10.0 | 止盈比例(%) |

#### 交易时间配置

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| trade_time_start | string | 09:30:00 | 交易开始时间 |
| trade_time_end | string | 15:00:00 | 交易结束时间 |

### 3.2 券商客户端配置

#### 同花顺客户端（ths/gf_client）

```json
{
  "broker": "ths",
  "client_config": {
    "exe_path": "C:/gfzqrzrq/xiadan.exe"
  }
}
```

**注意**：需要先手动打开并登录客户端，程序会自动连接。

#### 国金客户端（gj_client）

```json
{
  "broker": "gj_client",
  "client_config": {
    "user": "888888888888",
    "password": "888888"
  }
}
```

#### 华泰客户端（ht_client）

```json
{
  "broker": "ht_client",
  "client_config": {
    "user": "华泰用户名",
    "password": "华泰明文密码",
    "comm_password": "华泰通讯密码"
  }
}
```

#### 雪球（xq）

```json
{
  "broker": "xq",
  "client_config": {
    "cookies": "雪球cookies",
    "portfolio_code": "ZH818559",
    "portfolio_market": "cn"
  }
}
```

### 3.3 通过Web界面配置

1. 访问 `http://localhost:9988/trade`
2. 点击"添加配置"
3. 填写配置信息
4. 保存并启用

---

## 交易策略

### 4.1 策略类型

系统支持三种策略类型：

#### strategy（策略选股）

基于技术指标和形态的策略选股，包括：

1. **龙头战法**（陈小群体系）⭐ 推荐
2. **动量三线**（VIP分批买）⭐ 推荐
3. 均线多头
4. 海龟交易法则
5. 突破平台
6. 停机坪
7. 回踩年线
8. 放量上涨
9. 高而窄的旗形
10. N型低吸模式
11. 低ATR成长
12. 无大幅回撤
13. 放量跌停

#### ai（AI分析）

基于AI分析结果的自动交易，从 `cn_stock_ai_analysis` 表读取分析结果。

#### manual（手动交易）

执行用户手动创建的交易订单。

### 4.2 龙头战法（陈小群体系）

#### 策略说明

龙头战法是基于陈小群情绪龙头理论，筛选市场中具有极高辨识度、合力强、处于主线地位的龙头标的。

#### 核心逻辑

**已爆发龙头**（`cn_stock_strategy_leading_dragon`）：
- ✅ 辨识度核心：最近5天至少2次涨停，或当前2连板以上
- ✅ 市场合力：成交额不低于5亿（主板）或3亿（创业板/科创板）
- ✅ 趋势顺势：收盘价站稳5日、10日均线，且5日均线向上
- ✅ 换手率验证：至少2%，理想状态5%以上

**潜在龙头预警**（`cn_stock_strategy_leading_dragon_potential`）：
- ✅ 资金关注度：成交额连续放大
- ✅ 价格突破：突破20日线或60日线
- ✅ 相对强度：最近5天累计涨幅10%-30%
- ✅ 换手率：3%-15%之间，活跃度上升

#### 使用建议

1. **买入时机**：
   - 龙头战法：适合追涨，捕捉已经启动的龙头
   - 龙头预警：适合提前布局，捕捉即将爆发的潜力股

2. **仓位管理**：
   - 龙头战法：可以重仓（单只最高20%）
   - 龙头预警：建议轻仓试探（单只10%以内）

3. **止损策略**：
   - 跌破5日均线考虑减仓
   - 跌破10日均线坚决止损

### 4.3 动量三线策略

#### 策略说明

动量三线是VIP分批买 + 动量三线卖出的组合策略，基于7/13/40均线系统。

#### 买入信号（VIP分批买）

**买点1**：金叉当日或金叉后价格站上40日线
- 信号强度：⭐⭐⭐
- 建议仓位：30%

**买点2**：金叉后首次回踩7日线 ⭐⭐⭐⭐⭐
- 信号强度：最高
- 建议仓位：40%

**买点3**：再次回踩7日线
- 信号强度：⭐⭐⭐⭐
- 建议仓位：30%

#### 卖出信号（三步卖出法）

**第一步**：7日线死叉13日线（预警）
- 操作：卖出 1/3 仓位
- 目的：预防性减仓

**第二步**：跌破13日均线（减仓）
- 操作：卖出 1/2 剩余仓位
- 目的：控制风险

**第三步**：跌破通道中线（清仓）
- 操作：全部卖出
- 目的：止损离场

#### 使用建议

1. **买入策略**：
   - 优先买点2（回踩7日线）
   - 分批建仓，降低风险

2. **卖出策略**：
   - 严格执行三步卖出
   - 不要一次性清仓，给股票修复机会

3. **适用场景**：
   - 适合趋势明确的股票
   - 不适合震荡市

### 4.4 策略组合建议

#### 组合1：龙头战法 + 动量三线（推荐）⭐⭐⭐⭐⭐

- **选股**：使用龙头战法选出强势股
- **买入**：使用动量三线确定买点
- **卖出**：使用动量三线三步卖出法

**优势**：
- 龙头战法保证选股质量
- 动量三线控制买卖点
- 风险可控，收益稳定

#### 组合2：多策略分散

- **龙头战法**：30%仓位
- **动量三线**：30%仓位
- **其他策略**：40%仓位

**优势**：
- 分散风险
- 捕捉不同类型机会

---

## 使用方法

### 5.1 启动流程

#### 步骤1：运行策略选股

```bash
# 每日开盘前运行，生成选股结果
python joestock/job/strategy_data_daily_job.py
```

这会将选股结果存入数据库表：
- `cn_stock_strategy_leading_dragon` - 龙头战法
- `cn_stock_strategy_leading_dragon_potential` - 龙头预警
- `cn_stock_strategy_momentum_three_line` - 动量三线
- 其他策略表...

#### 步骤2：启动券商客户端

**同花顺客户端**：
1. 手动打开客户端
2. 登录账户
3. 保持客户端运行

**其他客户端**：
- 程序会自动登录（需要配置用户名密码）

#### 步骤3：启动自动交易

```bash
# 方式1：直接运行策略
python joestock/trade/strategies/auto_strategy_trade.py

# 方式2：使用定时任务
python joestock/job/execute_daily_job.py
```

### 5.2 交易执行时间

- **09:35**：开盘后5分钟，执行买入策略
- **每5分钟**：检查持仓，执行卖出策略
- **14:55**：收盘前检查，同步订单和持仓

### 5.3 手动交易

#### 通过API创建订单

```bash
POST /joestock/api/trade/orders
Content-Type: application/json

{
  "code": "000001",
  "name": "平安银行",
  "trade_type": "buy",
  "price": 10.50,
  "amount": 100,
  "reason": "手动买入"
}
```

#### 通过Web界面

1. 访问 `http://localhost:9988/trade/orders`
2. 点击"创建订单"
3. 填写订单信息
4. 提交后会在下次策略执行时自动处理

---

## 监控和维护

### 6.1 日志查看

#### 交易日志

```bash
# 查看交易日志
tail -f joestock/log/auto_strategy_trade.log

# 查看最近100行
tail -n 100 joestock/log/auto_strategy_trade.log
```

#### 日志级别

- **INFO**：正常交易信息
- **WARN**：警告信息（如买入失败）
- **ERROR**：错误信息（如连接失败）

### 6.2 数据库监控

#### 查看订单

```sql
-- 查看今日订单
SELECT * FROM auto_trade_orders
WHERE DATE(created_at) = CURDATE()
ORDER BY created_at DESC;

-- 查看失败订单
SELECT * FROM auto_trade_orders
WHERE status = 'failed'
AND DATE(created_at) = CURDATE();
```

#### 查看持仓

```sql
-- 查看当前持仓
SELECT * FROM auto_trade_positions
WHERE amount > 0
ORDER BY created_at DESC;

-- 查看持仓盈亏
SELECT code, name, amount, cost_price, current_price,
       profit_loss, profit_loss_ratio
FROM auto_trade_positions
WHERE amount > 0;
```

#### 查看统计

```sql
-- 查看每日统计
SELECT * FROM auto_trade_statistics
WHERE date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
ORDER BY date DESC;
```

### 6.3 Web监控界面

访问 `http://localhost:9988/trade` 查看：

- 订单列表
- 持仓情况
- 交易统计
- 策略配置

---

## 故障排除

### 7.1 常见问题

#### Q1: 客户端连接失败

**症状**：
```
ERROR: 连接客户端失败
```

**解决方案**：
1. 检查客户端是否已打开并登录
2. 检查 exe_path 路径是否正确
3. 检查客户端版本是否支持
4. 尝试重启客户端

#### Q2: 买入失败：资金不足

**症状**：
```
WARN: 买入失败: 交易金额超过可用资金
```

**解决方案**：
1. 检查账户可用资金
2. 调整 `max_trade_amount` 参数
3. 减少 `max_position_count` 参数

#### Q3: 策略没有选出股票

**症状**：
```
INFO: 获取到 0 只策略选股股票
```

**解决方案**：
1. 检查策略选股任务是否运行
2. 检查数据库表是否有数据
3. 检查策略参数是否过于严格
4. 查看策略日志了解详情

#### Q4: 卖出失败：持仓不足

**症状**：
```
WARN: 卖出失败: 卖出数量超过可用数量
```

**解决方案**：
1. 检查持仓是否可用（T+1限制）
2. 检查是否有冻结持仓
3. 同步持仓数据

#### Q5: 动量三线卖出信号不触发

**症状**：
持仓一直不卖出

**解决方案**：
1. 检查是否有历史数据（至少40天）
2. 检查均线计算是否正确
3. 查看日志了解信号检查情况
4. 手动检查股票是否符合卖出条件

### 7.2 调试模式

#### 启用详细日志

修改 `auto_strategy_trade.py`：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

#### 测试模式

```python
# 在 init() 方法中添加
self.test_mode = True  # 测试模式，不实际下单
```

### 7.3 紧急处理

#### 立即停止交易

```bash
# 方式1：停止进程
ps aux | grep auto_strategy_trade
kill -9 <进程ID>

# 方式2：禁用配置
# 在数据库中设置 is_enabled = 0
UPDATE auto_trade_config SET is_enabled = 0 WHERE id = 1;
```

#### 清空待处理订单

```sql
-- 取消所有待处理订单
UPDATE auto_trade_orders
SET status = 'cancelled'
WHERE status = 'pending';
```

---

## 最佳实践

### 8.1 配置建议

#### 保守型配置

```json
{
  "max_position_count": 5,
  "max_single_position_ratio": 15.0,
  "max_total_position_ratio": 60.0,
  "stop_loss_ratio": 3.0,
  "take_profit_ratio": 8.0
}
```

**适用场景**：
- 新手用户
- 小资金账户
- 风险厌恶型

#### 激进型配置

```json
{
  "max_position_count": 15,
  "max_single_position_ratio": 25.0,
  "max_total_position_ratio": 90.0,
  "stop_loss_ratio": 8.0,
  "take_profit_ratio": 15.0
}
```

**适用场景**：
- 经验丰富用户
- 大资金账户
- 风险偏好型

#### 龙头战法专用配置

```json
{
  "strategy_names": ["龙头战法", "龙头预警"],
  "max_position_count": 8,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 20.0
}
```

### 8.2 使用建议

#### 1. 策略选择

- **新手**：建议使用龙头战法 + 动量三线
- **进阶**：可以添加均线多头、海龟交易等
- **高级**：自定义策略组合

#### 2. 仓位管理

- **总仓位**：不超过80%
- **单只股票**：不超过20%
- **新股票**：先试探10%，确认后加仓

#### 3. 风险控制

- **止损**：严格执行，不要心存侥幸
- **止盈**：分批止盈，不要一次性清仓
- **动量三线**：优先使用动量三线卖出信号

#### 4. 监控频率

- **开盘前**：检查策略选股结果
- **盘中**：每小时检查一次持仓
- **收盘后**：查看当日交易统计

#### 5. 定期维护

- **每日**：查看交易日志
- **每周**：分析交易统计，调整策略
- **每月**：回顾策略表现，优化参数

### 8.3 安全注意事项

#### 1. 密码安全

- 不要将配置文件提交到代码仓库
- 定期更换交易密码
- 使用强密码

#### 2. 资金安全

- 设置合理的交易金额上限
- 不要将全部资金用于自动交易
- 保留应急资金

#### 3. 系统安全

- 定期备份数据库
- 定期更新系统
- 监控异常登录

#### 4. 交易安全

- 测试模式验证后再实盘
- 小资金试运行
- 逐步增加仓位

---

## 附录

### A. 数据库表结构

#### auto_trade_config

交易配置表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 主键 |
| user_id | int | 用户ID |
| strategy_name | varchar | 策略名称 |
| strategy_type | varchar | 策略类型 |
| broker | varchar | 券商类型 |
| client_config_json | text | 客户端配置 |
| config_json | text | 其他配置 |
| is_enabled | tinyint | 是否启用 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

#### auto_trade_orders

交易订单表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 主键 |
| user_id | int | 用户ID |
| config_id | int | 配置ID |
| code | varchar | 股票代码 |
| name | varchar | 股票名称 |
| trade_type | varchar | 交易类型 |
| order_type | varchar | 订单类型 |
| price | decimal | 委托价格 |
| amount | int | 委托数量 |
| status | varchar | 订单状态 |
| strategy_name | varchar | 策略名称 |
| reason | text | 交易原因 |
| created_at | datetime | 创建时间 |

#### auto_trade_positions

持仓表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | int | 主键 |
| user_id | int | 用户ID |
| code | varchar | 股票代码 |
| name | varchar | 股票名称 |
| amount | int | 持仓数量 |
| cost_price | decimal | 成本价 |
| current_price | decimal | 当前价 |
| profit_loss | decimal | 盈亏金额 |
| profit_loss_ratio | decimal | 盈亏比例 |
| strategy_name | varchar | 策略名称 |
| created_at | datetime | 创建时间 |

### B. API接口

#### 获取配置

```
GET /joestock/api/trade/config?config_id=1
```

#### 创建/更新配置

```
POST /joestock/api/trade/config
Content-Type: application/json

{配置JSON}
```

#### 创建订单

```
POST /joestock/api/trade/orders
Content-Type: application/json

{订单JSON}
```

#### 查询订单

```
GET /joestock/api/trade/orders?status=pending
```

#### 查询持仓

```
GET /joestock/api/trade/positions
```

### C. 相关文档

- [easytrader 使用文档](../joestock/trade/usage.md)
- [交易配置用户指南](./TRADE_CONFIG_USER_GUIDE.md)
- [策略开发指南](./STRATEGY_DEVELOPMENT.md)

---

**更新时间**: 2026-02-16
**版本**: v2.0
**作者**: Joe Stock Team
