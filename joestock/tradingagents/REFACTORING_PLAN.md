# TradingAgents 重构计划

## 重构目标

1. **保留核心功能**：确保 agents、graph 等核心功能不受影响
2. **统一数据获取**：使用项目中现有的 `core/crawling` 和 `core/data_fetcher` 功能
3. **统一AI功能**：整合 `lib/ai` 和 `llm_adapters`，形成独立的AI服务模块

## 当前架构分析

### 数据获取层（需要重构）
- **位置**: `tradingagents/dataflows/`
- **问题**: 
  - 与 `core/crawling/stock_news_social_crawler.py` 功能重复
  - 与 `core/data_fetcher/` 功能重复
  - 数据获取逻辑分散
- **解决方案**: 
  - 创建统一的数据服务层 `tradingagents/services/data_service.py`
  - 封装 `core/crawling` 和 `core/data_fetcher` 的功能
  - `dataflows` 保留为适配层，调用新的数据服务

### AI功能层（需要重构）
- **位置**: `tradingagents/llm_adapters/`
- **问题**:
  - 与 `lib/ai/` 功能重复
  - LLM适配器实现分散
- **解决方案**:
  - 创建统一的AI服务层 `tradingagents/services/ai_service.py`
  - 整合 `lib/ai` 的功能
  - `llm_adapters` 保留为LangChain适配层，调用新的AI服务

## 重构步骤

### 阶段1: 创建服务层（不破坏现有功能）
1. 创建 `tradingagents/services/` 目录
2. 创建 `data_service.py` - 统一数据获取服务
3. 创建 `ai_service.py` - 统一AI服务
4. 创建 `__init__.py` - 导出服务接口

### 阶段2: 重构数据流（逐步迁移）
1. 更新 `dataflows/interface.py` 使用新的数据服务
2. 更新 `tools/unified_news_tool.py` 使用新的数据服务
3. 保持向后兼容

### 阶段3: 重构AI适配器（逐步迁移）
1. 更新 `llm_adapters/` 使用新的AI服务
2. 保持LangChain兼容性
3. 更新 `graph/trading_graph.py` 使用新的AI服务

### 阶段4: 更新智能体（最后一步）
1. 更新 `agents/analysts/` 使用新的服务
2. 确保核心功能不受影响
3. 测试所有功能

## 目录结构

```
tradingagents/
├── services/              # 新增：统一服务层
│   ├── __init__.py
│   ├── data_service.py   # 数据获取服务
│   └── ai_service.py     # AI服务
├── dataflows/            # 保留：适配层
│   └── interface.py      # 调用 services
├── llm_adapters/         # 保留：LangChain适配层
│   └── ...               # 调用 services
├── agents/               # 核心：不受影响
├── graph/                # 核心：逐步迁移
└── tools/                # 工具：逐步迁移
```

## 实施原则

1. **向后兼容**：保持现有API不变
2. **逐步迁移**：分阶段实施，每个阶段可独立测试
3. **核心优先**：确保核心功能（agents, graph）不受影响
4. **统一接口**：新服务层提供统一的接口

