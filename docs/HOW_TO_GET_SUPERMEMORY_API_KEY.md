# 如何获取 Supermemory API Key

## 🎯 快速步骤

### 步骤1: 访问开发者控制台

打开浏览器，访问：
**https://console.supermemory.ai**

### 步骤2: 注册/登录账号

- 如果没有账号，点击 **Sign Up** 注册
- 如果已有账号，点击 **Sign In** 登录

### 步骤3: 进入 API Keys 页面

登录后，在控制台中找到 **API Keys** 或 **API 密钥** 菜单

### 步骤4: 创建 API Key

1. 点击 **Create API Key** 或 **创建 API Key** 按钮
2. 输入 API Key 名称（可选，用于标识用途，如 "joe-stock"）
3. 点击 **Create** 或 **创建**

### 步骤5: 复制 API Key

创建成功后，会显示 API Key（格式类似：`sk-xxxxxxxxxxxxx`）

⚠️ **重要：** API Key 只显示一次，请立即复制保存！

---

## 📸 详细步骤（图文说明）

### 1. 访问控制台

在浏览器中打开：
```
https://console.supermemory.ai
```

### 2. 注册账号

如果是新用户：

1. 点击页面上的 **Sign Up** 或 **注册** 按钮
2. 填写注册信息：
   - 邮箱地址
   - 密码
   - 确认密码
3. 完成邮箱验证（如果需要）
4. 登录账号

### 3. 登录账号

如果已有账号：

1. 点击 **Sign In** 或 **登录** 按钮
2. 输入邮箱和密码
3. 点击登录

### 4. 进入 API Keys 页面

登录后，在控制台界面中：

1. 找到左侧菜单或顶部导航栏
2. 点击 **API Keys** 或 **API 密钥** 选项
3. 进入 API Keys 管理页面

### 5. 创建新的 API Key

在 API Keys 页面：

1. 点击 **Create API Key** 或 **创建 API Key** 按钮
2. 在弹出的对话框中：
   - **Name（名称）**：输入一个描述性名称，如 "joe-stock-production"（可选）
   - **Description（描述）**：输入用途说明（可选）
3. 点击 **Create** 或 **创建** 按钮

### 6. 复制并保存 API Key

创建成功后：

1. 页面会显示新创建的 API Key（格式：`sk-xxxxxxxxxxxxx`）
2. **立即复制** API Key（点击复制按钮或手动复制）
3. **保存到安全的地方**：
   - 保存到 `.env` 文件
   - 或保存到密码管理器
   - ⚠️ **注意：** API Key 只显示一次，关闭页面后无法再次查看

### 7. 设置环境变量

将 API Key 设置为环境变量：

**Windows:**
```bash
set SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

**Linux/Mac:**
```bash
export SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

**或添加到 .env 文件:**
```bash
SUPERMEMORY_API_KEY=sk-xxxxxxxxxxxxx
```

---

## 🔐 API Key 格式

Supermemory API Key 通常格式为：
```
sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

例如：
```
sk-abc123def456ghi789jkl012mno345pqr678
```

---

## ⚠️ 安全注意事项

### 1. 保护 API Key

- ✅ **不要**将 API Key 提交到 Git 仓库
- ✅ **不要**在公开场合分享 API Key
- ✅ **不要**在代码中硬编码 API Key
- ✅ **使用**环境变量或 `.env` 文件（已添加到 `.gitignore`）

### 2. API Key 泄露处理

如果 API Key 泄露：

1. 立即登录控制台
2. 删除泄露的 API Key
3. 创建新的 API Key
4. 更新所有使用该 Key 的地方

### 3. 权限管理

- 为不同环境创建不同的 API Key
- 生产环境使用独立的 API Key
- 定期轮换 API Key

---

## 🎯 不同环境的 API Key

### 开发环境

```bash
# .env.development
SUPERMEMORY_API_KEY=sk-dev-xxxxxxxxxxxxx
```

### 测试环境

```bash
# .env.test
SUPERMEMORY_API_KEY=sk-test-xxxxxxxxxxxxx
```

### 生产环境

```bash
# .env.production
SUPERMEMORY_API_KEY=sk-prod-xxxxxxxxxxxxx
```

---

## 📋 检查清单

获取 API Key 后，确认以下事项：

- [ ] API Key 已复制并保存到安全位置
- [ ] 环境变量已设置（`SUPERMEMORY_API_KEY`）
- [ ] `.env` 文件已添加到 `.gitignore`（如果使用）
- [ ] API Key 格式正确（以 `sk-` 开头）
- [ ] 已测试 API Key 是否有效

---

## ✅ 验证 API Key

### 方法1: 运行测试代码

```bash
python joestock/lib/storage/supermemory_integration_example.py
```

如果看到 "✅ Supermemory 存储适配器初始化成功"，说明 API Key 有效。

### 方法2: 查看日志

运行系统后，查看日志：

```bash
grep -i supermemory joestock/log/stock_execute_job.log
```

看到 "✅ Supermemory 存储适配器初始化成功" 表示 API Key 有效。

### 方法3: 简单测试

```python
from joestock.lib.storage.supermemory_store import get_supermemory_store

store = get_supermemory_store()
if store:
    print("✅ API Key 有效")
else:
    print("❌ API Key 无效或未设置")
```

---

## 🆘 常见问题

### Q1: 找不到 API Keys 页面

**A:** 
- 确保已登录账号
- 检查控制台菜单栏
- 尝试直接访问：https://console.supermemory.ai/api-keys

### Q2: 创建 API Key 失败

**A:**
- 检查网络连接
- 确认账号状态正常
- 尝试刷新页面重试
- 联系 Supermemory 支持

### Q3: API Key 格式不对

**A:**
- Supermemory API Key 通常以 `sk-` 开头
- 如果格式不对，可能是复制不完整
- 重新创建并完整复制

### Q4: API Key 无效

**A:**
- 检查是否完整复制（没有遗漏字符）
- 确认没有多余的空格
- 检查环境变量是否正确设置
- 尝试重新创建 API Key

### Q5: 忘记保存 API Key

**A:**
- API Key 只显示一次
- 需要删除旧 Key 并创建新的
- 在控制台的 API Keys 页面可以删除和创建

---

## 📞 获取帮助

如果遇到问题：

1. **查看官方文档**
   - https://docs.supermemory.ai

2. **联系支持**
   - 邮箱：support@supermemory.com
   - Discord：https://discord.gg/HXvsGK2f

3. **检查控制台**
   - 登录 https://console.supermemory.ai
   - 查看帮助文档或常见问题

---

## 🎉 完成

获取 API Key 后，按照以下步骤配置：

1. **设置环境变量**
   ```bash
   export SUPERMEMORY_API_KEY=your_api_key_here
   ```

2. **验证配置**
   ```bash
   python joestock/lib/storage/supermemory_integration_example.py
   ```

3. **开始使用**
   - 系统会自动使用 Supermemory 功能
   - AI 分析会自动获取历史上下文
   - 分析结果会自动保存

---

## 📚 相关文档

- [配置说明](SUPERMEMORY_CONFIGURATION.md)
- [快速开始](../SUPERMEMORY_QUICKSTART.md)
- [整合指南](SUPERMEMORY_INTEGRATION.md)
