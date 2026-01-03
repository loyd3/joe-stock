# crawling 模块功能说明

`joestock/core/crawling` 目录包含股票数据爬虫模块，主要用于从各种数据源（主要是东方财富网、新浪财经等）爬取股票相关数据。

## 文件功能概览

### 1. `stock_spot_multi_source.py` - 多数据源股票实时行情获取器

**功能**：多数据源股票实时行情获取，支持自动降级和统一数据结构

**主要特性**：
- 支持多个数据源：东方财富（EastMoney）、AKShare、Tushare、数据库缓存
- 自动降级机制：当主数据源不可用时，自动切换到备用数据源
- 统一数据结构：将不同数据源的字段映射到统一的标准字段
- IP封禁检测：检测东方财富API是否被封禁

**核心类**：
- `StockSpotDataSource`：数据源枚举
- `UnifiedStockSpotData`：统一数据结构，包含字段映射和标准化方法
- `MultiSourceStockSpotFetcher`：多数据源获取器，实现自动降级逻辑

**主要方法**：
- `fetch_stock_spot_data()`：获取股票实时行情数据
- `_check_available_sources()`：检查可用数据源
- `normalize_dataframe()`：标准化不同数据源的DataFrame

---

### 2. `stock_hist_em.py` - 东方财富股票历史数据

**功能**：从东方财富网获取股票历史行情数据（日线、分钟线等）

**主要功能**：
- 检测东方财富API连接状态和IP封禁情况
- 获取A股实时行情（spot data）
- 获取股票历史日线数据
- 获取股票分钟线数据（1分钟、5分钟等）
- 股票代码与ID映射

**主要函数**：
- `check_eastmoney_api_status()`：检测API状态
- `stock_zh_a_spot_em()`：获取A股实时行情
- `stock_zh_a_hist()`：获取股票历史日线数据
- `stock_zh_a_hist_min_em()`：获取股票分钟线数据
- `code_id_map_em()`：股票代码与ID映射

**数据字段**：
- 日期、开盘价、收盘价、最高价、最低价
- 成交量、成交额、涨跌幅、换手率等

---

### 3. `fund_etf_em.py` - 东方财富ETF基金数据

**功能**：从东方财富网获取ETF基金行情数据

**主要功能**：
- 获取ETF实时行情
- 获取ETF历史数据（日线、分钟线）
- ETF代码与ID映射

**主要函数**：
- `fund_etf_spot_em()`：获取ETF实时行情
- `fund_etf_hist_em()`：获取ETF历史日线数据
- `fund_etf_hist_min_em()`：获取ETF分钟线数据
- `_fund_etf_code_id_map_em()`：ETF代码与ID映射

**数据字段**：
- 代码、名称、最新价、涨跌幅、成交量、成交额等

---

### 4. `stock_dzjy_em.py` - 东方财富大宗交易数据

**功能**：从东方财富网获取大宗交易相关数据

**主要功能**：
- 大宗交易市场统计
- 大宗交易明细查询
- 大宗交易行业统计
- 营业部排名

**主要函数**：
- `stock_dzjy_sctj()`：大宗交易市场统计
- `stock_dzjy_mrmx()`：大宗交易明细查询（按股票代码、日期范围）
- `stock_dzjy_mrtj()`：大宗交易每日统计
- `stock_dzjy_hygtj()`：大宗交易行业统计
- `stock_dzjy_hyyybtj()`：大宗交易行业营业部统计
- `stock_dzjy_yybph()`：大宗交易营业部排名

**数据字段**：
- 交易日期、股票代码、成交价格、成交数量、成交金额
- 溢价率、折价率、买卖方向等

---

### 5. `stock_fhps_em.py` - 东方财富分红送配数据

**功能**：从东方财富网获取股票分红送配信息

**主要功能**：
- 获取指定报告期的分红送配数据
- 支持分页获取所有数据

**主要函数**：
- `stock_fhps_em(date)`：获取指定报告期的分红送配数据

**参数**：
- `date`：报告期，格式如 "20210630"（YYYYMMDD）

**数据字段**：
- 股票代码、股票名称、报告期
- 分红方案、送股方案、转增方案
- 股权登记日、除权除息日、派息日等

---

### 6. `stock_fund_em.py` - 东方财富资金流向数据

**功能**：从东方财富网获取股票资金流向数据

**主要功能**：
- 个股资金流向排名（今日、3日、5日、10日）
- 板块资金流向排名

**主要函数**：
- `stock_individual_fund_flow_rank(indicator)`：个股资金流向排名
- `stock_sector_fund_flow_rank()`：板块资金流向排名

**参数**：
- `indicator`：时间周期，可选 "今日"、"3日"、"5日"、"10日"

**数据字段**：
- 股票代码、股票名称、最新价、涨跌幅
- 主力净流入、超大单净流入、大单净流入
- 中单净流入、小单净流入等

---

### 7. `stock_lhb_em.py` - 东方财富龙虎榜数据

**功能**：从东方财富网获取龙虎榜相关数据

**主要功能**：
- 龙虎榜详情查询（按日期范围）
- 龙虎榜股票统计
- 龙虎榜机构统计
- 龙虎榜营业部统计
- 龙虎榜行业统计
- 龙虎榜交易员统计
- 指定股票的龙虎榜历史

**主要函数**：
- `stock_lhb_detail_em(start_date, end_date)`：龙虎榜详情
- `stock_lhb_stock_statistic_em(symbol)`：龙虎榜股票统计
- `stock_lhb_jgmmtj_em()`：龙虎榜机构买卖统计
- `stock_lhb_jgstatistic_em(symbol)`：龙虎榜机构统计
- `stock_lhb_hyyyb_em()`：龙虎榜行业营业部统计
- `stock_lhb_yybph_em(symbol)`：龙虎榜营业部排名
- `stock_lhb_traderstatistic_em(symbol)`：龙虎榜交易员统计
- `stock_lhb_stock_detail_date_em(symbol)`：指定股票的龙虎榜日期列表
- `stock_lhb_stock_detail_em()`：指定股票的龙虎榜详情

**数据字段**：
- 股票代码、股票名称、交易日期
- 收盘价、涨跌幅、龙虎榜净买入额
- 买入额、卖出额、成交额占比
- 上榜原因、后续涨跌幅等

---

### 8. `stock_lhb_sina.py` - 新浪财经龙虎榜数据

**功能**：从新浪财经获取龙虎榜数据（作为东方财富的备用数据源）

**主要功能**：
- 龙虎榜每日详情
- 龙虎榜个股统计
- 龙虎榜营业部统计
- 龙虎榜机构统计
- 龙虎榜机构明细

**主要函数**：
- `stock_lhb_detail_daily_sina(trade_date, symbol)`：龙虎榜每日详情
- `stock_lhb_ggtj_sina(recent_day)`：龙虎榜个股统计
- `stock_lhb_yytj_sina(recent_day)`：龙虎榜营业部统计
- `stock_lhb_jgzz_sina(recent_day)`：龙虎榜机构统计
- `stock_lhb_jgmx_sina()`：龙虎榜机构明细

**数据字段**：
- 股票代码、股票名称、交易日期
- 买入金额、卖出金额、净买入额
- 营业部名称、机构名称等

---

### 9. `trade_date_hist.py` - 交易日历数据

**功能**：从新浪财经获取交易日历数据

**主要功能**：
- 获取A股交易日历
- 判断指定日期是否为交易日
- 获取指定日期范围内的交易日列表

**主要函数**：
- `tool_trade_date_hist_sina()`：获取交易日历数据

**数据字段**：
- 交易日期
- 是否交易日标识

**用途**：
- 用于判断股票交易日期
- 用于计算交易日数量
- 用于更新交易日历文件

---

### 10. `stock_news_social_crawler.py` - 股票新闻和社交媒体信息爬取器

**功能**：结合 spider 的爬取功能和 AI 智能解析功能，爬取并解析指定股票的新闻、社交媒体等信息

**主要特性**：
- **多数据源支持**：支持多个新闻网站和社交媒体平台
- **智能内容解析**：使用 AI 自动提取关键信息、分析情绪
- **灵活配置**：通过 JSON 配置文件管理数据源
- **去重和排序**：自动去重并按时间排序
- **错误处理**：优雅的错误处理和降级机制

**支持的数据源**：
- **新闻源**：东方财富、新浪财经、同花顺、雪球、财联社、百度新闻、Google News、AKShare
- **社交媒体**：雪球讨论、股吧（东方财富）

**主要函数**：
- `StockNewsSocialCrawler`：爬取器类
  - `crawl_stock_news()`：爬取股票新闻
  - `crawl_social_media()`：爬取社交媒体信息
  - `crawl_all()`：爬取所有信息（新闻+社交媒体）
- `crawl_stock_news_social()`：便捷函数

**返回数据格式**：
```python
{
    'stock_code': '000001',
    'stock_name': '平安银行',
    'crawl_time': '2024-01-01T12:00:00',
    'news': [
        {
            'title': '新闻标题',
            'content': '新闻内容',
            'url': '新闻链接',
            'source': '数据源名称',
            'publish_time': '发布时间',
            'sentiment': {  # 如果启用AI
                'sentiment': 'positive/negative/neutral',
                'score': 0.8,
                'confidence': 0.9
            },
            'key_points': ['关键点1', '关键点2']
        },
        ...
    ],
    'social_media': [...],
    'summary': {
        'total_news': 50,
        'news_sources': {...},
        'sentiment_distribution': {...}
    }
}
```

**使用示例**：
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
```

**配置文件**：`config/stock_news_social.json`

**详细文档**：请参考 `stock_news_social_README.md`

---

## 数据源说明

### 主要数据源

1. **东方财富网（EastMoney）**
   - 最常用的数据源
   - 数据全面，更新及时
   - 可能面临IP封禁问题

2. **新浪财经（Sina）**
   - 备用数据源
   - 主要用于龙虎榜和交易日历数据

3. **AKShare**
   - 备用数据源
   - 通过 `stock_spot_multi_source.py` 集成

4. **Tushare**
   - 备用数据源（需要token）
   - 通过 `stock_spot_multi_source.py` 集成

5. **数据库缓存**
   - 降级方案
   - 当所有外部数据源不可用时使用

---

## 使用示例

### 获取股票实时行情

```python
from joestock.core.crawling.stock_spot_multi_source import get_multi_source_fetcher

fetcher = get_multi_source_fetcher()
data = fetcher.fetch_stock_spot_data()
print(data.head())
```

### 获取股票历史数据

```python
from joestock.core.crawling.stock_hist_em import stock_zh_a_hist

# 获取股票历史数据
data = stock_zh_a_hist(
    symbol="600519",  # 股票代码
    period="daily",   # 周期：daily, weekly, monthly
    start_date="20230101",
    end_date="20231231",
    adjust="qfq"      # 复权类型：qfq(前复权), hfq(后复权), ""
)
```

### 获取龙虎榜数据

```python
from joestock.core.crawling.stock_lhb_em import stock_lhb_detail_em

# 获取指定日期范围的龙虎榜详情
data = stock_lhb_detail_em(
    start_date="20230101",
    end_date="20230131"
)
```

### 获取资金流向数据

```python
from joestock.core.crawling.stock_fund_em import stock_individual_fund_flow_rank

# 获取5日资金流向排名
data = stock_individual_fund_flow_rank(indicator="5日")
```

---

## 注意事项

1. **IP封禁问题**：
   - 东方财富API可能对频繁请求进行IP封禁
   - 建议使用 `check_eastmoney_api_status()` 检测API状态
   - 使用 `stock_spot_multi_source.py` 的多数据源机制自动降级

2. **数据更新频率**：
   - 实时行情数据需要实时获取
   - 历史数据可以缓存使用

3. **数据格式**：
   - 所有函数返回 `pandas.DataFrame`
   - 字段名称可能因数据源不同而略有差异
   - 使用 `UnifiedStockSpotData` 进行标准化

4. **错误处理**：
   - 建议使用 try-except 包裹数据获取函数
   - 多数据源获取器已内置错误处理和重试机制

---

## 依赖关系

- `pandas`：数据处理
- `requests`：HTTP请求
- `tqdm`：进度条显示
- `BeautifulSoup`：HTML解析（新浪财经）
- `py_mini_racer`：JavaScript执行（交易日历）

---

## 扩展建议

1. **添加新数据源**：
   - 在 `stock_spot_multi_source.py` 中添加新的数据源枚举
   - 实现对应的获取和标准化方法

2. **缓存机制**：
   - 可以添加Redis缓存减少API调用
   - 历史数据可以缓存到数据库

3. **异步请求**：
   - 对于批量数据获取，可以考虑使用异步请求提高效率


