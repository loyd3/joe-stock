# 新闻爬取测试文档

## 概述

本目录包含针对智能分析新闻爬取功能的测试类和方法。

## 文件结构

```
tests/
├── __init__.py
├── test_news_crawler.py          # 主要测试类
├── test_news_crawler_helpers.py  # 测试辅助工具
└── README.md                     # 本文档
```

## 测试类说明

### TestNewsCrawler

主要的单元测试类，包含以下测试方法：

1. **test_crawler_initialization** - 测试爬取器初始化
   - 测试不使用AI的初始化
   - 测试使用AI的初始化

2. **test_search_terms_generation** - 测试搜索关键词组合生成
   - 验证多关键词组合逻辑

3. **test_search_terms_with_code_only** - 测试只有股票代码时的关键词生成
   - 验证当没有公司名称时的处理

4. **test_search_terms_with_combined_keywords** - 测试组合关键词生成
   - 测试上海股票（60开头）的关键词组合
   - 测试深圳股票（00开头）的关键词组合

5. **test_crawl_from_news_source_with_multiple_keywords** - 测试多关键词搜索
   - 验证对每个关键词都进行搜索

6. **test_akshare_code_extraction** - 测试 AKShare 数据源的股票代码提取
   - 验证从组合关键词中提取股票代码

7. **test_error_handling** - 测试错误处理
   - 验证异常情况下的容错性

8. **test_source_selection** - 测试数据源选择
   - 验证指定数据源的功能
   - 验证禁用数据源的过滤

9. **test_news_deduplication** - 测试新闻去重功能
   - 验证重复新闻的去除

### TestNewsCrawlerIntegration

集成测试类（需要实际网络连接），包含：

1. **test_real_crawl_with_ai** - 实际爬取测试（使用AI）
2. **test_real_crawl_without_ai** - 实际爬取测试（不使用AI）

**注意**：集成测试默认被跳过，需要手动启用。

## 测试辅助工具

`test_news_crawler_helpers.py` 提供了以下辅助函数：

### 创建模拟数据

- `create_mock_news_item()` - 创建模拟新闻项
- `create_mock_news_list()` - 创建模拟新闻列表
- `create_mock_source_config()` - 创建模拟数据源配置
- `create_mock_akshare_config()` - 创建模拟 AKShare 数据源配置

### 验证功能

- `validate_news_item()` - 验证新闻项的结构
- `validate_news_list()` - 验证新闻列表

### 工具函数

- `extract_search_terms_from_crawler()` - 提取预期的搜索关键词
- `compare_news_lists()` - 比较两个新闻列表

## 运行测试

### 运行所有测试

```bash
# 从项目根目录运行
python -m pytest tests/test_news_crawler.py -v

# 或使用 unittest
python -m unittest tests.test_news_crawler -v
```

### 运行特定测试类

```bash
# 运行 TestNewsCrawler 的所有测试
python -m unittest tests.test_news_crawler.TestNewsCrawler -v

# 运行特定测试方法
python -m unittest tests.test_news_crawler.TestNewsCrawler.test_crawler_initialization -v
```

### 运行集成测试

```bash
# 需要先修改测试文件，移除 @unittest.skip 装饰器
python -m unittest tests.test_news_crawler.TestNewsCrawlerIntegration -v
```

### 直接运行测试文件

```bash
python tests/test_news_crawler.py
```

## 测试覆盖范围

### 已覆盖的功能

✅ 爬取器初始化（带/不带AI）  
✅ 多关键词组合生成  
✅ 股票代码单独搜索  
✅ 组合关键词搜索（公司名+股票代码）  
✅ 多关键词遍历搜索  
✅ AKShare 股票代码提取  
✅ 错误处理和容错性  
✅ 数据源选择  
✅ 新闻去重  

### 待覆盖的功能

⚠️ AI智能解析功能（需要实际AI调用）  
⚠️ 实际网络请求（集成测试）  
⚠️ 新闻详情爬取  
⚠️ 情绪分析结果验证  

## 使用示例

### 基本使用

```python
from tests.test_news_crawler_helpers import create_mock_news_item, validate_news_item

# 创建模拟新闻
news = create_mock_news_item(
    title="测试新闻",
    content="这是测试内容",
    source="测试数据源"
)

# 验证新闻结构
is_valid, error = validate_news_item(news)
if is_valid:
    print("新闻结构有效")
else:
    print(f"验证失败: {error}")
```

### 在测试中使用

```python
import unittest
from unittest.mock import patch, MagicMock
from tests.test_news_crawler_helpers import create_mock_news_list

class MyTest(unittest.TestCase):
    @patch('joestock.core.crawling.stock_news_social_crawler.StockNewsSocialCrawler')
    def test_my_function(self, mock_crawler):
        # 创建模拟新闻列表
        mock_news = create_mock_news_list(count=5)
        
        # 设置 mock 返回值
        mock_crawler.return_value.crawl_stock_news.return_value = mock_news
        
        # 执行测试
        # ...
```

## 注意事项

1. **Mock 使用**：单元测试大量使用 Mock 来避免实际网络请求和AI调用，确保测试快速且稳定。

2. **集成测试**：集成测试需要实际网络连接和API密钥，默认被跳过。运行前请确保：
   - 网络连接正常
   - 相关API密钥已配置
   - 有足够的API配额

3. **测试数据**：测试使用模拟数据，不会影响实际数据。

4. **依赖项**：确保已安装所有测试依赖：
   ```bash
   pip install -r requirements.txt
   ```

## 扩展测试

### 添加新的测试方法

1. 在 `TestNewsCrawler` 类中添加新的测试方法
2. 使用 `@patch` 装饰器 Mock 外部依赖
3. 使用辅助工具创建测试数据
4. 验证预期结果

### 添加新的辅助函数

在 `test_news_crawler_helpers.py` 中添加新的辅助函数，遵循现有代码风格。

## 故障排除

### 导入错误

如果遇到导入错误，确保：
- 从项目根目录运行测试
- Python 路径包含项目根目录

### Mock 失败

如果 Mock 失败，检查：
- Mock 路径是否正确
- 是否使用了正确的装饰器顺序
- 是否需要 Mock 更多依赖

### 集成测试失败

集成测试失败可能因为：
- 网络连接问题
- API 密钥未配置
- API 配额不足
- 数据源服务不可用

## 贡献

添加新测试时，请：
1. 遵循现有代码风格
2. 添加适当的文档字符串
3. 使用辅助工具创建测试数据
4. 确保测试可以独立运行
5. 更新本文档
