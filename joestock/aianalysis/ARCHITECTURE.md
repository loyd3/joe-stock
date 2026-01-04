# AIAnalysis 架构设计

## 目标

创建一个简洁、清晰的 AI 股票分析模块，专注于核心功能：
- AI 驱动的股票分析
- 多智能体协作
- 统一的数据和 AI 服务

## 目录结构

```
aianalysis/
├── __init__.py                 # 模块入口
├── core/                       # 核心功能
│   ├── __init__.py
│   ├── analyst/                # 分析师模块
│   │   ├── __init__.py
│   │   ├── base.py             # 分析师基类
│   │   ├── news_analyst.py     # 新闻分析师
│   │   ├── social_analyst.py   # 社交媒体分析师
│   │   ├── market_analyst.py   # 市场分析师
│   │   ├── fundamentals_analyst.py  # 基本面分析师
│   │   └── quantitative_analyst.py   # 量化分析师
│   ├── workflow/               # 工作流模块
│   │   ├── __init__.py
│   │   ├── graph.py            # 主工作流图
│   │   ├── nodes.py            # 工作流节点
│   │   └── state.py            # 状态管理
│   └── manager/                # 管理模块
│       ├── __init__.py
│       ├── research_manager.py # 研究管理
│       └── risk_manager.py     # 风险管理
├── services/                   # 服务层（从 tradingagents/services 迁移）
│   ├── __init__.py
│   ├── data_service.py         # 数据服务
│   └── ai_service.py           # AI服务
├── utils/                      # 工具函数
│   ├── __init__.py
│   ├── stock_utils.py          # 股票工具
│   └── validators.py           # 验证器
└── README.md                   # 使用说明
```

## 核心模块说明

### 1. core/analyst/ - 分析师模块
- **职责**：各种类型的股票分析师
- **特点**：统一的接口，易于扩展
- **来源**：从 `tradingagents/agents/analysts/` 重构

### 2. core/workflow/ - 工作流模块
- **职责**：协调多个分析师的工作流
- **特点**：基于 LangGraph 的工作流引擎
- **来源**：从 `tradingagents/graph/` 重构

### 3. core/manager/ - 管理模块
- **职责**：研究管理和风险管理
- **来源**：从 `tradingagents/agents/managers/` 重构

### 4. services/ - 服务层
- **职责**：统一的数据和AI服务
- **来源**：从 `tradingagents/services/` 迁移

## 设计原则

1. **简洁性**：只保留核心分析功能
2. **模块化**：清晰的模块划分
3. **可扩展**：易于添加新的分析师类型
4. **统一接口**：使用统一的服务层

## 与 tradingagents 的关系

- `aianalysis` 是 `tradingagents` 的精简和重构版本
- 专注于 AI 股票分析的核心功能
- `tradingagents` 保留作为完整的多智能体系统（向后兼容）

