# Supermemory 本地服务使用说明

## 🎯 概述

本项目已整合 Supermemory 代码，支持**本地服务模式**，无需 API Key，只需一个开关即可启用/禁用。

---

## ⚙️ 配置

### 最小配置（推荐）

只需设置两个环境变量：

```bash
SUPERMEMORY_ENABLED=true      # 启用 Supermemory
SUPERMEMORY_USE_LOCAL=true    # 使用本地服务
```

### 完整配置

```bash
# 基本配置
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787

# 功能开关（可选）
SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
SUPERMEMORY_AUTO_SAVE_NEWS=true
SUPERMEMORY_AUTO_SAVE_STOCK_DATA=false
SUPERMEMORY_ENABLE_CONTEXT=true
SUPERMEMORY_CONTEXT_LIMIT=5
```

---

## 🔧 配置项说明

### 必需配置

| 配置项 | 说明 | 值 |
|--------|------|-----|
| `SUPERMEMORY_ENABLED` | 是否启用 Supermemory | `true` / `false` |
| `SUPERMEMORY_USE_LOCAL` | 是否使用本地服务 | `true` / `false` |

### 可选配置

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `SUPERMEMORY_LOCAL_URL` | 本地服务地址 | `http://localhost:8787` |
| `SUPERMEMORY_AUTO_SAVE_ANALYSIS` | 自动保存分析结果 | `true` |
| `SUPERMEMORY_AUTO_SAVE_NEWS` | 自动保存新闻 | `true` |
| `SUPERMEMORY_ENABLE_CONTEXT` | 启用上下文检索 | `true` |

---

## 📝 配置方式

### 方式1: 环境变量

**Windows:**
```bash
set SUPERMEMORY_ENABLED=true
set SUPERMEMORY_USE_LOCAL=true
```

**Linux/Mac:**
```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
```

### 方式2: .env 文件

编辑 `.env` 文件：
```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

---

## ✅ 验证配置

### 查看日志

```bash
grep -i "Supermemory.*初始化成功" joestock/log/stock_execute_job.log
```

**成功标志：**
```
✅ Supermemory 存储适配器初始化成功 (本地服务, container: joe-stock)
```

**未启用标志：**
```
⚠️ Supermemory 存储未初始化: Supermemory 未启用
```

### 运行测试

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

store = get_supermemory_store()
if store:
    print("✅ Supermemory 已启用（本地服务）")
    print(f"   服务类型: {'本地服务' if store.use_local_service else '云端服务'}")
else:
    print("❌ Supermemory 未启用")
```

---

## 🔄 启用/禁用

### 启用

```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
```

### 禁用

```bash
export SUPERMEMORY_ENABLED=false
```

---

## 🎯 使用场景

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
```

**效果：**
- ✅ 使用本地 Supermemory 服务
- ✅ 不需要 API Key
- ✅ 所有功能启用

### 场景3: 自定义服务地址

```bash
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://192.168.1.100:8787
```

---

## ⚠️ 注意事项

1. **确保本地服务运行**
   - 默认地址：`http://localhost:8787`
   - 如果服务在其他地址，设置 `SUPERMEMORY_LOCAL_URL`

2. **网络连接**
   - 确保可以访问本地服务地址
   - 检查防火墙设置

3. **功能开关**
   - `SUPERMEMORY_ENABLED` 是总开关
   - 设置为 `false` 时，所有功能禁用

---

## 🐛 故障排除

### 问题1: 连接失败

**检查：**
1. 本地服务是否运行
2. 服务地址是否正确
3. 端口是否正确

**解决：**
```bash
# 检查服务
curl http://localhost:8787/health

# 或检查端口
netstat -an | grep 8787
```

### 问题2: 功能未启用

**检查：**
1. `SUPERMEMORY_ENABLED` 是否为 `true`
2. `SUPERMEMORY_USE_LOCAL` 是否为 `true`
3. 查看日志确认原因

---

## 📚 相关文档

- [快速开始](../SUPERMEMORY_LOCAL_QUICKSTART.md)
- [配置说明](SUPERMEMORY_CONFIGURATION.md)
- [整合指南](SUPERMEMORY_INTEGRATION.md)
