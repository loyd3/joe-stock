# 自动交易系统使用文档

## 概述

自动交易系统是基于策略选股结果的自动化交易功能，支持风险控制、订单管理、持仓管理和交易监控。

## 功能特性

### 1. 风险控制

- **最大持仓数量**：限制同时持有的股票数量
- **单股仓位限制**：限制单只股票的最大仓位比例
- **总仓位限制**：限制总仓位占资金的比例
- **交易金额限制**：限制最小和最大单次交易金额
- **止盈止损**：自动执行止盈和止损策略
- **交易时间控制**：限制交易时间段

### 2. 订单管理

- **订单创建**：自动创建买入和卖出订单
- **订单跟踪**：跟踪订单状态（待成交、已成交、部分成交、已取消、失败）
- **订单查询**：支持按状态筛选和分页查询
- **订单日志**：记录所有订单操作

### 3. 持仓管理

- **持仓同步**：自动同步券商持仓到数据库
- **持仓监控**：实时监控持仓盈亏
- **止盈止损**：自动执行止盈止损策略

### 4. 交易统计

- **每日统计**：统计每日交易次数、盈亏、持仓等
- **历史统计**：查看历史交易统计数据
- **资产统计**：统计总资产、可用资金等

### 5. 交易日志

- **日志记录**：记录所有交易操作和错误
- **日志分类**：按类型分类（交易、错误、警告、信息）
- **日志查询**：支持按类型筛选和分页查询

## 系统架构

### 核心模块

1. **AutoTradeEngine** (`joestock/trade/auto_trade_engine.py`)
   - 自动交易引擎
   - 风险控制
   - 订单管理
   - 持仓管理

2. **RiskController** (`joestock/trade/auto_trade_engine.py`)
   - 风险检查
   - 交易时间检查
   - 止盈止损计算

3. **OrderManager** (`joestock/trade/auto_trade_engine.py`)
   - 订单创建和更新
   - 订单查询
   - 交易日志记录

4. **PositionManager** (`joestock/trade/auto_trade_engine.py`)
   - 持仓更新
   - 持仓查询
   - 持仓同步

### 交易策略

**auto_strategy_trade.py** (`joestock/trade/strategies/auto_strategy_trade.py`)
- 基于策略选股结果的自动交易
- 从数据库读取策略选股结果
- 自动执行买入和卖出
- 止盈止损管理

## 数据库表结构

### 1. auto_trade_config - 交易配置表

存储交易配置信息，包括风险控制参数、交易时间等。

### 2. auto_trade_orders - 交易订单表

存储所有交易订单，包括买入和卖出订单。

### 3. auto_trade_positions - 交易持仓表

存储当前持仓信息。

### 4. auto_trade_logs - 交易日志表

存储所有交易日志。

### 5. auto_trade_statistics - 交易统计表

存储每日交易统计数据。

详细表结构请参考：`database/create_auto_trade_tables.sql`

## 使用步骤

### 1. 初始化数据库

执行 SQL 脚本创建表：

```bash
mysql -u root -p stock < database/create_auto_trade_tables.sql
```

### 2. 配置交易客户端

编辑 `joestock/config/trade_client.json`：

```json
{
  "user": "交易账号",
  "password": "交易密码",
  "exe_path": "交易软件路径"
}
```

### 3. 配置交易策略

在 `joestock/trade/strategies/auto_strategy_trade.py` 中配置：

```python
# 策略配置
self.strategy_names = []  # 要执行的策略列表，空列表表示执行所有策略
self.max_buy_per_day = 5  # 每天最大买入数量
self.buy_amount_per_stock = 10000  # 每只股票买入金额（元）
self.sell_profit_ratio = 0.10  # 止盈比例（10%）
self.sell_loss_ratio = -0.05  # 止损比例（-5%）
```

### 4. 启动交易服务

```bash
cd joestock/bin
python run_trade.bat  # Windows
# 或
bash run_trade.sh     # Linux/Mac
```

### 5. Web 界面管理

访问 `http://localhost:9988/trade` 进行交易管理：

- **交易配置**：创建和管理交易配置
- **订单管理**：查看和管理交易订单
- **持仓管理**：查看当前持仓
- **交易统计**：查看交易统计数据
- **交易日志**：查看交易日志

## 交易流程

### 买入流程

1. 策略选股结果生成（每日17:00后）
2. 交易策略读取选股结果（每日9:35）
3. 风险检查（资金、仓位、时间等）
4. 创建买入订单
5. 执行买入操作
6. 更新持仓信息
7. 记录交易日志

### 卖出流程

1. 定时检查持仓（每5分钟）
2. 计算盈亏比例
3. 检查止盈止损条件
4. 风险检查
5. 创建卖出订单
6. 执行卖出操作
7. 更新持仓信息
8. 记录交易日志

## 风险控制参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| max_position_count | 最大持仓数量 | 10 |
| max_single_position_ratio | 单股最大仓位比例（%） | 20% |
| max_total_position_ratio | 总仓位最大比例（%） | 80% |
| min_trade_amount | 最小交易金额（元） | 1000 |
| max_trade_amount | 最大单次交易金额（元） | 100000 |
| stop_loss_ratio | 止损比例（%） | 5% |
| take_profit_ratio | 止盈比例（%） | 10% |
| trade_time_start | 交易开始时间 | 09:30:00 |
| trade_time_end | 交易结束时间 | 15:00:00 |

## 注意事项

### ⚠️ 风险提示

1. **实盘交易风险**：自动交易涉及真实资金，请谨慎使用
2. **策略风险**：策略选股结果仅供参考，不保证盈利
3. **系统风险**：系统故障可能导致交易失败或重复交易
4. **市场风险**：股市有风险，投资需谨慎

### 使用建议

1. **测试环境**：建议先在测试环境或模拟账户中测试
2. **小额测试**：首次使用建议设置较小的交易金额
3. **监控交易**：定期检查交易订单和持仓情况
4. **及时止损**：设置合理的止损比例，控制风险
5. **策略优化**：根据实际情况调整策略参数

### 常见问题

**Q: 如何停止自动交易？**

A: 在 Web 界面中禁用交易配置，或停止交易服务。

**Q: 如何查看交易记录？**

A: 在 Web 界面的"订单管理"和"交易日志"中查看。

**Q: 如何修改交易策略？**

A: 编辑 `joestock/trade/strategies/auto_strategy_trade.py` 文件，修改策略参数。

**Q: 交易失败怎么办？**

A: 查看"交易日志"中的错误信息，检查交易配置和账户状态。

## 相关文档

- [交易引擎源码](joestock/trade/auto_trade_engine.py)
- [自动交易策略](joestock/trade/strategies/auto_strategy_trade.py)
- [数据库表结构](database/create_auto_trade_tables.sql)
- [easytrader 使用文档](joestock/trade/usage.md)

