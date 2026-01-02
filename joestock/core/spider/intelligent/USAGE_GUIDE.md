# 智能内容提取使用指南

## 概述

智能内容提取模块类似 Firecrawl，使用 AI 和规则结合的方式，自动从 HTML 和 API 响应中提取关键内容。

## 核心功能

1. **HTML 智能解析**：自动提取标题、内容、链接、图片、元数据
2. **API 响应解析**：智能理解 JSON/XML 数据结构
3. **AI 增强**：使用 AI 理解内容语义，提取关键信息
4. **规则 + AI 结合**：规则提取基础信息，AI 提取深层语义

## 快速开始

### 示例1：提取 HTML 内容

```python
from joestock.core.spider.intelligent import extract_from_html

html = """
<html>
<head>
    <title>股票分析报告</title>
    <meta name="description" content="深度分析">
</head>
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

print(f"标题: {result.get('title')}")
print(f"描述: {result.get('description')}")
print(f"内容: {result.get('content')[:200]}...")
print(f"链接数: {len(result.get('links', []))}")
print(f"图片数: {len(result.get('images', []))}")

# AI 分析结果（如果启用）
if 'ai_analysis' in result:
    print(f"AI 分析: {result['ai_analysis']}")
if 'key_points' in result:
    print(f"关键点: {result['key_points']}")
```

### 示例2：提取 API 响应

```python
from joestock.core.spider.intelligent import extract_from_api

# JSON API 响应
api_response = {
    "code": 200,
    "data": {
        "stock_code": "600519",
        "stock_name": "贵州茅台",
        "price": 100.5,
        "change": 2.5,
        "volume": 1000000
    },
    "message": "success"
}

# 使用 AI 智能提取
result = extract_from_api(api_response, content_type="json", use_ai=True)

print(f"类型: {result.get('type')}")
print(f"关键字段: {result.get('keys', [])}")
print(f"数据: {result.get('data')}")

# AI 分析
if 'ai_analysis' in result:
    print(f"AI 分析: {result['ai_analysis']}")
```

### 示例3：从 URL 提取

```python
from joestock.core.spider.intelligent import extract_from_url

# 自动请求并提取
result = extract_from_url("https://example.com/article", use_ai=True)

if "error" not in result:
    print(f"标题: {result.get('title')}")
    print(f"域名: {result.get('domain')}")
    print(f"内容: {result.get('content')[:200]}...")
else:
    print(f"提取失败: {result['error']}")
```

## 集成到现有爬虫

### 方式1：使用 IntelligentMiddle（推荐）

```python
from joestock.core.spider.intelligent import IntelligentMiddle
from joestock.core.spider.config_manager import get_config_manager

class MyIntelligentScraper(IntelligentMiddle):
    def __init__(self, script_name='my_scraper', user_id=None):
        # 从数据库加载配置
        config_manager = get_config_manager()
        config = config_manager.get_config(script_name, user_id)
        
        if not config:
            raise ValueError(f"未找到配置: {script_name}")
        
        # 初始化智能中间件（自动启用 AI）
        super().__init__(
            params=config,
            use_ai=True,
            ai_provider="deepseek"
        )
    
    def scrape_data(self, search_condition):
        # 你的爬取逻辑
        # get_page_detail 会自动使用智能解析
        url = "https://example.com/page"
        html = self._fetch_html(url)
        result = self.get_page_detail(html)  # 自动智能解析
        
        # result 包含：
        # - title, content, description
        # - links, images, metadata
        # - ai_analysis, key_points (如果启用 AI)
        
        return result
```

### 方式2：在现有爬虫中使用

```python
from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.intelligent import extract_from_html

class MyScraper(DataMiddle):
    def get_page_detail(self, html):
        # 使用智能提取
        extracted = extract_from_html(html, use_ai=True)
        
        # 转换为原有格式（保持兼容）
        return {
            "title": extracted.get("title", ""),
            "content": extracted.get("content", ""),
            "description": extracted.get("description", ""),
        }
```

### 方式3：仅对特定页面使用智能解析

```python
from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.intelligent import extract_from_html

class MyScraper(DataMiddle):
    def get_page_detail(self, html):
        # 判断是否需要智能解析
        if self._need_intelligent_parse(html):
            # 使用智能解析
            extracted = extract_from_html(html, use_ai=True)
            return self._format_result(extracted)
        else:
            # 使用传统解析
            return super().get_page_detail(html)
    
    def _need_intelligent_parse(self, html):
        # 判断逻辑：例如内容复杂、结构不清晰等
        return len(html) > 10000  # 示例：长内容使用智能解析
```

## 处理 API 数据

### 爬取 API 并智能解析

```python
from joestock.core.spider.intelligent import IntelligentMiddle

class APIScraper(IntelligentMiddle):
    def scrape_api(self, url):
        # 使用智能中间件的 API 爬取方法
        result = self.scrape_api_data(url, method="get")
        
        # result 包含：
        # - type, content_type
        # - data, keys
        # - ai_analysis (如果启用 AI)
        
        return result
```

### 直接解析 API 响应

```python
from joestock.core.spider.intelligent import extract_from_api

# 从 HTTP 响应获取数据
import requests
response = requests.get("https://api.example.com/data")
data = response.json()

# 智能提取
result = extract_from_api(data, content_type="json", use_ai=True)
```

## 配置选项

### AI 提供商选择

```python
from joestock.core.spider.intelligent import IntelligentContentExtractor

# 使用 DeepSeek（默认，推荐）
extractor = IntelligentContentExtractor(ai_provider="deepseek")

# 使用 Qwen
extractor = IntelligentContentExtractor(ai_provider="qwen")

# 使用 Ollama（本地）
extractor = IntelligentContentExtractor(ai_provider="ollama")
```

### 禁用 AI（仅使用规则）

```python
# 禁用 AI，仅使用规则提取（更快，但精度较低）
result = extract_from_html(html, use_ai=False)
```

## 提取结果说明

### HTML 提取结果

```python
{
    # 基础信息（规则提取）
    "title": "页面标题",
    "description": "页面描述",
    "content": "主要内容文本",
    "url": "页面URL（如果提供）",
    "domain": "域名",
    
    # 结构化数据
    "links": [
        {"url": "链接地址", "text": "链接文本"}
    ],
    "images": [
        {"url": "图片地址", "alt": "图片描述"}
    ],
    "metadata": {
        "author": "作者",
        "keywords": "关键词",
        ...
    },
    
    # AI 增强信息（如果启用 AI）
    "ai_analysis": "AI 分析结果文本",
    "key_points": ["关键点1", "关键点2"],
    "structured_data": {
        # AI 提取的结构化数据
    },
    "content_type": "内容类型（如：新闻、产品、数据）"
}
```

### API 提取结果

```python
{
    # 基础信息
    "type": "api",
    "content_type": "json",
    "data": {...},  # 原始数据
    "keys": ["字段1", "字段2"],  # 关键字段列表
    
    # AI 增强信息（如果启用 AI）
    "ai_analysis": "AI 分析结果",
    "data_structure": "数据结构描述",
    "key_values": {
        # 关键值
    },
    "summary": "数据摘要"
}
```

## 最佳实践

1. **合理使用 AI**：
   - 复杂内容使用 AI
   - 简单内容使用规则即可
   - 可以混合使用

2. **错误处理**：
   ```python
   result = extract_from_html(html, use_ai=True)
   if "error" in result:
       # 降级到规则提取
       result = extract_from_html(html, use_ai=False)
   ```

3. **性能优化**：
   - 批量处理时，可以先规则提取，再对重要内容使用 AI
   - 缓存 AI 分析结果（如果内容相同）

4. **内容过滤**：
   ```python
   result = extract_from_html(html)
   # 过滤低质量内容
   if len(result.get('content', '')) < 100:
       # 内容太短，可能提取失败
       pass
   ```

## 与现有功能结合

### 结合 RAG

```python
from joestock.core.spider.intelligent import extract_from_html
from joestock.lib.ai import create_rag_store

# 提取内容
result = extract_from_html(html, use_ai=True)

# 添加到 RAG
rag_store = create_rag_store()
rag_store.add_documents([result.get('content', '')])
```

### 结合网络搜索

```python
from joestock.core.spider.intelligent import extract_from_url
from joestock.lib.ai import search_web

# 搜索相关页面
search_results = search_web("股票分析", engine="multi")

# 提取每个搜索结果
for item in search_results.get('items', []):
    url = item.get('link')
    if url:
        extracted = extract_from_url(url, use_ai=True)
        print(f"标题: {extracted.get('title')}")
```

## 故障排除

### AI 解析失败

如果 AI 解析失败，系统会自动降级到规则提取：

```python
result = extract_from_html(html, use_ai=True)
# 即使 AI 失败，也会返回规则提取的结果
```

### 内容提取不准确

1. 检查 HTML 结构是否标准
2. 尝试使用 AI 增强提取
3. 手动指定选择器（在自定义爬虫中）

### API 解析失败

1. 检查响应格式是否正确
2. 确认 content_type 参数
3. 查看原始响应数据

## 完整示例

```python
#!/usr/bin/env python3
from joestock.core.spider.intelligent import IntelligentMiddle
from joestock.core.spider.config_manager import get_config_manager

class NewsScraper(IntelligentMiddle):
    """新闻爬虫示例"""
    
    def __init__(self, script_name='news'):
        config_manager = get_config_manager()
        config = config_manager.get_config(script_name)
        
        super().__init__(
            params=config,
            use_ai=True,
            ai_provider="deepseek"
        )
    
    def scrape_news(self, url):
        """爬取新闻"""
        from joestock.lib.http.http_client import request_main as req
        
        response = req.request('get', url)
        if response and response.status_code == 200:
            # 使用智能解析
            result = self.get_page_detail(response.text)
            
            # 结果包含：
            # - title, content, description
            # - ai_analysis, key_points
            # - links, images, metadata
            
            return result
        return None

# 使用
scraper = NewsScraper('news')
result = scraper.scrape_news("https://example.com/news/123")
print(result)
```

