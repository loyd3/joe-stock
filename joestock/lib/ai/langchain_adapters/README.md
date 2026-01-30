# LangChain 适配器模块

## 简介

本模块提供 LangChain/LangGraph 兼容的 LLM 适配器，所有适配器都使用 `lib/ai` 的配置管理，确保项目中所有 AI 功能来自同一个模块。

## 设计原则

1. **统一配置管理**：使用 `lib/ai/config_manager.AIConfigManager` 获取 API 密钥和配置
2. **不依赖 tradingagents**：完全独立，不依赖 `tradingagents` 模块
3. **简化实现**：移除复杂的 token tracking，使用标准 logging
4. **向后兼容**：提供与 `tradingagents.llm_adapters` 相同的接口

## 可用适配器

### 1. ChatDeepSeek
DeepSeek 模型的 LangChain 适配器

```python
from joestock.lib.ai.langchain_adapters import ChatDeepSeek

llm = ChatDeepSeek(
    model="deepseek-chat",
    temperature=0.1,
    max_tokens=2000,
    user_id=1  # 可选，用于获取用户特定配置
)
```

### 2. ChatDashScopeOpenAI
阿里百炼（DashScope）的 OpenAI 兼容适配器

```python
from joestock.lib.ai.langchain_adapters import ChatDashScopeOpenAI

llm = ChatDashScopeOpenAI(
    model="qwen-plus",
    temperature=0.1,
    max_tokens=2000,
    user_id=1
)
```

### 3. ChatGoogleOpenAI
Google AI (Gemini) 的 OpenAI 兼容适配器

```python
from joestock.lib.ai.langchain_adapters import ChatGoogleOpenAI

llm = ChatGoogleOpenAI(
    model="gemini-2.5-flash",
    temperature=0.1,
    max_tokens=2000,
    user_id=1
)
```

### 4. ChatCustomOpenAI
自定义 OpenAI 端点适配器（用于代理/聚合平台）

```python
from joestock.lib.ai.langchain_adapters import ChatCustomOpenAI

llm = ChatCustomOpenAI(
    model="gpt-3.5-turbo",
    base_url="https://api.example.com/v1",
    temperature=0.1,
    max_tokens=2000,
    user_id=1
)
```

## 配置管理

所有适配器都使用 `lib/ai/config_manager.AIConfigManager` 来获取配置：

1. **优先级顺序**：
   - 参数传入的 `api_key`
   - 数据库 `ai_config` 表中的配置（用户级 > 全局）
   - 环境变量
   - 默认值（仅 base_url 和 model）

2. **配置键映射**：
   - `deepseek` → `api_key_deepseek`
   - `dashscope` → `api_key_dashscope`
   - `google` → `api_key_google`

## 与 tradingagents 的区别

| 特性 | tradingagents.llm_adapters | lib/ai/langchain_adapters |
|------|---------------------------|--------------------------|
| 配置管理 | `tradingagents.utils.api_key_manager` | `lib/ai/config_manager` |
| 日志系统 | `tradingagents.utils.logging_manager` | 标准 `logging` |
| Token 追踪 | `tradingagents.config.config_manager.token_tracker` | 简化版本（仅日志） |
| 内容过滤 | `tradingagents.utils.content_filter` | 移除（简化） |
| 依赖关系 | 依赖 `tradingagents` | 完全独立 |

## 使用示例

### 在 tradingagents 中使用

```python
# tradingagents 的 LLM 适配器会使用 lib/ai/langchain_adapters
from joestock.tradingagents.graph import TradingAgentsGraph
graph = TradingAgentsGraph(selected_analysts=["market", "news"], config={...})
# graph 内部会使用 LangChain 适配器
```

### 直接使用适配器

```python
from joestock.lib.ai.langchain_adapters import ChatDeepSeek

# 自动从配置管理器获取 API key
llm = ChatDeepSeek(model="deepseek-chat", user_id=1)

# 使用 LangChain 接口
response = llm.invoke("你好")
print(response.content)
```

## 迁移指南

从 `tradingagents.llm_adapters` 迁移：

```python
# 旧代码
from joestock.tradingagents.llm_adapters.deepseek_adapter import ChatDeepSeek

# 新代码
from joestock.lib.ai.langchain_adapters import ChatDeepSeek
```

接口完全兼容，无需修改其他代码。

