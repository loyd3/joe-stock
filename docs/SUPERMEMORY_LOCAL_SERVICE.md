# Supermemory 本地服务配置指南

## 🎯 概述

本项目已整合 Supermemory 代码，支持使用**本地 Supermemory 服务**，无需 API Key，只需一个开关即可启用/禁用。

---

## ⚙️ 配置方法

### 方式1: 环境变量（推荐）

**启用本地服务：**
```bash
# Windows
set SUPERMEMORY_ENABLED=true
set SUPERMEMORY_USE_LOCAL=true
set SUPERMEMORY_LOCAL_URL=http://localhost:8787

# Linux/Mac
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
export SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

**禁用 Supermemory：**
```bash
# Windows
set SUPERMEMORY_ENABLED=false

# Linux/Mac
export SUPERMEMORY_ENABLED=false
```

### 方式2: .env 文件

编辑 `.env` 文件：

```bash
# 启用本地 Supermemory 服务
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787

# 功能开关（可选）
SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
SUPERMEMORY_AUTO_SAVE_NEWS=true
SUPERMEMORY_ENABLE_CONTEXT=true
```

---

## 🔧 配置项说明

### 必需配置

| 配置项 | 说明 | 示例值 |
|--------|------|--------|
| `SUPERMEMORY_ENABLED` | 是否启用 Supermemory | `true` / `false` |
| `SUPERMEMORY_USE_LOCAL` | 是否使用本地服务 | `true` / `false` |

### 可选配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `SUPERMEMORY_LOCAL_URL` | 本地服务地址 | `http://localhost:8787` |
| `SUPERMEMORY_AUTO_SAVE_ANALYSIS` | 自动保存分析结果 | `true` |
| `SUPERMEMORY_AUTO_SAVE_NEWS` | 自动保存新闻 | `true` |
| `SUPERMEMORY_AUTO_SAVE_STOCK_DATA` | 自动保存股票数据 | `false` |
| `SUPERMEMORY_ENABLE_CONTEXT` | 启用上下文检索 | `true` |
| `SUPERMEMORY_CONTEXT_LIMIT` | 上下文数量限制 | `5` |

---

## 🚀 快速开始

### 步骤1: 确保本地服务运行

确保你的本地 Supermemory 服务正在运行（例如在 `http://localhost:8787`）

### 步骤2: 配置启用

```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
```

### 步骤3: 验证

运行系统，查看日志：

```bash
grep -i supermemory joestock/log/stock_execute_job.log
```

应该看到：
```
✅ Supermemory 存储适配器初始化成功 (本地服务, container: joe-stock)
```

---

## 📊 使用场景

### 场景1: 完全禁用

```bash
SUPERMEMORY_ENABLED=false
```

**效果：**
- ✅ 系统正常运行
- ❌ Supermemory 功能禁用
- ⚠️ 日志显示警告（不影响运行）

### 场景2: 启用本地服务

```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

**效果：**
- ✅ 使用本地 Supermemory 服务
- ✅ 不需要 API Key
- ✅ 所有功能启用

### 场景3: 自定义本地服务地址

```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://192.168.1.100:8787
```

---

## 🔍 验证配置

### 方法1: 查看日志

```bash
grep -i supermemory joestock/log/stock_execute_job.log
```

**成功标志：**
```
✅ Supermemory 存储适配器初始化成功 (本地服务, container: joe-stock)
```

**未启用标志：**
```
⚠️ Supermemory 存储未初始化: Supermemory 未启用
```

### 方法2: 运行测试

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

store = get_supermemory_store()
if store:
    print("✅ Supermemory 已启用（本地服务）")
else:
    print("❌ Supermemory 未启用")
```

---

## ⚠️ 注意事项

### 1. 本地服务地址

- 默认地址：`http://localhost:8787`
- 如果服务在其他地址，设置 `SUPERMEMORY_LOCAL_URL`
- 确保服务正在运行

### 2. 网络连接

- 确保可以访问本地服务地址
- 检查防火墙设置
- 确认服务端口正确

### 3. 功能开关

- `SUPERMEMORY_ENABLED` 是总开关
- 设置为 `false` 时，所有 Supermemory 功能禁用
- 设置为 `true` 且 `SUPERMEMORY_USE_LOCAL=true` 时，使用本地服务

---

## 🐛 故障排除

### 问题1: 连接本地服务失败

**检查：**
1. 本地服务是否正在运行
2. 服务地址是否正确
3. 端口是否被占用

**解决：**
```bash
# 检查服务是否运行
curl http://localhost:8787/health

# 或检查端口
netstat -an | grep 8787
```

### 问题2: 仍然要求 API Key

**原因：** `SUPERMEMORY_USE_LOCAL` 未设置为 `true`

**解决：**
```bash
export SUPERMEMORY_USE_LOCAL=true
```

### 问题3: 功能未启用

**检查：**
1. `SUPERMEMORY_ENABLED` 是否为 `true`
2. 查看日志确认原因
3. 检查本地服务是否正常

---

## 📝 配置示例

### 最小配置（启用本地服务）

```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
```

### 完整配置

```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
SUPERMEMORY_AUTO_SAVE_NEWS=true
SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
SUPERMEMORY_ENABLE_CONTEXT=true
SUPERMEMORY_CONTEXT_LIMIT=5
SUPERMEMORY_CONTAINER_TAG=joe-stock
```

---

## 🎉 总结

### 本地服务配置

**只需两个配置：**
```bash
SUPERMEMORY_ENABLED=true      # 启用 Supermemory
SUPERMEMORY_USE_LOCAL=true    # 使用本地服务
```

**不需要：**
- ❌ API Key
- ❌ 云端账号
- ❌ 网络连接（除了本地服务）

**优势：**
- ✅ 完全本地化
- ✅ 数据隐私
- ✅ 无需 API Key
- ✅ 简单配置

---

## 📚 相关文档

- [配置说明](SUPERMEMORY_CONFIGURATION.md)
- [快速开始](../SUPERMEMORY_QUICKSTART.md)
- [整合指南](SUPERMEMORY_INTEGRATION.md)
