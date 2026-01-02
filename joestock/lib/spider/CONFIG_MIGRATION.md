# 爬虫配置迁移指南

本文档说明如何将爬虫配置从 JSON 文件迁移到数据库。

## 概述

爬虫配置已从 JSON 文件迁移到数据库，提供以下优势：

1. **集中管理**：所有配置统一存储在数据库中
2. **多用户支持**：支持用户特定的配置
3. **动态更新**：无需重启服务即可更新配置
4. **版本管理**：配置变更有时间戳记录
5. **查询方便**：可以通过 SQL 查询和管理配置

## 数据库表结构

### 1. spider_config（爬虫配置主表）

存储爬虫的基本配置信息，包括：
- 脚本名称（script_name）
- URL 模板（search_url, paging_url, detail_url 等）
- 功能开关（enable_multi_process, enable_save_database 等）
- 认证信息（cookie, headers, proxy, tushare_token 等）
- 其他配置（JSON 格式存储）

### 2. spider_search_keys（搜索关键词表）

存储搜索关键词列表，支持：
- 多个搜索关键词
- 每个关键词的选中状态
- 排序和索引

## 安装步骤

### 1. 执行 SQL 脚本创建表

```bash
# 方式1：使用 MySQL 命令行
mysql -u root -p stock < database/create_spider_config_tables.sql

# 方式2：在 MySQL 客户端中执行
source database/create_spider_config_tables.sql
```

### 2. 迁移现有 JSON 配置到数据库

#### 方式1：使用 Python 脚本（推荐）

```bash
# 迁移单个文件
python joestock/core/spider/scripts/migrate_json_to_db.py --file joestock/core/spider/scripts/stock.json

# 迁移所有 JSON 文件
python joestock/core/spider/scripts/migrate_json_to_db.py --all

# 指定脚本名称
python joestock/core/spider/scripts/migrate_json_to_db.py --file stock.json --script-name stock
```

#### 方式2：使用 SQL 脚本

```bash
mysql -u root -p stock < database/migrate_spider_config_from_json.sql
```

#### 方式3：手动迁移

使用 `SpiderConfigManager` API：

```python
from joestock.core.spider.config_manager import get_config_manager
from joestock.lib.storage.file_store import FileStore

# 读取 JSON 配置
file_store = FileStore('joestock/core/spider/scripts/stock.json')
config = file_store.read()

# 保存到数据库
config_manager = get_config_manager()
config_manager.save_config(config)
```

## 使用方法

### 1. 在爬虫中使用数据库配置

```python
from joestock.core.spider.scrapers.stock_scraper import StockScraper

# 从数据库加载配置（推荐）
scraper = StockScraper(script_name='stock')

# 从数据库加载用户特定配置
scraper = StockScraper(script_name='stock', user_id=123)

# 使用参数覆盖配置
scraper = StockScraper(
    script_name='stock',
    params={'tushare_token': 'your_token'}
)
```

### 2. 管理配置

```python
from joestock.core.spider.config_manager import get_config_manager

config_manager = get_config_manager()

# 获取配置
config = config_manager.get_config('stock')

# 保存配置
config_manager.save_config({
    'script_name': 'stock',
    'target_dir': '/path/to/output',
    'tushare_token': 'your_token',
    # ... 其他配置
})

# 列出所有配置
configs = config_manager.list_configs()

# 删除配置
config_manager.delete_config('stock')
```

## 配置字段说明

### 基础字段

- `script_name`: 爬虫脚本名称（唯一标识，必填）
- `target_dir`: 目标目录
- `save_path`: 保存路径

### URL 配置

- `search_url`: 搜索 URL 模板
- `paging_url`: 分页 URL 模板
- `detail_url`: 详情 URL 模板
- `detail_paging_url`: 详情分页 URL 模板
- `profile_url`: 个人资料 URL

### 功能开关

- `enable_multi_process`: 是否启用多进程
- `enable_new_only`: 是否仅获取新数据
- `enable_save_local`: 是否保存到本地
- `enable_save_database`: 是否保存到数据库
- `enable_random_proxy`: 是否启用随机代理

### 认证配置

- `cookie`: Cookie 字符串
- `headers`: 请求头（JSON 格式）
- `proxy`: 代理地址
- `tushare_token`: Tushare Token

### 搜索配置

- `search_conditions`: 搜索条件列表（用于实际爬取）
- `stored_search_keys`: 存储的搜索关键词列表（包含所有关键词）

## 重要变更

**注意**：从最新版本开始，爬虫模块已完全移除对 JSON 文件的依赖，所有配置必须从数据库获取。

如果配置不存在，爬虫将抛出错误。请确保在使用前已将配置迁移到数据库。

## 多用户支持

数据库配置支持多用户：

```python
# 系统默认配置（user_id = NULL）
config = config_manager.get_config('stock')

# 用户特定配置
config = config_manager.get_config('stock', user_id=123)

# 保存用户配置
config_manager.save_config(config, user_id=123)
```

当获取配置时，如果存在用户特定配置，则优先返回用户配置，否则返回系统默认配置。

## 视图查询

可以使用视图 `v_spider_config_full` 查询完整配置（包含搜索关键词）：

```sql
SELECT * FROM v_spider_config_full WHERE script_name = 'stock';
```

## 注意事项

1. **配置唯一性**：每个 `script_name` 在每个用户下只能有一个配置
2. **JSON 字段**：`headers`、`period`、`database_config_param`、`config_json` 等字段使用 JSON 格式存储
3. **外键约束**：`spider_search_keys` 表通过外键关联到 `spider_config`，删除配置时会自动删除关联的搜索关键词
4. **索引优化**：已为常用查询字段创建索引，提高查询性能

## 故障排除

### 问题1：配置未找到

**原因**：配置不存在或 `script_name` 不匹配

**解决**：
```python
# 检查配置是否存在
configs = config_manager.list_configs()
print(configs)

# 确认 script_name 是否正确
config = config_manager.get_config('stock')
if not config:
    # 从 JSON 迁移或创建新配置
    config_manager.save_config({...})
```

### 问题2：JSON 字段解析错误

**原因**：JSON 格式不正确

**解决**：检查数据库中的 JSON 字段格式，确保是有效的 JSON 字符串

### 问题3：搜索关键词未显示

**原因**：搜索关键词未正确关联

**解决**：
```python
# 检查搜索关键词
config_id = config_manager.get_config('stock')['id']  # 需要先获取配置ID
keys = config_manager.get_search_keys(config_id)
print(keys)
```

## 示例

完整的使用示例：

```python
from joestock.core.spider.config_manager import get_config_manager
from joestock.core.spider.scrapers.stock_scraper import StockScraper

# 1. 获取配置管理器
config_manager = get_config_manager()

# 2. 创建或更新配置
config = {
    'script_name': 'stock',
    'target_dir': '/data/stock',
    'tushare_token': 'your_token_here',
    'enable_save_local': True,
    'enable_save_database': False,
    'search_conditions': [
        {'name': '绝味食品', 'value': '603517.SH', 'period': '1mo'},
        {'name': '长江电力', 'value': '600900.SH', 'period': '1y'}
    ],
    'stored_search_keys': [
        {'name': '绝味食品', 'value': '603517.SH', 'isSelected': True, 'storeIndex': 0},
        {'name': '长江电力', 'value': '600900.SH', 'isSelected': False, 'storeIndex': 1}
    ]
}
config_manager.save_config(config)

# 3. 使用配置创建爬虫
scraper = StockScraper(script_name='stock')

# 4. 启动爬虫
result = scraper.start_scraper()
print(result)
```

## 相关文件

- `database/create_spider_config_tables.sql` - 创建表的 SQL 脚本
- `database/migrate_spider_config_from_json.sql` - 迁移示例 SQL
- `joestock/core/spider/config_manager.py` - 配置管理器
- `joestock/core/spider/scripts/migrate_json_to_db.py` - 迁移脚本

