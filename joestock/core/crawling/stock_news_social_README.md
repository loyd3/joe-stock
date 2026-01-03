# 股票新闻和社交媒体爬取模块

## 功能说明

`stock_news_social_crawler.py` 是一个强大的股票新闻和社交媒体信息爬取模块，结合了 spider 的爬取功能和 AI 智能解析功能，能够：

1. **多数据源支持**：支持多个新闻网站和社交媒体平台
2. **智能内容解析**：使用 AI 自动提取关键信息、分析情绪
3. **灵活配置**：通过 JSON 配置文件管理数据源
4. **去重和排序**：自动去重并按时间排序
5. **错误处理**：优雅的错误处理和降级机制

---

## 主要功能

### 1. 爬取股票新闻

支持从多个新闻源爬取股票相关新闻：
- 东方财富
- 新浪财经
- 同花顺
- 雪球
- 财联社
- 百度新闻
- Google News
- AKShare（API）

### 2. 爬取社交媒体信息

支持从社交媒体平台爬取讨论信息：
- 雪球讨论
- 股吧（东方财富）

### 3. 智能解析

- **内容提取**：自动提取标题、正文、发布时间等
- **情绪分析**：使用 AI 分析新闻情绪（正面/负面/中性）
- **关键点提取**：提取新闻关键信息
- **结构化数据**：返回结构化的数据格式

---

## 快速开始

### 基础使用

```python
from joestock.core.crawling.stock_news_social_crawler import crawl_stock_news_social

# 爬取股票新闻和社交媒体信息
result = crawl_stock_news_social(
    stock_code="000001",
    stock_name="平安银行",
    days=7,
    max_news=50,
    use_ai=True,
    ai_provider="deepseek"
)

# 查看结果
print(f"新闻数量: {len(result['news'])}")
print(f"社交媒体数量: {len(result['social_media'])}")
print(f"摘要: {result['summary']}")
```

### 高级使用

```python
from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler

# 创建爬取器实例
crawler = StockNewsSocialCrawler(
    use_ai=True,
    ai_provider="deepseek",
    config_file="stock_news_social.json"
)

# 只爬取新闻
news = crawler.crawl_stock_news(
    stock_code="600519",
    stock_name="贵州茅台",
    days=14,
    max_news=30,
    sources=["东方财富", "新浪财经"]  # 指定数据源
)

# 查看新闻
for item in news:
    print(f"标题: {item['title']}")
    print(f"来源: {item['source']}")
    print(f"时间: {item['publish_time']}")
    if item.get('sentiment'):
        print(f"情绪: {item['sentiment']['sentiment']}")
    print("-" * 50)
```

---

## API 文档

### `StockNewsSocialCrawler` 类

#### 初始化

```python
crawler = StockNewsSocialCrawler(
    use_ai=True,              # 是否使用AI智能解析
    ai_provider="deepseek",   # AI提供商
    config_file="stock_news_social.json"  # 配置文件路径
)
```

#### 方法

##### `crawl_stock_news()`

爬取股票新闻

**参数**：
- `stock_code` (str): 股票代码（如 "000001"）
- `stock_name` (str, optional): 股票名称
- `days` (int): 爬取最近N天的新闻，默认7
- `max_news` (int): 最大新闻数量，默认50
- `sources` (List[str], optional): 指定数据源列表

**返回**：
```python
[
    {
        'title': '新闻标题',
        'content': '新闻内容',
        'url': '新闻链接',
        'source': '数据源名称',
        'publish_time': '发布时间',
        'sentiment': {  # 如果启用AI
            'sentiment': 'positive/negative/neutral',
            'score': 0.8,
            'confidence': 0.9,
            'keywords': ['关键词1', '关键词2']
        },
        'key_points': ['关键点1', '关键点2']  # 如果启用AI
    },
    ...
]
```

##### `crawl_social_media()`

爬取社交媒体信息

**参数**：
- `stock_code` (str): 股票代码
- `stock_name` (str, optional): 股票名称
- `days` (int): 爬取最近N天的信息，默认7
- `max_posts` (int): 最大帖子数量，默认50
- `sources` (List[str], optional): 指定数据源列表

**返回**：社交媒体信息列表（格式类似新闻）

##### `crawl_all()`

爬取所有信息（新闻+社交媒体）

**参数**：
- `stock_code` (str): 股票代码
- `stock_name` (str, optional): 股票名称
- `days` (int): 爬取最近N天的信息，默认7
- `max_news` (int): 最大新闻数量，默认50
- `max_social` (int): 最大社交媒体信息数量，默认50

**返回**：
```python
{
    'stock_code': '000001',
    'stock_name': '平安银行',
    'crawl_time': '2024-01-01T12:00:00',
    'news': [...],  # 新闻列表
    'social_media': [...],  # 社交媒体列表
    'summary': {
        'total_news': 50,
        'total_social': 20,
        'news_sources': {
            '东方财富': 15,
            '新浪财经': 20,
            ...
        },
        'sentiment_distribution': {
            'positive': 20,
            'negative': 10,
            'neutral': 20
        }
    }
}
```

### 便捷函数

#### `crawl_stock_news_social()`

便捷函数，快速爬取股票新闻和社交媒体信息

**参数**：
- `stock_code` (str): 股票代码
- `stock_name` (str, optional): 股票名称
- `days` (int): 爬取最近N天的信息，默认7
- `max_news` (int): 最大新闻数量，默认50
- `use_ai` (bool): 是否使用AI，默认True
- `ai_provider` (str): AI提供商，默认"deepseek"

**返回**：与 `crawl_all()` 相同

---

## 配置文件

配置文件位于 `joestock/core/crawling/config/stock_news_social.json`

### 配置结构

```json
{
  "news_sources": [
    {
      "name": "数据源名称",
      "type": "web/api/rss",
      "enabled": true,
      "base_url": "基础URL",
      "search_url_template": "搜索URL模板",
      "selectors": {
        "list": "列表选择器",
        "title": "标题选择器",
        "time": "时间选择器",
        "content": "内容选择器",
        "base_url": "基础URL（用于相对链接）"
      }
    }
  ],
  "social_sources": [...],
  "settings": {
    "request_delay": {"min": 1, "max": 3},
    "timeout": 10,
    "max_retries": 3,
    "enable_cache": true,
    "cache_ttl": 3600
  }
}
```

### 添加新数据源

在配置文件中添加新的数据源配置：

```json
{
  "name": "新数据源",
  "type": "web",
  "enabled": true,
  "base_url": "https://example.com",
  "search_url_template": "https://example.com/search?q={keyword}",
  "selectors": {
    "list": ".news-item",
    "title": "a.title",
    "time": ".time",
    "content": ".summary",
    "base_url": "https://example.com"
  }
}
```

---

## 使用场景

### 1. 股票分析

```python
# 获取股票最新新闻，用于投资决策
news = crawler.crawl_stock_news("000001", "平安银行", days=7, max_news=50)

# 分析情绪分布
positive = sum(1 for n in news if n.get('sentiment', {}).get('sentiment') == 'positive')
negative = sum(1 for n in news if n.get('sentiment', {}).get('sentiment') == 'negative')

print(f"正面新闻: {positive}, 负面新闻: {negative}")
```

### 2. 舆情监控

```python
# 定期监控股票舆情
result = crawler.crawl_all("600519", "贵州茅台", days=1, max_news=100)

# 检查是否有重大负面新闻
negative_news = [
    n for n in result['news'] 
    if n.get('sentiment', {}).get('sentiment') == 'negative'
]

if negative_news:
    print(f"发现 {len(negative_news)} 条负面新闻")
    for news in negative_news:
        print(f"- {news['title']}")
```

### 3. 数据收集

```python
# 批量收集多个股票的新闻数据
stocks = [("000001", "平安银行"), ("600519", "贵州茅台")]

all_data = {}
for code, name in stocks:
    result = crawler.crawl_all(code, name, days=30, max_news=100)
    all_data[code] = result
    
    # 保存到数据库或文件
    # ...
```

---

## 注意事项

### 1. 请求频率

- 建议在请求之间添加延迟（已内置随机延迟）
- 避免过于频繁的请求，可能导致IP封禁
- 可以使用缓存减少重复请求

### 2. AI 使用

- AI 解析会增加处理时间，但能提供更准确的结果
- 如果不使用 AI，解析速度更快，但精度较低
- AI 提供商需要配置相应的 API 密钥

### 3. 数据源可用性

- 某些数据源可能不稳定或需要登录
- 建议启用多个数据源，提高成功率
- 定期检查数据源配置，更新失效的URL或选择器

### 4. 错误处理

- 单个数据源失败不会影响其他数据源
- 建议在生产环境中添加重试机制
- 记录错误日志，便于排查问题

---

## 依赖

- `joestock.lib.spider` - 爬虫和智能解析功能
- `joestock.lib.ai` - AI 功能
- `joestock.core.crawling.crawling_utils` - 爬虫工具
- `requests` - HTTP 请求
- `beautifulsoup4` - HTML 解析
- `pandas` - 数据处理

---

## 示例代码

详细示例请参考 `stock_news_social_example.py`

---

## 扩展开发

### 添加新的数据源类型

1. 在配置文件中添加数据源配置
2. 如果需要特殊处理，可以在 `_crawl_web_news()` 或 `_crawl_api_news()` 中添加逻辑

### 自定义解析逻辑

继承 `StockNewsSocialCrawler` 类，重写相应方法：

```python
class CustomCrawler(StockNewsSocialCrawler):
    def _crawl_web_news(self, source_config, search_term, start_date, end_date, max_news):
        # 自定义解析逻辑
        ...
```

---

## 总结

`stock_news_social_crawler.py` 提供了一个完整的股票新闻和社交媒体信息爬取解决方案，结合了：

- **多数据源支持**：灵活的数据源配置
- **智能解析**：AI 驱动的内容提取和情绪分析
- **易于使用**：简单的 API 和便捷函数
- **可扩展性**：易于添加新数据源和自定义逻辑

适用于股票分析、舆情监控、数据收集等多种场景。

