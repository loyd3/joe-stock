# 如何获取 Supermemory API Key

## 🚀 5步快速获取

### 1️⃣ 访问控制台

打开浏览器，访问：
**https://console.supermemory.ai**

### 2️⃣ 注册/登录

- 新用户：点击 **Sign Up** 注册
- 老用户：点击 **Sign In** 登录

### 3️⃣ 进入 API Keys

登录后，在控制台中找到并点击 **API Keys** 菜单

### 4️⃣ 创建 API Key

1. 点击 **Create API Key** 按钮
2. 输入名称（可选，如 "joe-stock"）
3. 点击 **Create**

### 5️⃣ 复制保存

- 复制显示的 API Key（格式：`sk-xxxxxxxxxxxxx`）
- ⚠️ **重要：** 只显示一次，请立即保存！

---

## ⚙️ 配置使用

### 设置环境变量

**Windows:**
```bash
set SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

**Linux/Mac:**
```bash
export SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

### 或添加到 .env 文件

```bash
SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

---

## ✅ 验证

运行测试验证 API Key：

```bash
python joestock/lib/storage/supermemory_integration_example.py
```

看到 "✅ Supermemory 存储适配器初始化成功" 表示配置成功！

---

## 🔗 相关链接

- **控制台**: https://console.supermemory.ai
- **文档**: https://docs.supermemory.ai
- **支持**: support@supermemory.com

---

## ⚠️ 安全提示

- ❌ 不要将 API Key 提交到 Git
- ❌ 不要在公开场合分享
- ✅ 使用环境变量或 .env 文件
- ✅ 定期轮换 API Key
