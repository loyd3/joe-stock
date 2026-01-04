# 服务层使用示例

## 数据服务使用示例

### 获取股票新闻

```python
from joestock.tradingagents.services import get_data_service

# 获取数据服务实例
data_service = get_data_service()

# 获取股票新闻
news = data_service.get_stock_news(
    stock_code="000001",
    stock_name="平安银行",
    days=7,
    max_news=50
)

for item in news:
    print(f"标题: {item['title']}")
    print(f"来源: {item['source']}")
    print(f"时间: {item['publish_time']}")
    print("---")
```

### 获取社交媒体信息

```python
# 获取社交媒体信息
posts = data_service.get_social_media(
    stock_code="000001",
    stock_name="平安银行",
    days=7,
    max_posts=50
)

for post in posts:
    print(f"标题: {post['title']}")
    print(f"作者: {post.get('author', '未知')}")
    print(f"点赞: {post.get('likes', 0)}")
    print("---")
```

### 获取所有数据

```python
# 一次性获取新闻和社交媒体
all_data = data_service.get_all_data(
    stock_code="000001",
    stock_name="平安银行",
    days=7,
    max_news=50,
    max_social=50
)

print(f"新闻数量: {len(all_data['news'])}")
print(f"社交媒体数量: {len(all_data['social_media'])}")
```

## AI服务使用示例

### 使用原生接口

```python
from joestock.tradingagents.services import get_ai_service

# 获取AI服务实例
ai_service = get_ai_service(
    provider="deepseek",
    model="deepseek-chat",
    temperature=0.7
)

# 使用原生接口
messages = [
    {"role": "user", "content": "分析一下000001这只股票"}
]

response = ai_service.chat_completion(messages)
print(response)
```

### 使用LangChain适配器

```python
# 获取LangChain适配器（用于兼容现有代码）
llm = ai_service.get_langchain_adapter()

# 使用LangChain接口
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一位专业的股票分析师"),
    ("user", "分析一下{stock_code}这只股票")
])

chain = prompt | llm
result = chain.invoke({"stock_code": "000001"})
print(result.content)
```

### 使用RAG增强分析

```python
# 使用RAG增强的分析
result = ai_service.analyze_with_rag(
    prompt="分析一下000001这只股票的最新情况",
    collection_name="stock_analysis",
    top_k=5
)
print(result)
```

## 在现有代码中迁移

### 迁移前（使用 dataflows）

```python
from joestock.tradingagents.dataflows.interface import get_china_stock_news

news = get_china_stock_news("000001", max_news=50)
```

### 迁移后（使用服务层）

```python
from joestock.tradingagents.services import get_data_service

data_service = get_data_service()
news = data_service.get_stock_news("000001", max_news=50)
```

### 迁移前（使用 llm_adapters）

```python
from joestock.tradingagents.llm_adapters.deepseek_adapter import ChatDeepSeek

llm = ChatDeepSeek(model="deepseek-chat")
result = llm.invoke([{"role": "user", "content": "分析股票"}])
```

### 迁移后（使用服务层）

```python
from joestock.tradingagents.services import get_ai_service

ai_service = get_ai_service(provider="deepseek", model="deepseek-chat")
llm = ai_service.get_langchain_adapter()
result = llm.invoke([{"role": "user", "content": "分析股票"}])
```

