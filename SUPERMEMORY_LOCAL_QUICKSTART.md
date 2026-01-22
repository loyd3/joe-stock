# Supermemory 本地服务快速开始

## 🎯 一句话配置

**启用本地 Supermemory 服务：**
```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
```

**禁用 Supermemory：**
```bash
export SUPERMEMORY_ENABLED=false
```

---

## 📋 完整配置（.env 文件）

```bash
# 启用本地 Supermemory 服务
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787

# 功能开关（可选，使用默认值即可）
SUPERMEMORY_AUTO_SAVE_ANALYSIS=true
SUPERMEMORY_AUTO_SAVE_NEWS=true
SUPERMEMORY_ENABLE_CONTEXT=true
```

---

## ✅ 验证

运行系统后，查看日志：
```bash
grep -i "Supermemory.*初始化成功" joestock/log/stock_execute_job.log
```

看到以下内容表示成功：
```
✅ Supermemory 存储适配器初始化成功 (本地服务, container: joe-stock)
```

---

## 🔧 配置说明

### 必需配置

- `SUPERMEMORY_ENABLED=true` - 启用 Supermemory
- `SUPERMEMORY_USE_LOCAL=true` - 使用本地服务

### 可选配置

- `SUPERMEMORY_LOCAL_URL` - 本地服务地址（默认：`http://localhost:8787`）

---

## ❓ 常见问题

**Q: 需要 API Key 吗？**
A: **不需要！** 本地服务不需要 API Key。

**Q: 如何禁用？**
A: 设置 `SUPERMEMORY_ENABLED=false`

**Q: 本地服务地址是什么？**
A: 默认 `http://localhost:8787`，可通过 `SUPERMEMORY_LOCAL_URL` 自定义

---

## 📚 更多信息

- [本地服务详细配置](docs/SUPERMEMORY_LOCAL_SERVICE.md)
- [配置说明](docs/SUPERMEMORY_CONFIGURATION.md)
