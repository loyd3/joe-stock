# 股票推荐系统使用文档

## 一、系统概述

股票推荐系统是一个综合性的股票分析和推荐平台，整合了：
- **基本面数据**：财务指标、估值指标、盈利能力等
- **技术面数据**：MACD、KDJ、RSI等技术指标
- **资金面数据**：成交量、成交额、市值等
- **新闻数据**：股票相关新闻的情绪分析
- **市场环境**：整体市场趋势、行业表现等

通过多维度评分，生成股票推荐列表并给出投资建议。

## 二、评分体系

### 2.1 评分维度

系统采用5个维度进行评分，总分100分：

| 维度 | 权重 | 评分范围 | 说明 |
|------|------|----------|------|
| **基本面** | 30% | 0-30分 | PE、PB、ROE、财务质量等 |
| **技术面** | 25% | 0-25分 | MACD、KDJ、RSI、价格趋势等 |
| **资金面** | 15% | 0-15分 | 成交额、市值、流动性等 |
| **新闻** | 15% | 0-15分 | 新闻情绪、相关性等 |
| **市场环境** | 15% | 0-15分 | 市场趋势、行业表现等 |

### 2.2 评分细则

#### 基本面评分 (30分)

1. **估值指标** (10分)
   - PE评分 (5分): PE ≤ 15得5分，≤20得4分，≤30得3分，≤50得2分，>50得1分
   - PB评分 (5分): PB ≤ 1.5得5分，≤3得4分，≤5得3分，≤10得2分，>10得1分

2. **盈利能力** (10分)
   - ROE评分: ROE ≥ 20得10分，≥15得8分，≥10得6分，≥5得4分，<5得2分

3. **财务质量** (10分)
   - 毛利率 (3分): ≥40得3分，≥30得2.5分，≥20得2分，≥10得1分
   - 资产负债率 (3分): ≤30得3分，≤50得2.5分，≤70得2分，≤85得1分
   - 净利润增长率 (4分): ≥30%得4分，≥20%得3分，≥10%得2分，≥0%得1分

**行业调整**: 根据行业特点调整PE/PB/ROE标准

#### 技术面评分 (25分)

1. **趋势指标** (10分)
   - MACD (3分): 金叉且MACD>0得3分，金叉得2分，MACD>0得1分
   - KDJ (3分): K>D且K<80得3分，K>D得2分，K<20得1分
   - RSI (4分): 30≤RSI≤70得4分，20-30或70-80得2分，其他得1分

2. **价格趋势** (8分)
   - 涨跌幅 (4分): ≥5%得4分，≥3%得3分，≥1%得2分，>0得1分
   - 60日涨跌幅 (4分): ≥20%得4分，≥10%得3分，≥0%得2分，≥-10%得1分

3. **成交量** (7分)
   - 量比 (4分): 1.2-3得4分，1-1.2或3-5得3分，>5得2分，其他得1分
   - 换手率 (3分): 3-10%得3分，1-3%或10-20%得2分，>20%得1分

#### 资金面评分 (15分)

1. **成交额** (8分)
   - ≥10亿得8分，≥5亿得6分，≥1亿得4分，≥5000万得2分，其他得1分

2. **市值** (7分)
   - 100-500亿得7分，50-100亿或500-1000亿得6分，>1000亿得5分，20-50亿得4分，其他得2分

#### 新闻评分 (15分)

1. **正面新闻占比** (10分)
   - ≥70%得10分，≥50%得7分，≥30%得5分，≥10%得3分，其他得1分

2. **负面新闻扣分**
   - ≥70%扣5分，≥50%扣3分，≥30%扣1分

3. **新闻相关性** (5分)
   - 平均相关性 × 5分

#### 市场环境评分 (15分)

1. **市场情绪** (5分)
   - 情绪>0.3得5分，>0.1得3分，<-0.3扣5分，<-0.1扣3分

2. **行业表现** (5分)
   - 表现>0.1得5分，>0得3分，<-0.1扣5分，<0扣3分

3. **市场趋势** (5分)
   - 牛市得5分，熊市扣5分，中性得0分

### 2.3 风险等级

根据以下因素确定风险等级：

- **低风险**: 风险因素 < 2
- **中风险**: 风险因素 = 2
- **高风险**: 风险因素 ≥ 3

风险因素包括：
1. 总分 < 50
2. 振幅 > 10%
3. 换手率 > 20%
4. 资产负债率 > 70%
5. RSI > 80（超买）

### 2.4 推荐等级

根据总分和风险等级确定推荐：

- **强烈买入** (strong_buy): 总分 ≥ 80 且 低风险
- **买入** (buy): 总分 ≥ 70 且 低/中风险
- **持有** (hold): 总分 ≥ 60
- **卖出** (sell): 总分 ≥ 50
- **强烈卖出** (strong_sell): 总分 < 50

## 三、API接口

### 3.1 生成推荐

**接口**: `POST /joestock/api/stock/recommendation`

**请求参数**:

```json
{
  "filters": {
    "date": "2024-01-15",  // 可选，分析日期
    "marketType": "A股",    // 可选，市场类型
    "code": "000001"        // 可选，股票代码
  },
  "minScore": 60.0,         // 可选，最低评分阈值，默认60
  "maxRecommendations": 50, // 可选，最大推荐数量，默认50
  "recommendationTypes": ["strong_buy", "buy", "hold"], // 可选，推荐类型过滤
  "saveToDatabase": false   // 可选，是否保存到数据库，默认false
}
```

**响应示例**:

```json
{
  "status": "success",
  "data": {
    "recommendations": [
      {
        "code": "000001",
        "name": "平安银行",
        "date": "2024-01-15",
        "total_score": 85.5,
        "fundamental_score": 26.5,
        "technical_score": 22.0,
        "capital_score": 13.5,
        "news_score": 12.0,
        "market_score": 11.5,
        "risk_level": "low",
        "risk_level_cn": "低风险",
        "recommendation": "strong_buy",
        "recommendation_cn": "强烈买入",
        "details": {
          "fundamental": {...},
          "technical": {...},
          "capital": {...},
          "news": {...},
          "market": {...}
        }
      }
    ],
    "total": 1,
    "market_data": {
      "sentiment": 0.2,
      "trend": "bull",
      "industry_performance": 0.15
    },
    "analysis_date": "2024-01-15"
  }
}
```

## 四、使用示例

### 4.1 Python调用示例

```python
from joestock.core.stock_recommendation import StockRecommendationService

# 创建推荐服务
service = StockRecommendationService()

# 准备数据
stocks_data = [
    {
        'code': '000001',
        'name': '平安银行',
        'pe9': 8.5,
        'pb': 1.2,
        'roe': 12.5,
        # ... 其他数据
    }
]

# 生成推荐
recommendations = service.generate_recommendations(
    stocks_data=stocks_data,
    min_score=60.0,
    max_recommendations=50
)

# 查看结果
for rec in recommendations:
    print(f"{rec.code} {rec.name}: {rec.total_score}分, {rec.recommendation}")
```

### 4.2 JavaScript调用示例

```javascript
// 使用fetch调用API
fetch('/joestock/api/stock/recommendation', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    filters: {
      date: '2024-01-15',
      marketType: 'A股'
    },
    minScore: 60.0,
    maxRecommendations: 50,
    recommendationTypes: ['strong_buy', 'buy'],
    saveToDatabase: false
  })
})
.then(response => response.json())
.then(data => {
  if (data.status === 'success') {
    console.log('推荐股票:', data.data.recommendations);
  }
});
```

## 五、数据库表结构

### 5.1 推荐结果表

表名: `cn_stock_recommendation`

```sql
CREATE TABLE IF NOT EXISTS `cn_stock_recommendation` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `date` DATE NOT NULL,
  `code` VARCHAR(6) NOT NULL,
  `name` VARCHAR(20),
  `total_score` FLOAT,
  `fundamental_score` FLOAT,
  `technical_score` FLOAT,
  `capital_score` FLOAT,
  `news_score` FLOAT,
  `market_score` FLOAT,
  `risk_level` VARCHAR(10),
  `recommendation` VARCHAR(20),
  `details` TEXT,
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `idx_date_code` (`date`, `code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 六、最佳实践

### 6.1 使用建议

1. **定期更新**: 建议每日更新推荐结果，确保数据时效性
2. **结合分析**: 推荐结果仅供参考，需要结合人工分析
3. **风险控制**: 关注风险等级，高风险股票谨慎投资
4. **分散投资**: 不要集中投资，分散风险
5. **持续跟踪**: 定期跟踪推荐股票的表现，优化评分模型

### 6.2 注意事项

⚠️ **重要提示**:
1. **不构成投资建议**: 推荐结果仅供参考，不构成投资建议
2. **数据滞后性**: 财务数据存在滞后，可能无法反映最新情况
3. **市场风险**: 投资有风险，入市需谨慎
4. **模型局限性**: 评分模型可能存在局限性，需要结合实际情况

## 七、扩展开发

### 7.1 自定义评分权重

```python
from joestock.core.stock_recommendation import StockScoringEngine

engine = StockScoringEngine()

# 自定义权重
engine.weights = {
    'fundamental': 0.40,  # 提高基本面权重
    'technical': 0.20,
    'capital': 0.15,
    'news': 0.15,
    'market': 0.10,
}
```

### 7.2 集成新闻数据

```python
# 在 recommendation_handler.py 中实现
def _get_news_data(self, stocks_data):
    from joestock.tradingagents.dataflows.china_news_utils import get_china_stock_news
    
    news_dict = {}
    for stock in stocks_data:
        code = stock.get('code')
        name = stock.get('name')
        if code and name:
            news = get_china_stock_news(code, max_news=10)
            news_dict[code] = news
    
    return news_dict
```

### 7.3 集成市场环境数据

```python
# 在 recommendation_service.py 中实现
def get_market_environment(self, analysis_date):
    # 调用市场分析模块
    from joestock.tradingagents.agents.analysts.market_analyst import ...
    
    # 获取市场数据
    market_data = {
        'sentiment': market_sentiment,
        'trend': market_trend,
        'industry_performance': industry_perf,
    }
    
    return market_data
```

## 八、更新日志

- **2025-01-XX**: 初始版本发布
  - 实现多维度评分系统
  - 实现股票推荐服务
  - 实现API接口
  - 实现数据库存储

---

**最后提醒**: 投资有风险，任何推荐系统都不能保证盈利。请根据自己的风险承受能力和投资目标，谨慎做出投资决策。

