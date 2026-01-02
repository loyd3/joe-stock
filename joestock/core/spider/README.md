# 爬虫模块

本模块从 `joe-spider-scrapy` 项目迁移而来，提供了完整的爬虫功能封装。

## 目录结构

```
joestock/core/spider/
├── __init__.py              # 模块入口
├── base/                     # 基础类
│   ├── __init__.py
│   └── base_scraper.py       # 爬虫基类
├── middleware/               # 中间件
│   ├── __init__.py
│   ├── data_middle.py        # 数据爬虫中间件
│   ├── blog_middle.py        # 博客爬虫中间件
│   └── browser_middle.py     # 浏览器自动化中间件
├── intelligent/              # 智能解析模块（新增）
│   ├── __init__.py
│   ├── content_extractor.py  # 智能内容提取器
│   ├── ai_parser.py         # AI 内容解析器
│   ├── intelligent_middle.py # 智能爬虫中间件
│   ├── example.py           # 使用示例
│   └── README.md            # 智能解析文档
├── opera/                    # 操作类
│   ├── __init__.py
│   ├── scrapy_process.py     # 进程管理
│   ├── scrapy_result.py      # 结果处理
│   └── scrapy_data_saver.py  # 数据保存器
├── schedule/                 # 调度器
│   ├── __init__.py
│   └── schedule_main.py      # 主调度器
└── scrapers/                 # 具体爬虫实现
    ├── __init__.py
    └── stock_scraper.py       # 股票数据爬虫示例
```

## 依赖模块

爬虫模块依赖以下模块（已迁移到 `joestock/lib/`）：

- `joestock/lib/http/` - HTTP 客户端
- `joestock/lib/parser/` - HTML 解析器
- `joestock/lib/storage/` - 存储模块
- `joestock/lib/utils/` - 工具函数

## 新功能：智能内容提取（类似 Firecrawl）

爬虫模块已集成 AI 智能解析功能，可以自动提取网页和 API 的关键内容。

### 快速使用

```python
from joestock.core.spider.intelligent import extract_from_html, extract_from_api

# 从 HTML 提取内容（自动使用 AI）
result = extract_from_html(html_content, use_ai=True)
print(result['title'])      # 标题
print(result['content'])      # 主要内容
print(result['key_points'])   # AI 提取的关键点

# 从 API 响应提取内容
api_data = {"code": 200, "data": {...}}
result = extract_from_api(api_data, use_ai=True)
print(result['ai_analysis'])  # AI 分析结果
```

### 使用智能中间件

```python
from joestock.core.spider.intelligent import IntelligentMiddle

# 创建智能爬虫（自动使用 AI 解析）
scraper = IntelligentMiddle(
    params=config,
    use_ai=True,
    ai_provider="deepseek"
)

# 智能解析详情页
result = scraper.get_page_detail(html)
```

详细文档请参考：`joestock/core/spider/intelligent/README.md`

## 使用示例

### 1. 使用股票爬虫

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

# 启动爬虫
result = scraper.start_scraper()
print(result)
```

### 2. 使用调度器

```python
from joestock.core.spider.schedule.schedule_main import ScheduleMain

# 创建调度器
scheduler = ScheduleMain('stock')

# 运行爬虫
result = scheduler.run()
print(result)
```

### 3. 自定义爬虫

```python
from joestock.core.spider.middleware.data_middle import DataMiddle

class MyScraper(DataMiddle):
    def scrape_data(self, search_condition):
        # 实现你的爬取逻辑
        pass
```

## 注意事项

1. **配置管理**：所有配置已迁移到数据库，使用 `SpiderConfigManager` 管理配置。不再支持 JSON 文件配置。

2. **数据库存储**：如果需要使用 MongoDB、MySQL 或 Elasticsearch 存储，需要额外配置相应的存储模块。

3. **浏览器自动化**：`BrowserMiddle` 需要安装 selenium 或 playwright 等浏览器自动化库。

4. **依赖安装**：确保安装了以下依赖：
   - requests
   - httpx
   - beautifulsoup4
   - pandas
   - tushare（如果使用股票爬虫）
   - retrying

5. **数据库初始化**：使用前请确保已执行 `database/create_spider_config_tables.sql` 创建配置表。

## 迁移说明

本模块从 `joe-spider-scrapy` 项目迁移而来，主要变更：

1. 所有导入路径已调整为 `joestock.*` 格式
2. 工具函数迁移到 `joestock/lib/utils/`
3. 依赖模块迁移到 `joestock/lib/`
4. 数据库存储功能需要额外配置（可选）

## 扩展

如需添加新的爬虫，只需：

1. 在 `scrapers/` 目录下创建新的爬虫类
2. 继承 `DataMiddle`、`BlogMiddle` 或 `BaseScraper`
3. 实现必要的抽象方法
4. 在数据库中创建对应的配置（使用 `SpiderConfigManager.save_config()`）

