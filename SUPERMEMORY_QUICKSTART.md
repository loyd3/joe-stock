# Supermemory 快速开始指南

## 🚀 5分钟快速集成

### 步骤1: 安装依赖

```bash
pip install supermemory
```

### 步骤2: 配置 API Key

```bash
# Windows
set SUPERMEMORY_API_KEY=your_api_key_here

# Linux/Mac
export SUPERMEMORY_API_KEY=your_api_key_here
```

获取 API Key：
1. 访问 https://console.supermemory.ai
2. 注册并登录
3. 进入 API Keys 页面
4. 创建新的 API Key

### 步骤3: 功能开关（可选）

**本地服务：**
```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
# 其他功能开关使用默认值即可
```

**云端服务：**
```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_API_KEY=your_api_key
# 其他功能开关使用默认值即可
```

### 步骤4: 验证安装

```bash
python joestock/lib/storage/supermemory_integration_example.py
```

如果看到 "✅ Supermemory 存储适配器初始化成功"，说明安装成功！

---

## 📋 功能说明

### 已自动整合的功能

以下功能已自动整合，无需额外代码：

1. **AI 分析结果保存**
   - 位置：`joestock/web/aiAnalysisHandler.py`
   - 功能：每次 AI 分析后自动保存到 Supermemory

2. **新闻数据保存**
   - 位置：`joestock/aianalysis/services/data_service.py`
   - 功能：新闻获取后自动保存到 Supermemory

3. **股票数据保存**（可选）
   - 位置：`joestock/core/data_fetcher/data_fetcher_service.py`
   - 功能：股票数据保存时同时保存到 Supermemory
   - 默认关闭（数据量大）

4. **上下文检索**
   - 位置：`joestock/web/aiAnalysisHandler.py`
   - 功能：AI 分析前自动获取历史上下文

---

## 🎯 使用示例

### 示例1: 手动保存分析结果

```python
from joestock.lib.storage.supermemory_integration_helper import save_analysis_with_supermemory

save_analysis_with_supermemory(
    code="000001",
    name="平安银行",
    analysis_result={
        "decision": {"action": "买入", "confidence": 0.85},
        "state": {"market_report": "市场表现良好..."}
    },
    llm_provider="deepseek",
    llm_model="deepseek-chat"
)
```

### 示例2: 搜索历史记忆

```python
from joestock.lib.storage.supermemory_integration_helper import search_memories_for_stock

results = search_memories_for_stock(
    code="000001",
    query="最近的技术分析和投资建议",
    limit=10
)

for result in results:
    print(f"相似度: {result['similarity']:.2%}")
    print(f"内容: {result['memory']}")
```

### 示例3: 获取上下文（用于AI分析）

```python
from joestock.lib.storage.supermemory_integration_helper import get_stock_context_for_ai

context = get_stock_context_for_ai(
    code="000001",
    query="技术指标和基本面分析",
    limit=5
)

# 将上下文传递给AI模型
ai_prompt = f"""
基于以下历史信息，对股票 000001 进行分析：

{context}

请提供技术分析和投资建议。
"""
```

---

## ⚙️ 配置选项

### 环境变量配置

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `SUPERMEMORY_API_KEY` | - | Supermemory API Key（必需） |
| `SUPERMEMORY_ENABLED` | `true` | 是否启用 Supermemory |
| `SUPERMEMORY_AUTO_SAVE_ANALYSIS` | `true` | 自动保存分析结果 |
| `SUPERMEMORY_AUTO_SAVE_NEWS` | `true` | 自动保存新闻 |
| `SUPERMEMORY_AUTO_SAVE_STOCK_DATA` | `false` | 自动保存股票数据（默认关闭） |
| `SUPERMEMORY_AUTO_SAVE_STRATEGY` | `true` | 自动保存策略结果 |
| `SUPERMEMORY_ENABLE_CONTEXT` | `true` | 启用上下文检索 |
| `SUPERMEMORY_CONTEXT_LIMIT` | `5` | 上下文检索结果数量 |
| `SUPERMEMORY_CONTAINER_TAG` | `joe-stock` | 默认容器标签 |

### 推荐配置

```bash
# 平衡功能和性能的推荐配置
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=true
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false  # 数据量大，建议关闭
export SUPERMEMORY_AUTO_SAVE_STRATEGY=true
export SUPERMEMORY_ENABLE_CONTEXT=true
export SUPERMEMORY_CONTEXT_LIMIT=5
```

---

## 🔍 验证整合

### 检查日志

运行系统后，查看日志确认 Supermemory 正常工作：

```bash
# 查看相关日志
grep -i supermemory joestock/log/stock_execute_job.log
grep -i supermemory joestock/log/stock_web.log
```

应该看到类似日志：
```
✅ Supermemory 存储适配器初始化成功
✅ 分析结果已保存到 Supermemory: 000001 (ai_analysis), ID: xxx
✅ 从 Supermemory 获取到 000001 的上下文信息（1234 字符）
```

### 测试功能

1. **测试分析结果保存**
   - 执行一次 AI 分析
   - 检查日志中是否有 "已保存到 Supermemory" 的日志

2. **测试上下文检索**
   - 对同一只股票执行多次分析
   - 检查后续分析是否使用了历史上下文

3. **测试搜索功能**
   - 运行示例代码中的搜索示例
   - 验证搜索结果

---

## 🐛 故障排除

### 问题1: ImportError

```
ImportError: supermemory 包未安装
```

**解决：**
```bash
pip install supermemory
```

### 问题2: API Key 未设置

```
ValueError: SUPERMEMORY_API_KEY 未设置
```

**解决：**
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
```

### 问题3: 功能未生效

**检查：**
1. 确认环境变量已设置
2. 确认 `SUPERMEMORY_ENABLED=true`
3. 查看日志确认是否有错误

### 问题4: 性能问题

**优化：**
1. 关闭 `SUPERMEMORY_AUTO_SAVE_STOCK_DATA`（数据量大）
2. 降低 `SUPERMEMORY_CONTEXT_LIMIT`（减少检索数量）
3. 使用异步保存（已实现）

---

## 📚 更多资源

- [详细整合指南](docs/SUPERMEMORY_INTEGRATION.md)
- [整合完成报告](SUPERMEMORY_INTEGRATION_COMPLETE.md)
- [使用示例代码](joestock/lib/storage/supermemory_integration_example.py)
- [Supermemory 官方文档](https://docs.supermemory.ai)

---

## ✨ 下一步

1. ✅ 安装依赖和配置 API Key
2. ✅ 验证功能正常
3. ✅ 根据需求调整配置
4. ✅ 开始使用增强的 AI 分析功能

享受 Supermemory 带来的智能增强！
