# 智能选股系统优化说明

## 优化概述

已对智能选股系统进行全面优化，整合了项目中的所有数据源和分析功能，提供更全面、更准确的股票推荐。

## 优化内容

### 1. 数据源整合 ✅

#### 1.1 基本数据
- **来源**: `cn_stock_spot` 表
- **包含**: 价格、成交量、财务指标、估值指标等
- **用途**: 基本面评分、资金面评分

#### 1.2 技术指标数据
- **来源**: `cn_stock_indicators` 表
- **包含**: MACD、KDJ、RSI、BOLL等
- **用途**: 技术面评分

#### 1.3 K线形态数据
- **来源**: `cn_stock_pattern` 表
- **包含**: 60+种K线形态（看涨/看跌形态）
- **用途**: 技术面评分加分项（最多3分）
- **看涨形态**: 晨星、锤子线、吞没形态、刺透形态、三白兵等
- **看跌形态**: 暮星、上吊线、射击之星、乌云盖顶、三只乌鸦等

#### 1.4 策略数据
- **来源**: 11个策略表
  - `cn_stock_strategy_enter` - 放量上涨
  - `cn_stock_strategy_keep_increasing` - 均线多头
  - `cn_stock_strategy_parking_apron` - 停机坪
  - `cn_stock_strategy_backtrace_ma250` - 回踩年线
  - `cn_stock_strategy_breakthrough_platform` - 突破平台
  - `cn_stock_strategy_low_backtrace_increase` - 无大幅回撤
  - `cn_stock_strategy_turtle_trade` - 海龟交易法则
  - `cn_stock_strategy_high_tight_flag` - 高而窄的旗形
  - `cn_stock_strategy_climax_limitdown` - 放量跌停
  - `cn_stock_strategy_low_atr` - 低ATR成长
  - `cn_stock_strategy_n_shape_low_buy` - N型低吸模式
- **用途**: 技术面评分加分项（每个策略0.4分，最多2分）

### 2. 市场分析集成 ✅

#### 2.1 市场环境数据获取
- **优先**: 从数据库 `market_analysis_summary` 表获取（如果存在）
- **降级**: 通过主要指数（上证指数、深证成指等）计算市场情绪
- **数据包含**:
  - 市场情绪 (-1到1)
  - 市场趋势 (bull/bear/neutral)
  - 行业表现 (-1到1)
  - 大盘涨跌幅

#### 2.2 市场环境评分
- **权重**: 15分（总分100分）
- **评分规则**:
  - 市场情绪 > 0.3: +5分
  - 市场情绪 > 0.1: +3分
  - 市场情绪 < -0.3: -5分
  - 市场情绪 < -0.1: -3分
  - 行业表现 > 0.1: +5分
  - 行业表现 < -0.1: -5分
  - 牛市: +5分
  - 熊市: -5分

### 3. 新闻分析集成 ✅

#### 3.1 新闻数据获取
- **来源**: `get_china_stock_news()` 函数
- **数据源**: AKShare、东方财富、同花顺、新浪、和讯等
- **获取数量**: 每只股票最多5条新闻（前50只股票）

#### 3.2 新闻情绪分析
- **自动解析**: 新闻文本中的情绪关键词
- **正面关键词**: 涨、升、利好、增长、盈利、突破、上涨
- **负面关键词**: 跌、降、利空、下降、亏损、下跌、风险
- **相关性计算**: 基于股票代码和名称在新闻中的出现

#### 3.3 新闻评分
- **权重**: 15分（总分100分）
- **评分规则**:
  - 正面新闻占比 ≥ 70%: 10分
  - 正面新闻占比 ≥ 50%: 7分
  - 正面新闻占比 ≥ 30%: 5分
  - 负面新闻占比 ≥ 70%: -5分
  - 负面新闻占比 ≥ 50%: -3分
  - 平均相关性 × 5分

### 4. AI分析集成 ✅

#### 4.1 AI分析功能
- **可选启用**: 前端提供开关，默认关闭（耗时较长）
- **分析范围**: 只分析前10只推荐股票
- **分析维度**: 市场和基本面分析
- **LLM支持**: 支持所有已配置的LLM提供商（DeepSeek、DashScope等）

#### 4.2 AI分析结果
- **包含内容**:
  - 投资决策（买入/卖出/持有）
  - 置信度（0-1）
  - 风险评分（0-10）
- **保存**: 自动保存到数据库 `ai_analysis` 字段

### 5. 数据库保存优化 ✅

#### 5.1 表结构
```sql
CREATE TABLE `cn_stock_recommendation` (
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
  `ai_analysis` TEXT,        -- AI分析结果（JSON）
  `ai_confidence` FLOAT,     -- AI置信度
  `ai_risk_score` FLOAT,     -- AI风险评分
  `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `idx_date_code` (`date`, `code`),
  INDEX `idx_total_score` (`total_score`),
  INDEX `idx_recommendation` (`recommendation`)
)
```

#### 5.2 保存策略
- **默认保存**: 推荐结果默认保存到数据库
- **去重**: 按日期删除旧数据，插入新数据
- **AI分析**: 如果启用AI分析，结果一并保存

### 6. 前端优化 ✅

#### 6.1 默认参数调整
- **最低评分**: 从60降低到50（更宽松的筛选条件）
- **默认保存**: 推荐结果默认保存到数据库
- **AI分析**: 默认关闭（可选启用）

#### 6.2 新增功能
- **AI分析开关**: 可选择是否对推荐股票进行AI分析
- **保存选项**: 可选择是否保存到数据库
- **提示信息**: 添加评分范围建议（50-60）

## 评分体系优化

### 技术面评分增强

**原评分** (0-25分):
- 趋势指标: 10分
- 价格趋势: 8分
- 成交量: 7分

**优化后** (0-25分):
- 趋势指标: 10分
- **K线形态加分**: 最多3分
  - 看涨形态: +1.5分
  - 看跌形态: -1分
- **策略匹配加分**: 最多2分
  - 每个策略: +0.4分
- 价格趋势: 8分
- 成交量: 7分

## 数据流程

```
1. 获取股票基本数据 (cn_stock_spot)
   ↓
2. 获取技术指标数据 (cn_stock_indicators)
   ↓
3. 获取K线形态数据 (cn_stock_pattern)
   ↓
4. 获取策略数据 (11个策略表)
   ↓
5. 获取新闻数据 (新闻分析模块)
   ↓
6. 获取市场环境数据 (市场分析模块)
   ↓
7. 合并所有数据
   ↓
8. 计算综合评分
   - 基本面: 30分
   - 技术面: 25分（含K线形态和策略加分）
   - 资金面: 15分
   - 新闻: 15分
   - 市场环境: 15分
   ↓
9. 生成推荐列表（按评分排序）
   ↓
10. AI分析（可选，前10只）
    ↓
11. 保存到数据库
```

## 使用示例

### 基本使用

```javascript
// 前端调用
const response = await getStockRecommendations({
  filters: {
    date: '2024-01-15',
    marketType: 'A股'
  },
  minScore: 50,  // 降低的评分阈值
  maxRecommendations: 50,
  recommendationTypes: ['strong_buy', 'buy', 'hold'],
  enableAIAnalysis: false,  // 可选：启用AI分析
  saveToDatabase: true      // 默认保存
});
```

### 启用AI分析

```javascript
const response = await getStockRecommendations({
  filters: {
    marketType: 'A股'
  },
  minScore: 50,
  enableAIAnalysis: true,   // 启用AI分析
  llmProvider: 'deepseek',  // LLM提供商
  researchDepth: 2          // 研究深度
});
```

## 性能优化

1. **并行处理**: 
   - 股票评分并行计算（最多10个线程）
   - 新闻获取并行处理（前50只股票）

2. **数据限制**:
   - 股票数据: 最多1000只
   - 新闻数据: 每只股票最多5条
   - AI分析: 只分析前10只推荐股票

3. **缓存机制**:
   - 市场环境数据优先从数据库获取
   - 新闻数据可缓存（如果实现）

## 注意事项

1. **AI分析耗时**: 启用AI分析会显著增加处理时间（每只股票约1-3分钟）
2. **数据完整性**: 确保数据库中有足够的数据（基本数据、指标数据、K线形态、策略数据）
3. **新闻获取**: 新闻获取可能受网络限制，失败时不影响其他评分
4. **市场分析**: 如果市场分析表不存在，会使用简化方法（基于主要指数）

## 后续优化建议

1. **缓存机制**: 实现新闻和市场数据的缓存
2. **批量AI分析**: 优化AI分析的并发处理
3. **历史回测**: 添加推荐结果的历史回测功能
4. **个性化权重**: 允许用户自定义评分权重
5. **实时更新**: 支持实时数据更新和推荐刷新

---

**更新日期**: 2025-01-XX
**版本**: v2.0

