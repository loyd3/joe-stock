# 项目结构说明

本文档详细说明 joestock 股票系统的项目结构。

## 目录结构

### 根目录文件

- `README.md` - 项目主要说明文档
- `CONTRIBUTING.md` - 贡献指南
- `CHANGELOG.md` - 更新日志
- `PROJECT_STRUCTURE.md` - 项目结构说明（本文档）
- `requirements.txt` - 生产环境依赖
- `requirements-dev.txt` - 开发环境依赖
- `setup.py` - Python包安装配置
- `.env.example` - 环境变量配置示例
- `LICENSE` - 许可证文件

### joestock/ - 主应用目录

#### bin/ - 运行脚本
- `run_job.bat/sh` - 运行数据抓取和分析任务
- `run_web.bat/sh` - 启动Web服务
- `run_trade.bat/sh` - 启动交易服务
- `run_cron.bat/sh` - 运行定时任务
- `restart_web.sh` - 重启Web服务

#### core/ - 核心功能模块

**strategy/** - 选股策略模块（11个策略）
- `enter.py` - 放量上涨策略
- `keep_increasing.py` - 均线多头策略
- `parking_apron.py` - 停机坪策略
- `backtrace_ma250.py` - 回踩年线策略
- `breakthrough_platform.py` - 突破平台策略
- `low_backtrace_increase.py` - 无大幅回撤策略
- `turtle_trade.py` - 海龟交易法则
- `high_tight_flag.py` - 高而窄的旗形策略
- `climax_limitdown.py` - 放量跌停策略
- `low_atr.py` - 低ATR成长策略
- `n_shape_low_buy.py` - N型低吸模式策略（新增）

**crawling/** - 数据抓取模块
- `stock_hist_em.py` - 股票历史数据抓取
- `stock_fund_em.py` - 股票资金流向抓取
- `stock_lhb_em.py` - 龙虎榜数据抓取
- `fund_etf_em.py` - ETF数据抓取
- `trade_date_hist.py` - 交易日历抓取

**indicator/** - 指标计算模块
- `calculate_indicator.py` - 技术指标计算（32种指标）

**pattern/** - K线形态识别
- `pattern_recognitions.py` - 61种K线形态识别

**backtest/** - 回测模块
- `rate_stats.py` - 收益率统计

#### job/ - 定时任务模块

- `init_job.py` - 数据库初始化
- `basic_data_daily_job.py` - 基础数据抓取
- `basic_data_other_daily_job.py` - 其他基础数据抓取（包括基本面选股）
- `indicators_data_daily_job.py` - 指标计算任务
- `klinepattern_data_daily_job.py` - K线形态识别任务
- `strategy_data_daily_job.py` - 策略选股任务
- `backtest_data_daily_job.py` - 回测数据任务
- `execute_daily_job.py` - 整体作业执行
- `export_results.py` - 结果导出任务

#### lib/ - 工具库

- `database.py` - 数据库操作
- `config.py` - 统一配置管理（新增）
- `trade_time.py` - 交易时间处理
- `run_template.py` - 任务运行模板
- `singleton_type.py` - 单例模式
- `version.py` - 版本信息

#### web/ - Web服务

- `web_service.py` - Web服务主程序
- `base.py` - 基础Handler
- `dataTableHandler.py` - 数据表Handler
- `dataIndicatorsHandler.py` - 指标数据Handler
- `templates/` - HTML模板
- `static/` - 静态资源（CSS、JS、图片）

#### trade/ - 交易模块

- `trade_service.py` - 交易服务主程序
- `robot/` - 交易机器人引擎
- `strategies/` - 交易策略

#### config/ - 配置文件

- `trade_client.json` - 交易客户端配置

#### export/ - 导出文件目录

- 按时间戳组织的导出文件
- 包含策略选股结果和指标数据的Excel文件

#### log/ - 日志文件

- `stock_execute_job.log` - 任务执行日志
- `stock_web.log` - Web服务日志
- `stock_trade.log` - 交易服务日志

### docs/ - 项目文档

- `README.md` - 文档索引
- `STRATEGY_DEVELOPMENT.md` - 策略开发指南
- `DEPLOYMENT.md` - 部署指南

### examples/ - 示例代码

- `strategy_example.py` - 策略开发示例

### tests/ - 测试代码

- `test_strategy.py` - 策略测试示例

### docker/ - Docker配置

- `Dockerfile` - Docker镜像构建文件
- `build.sh` - 构建脚本

### supervisor/ - Supervisor配置

- `supervisord.conf` - Supervisor配置文件

## 数据流

1. **数据抓取** (`crawling/`) → 数据库
2. **指标计算** (`indicator/`) → 数据库
3. **形态识别** (`pattern/`) → 数据库
4. **策略选股** (`strategy/`) → 数据库
5. **回测验证** (`backtest/`) → 数据库
6. **结果展示** (`web/`) ← 数据库
7. **结果导出** (`export_results.py`) → Excel文件

## 配置管理

### 环境变量配置

使用 `.env` 文件管理配置（参考 `.env.example`）：

```bash
# 数据库配置
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_DATABASE=instockdb
DB_PORT=3306
```

### 统一配置模块

使用 `joestock/lib/config.py` 统一管理配置：

```python
from joestock.lib.config import config

db_config = config.get_db_config()
```

## 扩展开发

### 添加新策略

1. 在 `joestock/core/strategy/` 创建策略文件
2. 实现 `check()` 函数
3. 在 `tablestructure.py` 中注册
4. 参考 `docs/STRATEGY_DEVELOPMENT.md`

### 添加新指标

1. 在 `joestock/core/indicator/calculate_indicator.py` 中添加
2. 在 `tablestructure.py` 中定义表结构

### 添加新数据源

1. 在 `joestock/core/crawling/` 创建抓取模块
2. 在 `joestock/job/` 创建对应的任务文件

## 最佳实践

1. **配置管理**：使用环境变量，不要硬编码敏感信息
2. **错误处理**：添加完善的异常处理
3. **日志记录**：使用logging模块记录重要操作
4. **代码规范**：遵循PEP 8规范
5. **文档更新**：修改代码时同步更新文档

