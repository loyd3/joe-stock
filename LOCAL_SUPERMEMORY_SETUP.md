# 本地 Supermemory 服务配置

## 🎯 快速配置

### 启用本地服务（只需2步）

**步骤1: 设置启用开关**
```bash
export SUPERMEMORY_ENABLED=true
export SUPERMEMORY_USE_LOCAL=true
```

**步骤2: 确认本地服务运行**
确保你的本地 Supermemory 服务正在运行（默认地址：`http://localhost:8787`）

---

## ⚙️ 配置项

### 必需配置

| 配置项 | 值 | 说明 |
|--------|-----|------|
| `SUPERMEMORY_ENABLED` | `true` | 启用 Supermemory |
| `SUPERMEMORY_USE_LOCAL` | `true` | 使用本地服务 |

### 可选配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `SUPERMEMORY_LOCAL_URL` | `http://localhost:8787` | 本地服务地址 |

---

## 📝 .env 文件示例

```bash
# 启用本地 Supermemory 服务
SUPERMEMORY_ENABLED=true
SUPERMEMORY_USE_LOCAL=true
SUPERMEMORY_LOCAL_URL=http://localhost:8787
```

---

## ✅ 验证

查看日志确认：
```bash
grep -i "Supermemory.*初始化成功" joestock/log/stock_execute_job.log
```

应该看到：
```
✅ Supermemory 存储适配器初始化成功 (本地服务, container: joe-stock)
```

---

## 🔄 禁用

设置：
```bash
export SUPERMEMORY_ENABLED=false
```

---

## 📚 详细文档

查看 [本地服务配置指南](docs/SUPERMEMORY_LOCAL_SERVICE.md)
