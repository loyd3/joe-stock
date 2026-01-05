# 前端集成 aianalysis 服务

## 概述

前端智能分析功能已完全切换到使用 `aianalysis` 模块提供的服务。

## 已更新的文件

### 1. `joestock/web/aiAnalysisHandler.py`
- ✅ 移除对 `tradingagents` 的回退逻辑
- ✅ 完全使用 `aianalysis` 模块
- ✅ 使用 `AnalysisWorkflow` 作为主要接口
- ✅ 保留 `TradingAgentsGraph` 作为向后兼容别名

### 2. `joestock/web/marketTrendAnalysisHandler.py`
- ✅ 移除对 `tradingagents` 的回退逻辑
- ✅ 完全使用 `aianalysis` 模块
- ✅ 使用 `AnalysisWorkflow` 作为主要接口

## API 接口

### 1. 单个股票 AI 分析

**接口**: `GET /joestock/api/ai/analysis`

**参数**:
- `code`: 股票代码（必需）
- `name`: 股票名称（可选）
- `date`: 分析日期，格式 YYYY-MM-DD（可选，默认今天）
- `market_type`: 市场类型，A股/港股/美股（默认：A股）
- `llm_provider`: LLM 提供商，dashscope/deepseek/google/openai（默认：dashscope）
- `llm_model`: LLM 模型名称（可选，使用默认值）
- `research_depth`: 研究深度，1-3（默认：3）
- `analysts`: 分析师列表，逗号分隔（默认：market,social,news,fundamentals）
- `format`: 返回格式，json（默认：json）
- `use_cache`: 是否使用缓存，true/false（默认：true）

**响应**:
```json
{
  "status": "success",
  "code": "000001",
  "name": "平安银行",
  "date": "2025-01-20",
  "decision": {
    "action": "买入",
    "confidence": 0.85,
    "risk_score": 0.3,
    "target_price": 15.5,
    "reasoning": "..."
  },
  "reports": {
    "market_report": "...",
    "sentiment_report": "...",
    "news_report": "...",
    "fundamentals_report": "...",
    "quantitative_report": "..."
  }
}
```

### 2. 市场趋势分析

**接口**: `GET /joestock/api/ai/market-trend`

**参数**:
- `market_type`: 市场类型，A股/港股/美股（必需）
- `date`: 分析日期，格式 YYYY-MM-DD（可选，默认今天）
- `llm_provider`: LLM 提供商（默认：deepseek）
- `llm_model`: LLM 模型名称（可选）
- `research_depth`: 研究深度，1-3（默认：3）
- `format`: 返回格式，json（默认：json）
- `use_cache`: 是否使用缓存，true/false（默认：true）

**响应**:
```json
{
  "status": "success",
  "market_type": "A股",
  "date": "2025-01-20",
  "analysis": {
    "overview": "...",
    "reports": {
      "market_analysis": "...",
      "trend_analysis": "..."
    }
  }
}
```

### 3. 检查 AI 分析功能状态

**接口**: `GET /joestock/api/ai/status`

**响应**:
```json
{
  "status": "success",
  "available": true,
  "message": "AI 分析功能可用"
}
```

## 前端调用示例

### Vue 组件中使用

```typescript
import { analyzeSingleStock } from '@/api/modules/aiAnalysis';

// 执行分析
const result = await analyzeSingleStock({
  code: '000001',
  name: '平安银行',
  marketType: 'A股',
  llmProvider: 'dashscope',
  researchDepth: '3',
  analysts: ['market', 'social', 'news', 'fundamentals']
});
```

### 使用 HTTP 客户端

```typescript
import { aiAnalysisHttp } from '@/api/http';

// 执行分析
const response = await aiAnalysisHttp.get('/api/ai/analysis', {
  params: {
    code: '000001',
    market_type: 'A股',
    llm_provider: 'dashscope',
    research_depth: 3,
    analysts: 'market,social,news,fundamentals',
    format: 'json'
  }
});
```

## 后端实现细节

### 使用 aianalysis 模块

```python
from joestock.aianalysis.default_config import DEFAULT_CONFIG
from joestock.aianalysis.core.workflow import AnalysisWorkflow, TradingAgentsGraph
from joestock.aianalysis.utils.stock_validator import prepare_stock_data

# 创建工作流实例
workflow = AnalysisWorkflow(
    analysts=['market', 'social', 'news', 'fundamentals'],
    config=config,
    debug=False
)

# 执行分析
result = workflow.analyze(
    stock_code="000001",
    stock_name="平安银行",
    date="2025-01-20"
)
```

## 工具函数依赖

以下工具函数仍然从 `tradingagents` 导入，但它们是**通用工具**，不是核心分析功能：

1. **API Key 管理** (`tradingagents.utils.api_key_manager`)
   - 用于从数据库获取 API keys
   - 支持缓存和错误重试
   - 这是通用工具，不影响 aianalysis 的独立性

2. **Tushare 工具** (`tradingagents.dataflows.tushare_utils`)
   - 用于获取 Tushare 数据
   - 这是数据源工具，不影响 aianalysis 的独立性

**注意**: 这些工具函数的使用是可选的，如果不可用，系统会使用降级方案（如环境变量）。

## 迁移状态

### ✅ 已完成

1. ✅ `aiAnalysisHandler.py` - 完全使用 aianalysis
2. ✅ `marketTrendAnalysisHandler.py` - 完全使用 aianalysis
3. ✅ 移除所有回退到 tradingagents 的逻辑
4. ✅ 更新错误消息，明确说明使用 aianalysis

### 📝 注意事项

1. **向后兼容**: 保留 `TradingAgentsGraph` 作为 `AnalysisWorkflow` 的别名，确保现有代码可以无缝切换
2. **错误处理**: 如果 aianalysis 不可用，会返回明确的错误消息
3. **工具函数**: API key 管理和 Tushare 工具仍然从 tradingagents 导入，但这是通用工具，不影响核心功能

## 测试建议

1. **功能测试**: 确保所有分析功能正常工作
2. **错误处理**: 测试 aianalysis 不可用时的错误处理
3. **性能测试**: 确保分析性能满足要求
4. **兼容性测试**: 确保前端接口保持不变

## 后续优化

1. 考虑将 API key 管理工具迁移到公共模块
2. 考虑将 Tushare 工具迁移到公共模块
3. 完善错误处理和日志记录
4. 添加更多的单元测试和集成测试

