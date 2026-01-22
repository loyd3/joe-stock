# Supermemory 配置说明

## 📋 配置概览

### 是否需要配置？

**简短回答：**
- ✅ **可以不配置** - 系统会自动禁用 Supermemory 功能，不影响现有功能
- ✅ **建议配置** - 启用后可以获得 AI 分析增强、语义搜索等功能

### 配置级别

1. **必需配置**（如果要使用 Supermemory）
   - `SUPERMEMORY_API_KEY` - API Key（必需）

2. **可选配置**（功能开关）
   - `SUPERMEMORY_ENABLED` - 总开关
   - `SUPERMEMORY_AUTO_SAVE_*` - 各功能开关
   - `SUPERMEMORY_ENABLE_CONTEXT` - 上下文检索开关

3. **高级配置**（性能调优）
   - `SUPERMEMORY_CONTEXT_LIMIT` - 上下文数量
   - `SUPERMEMORY_CONTAINER_TAG` - 容器标签

---

## 🎯 三种使用模式

### 模式1: 完全不配置（默认）

**特点：**
- ✅ 系统正常运行
- ✅ 所有功能正常工作
- ❌ Supermemory 功能自动禁用
- ❌ 不保存到 Supermemory
- ❌ 不使用上下文检索

**适用场景：**
- 不需要 Supermemory 功能
- 只想使用原有功能
- 暂时不想配置

**行为：**
- 所有 Supermemory 相关代码会自动跳过
- 不会报错，不会影响主流程
- 日志中会显示 "⚠️ Supermemory 存储不可用"（警告级别，不影响运行）

### 模式2: 最小配置（仅 API Key）

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
```

**特点：**
- ✅ 启用所有 Supermemory 功能
- ✅ 使用默认配置
- ✅ 自动保存分析结果和新闻
- ✅ 启用上下文检索

**默认行为：**
- `SUPERMEMORY_ENABLED=true`（默认启用）
- `SUPERMEMORY_AUTO_SAVE_ANALYSIS=true`（自动保存分析）
- `SUPERMEMORY_AUTO_SAVE_NEWS=true`（自动保存新闻）
- `SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false`（不保存股票数据，避免数据量大）
- `SUPERMEMORY_ENABLE_CONTEXT=true`（启用上下文检索）

### 模式3: 完整配置（自定义）

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=true
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
export SUPERMEMORY_AUTO_SAVE_STRATEGY=true
export SUPERMEMORY_ENABLE_CONTEXT=true
export SUPERMEMORY_CONTEXT_LIMIT=5
export SUPERMEMORY_CONTAINER_TAG=joe-stock
```

**特点：**
- ✅ 完全控制所有功能
- ✅ 可以精确调整每个功能
- ✅ 适合生产环境

---

## ⚙️ 配置方法

### 方法1: 环境变量（推荐）

#### Windows

```bash
# 临时设置（当前会话有效）
set SUPERMEMORY_API_KEY=your_api_key_here

# 永久设置（系统环境变量）
# 1. 右键"此电脑" -> 属性 -> 高级系统设置
# 2. 环境变量 -> 系统变量 -> 新建
# 3. 变量名: SUPERMEMORY_API_KEY
# 4. 变量值: your_api_key_here
```

#### Linux/Mac

```bash
# 临时设置（当前会话有效）
export SUPERMEMORY_API_KEY=your_api_key_here

# 永久设置（添加到 ~/.bashrc 或 ~/.zshrc）
echo 'export SUPERMEMORY_API_KEY=your_api_key_here' >> ~/.bashrc
source ~/.bashrc
```

### 方法2: .env 文件（推荐用于开发）

1. 复制 `env.example` 为 `.env`：
```bash
cp env.example .env
```

2. 编辑 `.env` 文件，设置 API Key：
```bash
SUPERMEMORY_API_KEY=your_api_key_here
```

3. 系统会自动读取 `.env` 文件（如果使用了 python-dotenv）

### 方法3: 代码中配置（不推荐）

```python
from joestock.lib.storage.supermemory_store import init_supermemory_store

init_supermemory_store(
    api_key="your_api_key_here",
    default_container_tag="joe-stock"
)
```

---

## 🔧 配置项详解

### 必需配置

#### `SUPERMEMORY_API_KEY`

**说明：** Supermemory API Key（必需，如果要使用 Supermemory）

**获取方法：**
1. 访问 https://console.supermemory.ai
2. 注册并登录
3. 进入 **API Keys** 页面
4. 点击 **Create API Key** 生成

**示例：**
```bash
export SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

**不配置的影响：**
- Supermemory 功能自动禁用
- 系统正常运行，不影响其他功能
- 日志显示警告（不影响运行）

---

### 功能开关配置

#### `SUPERMEMORY_ENABLED`

**说明：** Supermemory 总开关

**默认值：** `true`

**可选值：**
- `true` - 启用 Supermemory
- `false` - 完全禁用 Supermemory

**示例：**
```bash
export SUPERMEMORY_ENABLED=true
```

**不配置：** 默认启用（如果设置了 API Key）

---

#### `SUPERMEMORY_AUTO_SAVE_ANALYSIS`

**说明：** 是否自动保存 AI 分析结果

**默认值：** `true`

**示例：**
```bash
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
```

**影响：**
- `true` - AI 分析后自动保存到 Supermemory
- `false` - 不自动保存（但可以手动保存）

---

#### `SUPERMEMORY_AUTO_SAVE_NEWS`

**说明：** 是否自动保存新闻

**默认值：** `true`

**示例：**
```bash
export SUPERMEMORY_AUTO_SAVE_NEWS=true
```

**影响：**
- `true` - 新闻获取后自动保存到 Supermemory
- `false` - 不自动保存

---

#### `SUPERMEMORY_AUTO_SAVE_STOCK_DATA`

**说明：** 是否自动保存股票数据

**默认值：** `false`（建议保持关闭）

**示例：**
```bash
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
```

**影响：**
- `true` - 股票数据保存时同时保存到 Supermemory（数据量大，可能产生较多 API 调用）
- `false` - 不自动保存（推荐，避免数据量过大）

**建议：** 保持 `false`，除非有特殊需求

---

#### `SUPERMEMORY_AUTO_SAVE_STRATEGY`

**说明：** 是否自动保存策略选股结果

**默认值：** `true`

**示例：**
```bash
export SUPERMEMORY_AUTO_SAVE_STRATEGY=true
```

---

#### `SUPERMEMORY_ENABLE_CONTEXT`

**说明：** 是否启用上下文检索（用于 AI 分析增强）

**默认值：** `true`

**示例：**
```bash
export SUPERMEMORY_ENABLE_CONTEXT=true
```

**影响：**
- `true` - AI 分析前自动获取历史上下文，增强分析准确性
- `false` - 不使用历史上下文

---

### 高级配置

#### `SUPERMEMORY_CONTEXT_LIMIT`

**说明：** 上下文检索结果数量限制

**默认值：** `5`

**示例：**
```bash
export SUPERMEMORY_CONTEXT_LIMIT=5
```

**建议值：**
- 快速分析：`3-5`
- 标准分析：`5-10`
- 深度分析：`10-20`

**影响：**
- 数值越大，上下文越丰富，但检索时间越长
- 数值越小，检索越快，但上下文可能不足

---

#### `SUPERMEMORY_CONTAINER_TAG`

**说明：** 默认容器标签（用于组织和隔离数据）

**默认值：** `joe-stock`

**示例：**
```bash
export SUPERMEMORY_CONTAINER_TAG=joe-stock
```

**用途：**
- 数据组织和隔离
- 多项目/多环境隔离
- 数据分类管理

**建议：**
- 生产环境：`joe-stock-prod`
- 测试环境：`joe-stock-test`
- 开发环境：`joe-stock-dev`

---

## 📊 配置场景示例

### 场景1: 完全禁用（不配置）

**配置：**
```bash
# 不设置任何 Supermemory 相关环境变量
```

**效果：**
- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ❌ Supermemory 功能禁用
- ⚠️ 日志显示警告（不影响运行）

**适用：** 不需要 Supermemory 功能

---

### 场景2: 仅启用分析增强（最小配置）

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_AUTO_SAVE_NEWS=false
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
export SUPERMEMORY_ENABLE_CONTEXT=true
```

**效果：**
- ✅ AI 分析自动获取历史上下文
- ✅ AI 分析结果自动保存
- ❌ 不保存新闻
- ❌ 不保存股票数据

**适用：** 只想要 AI 分析增强功能

---

### 场景3: 完整功能（推荐配置）

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=true
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false  # 数据量大，建议关闭
export SUPERMEMORY_AUTO_SAVE_STRATEGY=true
export SUPERMEMORY_ENABLE_CONTEXT=true
export SUPERMEMORY_CONTEXT_LIMIT=5
```

**效果：**
- ✅ 所有 Supermemory 功能启用
- ✅ AI 分析增强
- ✅ 分析结果和新闻自动保存
- ✅ 策略结果保存
- ❌ 股票数据不保存（避免数据量大）

**适用：** 生产环境推荐配置

---

### 场景4: 性能优化配置

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=false  # 减少 API 调用
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
export SUPERMEMORY_ENABLE_CONTEXT=true
export SUPERMEMORY_CONTEXT_LIMIT=3  # 减少检索数量
```

**效果：**
- ✅ 核心功能启用
- ✅ 减少 API 调用
- ✅ 提高性能

**适用：** API 配额有限或需要优化性能

---

## ✅ 配置验证

### 检查配置是否生效

#### 方法1: 查看日志

运行系统后，查看日志：

```bash
# 查看相关日志
grep -i supermemory joestock/log/stock_execute_job.log
```

**成功标志：**
```
✅ Supermemory 存储适配器初始化成功 (container: joe-stock)
```

**未配置标志：**
```
⚠️ Supermemory 存储不可用
⚠️ supermemory 未安装，Supermemory存储功能不可用
```

#### 方法2: 运行测试

```bash
python joestock/lib/storage/supermemory_integration_example.py
```

**成功输出：**
```
✅ Supermemory 存储适配器初始化成功
✅ 股票数据已保存，记忆ID: xxx
```

**未配置输出：**
```
⚠️ Supermemory 初始化失败: SUPERMEMORY_API_KEY 未设置
```

#### 方法3: 检查功能

1. **测试分析结果保存**
   - 执行一次 AI 分析
   - 查看日志是否有 "已保存到 Supermemory"

2. **测试上下文检索**
   - 对同一只股票执行多次分析
   - 检查后续分析是否使用了历史上下文

---

## 🚫 不配置的影响

### 系统行为

**完全不配置（无 API Key）：**
- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ✅ MySQL 存储正常
- ❌ Supermemory 功能自动禁用
- ⚠️ 日志显示警告（不影响运行）

**代码行为：**
```python
# 所有 Supermemory 相关代码都有容错处理
try:
    # Supermemory 操作
    save_to_supermemory(...)
except Exception:
    # 失败不影响主流程
    logger.debug("Supermemory 操作失败（非关键）")
```

### 功能影响

| 功能 | 不配置的影响 |
|------|-------------|
| AI 分析 | ✅ 正常工作，但缺少历史上下文增强 |
| 数据存储 | ✅ MySQL 存储正常 |
| 新闻获取 | ✅ 正常工作 |
| 策略选股 | ✅ 正常工作 |
| 语义搜索 | ❌ 不可用 |
| 上下文检索 | ❌ 不可用 |

---

## 💡 推荐配置

### 开发环境

```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=true
export SUPERMEMORY_ENABLE_CONTEXT=true
```

### 生产环境

```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=true
export SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false  # 数据量大，建议关闭
export SUPERMEMORY_AUTO_SAVE_STRATEGY=true
export SUPERMEMORY_ENABLE_CONTEXT=true
export SUPERMEMORY_CONTEXT_LIMIT=5
export SUPERMEMORY_CONTAINER_TAG=joe-stock-prod
```

---

## ❓ 常见问题

### Q1: 不配置可以使用吗？

**A:** 可以！系统会自动禁用 Supermemory 功能，不影响现有功能。

### Q2: 只配置 API Key 够吗？

**A:** 够！只配置 API Key 就会启用所有默认功能。

### Q3: 配置失败会影响系统吗？

**A:** 不会！所有 Supermemory 操作都有容错处理，失败不影响主流程。

### Q4: 如何临时禁用 Supermemory？

**A:** 设置 `SUPERMEMORY_ENABLED=false` 或删除 API Key。

### Q5: 如何只启用部分功能？

**A:** 通过环境变量控制各个功能开关，例如：
```bash
export SUPERMEMORY_AUTO_SAVE_NEWS=false  # 禁用新闻保存
export SUPERMEMORY_ENABLE_CONTEXT=true   # 启用上下文检索
```

---

## 📝 配置检查清单

- [ ] 是否需要 Supermemory 功能？
  - 否 → 不需要配置，系统自动禁用
  - 是 → 继续下一步

- [ ] 获取 API Key
  - 访问 https://console.supermemory.ai
  - 注册并创建 API Key

- [ ] 设置环境变量
  - `SUPERMEMORY_API_KEY`（必需）

- [ ] 可选：调整功能开关
  - 根据需求启用/禁用各功能

- [ ] 验证配置
  - 运行测试代码
  - 查看日志确认

---

## 🎯 总结

### 配置必要性

| 场景 | 是否需要配置 |
|------|------------|
| 不需要 Supermemory 功能 | ❌ 不需要 |
| 需要 Supermemory 功能 | ✅ 需要（至少 API Key） |
| 想要 AI 分析增强 | ✅ 需要（至少 API Key） |
| 想要语义搜索 | ✅ 需要（至少 API Key） |

### 最小配置

**如果要使用 Supermemory，最小配置只需要：**
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
```

**其他配置都有合理的默认值，可以不配置。**

### 不配置的影响

**完全不配置：**
- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ❌ Supermemory 功能禁用
- ⚠️ 日志显示警告（不影响运行）

---

## 📚 相关文档

- [快速开始指南](../SUPERMEMORY_QUICKSTART.md)
- [详细整合指南](SUPERMEMORY_INTEGRATION.md)
- [整合完成报告](../SUPERMEMORY_INTEGRATION_COMPLETE.md)
