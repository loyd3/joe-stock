# AIAnalysis - AI 股票智能分析模块

## 简介

AIAnalysis 是一个专注于 AI 驱动的股票分析核心功能的模块。它是从 `tradingagents` 重构而来，专注于：

- **AI 驱动的分析**：使用大语言模型进行股票分析
- **多维度分析**：新闻、社交媒体、市场、基本面、量化等多个维度
- **统一服务**：统一的数据服务和 AI 服务
- **简洁架构**：清晰的模块划分，易于使用和扩展

## 快速开始

### 基本使用

```python
from joestock.aianalysis import AnalysisWorkflow, DataService, AIService

# 初始化服务
data_service = DataService()
ai_service = AIService(provider="deepseek", model="deepseek-chat")

# 创建工作流
workflow = AnalysisWorkflow(
    analysts=["news", "social", "market"],
    ai_service=ai_service,
    data_service=data_service
)

# 运行分析
result = workflow.analyze(
    stock_code="000001",
    stock_name="平安银行"
)

print(result)
```

### 单独使用分析师

```python
from joestock.aianalysis import NewsAnalyst, DataService, AIService

# 初始化
data_service = DataService()
ai_service = AIService(provider="deepseek")
analyst = NewsAnalyst(ai_service=ai_service, data_service=data_service)

# 分析
report = analyst.analyze("000001", "平安银行")
print(report)
```

## 架构

```
aianalysis/
├── core/              # 核心功能
│   ├── analyst/       # 分析师模块
│   ├── workflow/      # 工作流模块
│   └── manager/       # 管理模块
├── services/          # 服务层
│   ├── data_service.py
│   └── ai_service.py
└── utils/             # 工具函数
```

## 核心功能

### 1. 分析师模块

- **NewsAnalyst**: 新闻分析
- **SocialAnalyst**: 社交媒体分析
- **MarketAnalyst**: 市场分析
- **FundamentalsAnalyst**: 基本面分析
- **QuantitativeAnalyst**: 量化分析

### 2. 工作流模块

- **AnalysisWorkflow**: 协调多个分析师的工作流

### 3. 服务层

- **DataService**: 统一的数据获取服务
- **AIService**: 统一的 AI 服务

## 与 tradingagents 的关系

- `aianalysis` 是 `tradingagents` 的精简和重构版本
- 专注于 AI 股票分析的核心功能
- `tradingagents` 保留作为完整的多智能体系统（向后兼容）

## 迁移指南

从 `tradingagents` 迁移到 `aianalysis`：

```python
# 旧代码（tradingagents）
from joestock.tradingagents.graph.trading_graph import TradingAgentsGraph
graph = TradingAgentsGraph(selected_analysts=["news", "social"])

# 新代码（aianalysis）
from joestock.aianalysis import AnalysisWorkflow
workflow = AnalysisWorkflow(analysts=["news", "social"])
```

注意：`aianalysis` 模块本身**不依赖** `tradingagents`。如果需要使用 `TradingAgentsGraph` 的功能，
必须通过 `set_trading_agents_graph_impl()` 注入实现：

```python
# 在外部代码中注入实现（如果需要使用 TradingAgentsGraph）
from joestock.aianalysis.core.workflow import set_trading_agents_graph_impl
from joestock.tradingagents.graph.trading_graph import TradingAgentsGraph  # 外部依赖
set_trading_agents_graph_impl(TradingAgentsGraph)

# 然后可以使用 AnalysisWorkflow
from joestock.aianalysis import AnalysisWorkflow
workflow = AnalysisWorkflow(analysts=["news", "social"])
```

## AI 功能统一

所有 AI 相关功能都来自 `lib/ai` 模块：

```python
# LangChain 适配器（用于 LangGraph）
from joestock.lib.ai.langchain_adapters import ChatDeepSeek, ChatDashScopeOpenAI

# 原生 AI 客户端
from joestock.lib.ai import get_client, DeepSeekClient, QwenClient

# 配置管理
from joestock.lib.ai.config_manager import AIConfigManager
```

## 开发计划

- [x] 创建目录结构
- [ ] 迁移服务层
- [ ] 重构分析师模块
- [ ] 重构工作流模块
- [ ] 编写测试
- [ ] 完善文档

