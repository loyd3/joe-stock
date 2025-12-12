# 公司档案模块

## 功能概述

公司档案系统提供以下功能：

1. **建立公司档案** - 创建和管理公司档案，存储公司基本信息
2. **按时间归档** - 自动收集并归档股票数据、指标数据、新闻等信息
3. **自由查看** - 通过时间线查看历史数据、新闻、分析结果
4. **AI分析** - 基于档案数据进行AI分析，生成分析报告

## 数据库表结构

### 1. company_profile - 公司档案主表
存储公司基本信息，包括：
- 股票代码、公司名称
- 市场类型、行业
- 档案状态、标签等

### 2. company_profile_data - 档案数据表
按时间存储各类数据：
- 股票数据（stock_data）
- 技术指标（indicators）
- K线数据（kline）
- 新闻（news）
- 分析结果（analysis）
- 自定义数据（custom）

### 3. company_profile_news - 档案新闻表
存储新闻信息：
- 新闻标题、内容、摘要
- 来源、链接、时间
- 情感倾向、重要性评分
- 相关性评分

### 4. company_profile_analysis - AI分析表
存储AI分析结果：
- 分析类型、范围
- 分析结果（JSON格式）
- 关键发现、投资建议
- 风险评估、置信度

### 5. company_profile_snapshot - 快照表
存储历史快照，用于快速查看历史状态

## API接口

### 档案管理
- `GET /joestock/api/company-profile` - 获取单个档案
- `POST /joestock/api/company-profile` - 创建/更新档案
- `GET /joestock/api/company-profile/list` - 获取档案列表

### 档案数据
- `GET /joestock/api/company-profile/data` - 获取档案数据
- `POST /joestock/api/company-profile/data` - 添加/更新数据

### 档案新闻
- `GET /joestock/api/company-profile/news` - 获取新闻
- `POST /joestock/api/company-profile/news` - 添加新闻

### AI分析
- `GET /joestock/api/company-profile/analysis` - 获取分析结果
- `POST /joestock/api/company-profile/analysis` - 创建分析任务

### 快照
- `GET /joestock/api/company-profile/snapshot` - 获取快照
- `POST /joestock/api/company-profile/snapshot` - 创建快照

## 使用流程

### 1. 创建档案
```javascript
// 前端调用
await http.post('/joestock/api/company-profile', {
  code: '000001',
  name: '平安银行',
  market_type: 'A股',
  industry: '银行'
})
```

### 2. 自动归档数据
创建档案后，系统会自动归档最近30天的数据：
- 股票数据（从 cn_stock_spot）
- 指标数据（从 cn_stock_indicators）
- 新闻数据（从 cn_stock_ai_analysis）

### 3. 查看档案
- 查看档案基本信息
- 按时间查看数据记录
- 查看新闻记录
- 查看AI分析结果

### 4. 运行AI分析
```javascript
// 创建分析任务
await http.post('/joestock/api/company-profile/analysis', {
  code: '000001',
  analysis_type: 'comprehensive',
  analysis_scope: '最近30天',
  analysis_prompt: '请分析该公司的投资价值'
})
```

## 数据归档服务

使用 `CompanyProfileDataArchiver` 服务自动归档数据：

```python
from joestock.web.modules.company_profile.services.data_archiver import CompanyProfileDataArchiver

archiver = CompanyProfileDataArchiver()
archiver.archive_all_data('000001', days=30)
```

## 前端使用

访问 `/company-profile` 页面：
1. 查看档案列表
2. 创建新档案
3. 查看档案详情
4. 运行AI分析

## 注意事项

1. 创建档案时会自动归档现有数据
2. 数据归档是增量式的，不会重复归档
3. AI分析需要集成实际的AI分析服务
4. 快照可以定期创建，用于历史状态查看
