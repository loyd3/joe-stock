# 智能内容提取模块

类似 Firecrawl 的功能，使用 AI 智能解析网页和 API 内容，自动提取关键信息。

## 功能特性

- ✅ **智能 HTML 解析**：自动提取标题、内容、链接、图片等
- ✅ **API 响应解析**：智能理解 API 数据结构
- ✅ **AI 增强**：使用 AI 理解内容语义，提取关键信息
- ✅ **规则 + AI 结合**：规则提取基础信息，AI 提取深层语义
- ✅ **无缝集成**：可集成到现有爬虫架构

## 快速开始

### 1. 从 HTML 提取内容

```python
from joestock.core.spider.intelligent import extract_from_html

html = """
<html>
<head><title>股票分析</title></head>
<body>
    <article>
        <h1>贵州茅台投资分析</h1>
        <p>公司财务状况优秀...</p>
    </article>
</body>
</html>
"""

# 使用 AI 智能提取
result = extract_from_html(html, use_ai=True)

print(result['title'])      # 标题
print(result['content'])      # 主要内容
print(result['description'])  # 描述
print(result['links'])        # 链接列表
print(result['images'])       # 图片列表
```

### 2. 从 API 响应提取内容

```python
from joestock.core.spider.intelligent import extract_from_api

api_response = {
    "code": 200,
    "data": {
        "stock_code": "600519",
        "price": 100.5
    }
}

# 使用 AI 智能提取
result = extract_from_api(api_response, content_type="json", use_ai=True)

print(result['type'])        # 数据类型
print(result['keys'])        # 关键字段
print(result.get('ai_analysis'))  # AI 分析结果
```

### 3. 从 URL 提取内容

```python
from joestock.core.spider.intelligent import extract_from_url

# 自动请求并提取
result = extract_from_url("https://example.com/article", use_ai=True)

print(result['title'])
print(result['content'])
print(result['domain'])
```

### 4. 使用智能中间件

```python
from joestock.core.spider.intelligent import IntelligentMiddle
from joestock.core.spider.config_manager import get_config_manager

# 从数据库加载配置
config_manager = get_config_manager()
config = config_manager.get_config('stock')

# 创建智能中间件
middleware = IntelligentMiddle(
    params=config,
    use_ai=True,
    ai_provider="deepseek"
)

# 智能解析详情页
html = "<html>...</html>"
result = middleware.get_page_detail(html)

# 智能爬取 API
api_result = middleware.scrape_api_data("https://api.example.com/data")
```

## 高级用法

### 自定义 AI 解析器

```python
from joestock.core.spider.intelligent import AIContentParser

# 使用不同的 AI 提供商
parser = AIContentParser(provider="qwen")

# 解析 HTML
result = parser.extract_from_html(html)

# 解析 API
result = parser.extract_from_api(api_data, "json")
```

### 结构化内容

```python
from joestock.core.spider.intelligent import structure_content

# 提取内容
extracted = extract_from_html(html)

# 结构化
structured = structure_content(extracted)

# 可以指定期望的结构
schema = {
    "title": str,
    "content": str,
    "metadata": dict
}
```

### 仅使用规则提取（不使用 AI）

```python
# 禁用 AI，仅使用规则提取
result = extract_from_html(html, use_ai=False)
```

## 提取结果格式

### HTML 提取结果

```python
{
    "title": "页面标题",
    "description": "页面描述",
    "content": "主要内容文本",
    "links": [
        {"url": "链接地址", "text": "链接文本"}
    ],
    "images": [
        {"url": "图片地址", "alt": "图片描述"}
    ],
    "metadata": {
        "author": "作者",
        "keywords": "关键词"
    },
    "ai_analysis": "AI 分析结果（如果启用）",
    "key_points": ["关键点1", "关键点2"],
    "structured_data": {}
}
```

### API 提取结果

```python
{
    "type": "api",
    "content_type": "json",
    "data": {...},
    "keys": ["字段1", "字段2"],
    "ai_analysis": "AI 分析结果（如果启用）",
    "data_structure": "数据结构描述",
    "key_values": {}
}
```

## 集成到现有爬虫

### 方式1：继承 IntelligentMiddle

```python
from joestock.core.spider.intelligent import IntelligentMiddle

class MyIntelligentScraper(IntelligentMiddle):
    def __init__(self, script_name='my_scraper', user_id=None):
        # 从数据库加载配置
        from joestock.core.spider.config_manager import get_config_manager
        config_manager = get_config_manager()
        config = config_manager.get_config(script_name, user_id)
        
        # 初始化智能中间件
        super().__init__(params=config, use_ai=True)
    
    def scrape_data(self, search_condition):
        # 你的爬取逻辑
        # get_page_detail 会自动使用智能解析
        pass
```

### 方式2：在现有爬虫中使用

```python
from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.intelligent import extract_from_html

class MyScraper(DataMiddle):
    def get_page_detail(self, html):
        # 使用智能提取
        extracted = extract_from_html(html, use_ai=True)
        
        # 转换为原有格式
        return {
            "title": extracted.get("title", ""),
            "content": extracted.get("content", ""),
        }
```

## 配置

### AI 配置

AI 配置从数据库 `ai_config` 表读取，参考 `joestock/lib/ai` 模块的配置方式。

### 使用不同的 AI 提供商

```python
# 使用 DeepSeek（默认）
extractor = IntelligentContentExtractor(ai_provider="deepseek")

# 使用 Qwen
extractor = IntelligentContentExtractor(ai_provider="qwen")

# 使用 Ollama
extractor = IntelligentContentExtractor(ai_provider="ollama")
```

## 性能优化

1. **缓存 AI 结果**：相同内容可以缓存 AI 分析结果
2. **批量处理**：可以批量提取多个页面
3. **降级策略**：AI 失败时自动降级到规则提取

## 注意事项

1. **AI 成本**：使用 AI 会产生 API 调用成本，建议合理使用
2. **解析精度**：规则提取速度快但精度有限，AI 提取精度高但速度较慢
3. **内容长度**：AI 处理的内容长度有限，超长内容会被截断

## 示例

完整示例请参考 `joestock/core/spider/intelligent/example.py`

