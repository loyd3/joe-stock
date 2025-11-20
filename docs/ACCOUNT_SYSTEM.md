# 账户系统实现说明

## 已完成的工作

### 1. 数据库结构
- ✅ 创建了 `user_account` 表（用户账户表）
- ✅ 创建了 `user_session` 表（用户会话表）
- ✅ 修改了 `cn_stock_attention` 表，添加了 `user_id` 字段
- ✅ 修改了 `ai_config` 表，添加了 `user_id` 字段
- ✅ 数据库迁移脚本：`database/add_user_account_system.sql`

### 2. 后端API
- ✅ 账户管理API (`/joestock/api/account`)
  - POST: 注册账户
  - GET: 获取当前用户信息
  - PUT: 更新用户信息
- ✅ 登录API (`/joestock/api/account/login`)
  - POST: 用户登录
- ✅ 登出API (`/joestock/api/account/logout`)
  - POST: 用户登出
- ✅ 修改密码API (`/joestock/api/account/change-password`)
  - POST: 修改密码
- ✅ 用户工具函数 (`joestock/web/user_utils.py`)
  - `get_user_id_from_session()`: 从会话获取用户ID
  - `require_login()`: 检查用户是否已登录

### 3. 前端页面
- ✅ 账户设置页面 (`/user/account-settings`)
  - 登录功能
  - 注册功能
  - 个人信息管理
  - 修改密码
  - 退出登录
- ✅ API接口文件 (`src/api/modules/account.ts`)
- ✅ 路由配置已更新

## 需要后续修改的地方

### 1. 收藏功能（需要修改）
文件：`joestock/web/dataIndicatorsHandler.py`

#### SaveCollectHandler (第170-192行)
需要修改：
```python
# 当前代码
sql = f"DELETE FROM `{table_name}` WHERE `code` = '{code}'"
# 和
sql = f"INSERT INTO `{table_name}`(`datetime`, `code`) VALUE('{datetime.datetime.now()}','{code}')"

# 需要改为
from joestock.web.user_utils import get_user_id_from_session
user_id = get_user_id_from_session(self)
if user_id:
    sql = f"DELETE FROM `{table_name}` WHERE `code` = '{code}' AND user_id = {user_id}"
    # 和
    sql = f"INSERT INTO `{table_name}`(`datetime`, `code`, `user_id`) VALUE('{datetime.datetime.now()}','{code}', {user_id})"
else:
    # 未登录用户，使用旧的逻辑（向后兼容）
    sql = f"DELETE FROM `{table_name}` WHERE `code` = '{code}' AND user_id IS NULL"
```

#### GetFavoritesHandler (第196-271行)
需要修改：
```python
# 在SQL查询中添加user_id过滤
from joestock.web.user_utils import get_user_id_from_session
user_id = get_user_id_from_session(self)

if user_id:
    sql = f"""SELECT a.code, a.datetime as collect_time,
             s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
             FROM `{table_name}` a
             LEFT JOIN (
                 SELECT code, name, date, new_price, change_rate, volume, deal_amount
                 FROM `cn_stock_spot` s1
                 WHERE s1.date = (
                     SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                 )
             ) s ON a.code = s.code
             WHERE a.user_id = {user_id}
             ORDER BY a.datetime DESC"""
else:
    # 未登录用户，只显示user_id为NULL的收藏（向后兼容）
    sql = f"""SELECT a.code, a.datetime as collect_time,
             s.name, s.date, s.new_price, s.change_rate, s.volume, s.deal_amount
             FROM `{table_name}` a
             LEFT JOIN (
                 SELECT code, name, date, new_price, change_rate, volume, deal_amount
                 FROM `cn_stock_spot` s1
                 WHERE s1.date = (
                     SELECT MAX(date) FROM `cn_stock_spot` WHERE code = s1.code
                 )
             ) s ON a.code = s.code
             WHERE a.user_id IS NULL
             ORDER BY a.datetime DESC"""
```

### 2. AI配置功能（需要修改）
文件：`joestock/web/aiConfigHandler.py`

需要修改所有handler，添加user_id过滤：
```python
from joestock.web.user_utils import get_user_id_from_session

# 在查询时添加user_id条件
user_id = get_user_id_from_session(self)
if user_id:
    # 查询用户特定的配置
    sql = "SELECT * FROM ai_config WHERE user_id = %s AND config_key = %s"
else:
    # 查询全局配置（user_id为NULL）
    sql = "SELECT * FROM ai_config WHERE user_id IS NULL AND config_key = %s"
```

### 3. 前端收藏页面（可选修改）
文件：`joestock/web/frontend/src/views/FavoritesView.vue`

如果用户未登录，可以显示提示信息，引导用户登录。

## 使用说明

### 1. 执行数据库迁移
```bash
mysql -u root -p stock < database/add_user_account_system.sql
```

### 2. 默认管理员账户
- 用户名：`admin`
- 密码：`admin123`
- **注意**：生产环境请立即修改默认密码！

### 3. 访问账户设置页面
- 路径：`/user/account-settings`
- 或在左侧菜单中点击"用户中心" -> "账户设置"

## 注意事项

1. **密码安全**：当前使用MD5哈希，生产环境建议使用bcrypt等更安全的哈希算法
2. **会话管理**：会话令牌存储在cookie中，默认7天过期
3. **向后兼容**：未登录用户仍可使用收藏功能，但收藏数据不会关联到任何账户
4. **数据迁移**：现有收藏数据需要手动迁移到对应的用户账户（如果需要）

## 后续优化建议

1. 添加密码强度验证
2. 添加邮箱验证功能
3. 添加找回密码功能
4. 添加账户激活/禁用管理（管理员功能）
5. 添加登录日志记录
6. 优化会话管理（支持多设备登录控制）
7. 添加API密钥管理（用于AI配置）

