# AIAnalysis 依赖说明

## 当前依赖状态

### ✅ 已独立（不依赖 tradingagents）

1. **配置模块** (`default_config.py`)
   - 完全独立，不依赖 `tradingagents`

2. **数据服务** (`services/data_service.py`)
   - 使用 `core/stockfetch.py` 和 `core/data_fetcher/`
   - 不再依赖 `tradingagents.dataflows`

3. **股票验证器** (`utils/stock_validator.py`)
   - 完全独立，使用 `aianalysis` 的服务层
   - 提供 `prepare_stock_data` 函数

4. **AI 服务** (`services/ai_service.py`)
   - ✅ 使用 `lib/ai/langchain_adapters` 中的适配器
   - ✅ 使用 `lib/ai/config_manager` 进行配置管理
   - ✅ 所有 AI 功能来自 `lib/ai` 模块

### ✅ 无直接依赖

**工作流图** (`core/workflow/graph.py`)
   - **当前状态**：✅ **完全不依赖** `tradingagents`
   - **实现方式**：通过依赖注入模式，支持外部注入 `TradingAgentsGraph` 实现
   - **设计原则**：`aianalysis` 模块本身可以独立导入和使用，不强制依赖 `tradingagents`
   - **使用方式**：如果需要使用 `TradingAgentsGraph` 功能，必须通过 `set_trading_agents_graph_impl()` 注入实现
   - **注意**：这是工作流逻辑的外部依赖（通过注入），不是模块级依赖。所有 AI 功能已统一到 `lib/ai`

## 依赖关系图

```
aianalysis/
├── default_config.py          ✅ 独立
├── services/
│   ├── data_service.py        ✅ 独立（使用 core/stockfetch）
│   └── ai_service.py          ✅ 独立（使用 lib/ai/langchain_adapters）
├── utils/
│   └── stock_validator.py     ✅ 独立
└── core/
    └── workflow/
        └── graph.py            ⚠️ 临时依赖 TradingAgentsGraph（工作流逻辑）

lib/ai/
└── langchain_adapters/         ✅ 新增：LangChain 适配器（统一 AI 功能）
    ├── deepseek_adapter.py
    ├── dashscope_adapter.py
    ├── google_adapter.py
    └── openai_compatible_base.py
```

## 迁移计划

### 阶段1: 配置和工具函数 ✅ 已完成
- [x] 独立 `default_config.py`
- [x] 独立 `stock_validator.py`
- [x] 更新 `data_service.py` 使用项目现有功能

### 阶段2: 工作流独立（进行中）
- [ ] 迁移分析师模块到 `aianalysis/core/analyst`
- [ ] 实现独立的工作流逻辑
- [ ] 移除对 `TradingAgentsGraph` 的依赖

### 阶段3: 基础设施独立（可选）
- [ ] 迁移 LLM 适配器到独立模块
- [ ] 或创建适配器抽象层

## 使用建议

1. **新代码**：优先使用 `aianalysis` 模块
2. **现有代码**：可以继续使用 `tradingagents`，但建议逐步迁移
3. **依赖检查**：使用 `grep -r "from joestock.tradingagents" joestock/aianalysis` 检查依赖
   - ✅ 结果：`aianalysis` 模块中**没有任何** `from joestock.tradingagents` 的导入
   - 注意：文档和错误消息中的示例代码不计算为实际依赖

