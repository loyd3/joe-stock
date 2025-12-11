# AI 分析功能集成说明

## 概述

已将 `joe-stock-analyze` 项目的 AI 分析能力集成到 `joe-stock` 项目中，作为子功能模块。

## 已完成的集成

### 1. 后端集成
- ✅ 创建了 `aiAnalysisHandler.py`，提供 AI 分析 API
- ✅ 添加了路由配置 `/joestock/api/ai/analysis` 和 `/joestock/api/ai/status`
- ✅ 使用线程池执行耗时的分析任务，避免阻塞事件循环

### 2. 前端集成
- ✅ 创建了 `AIAnalysisView.vue` 前端页面
- ✅ 添加了路由 `/ai-analysis`
- ✅ 在菜单中添加了 "AI 智能分析" 入口

### 3. 功能特性
- 支持多种 LLM 提供商（DashScope、DeepSeek、Google AI、OpenAI）
- 支持多种市场类型（A股、港股、美股）
- 可配置研究深度（1-5级）
- 可选择不同的分析师（市场、社交、新闻、基本面）
- 显示完整的分析报告（市场分析、基本面分析、风险评估等）

## 配置要求

### 1. 项目路径配置

确保 `joe-stock-analyze` 项目位于与 `joe-stock` 同级目录：

```
D:\projects\
  ├── joe-stock\
  └── joe-stock-analyze\
```

### 2. Python 依赖

在 `joe-stock` 项目中安装必要的依赖：

```bash
# 安装 tradingagents 相关依赖
pip install langchain langchain-core langchain-openai langchain-google-genai
pip install langgraph dashscope google-generativeai
pip install akshare tushare yfinance finnhub-python
pip install pymongo chromadb
```

或者直接安装 `joe-stock-analyze` 项目的依赖：

```bash
cd D:\projects\joe-stock-analyze
pip install -r requirements.txt
```

### 3. 环境变量配置

在 `joe-stock` 项目根目录创建或更新 `.env` 文件：

```env
# LLM API 密钥（至少配置一个）
DASHSCOPE_API_KEY=your_dashscope_key
DEEPSEEK_API_KEY=your_deepseek_key
GOOGLE_API_KEY=your_google_key
OPENAI_API_KEY=your_openai_key

# 数据源 API 密钥
FINNHUB_API_KEY=your_finnhub_key
TUSHARE_TOKEN=your_tushare_token

# TradingAgents 配置（可选）
TRADINGAGENTS_DATA_DIR=./data
TRADINGAGENTS_RESULTS_DIR=./results
TRADINGAGENTS_CACHE_DIR=./cache
```

## 使用方法

### 1. 访问 AI 分析页面

- 通过左侧菜单点击 "AI 智能分析"
- 或直接访问 `/joestock/ai-analysis`

### 2. 配置分析参数

- **股票代码**: 输入要分析的股票代码（如：000001）
- **市场类型**: 选择 A股、港股或美股
- **LLM 提供商**: 选择使用的 AI 模型提供商
- **研究深度**: 选择 1-5 级分析深度
- **分析师**: 选择需要的分析维度（市场、社交、新闻、基本面）

### 3. 执行分析

点击 "开始分析" 按钮，系统将：
1. 验证股票代码并预获取数据
2. 初始化 AI 分析引擎
3. 执行多维度分析
4. 生成投资决策和详细报告

### 4. 查看结果

分析完成后，页面将显示：
- **投资决策**: 买入/卖出/持有建议，置信度，风险评分
- **市场分析报告**: 技术面分析
- **基本面分析报告**: 财务指标分析
- **市场情绪分析**: 社交媒体和投资者情绪
- **新闻事件分析**: 相关新闻影响
- **风险评估报告**: 多角度风险评估
- **投资计划**: 具体的操作建议

## API 接口

### 1. 检查 AI 分析功能状态

```
GET /joestock/api/ai/status
```

响应：
```json
{
  "status": "success",
  "available": true,
  "message": "AI 分析功能可用"
}
```

### 2. 执行 AI 分析

```
GET /joestock/api/ai/analysis?code=000001&market_type=A股&llm_provider=dashscope&research_depth=3&analysts=market,social,news,fundamentals&format=json
```

参数：
- `code`: 股票代码（必需）
- `name`: 股票名称（可选）
- `date`: 分析日期，格式 YYYY-MM-DD（可选，默认今天）
- `market_type`: 市场类型，A股/港股/美股（默认：A股）
- `llm_provider`: LLM 提供商，dashscope/deepseek/google/openai（默认：dashscope）
- `llm_model`: LLM 模型名称（可选，使用默认值）
- `research_depth`: 研究深度，1-3（默认：3）
- `analysts`: 分析师列表，逗号分隔（默认：market,social,news,fundamentals）
- `format`: 返回格式，json（默认）

响应：
```json
{
  "status": "success",
  "code": "000001",
  "name": "平安银行",
  "date": "2025-11-16",
  "market_type": "A股",
  "decision": {
    "action": "买入",
    "confidence": 0.75,
    "risk_score": 0.35,
    "target_price": 12.50,
    "reasoning": "基于AI分析..."
  },
  "state": {
    "market_report": "...",
    "fundamentals_report": "...",
    ...
  }
}
```

## 注意事项

1. **依赖项目**: AI 分析功能需要 `joe-stock-analyze` 项目可用，确保项目路径正确
2. **API 密钥**: 需要配置至少一个 LLM API 密钥才能使用
3. **分析耗时**: AI 分析可能需要几分钟时间，请耐心等待
4. **成本**: 使用 LLM API 会产生费用，请注意控制使用量
5. **数据源**: 确保配置了必要的数据源 API 密钥（如 Finnhub、Tushare）

## 故障排除

### 问题：AI 分析功能不可用

**解决方案**：
1. 检查 `joe-stock-analyze` 项目路径是否正确
2. 检查 Python 依赖是否已安装
3. 查看后端日志确认错误信息

### 问题：分析失败

**解决方案**：
1. 检查 API 密钥是否正确配置
2. 检查股票代码是否正确
3. 检查网络连接是否正常
4. 查看后端日志获取详细错误信息

### 问题：导入错误

**解决方案**：
1. 确保已安装所有必要的 Python 依赖
2. 检查 `joe-stock-analyze` 项目是否完整
3. 确保 Python 路径配置正确

## 后续优化建议

1. 添加分析历史记录功能
2. 支持批量分析多个股票
3. 添加分析结果导出功能
4. 优化分析性能，减少等待时间
5. 添加更多可视化图表展示分析结果

