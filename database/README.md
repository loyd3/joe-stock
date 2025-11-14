# 数据库初始化说明

本文档说明如何初始化 joestock 股票系统的数据库。

## 数据库要求

- MySQL 5.7+ 或 MariaDB 10.3+
- 主机：127.0.0.1:3306（本地MySQL）
- 数据库名：stock
- 字符集：utf8mb4
- 排序规则：utf8mb4_general_ci

## 初始化方式

### 方式一：使用SQL脚本（推荐）

1. **使用MySQL命令行工具**：
   ```bash
   mysql -u root -p < database/init_database.sql
   ```

2. **使用MySQL客户端（如Navicat、DBeaver等）**：
   - 打开 `database/init_database.sql` 文件
   - 连接到MySQL服务器
   - 执行SQL脚本

3. **使用Python脚本**：
   ```bash
   cd joestock/job
   python init_job.py
   ```

### 方式二：使用Python脚本自动创建

```bash
cd joestock/job
python init_job.py
```

脚本会自动：
1. 检查数据库是否存在，不存在则创建
2. 读取 `database/init_database.sql` 文件
3. 创建所有表结构

## 数据库表说明

### 基础数据表

1. **cn_stock_attention** - 我的关注
2. **cn_stock_spot** - 每日股票数据
3. **cn_stock_spot_buy** - 基本面选股
4. **cn_etf_spot** - 每日ETF数据

### 资金流向表

5. **cn_stock_fund_flow** - 股票资金流向
6. **cn_stock_fund_flow_industry** - 行业资金流向
7. **cn_stock_fund_flow_concept** - 概念资金流向

### 其他数据表

8. **cn_stock_bonus** - 股票分红配送
9. **cn_stock_top** - 股票龙虎榜
10. **cn_stock_blocktrade** - 股票大宗交易

### 分析数据表

11. **cn_stock_foreign_key** - 股票外键
12. **cn_stock_indicators** - 股票指标数据（32种技术指标）
13. **cn_stock_indicators_buy** - 股票指标买入
14. **cn_stock_indicators_sell** - 股票指标卖出
15. **cn_stock_pattern** - 股票K线形态（61种形态）
16. **cn_stock_backtest_data** - 股票回测数据

### 策略选股表（11个策略）

17. **cn_stock_strategy_enter** - 放量上涨策略
18. **cn_stock_strategy_keep_increasing** - 均线多头策略
19. **cn_stock_strategy_parking_apron** - 停机坪策略
20. **cn_stock_strategy_backtrace_ma250** - 回踩年线策略
21. **cn_stock_strategy_breakthrough_platform** - 突破平台策略
22. **cn_stock_strategy_low_backtrace_increase** - 无大幅回撤策略
23. **cn_stock_strategy_turtle_trade** - 海龟交易法则
24. **cn_stock_strategy_high_tight_flag** - 高而窄的旗形策略
25. **cn_stock_strategy_climax_limitdown** - 放量跌停策略
26. **cn_stock_strategy_low_atr** - 低ATR成长策略
27. **cn_stock_strategy_n_shape_low_buy** - N型低吸模式策略

## 表结构特点

- 所有表使用 `utf8mb4` 字符集
- 主键：通常为 `(date, code)` 组合
- 索引：在 `date` 和 `code` 字段上创建索引，提高查询性能
- 存储引擎：InnoDB
- 行格式：Dynamic

## 数据存储说明

所有获取的数据都会自动保存到对应的数据库表中：

1. **基础数据**：通过 `basic_data_daily_job.py` 保存到基础数据表
2. **指标数据**：通过 `indicators_data_daily_job.py` 保存到指标表
3. **K线形态**：通过 `klinepattern_data_daily_job.py` 保存到形态表
4. **策略选股**：通过 `strategy_data_daily_job.py` 保存到策略表
5. **回测数据**：通过 `backtest_data_daily_job.py` 保存到回测表

## 配置数据库连接

系统默认使用本地MySQL数据库（127.0.0.1:3306），数据库名为 `stock`。

在 `.env` 文件或环境变量中配置（可选，如需修改默认值）：

```bash
DB_HOST=127.0.0.1
DB_USER=root
DB_PASSWORD=your_password
DB_DATABASE=stock
DB_PORT=3306
```

## 验证安装

执行以下SQL查询验证表是否创建成功：

```sql
USE stock;
SHOW TABLES;
SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'stock';
```

应该看到27个表。

## 注意事项

1. **备份数据**：在生产环境中，建议定期备份数据库
2. **磁盘空间**：确保有足够的磁盘空间存储历史数据
3. **性能优化**：对于大量历史数据，可以考虑分区表或归档策略
4. **索引维护**：定期检查索引使用情况，优化查询性能

## 故障排除

### 问题1：表已存在错误

如果表已存在，可以：
- 删除现有表：`DROP TABLE IF EXISTS table_name;`
- 或使用 `CREATE TABLE IF NOT EXISTS`（SQL脚本已包含）

### 问题2：字符集错误

确保数据库和表都使用 `utf8mb4` 字符集：
```sql
ALTER DATABASE stock CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

### 问题3：权限不足

确保数据库用户有创建数据库和表的权限：
```sql
GRANT ALL PRIVILEGES ON stock.* TO 'your_user'@'localhost';
FLUSH PRIVILEGES;
```

