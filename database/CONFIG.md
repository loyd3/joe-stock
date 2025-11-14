# 数据库配置说明

## 默认配置

系统已配置为使用**本地MySQL数据库**：

- **主机地址**：127.0.0.1
- **端口**：3306
- **数据库名**：stock
- **字符集**：utf8mb4
- **排序规则**：utf8mb4_general_ci

## 配置位置

数据库配置在以下文件中：

1. **`joestock/lib/config.py`** - 统一配置管理（默认值）
2. **`joestock/lib/database.py`** - 数据库连接（兼容旧版本）
3. **`env.example`** - 环境变量示例文件

## 使用方式

### 方式一：使用默认配置（推荐）

系统已默认配置为本地MySQL，**无需任何配置**即可使用：

```bash
# 直接运行初始化脚本
cd joestock/job
python init_job.py
```

系统会自动：
1. 连接到 127.0.0.1:3306
2. 创建 `stock` 数据库（如果不存在）
3. 创建所有表结构

### 方式二：通过环境变量修改配置

如果需要修改默认配置，可以：

1. **创建 `.env` 文件**：
   ```bash
   cp env.example .env
   ```

2. **编辑 `.env` 文件**，修改数据库配置：
   ```bash
   DB_HOST=127.0.0.1
   DB_USER=root
   DB_PASSWORD=your_password
   DB_DATABASE=stock
   DB_PORT=3306
   ```

3. **或者在系统环境变量中设置**：
   ```bash
   export DB_HOST=127.0.0.1
   export DB_USER=root
   export DB_PASSWORD=your_password
   export DB_DATABASE=stock
   export DB_PORT=3306
   ```

## 数据存储

所有系统获取的数据都会自动保存到 `stock` 数据库的对应表中：

- ✅ 基础数据 → `cn_stock_spot`, `cn_etf_spot` 等
- ✅ 资金流向 → `cn_stock_fund_flow` 等
- ✅ 技术指标 → `cn_stock_indicators` 等
- ✅ K线形态 → `cn_stock_pattern` 等
- ✅ 策略选股 → `cn_stock_strategy_*` 等
- ✅ 回测数据 → `cn_stock_backtest_data` 等

## 验证连接

### 1. 检查数据库连接

```python
from joestock.lib.config import config
print(f"数据库配置: {config.get_db_config()}")
```

### 2. 测试数据库连接

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p stock
```

### 3. 查看数据库和表

```sql
USE stock;
SHOW TABLES;
SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'stock';
```

应该看到27个表。

## 注意事项

1. **确保MySQL服务运行**：
   ```bash
   # Windows
   net start MySQL
   
   # Linux/Mac
   sudo systemctl start mysql
   # 或
   sudo service mysql start
   ```

2. **确保有创建数据库的权限**：
   ```sql
   GRANT ALL PRIVILEGES ON stock.* TO 'root'@'localhost';
   FLUSH PRIVILEGES;
   ```

3. **如果数据库已存在**：
   - 系统会自动使用现有数据库
   - 只会创建不存在的表
   - 不会删除或修改现有数据

4. **密码设置**：
   - 如果MySQL root用户没有密码，`DB_PASSWORD` 可以留空
   - 如果有密码，需要在 `.env` 文件或环境变量中设置

## 故障排除

### 问题1：连接失败

**错误**：`Can't connect to MySQL server on '127.0.0.1'`

**解决**：
1. 检查MySQL服务是否运行
2. 检查端口3306是否被占用
3. 检查防火墙设置

### 问题2：权限不足

**错误**：`Access denied for user`

**解决**：
```sql
GRANT ALL PRIVILEGES ON stock.* TO 'root'@'localhost';
FLUSH PRIVILEGES;
```

### 问题3：数据库不存在

**错误**：`Unknown database 'stock'`

**解决**：
- 运行初始化脚本会自动创建数据库
- 或手动创建：`CREATE DATABASE stock CHARACTER SET utf8mb4;`

## 配置优先级

配置读取优先级（从高到低）：

1. 环境变量（`DB_HOST`, `DB_USER` 等）
2. `.env` 文件（如果使用python-dotenv）
3. `joestock/lib/config.py` 中的默认值

当前默认值：
- `DB_HOST = '127.0.0.1'`
- `DB_PORT = 3306`
- `DB_DATABASE = 'stock'`

