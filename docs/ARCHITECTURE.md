# joestock 系统架构文档

## 目录

- [系统概述](#系统概述)
- [整体架构](#整体架构)
- [技术栈](#技术栈)
- [核心模块](#核心模块)
- [数据流](#数据流)
- [前后端架构](#前后端架构)
- [数据库设计](#数据库设计)
- [部署架构](#部署架构)
- [扩展开发](#扩展开发)

## 系统概述

**joestock** 是一个功能完整的股票量化分析系统，通过多源数据抓取、指标计算与策略筛选，为二级市场研究提供可复用的流水线。

### 核心功能

1. **数据抓取**：股票、ETF、行业、概念等日线数据
2. **技术指标**：32+ 种技术指标计算
3. **K线形态**：61 种 K 线形态识别
4. **策略选股**：12+ 种选股策略
5. **回测验证**：策略回测和成功率验证
6. **自动交易**：支持自动交易（需配置）
7. **AI分析**：基于大语言模型的智能分析
8. **Web界面**：现代化 Web 界面展示

## 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户层                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Web界面  │  │  移动端   │  │  API接口  │  │  命令行   │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────┐
│                      应用服务层                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │  Web服务     │  │  定时任务     │  │  交易服务     │    │
│  │  (Tornado)   │  │  (Cron Jobs) │  │  (Trade Bot)  │    │
│  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────┐
│                      业务逻辑层                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │数据抓取  │  │指标计算  │  │形态识别  │  │策略选股  │   │
│  │(Crawling)│  │(Indicator)│  │(Pattern) │  │(Strategy)│   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │回测验证  │  │AI分析    │  │数据管理  │                 │
│  │(Backtest)│  │(AI Agent)│  │(Management)│              │
│  └──────────┘  └──────────┘  └──────────┘                 │
└─────────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────┐
│                      数据存储层                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │  MySQL   │  │  缓存    │  │  文件    │                 │
│  │ (主数据库)│  │ (Cache)  │  │ (Export) │                 │
│  └──────────┘  └──────────┘  └──────────┘                 │
└─────────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────────┐
│                      外部数据源                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │ 东方财富  │  │  AKShare │  │  其他    │                 │
│  │ (EastMoney)│ │  (Data)  │  │ (Others) │                 │
│  └──────────┘  └──────────┘  └──────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

## 技术栈

### 后端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.8+ | 主要开发语言 |
| Tornado | 6.x | 异步 Web 框架 |
| MySQL/MariaDB | 5.7+ | 关系型数据库 |
| TA-Lib | 0.4.0+ | 技术指标计算库 |
| pandas | Latest | 数据处理和分析 |
| numpy | Latest | 数值计算 |
| Bokeh | Latest | 数据可视化 |

### 前端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | 3.x | 前端框架 |
| TypeScript | 5.x | 类型支持 |
| Element Plus | Latest | UI 组件库 |
| Vite | Latest | 构建工具 |
| Vue Router | 4.x | 路由管理 |
| Pinia | 2.x | 状态管理 |
| Axios | Latest | HTTP 客户端 |

### AI 技术栈

| 技术 | 用途 |
|------|------|
| LangChain | AI Agent 框架 |
| OpenAI API | 大语言模型接口 |
| DeepSeek API | 大语言模型接口 |
| DashScope API | 大语言模型接口 |

## 核心模块

### 1. 数据抓取模块 (`core/crawling/`)

负责从各种数据源抓取股票相关数据：

- **stock_hist_em.py**: 股票历史数据抓取（东方财富）
- **stock_fund_em.py**: 股票资金流向抓取
- **stock_lhb_em.py**: 龙虎榜数据抓取
- **stock_fhps_em.py**: 分红配送数据抓取
- **stock_dzjy_em.py**: 大宗交易数据抓取
- **fund_etf_em.py**: ETF 数据抓取
- **trade_date_hist.py**: 交易日历抓取

### 2. 指标计算模块 (`core/indicator/`)

基于 TA-Lib 和 pandas 计算技术指标：

- **calculate_indicator.py**: 32+ 种技术指标计算
  - MACD, KDJ, RSI, BOLL, CCI, WR, VR, ROC, DMI, ATR, DMA, OBV, SAR, PSY, BRAR, EMV, BIAS, TEMA, MFI, VWMA, PPO, WT, Supertrend, DPO, VHF, RVI, FI, ENE, STOCHRSI, TRIX, CR 等

### 3. K线形态识别模块 (`core/pattern/`)

识别 61 种 K 线形态：

- **pattern_recognitions.py**: K 线形态识别算法
  - 支持经典烛形识别（如：三只乌鸦、晨星、暮星、锤头等）
  - 支持批量标注与信号权重配置

### 4. 策略选股模块 (`core/strategy/`)

12+ 种选股策略：

- **enter.py**: 放量上涨策略
- **keep_increasing.py**: 均线多头策略
- **parking_apron.py**: 停机坪策略
- **backtrace_ma250.py**: 回踩年线策略
- **breakthrough_platform.py**: 突破平台策略
- **low_backtrace_increase.py**: 无大幅回撤策略
- **turtle_trade.py**: 海龟交易法则
- **high_tight_flag.py**: 高而窄的旗形策略
- **climax_limitdown.py**: 放量跌停策略
- **low_atr.py**: 低ATR成长策略
- **n_shape_low_buy.py**: N型低吸模式策略
- **fundamentals.py**: 基本面选股策略

### 5. 回测模块 (`core/backtest/`)

策略回测和验证：

- **rate_stats.py**: 收益率统计和回测分析

### 6. Web 服务模块 (`web/`)

提供 Web 界面和 API 接口：

#### 后端模块化架构

```
web/
├── modules/              # 模块化架构
│   ├── base.py         # 模块基类
│   ├── registry.py     # 模块注册表
│   ├── loader.py       # 模块加载器
│   ├── stock_data/     # 股票数据模块
│   ├── ai_analysis/     # AI分析模块
│   ├── system_management/ # 系统管理模块
│   └── user/           # 用户模块
├── web_service.py      # Web服务主程序
├── base.py             # 基础Handler
└── frontend/           # 前端代码
    ├── src/
    │   ├── config/     # 配置
    │   ├── modules/   # 模块化视图
    │   ├── api/       # API接口
    │   └── views/     # 共享视图
    └── dist/          # 构建产物
```

#### 前端模块化架构

```
frontend/src/
├── config/
│   └── modules.ts      # 模块配置定义
├── modules/            # 功能模块
│   ├── stock-data/     # 股票数据模块
│   ├── ai-analysis/    # AI分析模块
│   ├── system-management/ # 系统管理模块
│   └── user/          # 用户模块
├── api/
│   └── modules/      # API模块
├── router/            # 路由配置
└── views/             # 共享视图
```

### 7. 定时任务模块 (`job/`)

定时执行数据抓取和分析任务：

- **init_job.py**: 数据库初始化
- **basic_data_daily_job.py**: 基础数据抓取（实时）
- **basic_data_other_daily_job.py**: 其他基础数据抓取
- **indicators_data_daily_job.py**: 指标计算任务
- **klinepattern_data_daily_job.py**: K线形态识别任务
- **strategy_data_daily_job.py**: 策略选股任务
- **backtest_data_daily_job.py**: 回测数据任务
- **execute_daily_job.py**: 整体作业执行
- **export_results.py**: 结果导出任务

### 8. 交易模块 (`trade/`)

自动交易功能：

- **trade_service.py**: 交易服务主程序
- **robot/**: 交易机器人引擎
- **strategies/**: 交易策略（如自动打新股）

### 9. AI 分析模块 (`tradingagents/`)

基于大语言模型的智能分析：

- **agents/**: AI Agent 实现
  - **analysts/**: 分析师 Agent
  - **researchers/**: 研究员 Agent
  - **risk_mgmt/**: 风险管理 Agent
  - **trader/**: 交易员 Agent
  - **managers/**: 管理 Agent
- **dataflows/**: 数据流处理
- **graph/**: 决策图
- **llm_adapters/**: LLM 适配器
- **config/**: 配置管理

## 数据流

### 1. 数据抓取流程

```
外部数据源 → 数据抓取模块 → 数据清洗 → 数据库存储
```

### 2. 指标计算流程

```
历史数据 → 指标计算模块 → 技术指标 → 数据库存储
```

### 3. 策略选股流程

```
指标数据 + K线形态 → 策略模块 → 选股结果 → 数据库存储
```

### 4. 回测验证流程

```
选股结果 → 回测模块 → 收益率统计 → 数据库存储
```

### 5. Web 展示流程

```
数据库 → Web API → 前端请求 → 数据展示
```

### 6. AI 分析流程

```
股票数据 → AI Agent → 多Agent协作 → 分析报告 → 数据库存储
```

## 前后端架构

### 后端架构

#### 模块化设计

后端采用模块化架构，每个模块独立管理：

```python
# 模块基类
class BaseModule(ABC):
    def get_routes(self) -> List[ModuleRoute]:
        """返回模块的所有路由"""
        pass

# 模块注册
from joestock.web.modules.loader import load_all_modules
load_all_modules()

# 自动路由注册
routes = get_all_routes()
```

#### 路由管理

- 模块路由：`/joestock/{module}/{action}`
- API 路由：`/joestock/api/{module}/{action}`
- 静态资源：`/static/`
- 前端路由：`/` (SPA)

### 前端架构

#### 模块化设计

前端采用 Vue 3 + TypeScript 模块化架构：

```typescript
// 模块配置
interface ModuleConfig {
  id: string;
  name: string;
  icon: string;
  path: string;
  routes: ModuleRoute[];
  menuItems?: MenuItem[];
  apiModule?: string;
}

// 自动路由生成
const routes = generateAllRoutes();
```

#### 状态管理

使用 Pinia 进行状态管理：

- **user store**: 用户信息和权限
- **app store**: 应用全局状态

#### API 管理

统一的 API 接口管理：

```typescript
// API 模块化
import http from '@/api/http';
import { aiAnalysisHttp } from '@/api/http';

// 统一错误处理
http.interceptors.response.use(
  response => response.data,
  error => handleError(error)
);
```

## 数据库设计

### 主要数据表

1. **股票基础数据表**
   - `cn_stock_spot`: 股票日线数据
   - `cn_stock_fund_flow`: 股票资金流向
   - `cn_stock_bonus`: 股票分红配送
   - `cn_stock_top`: 股票龙虎榜
   - `cn_stock_blocktrade`: 股票大宗交易

2. **指标数据表**
   - `cn_stock_indicators`: 技术指标数据

3. **形态数据表**
   - `cn_stock_kline_pattern`: K线形态数据

4. **策略数据表**
   - `cn_stock_spot_buy`: 策略选股结果
   - `cn_stock_strategies_*`: 各策略数据表

5. **回测数据表**
   - `cn_stock_backtest`: 回测结果

6. **用户数据表**
   - `users`: 用户信息
   - `user_favorites`: 用户收藏
   - `user_ai_config`: 用户AI配置

7. **系统数据表**
   - `system_menu`: 系统菜单配置
   - `cn_stock_ai_analysis`: AI分析结果

### 数据库设计原则

1. **历史数据保留**：所有数据表都保留历史记录
2. **索引优化**：关键字段建立索引
3. **分区策略**：大数据表考虑按日期分区
4. **数据完整性**：使用外键约束保证数据完整性

## 部署架构

### 开发环境

```
开发者机器
├── Python 3.8+
├── MySQL 5.7+
├── Node.js 16+
└── 本地开发服务器
```

### 生产环境

#### 单机部署

```
服务器
├── Web服务 (Tornado)
├── 定时任务 (Cron)
├── MySQL数据库
└── 静态文件服务
```

#### Docker 部署

```
Docker容器
├── joestock容器
│   ├── Web服务
│   └── 定时任务
└── MySQL容器
    └── 数据库服务
```

#### 分布式部署（可选）

```
负载均衡器
├── Web服务器1 (Tornado)
├── Web服务器2 (Tornado)
└── 数据库服务器 (MySQL主从)
```

## 扩展开发

### 添加新策略

1. 在 `core/strategy/` 创建策略文件
2. 实现 `check()` 函数
3. 在 `tablestructure.py` 中注册
4. 参考 `docs/STRATEGY_DEVELOPMENT.md`

### 添加新指标

1. 在 `core/indicator/calculate_indicator.py` 中添加
2. 在 `tablestructure.py` 中定义表结构
3. 在 `core/kline/indicator_web_dic.py` 中配置

### 添加新数据源

1. 在 `core/crawling/` 创建抓取模块
2. 在 `job/` 创建对应的任务文件
3. 在 `tablestructure.py` 中定义表结构

### 添加新模块

#### 后端模块

1. 在 `web/modules/` 创建模块目录
2. 继承 `BaseModule` 实现模块类
3. 在 `loader.py` 中注册模块

#### 前端模块

1. 在 `frontend/src/modules/` 创建模块目录
2. 在 `config/modules.ts` 中配置模块
3. 创建模块视图和 API

详细步骤请参考：
- [后端模块开发指南](joestock/web/modules/README.md)
- [前端模块开发指南](joestock/web/frontend/MODULE_ARCHITECTURE.md)

## 性能优化

### 数据处理优化

1. **多线程处理**：使用线程池处理批量数据
2. **批量操作**：数据库批量插入和更新
3. **缓存机制**：使用缓存减少数据库查询
4. **索引优化**：关键字段建立索引

### Web 服务优化

1. **异步处理**：使用 Tornado 异步特性
2. **静态资源**：CDN 加速静态资源
3. **前端优化**：代码分割、懒加载
4. **数据库连接池**：复用数据库连接

## 安全设计

### 认证授权

1. **用户认证**：基于 Session 的认证机制
2. **权限控制**：基于角色的权限管理
3. **API 安全**：Token 验证和请求签名

### 数据安全

1. **敏感数据加密**：用户密码、API Key 加密存储
2. **SQL 注入防护**：使用参数化查询
3. **XSS 防护**：前端输入验证和转义

## 监控和日志

### 日志系统

- **应用日志**：`joestock/log/stock_web.log`
- **任务日志**：`joestock/log/stock_execute_job.log`
- **交易日志**：`joestock/log/stock_trade.log`

### 系统监控

- **系统日志**：通过 Web 界面查看系统日志
- **性能监控**：监控系统资源使用情况
- **错误追踪**：记录和追踪系统错误

## 相关文档

- [项目结构说明](../PROJECT_STRUCTURE.md)
- [快速启动指南](../QUICKSTART.md)
- [策略开发指南](STRATEGY_DEVELOPMENT.md)
- [部署指南](DEPLOYMENT.md)
- [后端模块架构](joestock/web/BACKEND_MODULE_ARCHITECTURE.md)
- [前端模块架构](joestock/web/frontend/MODULE_ARCHITECTURE.md)

