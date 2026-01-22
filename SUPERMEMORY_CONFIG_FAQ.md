# Supermemory 配置常见问题 FAQ

## ❓ 快速回答

### Q1: Supermemory 需要配置吗？

**A:** 
- **可以不配置** - 系统会自动禁用 Supermemory，不影响现有功能
- **建议配置** - 启用后可以获得 AI 分析增强、语义搜索等功能

### Q2: 不配置可以使用系统吗？

**A:** 完全可以！系统设计为**向后兼容**，不配置 Supermemory 时：
- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ✅ MySQL 存储正常
- ❌ Supermemory 功能自动禁用
- ⚠️ 日志显示警告（不影响运行）

### Q3: 最小配置是什么？

**A:** 只需要一个环境变量：
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
```

其他配置都有合理的默认值。

---

## 🔧 配置相关问题

### Q4: 如何获取 API Key？

**A:** 
1. 访问 https://console.supermemory.ai
2. 注册并登录
3. 进入 **API Keys** 页面
4. 点击 **Create API Key** 生成

### Q5: 配置在哪里设置？

**A:** 三种方式：

**方式1: 环境变量（推荐）**
```bash
# Windows
set SUPERMEMORY_API_KEY=your_api_key

# Linux/Mac
export SUPERMEMORY_API_KEY=your_api_key
```

**方式2: .env 文件**
```bash
# 编辑 .env 文件
SUPERMEMORY_API_KEY=your_api_key
```

**方式3: 代码中（不推荐）**
```python
from joestock.lib.storage.supermemory_store import init_supermemory_store
init_supermemory_store(api_key="your_api_key")
```

### Q6: 配置失败会影响系统吗？

**A:** **不会！** 所有 Supermemory 操作都有容错处理：

```python
try:
    # Supermemory 操作
    save_to_supermemory(...)
except Exception:
    # 失败不影响主流程
    logger.debug("Supermemory 操作失败（非关键）")
```

即使 Supermemory 完全不可用，系统也会正常运行。

### Q7: 如何临时禁用 Supermemory？

**A:** 三种方式：

**方式1: 设置环境变量**
```bash
export SUPERMEMORY_ENABLED=false
```

**方式2: 删除 API Key**
```bash
unset SUPERMEMORY_API_KEY
```

**方式3: 不安装包**
```bash
# 不安装 supermemory 包
# pip install supermemory  # 不执行这行
```

### Q8: 如何只启用部分功能？

**A:** 通过环境变量控制：

```bash
# 只启用分析结果保存和上下文检索
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
export SUPERMEMORY_AUTO_SAVE_NEWS=false
export SUPERMEMORY_ENABLE_CONTEXT=true
```

---

## 🎯 功能相关问题

### Q9: 不配置会有什么功能缺失？

**A:** 
- ❌ 无法使用语义搜索
- ❌ 无法获取历史上下文（AI 分析增强）
- ❌ 分析结果不保存到 Supermemory
- ❌ 新闻不保存到 Supermemory

**但以下功能正常：**
- ✅ AI 分析（不增强）
- ✅ MySQL 数据存储
- ✅ 新闻获取
- ✅ 策略选股
- ✅ 所有原有功能

### Q10: 配置后有什么好处？

**A:**
- ✅ AI 分析自动获取历史上下文，更准确
- ✅ 分析结果自动保存，形成知识库
- ✅ 支持自然语言搜索历史数据
- ✅ 发现跨时间、跨股票的关联性

### Q11: 配置会影响性能吗？

**A:** 
- **影响很小** - Supermemory 操作都是异步的
- **可控制** - 可以通过配置关闭不需要的功能
- **可优化** - 调整 `SUPERMEMORY_CONTEXT_LIMIT` 等参数

---

## 🐛 故障排除

### Q12: 看到 "⚠️ Supermemory 存储不可用" 警告

**A:** 这是正常的，表示：
- Supermemory 未配置或不可用
- 系统自动禁用了 Supermemory 功能
- **不影响系统正常运行**

如果想启用，配置 API Key 即可。

### Q13: 看到 "ValueError: SUPERMEMORY_API_KEY 未设置"

**A:** 这表示代码尝试使用 Supermemory 但未配置。

**解决：**
1. 设置 API Key：`export SUPERMEMORY_API_KEY=your_api_key`
2. 或禁用 Supermemory：`export SUPERMEMORY_ENABLED=false`

### Q14: 看到 "ImportError: supermemory 包未安装"

**A:** 需要安装 Supermemory SDK：

```bash
pip install supermemory
```

如果不想使用 Supermemory，可以不安装，系统会自动禁用相关功能。

---

## 📊 配置场景

### 场景1: 完全不需要 Supermemory

**配置：** 不配置任何 Supermemory 相关环境变量

**结果：**
- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ❌ Supermemory 功能禁用

### 场景2: 只想要 AI 分析增强

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key
export SUPERMEMORY_AUTO_SAVE_NEWS=false
export SUPERMEMORY_ENABLE_CONTEXT=true
```

**结果：**
- ✅ AI 分析自动获取历史上下文
- ✅ 分析结果自动保存
- ❌ 不保存新闻

### 场景3: 完整功能

**配置：**
```bash
export SUPERMEMORY_API_KEY=your_api_key
# 其他使用默认值
```

**结果：**
- ✅ 所有 Supermemory 功能启用
- ✅ 使用默认配置

---

## ✅ 配置检查

### 如何确认配置是否生效？

**方法1: 查看日志**
```bash
grep -i supermemory joestock/log/stock_execute_job.log
```

看到 "✅ Supermemory 存储适配器初始化成功" 表示配置成功。

**方法2: 运行测试**
```bash
python joestock/lib/storage/supermemory_integration_example.py
```

**方法3: 执行 AI 分析**
- 执行一次 AI 分析
- 查看日志是否有 "已保存到 Supermemory"

---

## 📝 总结

### 配置必要性

| 需求 | 是否需要配置 |
|------|------------|
| 不需要 Supermemory | ❌ 不需要 |
| 需要 Supermemory | ✅ 需要（至少 API Key） |

### 最小配置

**如果要使用 Supermemory：**
```bash
export SUPERMEMORY_API_KEY=your_api_key_here
```

**其他配置都有默认值，可以不配置。**

### 不配置的影响

- ✅ 系统正常运行
- ✅ 所有原有功能正常
- ❌ Supermemory 功能禁用
- ⚠️ 日志显示警告（不影响运行）

---

## 📚 更多信息

- [配置详细说明](docs/SUPERMEMORY_CONFIGURATION.md)
- [快速开始指南](SUPERMEMORY_QUICKSTART.md)
- [整合文档](docs/SUPERMEMORY_INTEGRATION.md)
