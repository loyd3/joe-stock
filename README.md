# joestock 股票分析系统

<div align="center">

[![CI](https://github.com/loyd3/joe-stock/actions/workflows/ci.yml/badge.svg)](https://github.com/loyd3/joe-stock/actions)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python](https://img.shields.io/badge/Python-3.8%2B-green)](https://python.org)
[![Vue.js](https://img.shields.io/badge/Vue.js-3.x-green)](https://vuejs.org)
[![CodeQL](https://github.com/loyd3/joe-stock/actions/workflows/codeql.yml/badge.svg)](https://github.com/loyd3/joe-stock/actions)

**数据抓取 · 技术指标 · 策略选股 · 回测验证 · 自动交易**

[快速开始](#快速开始) | [功能介绍](#功能介绍) | [安装说明](#安装说明) | [开源致谢](#开源致谢)

</div>

---

## 📖 项目简介

**joestock** 是一个功能完整的股票量化分析系统，通过多源数据抓取、指标计算与策略筛选，为二级市场研究提供可复用的流水线。

### ✨ 核心特性

- 📊 **多维度数据抓取**：股票、ETF、行业、概念等日线数据
- 📈 **32+ 技术指标**：基于 TA-Lib 和 pandas
- 🎯 **61 种 K 线形态识别**：精准识别经典烛形
- 🧠 **12+ 选股策略**：放量上涨、停机坪、回踩年线、N型低吸等
- 🔄 **策略回测验证**：验证策略成功率
- 🤖 **自动交易支持**：内置自动打新策略
- 🌐 **现代化 Web 界面**：Vue 3 + Element Plus + Vite
- ⚡ **高性能**：多线程处理，单日数据处理仅需约 4 分钟

## 快速开始

### 环境要求
- Python 3.8+
- MySQL 5.7+ 或 MariaDB 10.3+
- TA-Lib

### 安装步骤

```bash
# 克隆项目
git clone https://github.com/loyd3/joe-stock.git
cd joe-stock

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp env.example .env
# 编辑 .env 文件配置数据库

# 初始化数据库
cd joestock/job
python init_job.py
```

### 运行系统

```bash
# 在项目根目录
python main.py

# 访问 http://localhost:9988
```

## 功能介绍

### 一、股票每日数据
股票数据、资金流向、分红配送、龙虎榜、大宗交易、基本面数据、ETF数据等。

### 二、股票指标计算
基于 TA-Lib 和 pandas 计算 32+ 技术指标：
MACD、KDJ、BOLL、TRIX、RSI、CCI、W&R、VR、ROC、DMI、OBV、SAR、PSY、BRAR、EMV、BIAS 等。

### 三、K线形态识别
精准识别 61 种 K 线形态：两只乌鸦、三只乌鸦、三白兵、弃婴、捉腰带线、乌云压顶、十字、吞噬模式、暮星、晨星、锤头、上吊线、射击之星等。

### 四、策略选股
内置 12+ 选股策略：
- 放量上涨
- 均线多头
- 停机坪
- 回踩年线
- 突破平台
- 无大幅回撤
- 海龟交易法则
- 高而窄的旗形
- 放量跌停
- 低ATR成长
- N型低吸模式
- 股票基本面选股

### 五、选股验证回测
对选出的股票进行回测，验证策略成功率。

### 六、自动交易
支持自动交易，内置自动打新策略。

### 七、Web 可视化
基于 Vue 3 + Element Plus + Vite 的现代化 Web 界面，支持 PC、平板、手机。

## 安装说明

详细安装说明请参考 [INSTALL.md](docs/INSTALL.md)

### 快速依赖安装

```bash
# 1. 安装 Python 依赖
pip install -r requirements.txt

# 2. 安装 TA-Lib (macOS)
brew install ta-lib
pip install TA-Lib

# 3. 安装 TA-Lib (Ubuntu/Debian)
sudo apt-get install ta-lib
pip install TA-Lib
```

## 项目结构

```
joe-stock/
├── joestock/               # 主应用目录
│   ├── core/              # 核心功能模块
│   │   ├── crawling/      # 数据抓取
│   │   ├── indicator/     # 指标计算
│   │   ├── pattern/       # 形态识别
│   │   ├── strategy/      # 选股策略
│   │   └── backtest/      # 回测模块
│   ├── web/               # Web服务
│   ├── trade/             # 交易模块
│   └── job/               # 定时任务
├── docs/                  # 项目文档
├── tests/                 # 测试代码
├── requirements.txt       # 依赖配置
└── main.py               # 主入口
```

## 开源致谢

本项目基于众多优秀的开源项目构建，特此感谢：

### 核心依赖

| 项目 | 用途 | 许可证 |
|------|------|--------|
| [TA-Lib](https://ta-lib.org/) | 技术指标计算 | BSD |
| [pandas](https://pandas.pydata.org/) | 数据处理 | BSD |
| [numpy](https://numpy.org/) | 数值计算 | BSD |
| [tornado](https://www.tornadoweb.org/) | Web 框架 | Apache 2.0 |
| [Vue.js](https://vuejs.org/) | 前端框架 | MIT |
| [Element Plus](https://element-plus.org/) | UI 组件库 | MIT |

### 数据与交易

| 项目 | 用途 | 许可证 |
|------|------|--------|
| [akshare](https://www.akshare.xyz/) | 股票数据获取 | MIT |
| [tushare](https://tushare.pro/) | 金融数据接口 | BSD |
| [baostock](http://www.baostock.com/) | 股票数据 | MIT |
| [easytrader](https://github.com/shidenggui/easytrader) | 自动交易 | MIT |
| [yfinance](https://github.com/ranaroussi/yfinance) | Yahoo 金融数据 | Apache 2.0 |

### AI/ML 相关

| 项目 | 用途 | 许可证 |
|------|------|--------|
| [LangChain](https://langchain.com/) | LLM 应用框架 | MIT |
| [OpenAI](https://openai.com/) | AI 模型接口 | MIT |
| [scikit-learn](https://scikit-learn.org/) | 机器学习 | BSD |
| [scipy](https://scipy.org/) | 科学计算 | BSD |

### 其他工具库

| 项目 | 用途 | 许可证 |
|------|------|--------|
| [peewee](http://docs.peewee-orm.com/) | ORM | MIT |
| [SQLAlchemy](https://www.sqlalchemy.org/) | SQL 工具 | MIT |
| [Bokeh](https://bokeh.org/) | 数据可视化 | BSD |
| [requests](https://requests.readthedocs.io/) | HTTP 请求 | Apache 2.0 |
| [beautifulsoup4](https://www.crummy.com/software/BeautifulSoup/) | HTML 解析 | MIT |
| [click](https://click.palletsprojects.com/) | CLI 框架 | BSD |
| [python-dotenv](https://saurabh-kumar.com/python-dotenv/) | 环境变量 | BSD |

完整依赖列表请参见 [requirements.txt](requirements.txt)

### 参考项目

本项目开发参考了以下开源项目：
- [shidenggui](https://github.com/shidenggui) - easytrader 等交易工具
- [pythonstock](https://github.com/pythonstock) - 股票分析系统
- [sngyai](https://github.com/sngyai) - 相关股票项目

## 许可证

本项目采用 [Apache License 2.0](LICENSE) 许可证。

## 贡献指南

欢迎提交 Issue 和 Pull Request！

请参见 [CONTRIBUTING.md](CONTRIBUTING.md)

## 安全说明

**⚠️ 风险提示**：股市有风险，投资需谨慎。本系统仅供学习、股票分析使用，不构成投资建议，投资盈亏概不负责。

**⚠️ 信息安全**：
- 请勿将 API 密钥、数据库密码等敏感信息提交到代码仓库
- 使用 `.env` 文件管理敏感配置（已添加至 .gitignore）
- 交易密码等敏感信息请妥善保管

## 联系方式

如有问题或建议，欢迎通过以下方式联系：
- 提交 [GitHub Issue](https://github.com/loyd3/joe-stock/issues)
- 发送邮件至项目维护者

---

_Made with ❤️ for quantitative trading_
