# AI 功能统一说明

## 概述

所有涉及 AI 的功能现在都统一来自 `lib/ai` 模块，确保项目中 AI 功能的统一管理和一致性。

## 完成的工作

### ✅ 1. 创建 LangChain 适配器模块

在 `lib/ai/langchain_adapters/` 中创建了以下适配器：

- **ChatDeepSeek** - DeepSeek 模型的 LangChain 适配器
- **ChatDashScopeOpenAI** - 阿里百炼（DashScope）的 OpenAI 兼容适配器
- **ChatGoogleOpenAI** - Google AI (Gemini) 的 OpenAI 兼容适配器
- **ChatCustomOpenAI** - 自定义 OpenAI 端点适配器
- **OpenAICompatibleBase** - OpenAI 兼容适配器基类

### ✅ 2. 统一配置管理

所有适配器都使用 `lib/ai/config_manager.AIConfigManager` 来获取配置：

- API 密钥获取优先级：参数传入 > 数据库配置 > 环境变量
- 支持用户级和全局配置
- 统一的配置键映射

### ✅ 3. 更新 aianalysis 使用统一适配器

- `aianalysis/services/ai_service.py` 现在使用 `lib/ai/langchain_adapters`
- 移除了对 `tradingagents.llm_adapters` 的依赖
- 所有 AI 功能现在来自 `lib/ai` 模块

### ✅ 4. 简化实现

- 移除了复杂的 token tracking（使用简化版本）
- 使用标准 `logging` 而不是 `tradingagents.utils.logging_manager`
- 移除了内容过滤依赖（简化实现）

## 架构图

```
lib/ai/                          # 统一的 AI 模块
├── config_manager.py            # 配置管理（API keys, base_urls）
├── langchain_adapters/          # LangChain 适配器（新增）
│   ├── deepseek_adapter.py
│   ├── dashscope_adapter.py
│   ├── google_adapter.py
│   └── openai_compatible_base.py
├── deepseek/                    # 原生 DeepSeek 客户端
├── qwen/                        # 原生 Qwen 客户端
└── ...

aianalysis/
├── services/
│   └── ai_service.py            # 使用 lib/ai/langchain_adapters
└── ...
```

## 使用方式

### 在 aianalysis 中使用

```python
from joestock.aianalysis.services import AIService

# AIService 自动使用 lib/ai/langchain_adapters
ai_service = AIService(provider="deepseek", model="deepseek-chat")
langchain_llm = ai_service.get_langchain_adapter()
```

### 直接使用适配器

```python
from joestock.lib.ai.langchain_adapters import ChatDeepSeek

# 自动从配置管理器获取 API key
llm = ChatDeepSeek(model="deepseek-chat", user_id=1)
response = llm.invoke("你好")
```

## 优势

1. **统一管理**：所有 AI 功能来自同一个模块（`lib/ai`）
2. **配置一致**：使用统一的配置管理器
3. **减少依赖**：不依赖 `tradingagents` 的 AI 相关功能
4. **易于维护**：AI 功能的修改只需在一个地方进行
5. **向后兼容**：接口与 `tradingagents.llm_adapters` 兼容

## 迁移状态

- ✅ LangChain 适配器已迁移到 `lib/ai/langchain_adapters`
- ✅ `aianalysis` 使用统一的适配器
- ✅ 配置管理统一使用 `lib/ai/config_manager`
- ⚠️ `tradingagents` 中的适配器保留（向后兼容，但建议迁移）

## 后续计划

1. 逐步将 `tradingagents` 中的代码迁移到使用 `lib/ai/langchain_adapters`
2. 最终移除 `tradingagents.llm_adapters` 模块
3. 所有项目中的 AI 功能都通过 `lib/ai` 模块访问

