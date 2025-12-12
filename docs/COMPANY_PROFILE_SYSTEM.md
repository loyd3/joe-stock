# 公司档案系统使用说明

## 功能概述

公司档案系统是一个完整的企业信息管理平台，支持：

1. **建立公司档案** - 创建和管理公司基本信息
2. **按时间归档** - 自动收集并归档股票数据、指标、新闻等信息
3. **自由查看** - 通过时间线查看历史数据、新闻、分析结果
4. **AI分析** - 基于档案数据进行AI分析，生成分析报告

## 快速开始

### 1. 初始化数据库

执行数据库迁移脚本：

```bash
# Windows
mysql -u root -p < database/create_company_profile_tables.sql

# Linux/Mac
mysql -u root -p < database/create_company_profile_tables.sql
```

或者使用迁移脚本：

```bash
mysql -u root -p < migrations/0004_create_company_profile_tables.sql
```

### 2. 访问前端界面

启动前端服务后，访问：
- URL: `http://localhost:8080/company-profile`
- 或通过菜单：`公司档案`

### 3. 创建档案

1. 点击"新建档案"按钮
2. 填写股票代码、公司名称等信息
3. 点击"保存"
4. 系统会自动归档最近30天的数据

## 功能详解

### 档案管理

#### 创建档案
```javascript
POST /joestock/api/company-profile
{
  "code": "000001",
  "name": "平安银行",
  "market_type": "A股",
  "industry": "银行",
  "listing_date": "1991-04-03",
  "description": "公司简介",
  "tags": "蓝筹,金融,银行"
}
```

#### 查看档案列表
- 支持搜索（股票代码、公司名称）
- 支持筛选（市场类型、状态）
- 显示统计数据（数据条数、新闻数、分析数）

#### 查看档案详情
- 档案基本信息
- 数据记录（按时间排序）
- 新闻记录（按重要性排序）
- AI分析结果

### 数据归档

#### 自动归档
创建档案时，系统会自动归档：
- **股票数据** - 从 `cn_stock_spot` 表归档最近30天数据
- **指标数据** - 从 `cn_stock_indicators` 表归档
- **新闻数据** - 从 `cn_stock_ai_analysis` 表提取新闻

#### 手动归档
使用归档服务：

```python
from joestock.web.modules.company_profile.services.data_archiver import CompanyProfileDataArchiver

archiver = CompanyProfileDataArchiver()
archiver.archive_all_data('000001', days=30)
```

### 数据查看

#### 按时间查看
- 选择日期范围
- 筛选数据类型
- 查看数据详情

#### 按类型查看
- 股票数据（stock_data）
- 技术指标（indicators）
- K线数据（kline）
- 新闻（news）
- 分析结果（analysis）

### AI分析

#### 创建分析任务
1. 在档案详情页，切换到"AI分析"标签
2. 选择分析类型：
   - 综合分析（comprehensive）
   - 基本面分析（fundamental）
   - 技术分析（technical）
   - 新闻分析（news）
   - 情绪分析（sentiment）
3. 选择分析范围：
   - 最近7天
   - 最近30天
   - 最近90天
   - 最近1年
4. 可选：输入自定义提示词
5. 点击"开始分析"

#### 查看分析结果
- 分析摘要
- 关键发现
- 投资建议
- 风险评估
- 详细报告

## 数据库表说明

### company_profile
公司档案主表，存储基本信息。

### company_profile_data
档案数据表，按时间存储各类数据：
- `data_type`: 数据类型（stock_data/indicators/kline/news/analysis/custom）
- `data_category`: 数据分类
- `data_key`: 数据键（用于标识具体数据项）
- `data_value`: 数据值（JSON格式）

### company_profile_news
档案新闻表，存储新闻信息：
- `title`: 新闻标题
- `content`: 新闻内容
- `summary`: 新闻摘要
- `source`: 新闻来源
- `sentiment`: 情感倾向（positive/negative/neutral）
- `importance`: 重要性评分（0-100）
- `relevance_score`: 相关性评分（0-1）

### company_profile_analysis
AI分析表，存储分析结果：
- `analysis_type`: 分析类型
- `analysis_scope`: 分析范围
- `analysis_result`: 分析结果（JSON格式）
- `analysis_summary`: 分析摘要
- `key_findings`: 关键发现
- `recommendations`: 投资建议
- `risk_assessment`: 风险评估

### company_profile_snapshot
快照表，存储历史快照：
- `snapshot_type`: 快照类型（daily/weekly/monthly/quarterly/yearly）
- `snapshot_data`: 快照数据（JSON格式）

## API接口文档

### 档案管理

#### 获取档案列表
```
GET /joestock/api/company-profile/list
参数:
  - page: 页码（默认1）
  - page_size: 每页数量（默认20）
  - search: 搜索关键词
  - market_type: 市场类型
  - status: 档案状态（默认active）
```

#### 获取单个档案
```
GET /joestock/api/company-profile?code=000001
或
GET /joestock/api/company-profile?id=1
```

#### 创建/更新档案
```
POST /joestock/api/company-profile
Body: {
  "code": "000001",
  "name": "平安银行",
  ...
}
```

### 档案数据

#### 获取数据
```
GET /joestock/api/company-profile/data?code=000001&start_date=2024-12-01&end_date=2024-12-12
```

#### 添加数据
```
POST /joestock/api/company-profile/data
Body: {
  "code": "000001",
  "date": "2024-12-12",
  "data_type": "stock_data",
  "data_value": {...}
}
```

### 档案新闻

#### 获取新闻
```
GET /joestock/api/company-profile/news?code=000001&start_date=2024-12-01
```

#### 添加新闻
```
POST /joestock/api/company-profile/news
Body: {
  "code": "000001",
  "news_date": "2024-12-12",
  "title": "新闻标题",
  "content": "新闻内容",
  ...
}
```

### AI分析

#### 创建分析
```
POST /joestock/api/company-profile/analysis
Body: {
  "code": "000001",
  "analysis_type": "comprehensive",
  "analysis_scope": "最近30天",
  "analysis_prompt": "请分析该公司的投资价值"
}
```

#### 获取分析结果
```
GET /joestock/api/company-profile/analysis?code=000001
或
GET /joestock/api/company-profile/analysis?id=1
```

## 使用示例

### 示例1：创建档案并归档数据

```python
# 1. 创建档案
POST /joestock/api/company-profile
{
  "code": "000001",
  "name": "平安银行",
  "market_type": "A股",
  "industry": "银行"
}

# 2. 系统自动归档数据（创建时自动执行）
# 或手动调用归档服务
from joestock.web.modules.company_profile.services.data_archiver import CompanyProfileDataArchiver
archiver = CompanyProfileDataArchiver()
archiver.archive_all_data('000001', days=30)
```

### 示例2：查看档案并运行AI分析

```javascript
// 1. 获取档案
const profile = await http.get('/joestock/api/company-profile', {
  params: { code: '000001' }
})

// 2. 创建AI分析
const analysis = await http.post('/joestock/api/company-profile/analysis', {
  code: '000001',
  analysis_type: 'comprehensive',
  analysis_scope: '最近30天',
  analysis_prompt: '请分析该公司的投资价值和风险'
})

// 3. 查看分析结果
const result = await http.get('/joestock/api/company-profile/analysis', {
  params: { id: analysis.data.id }
})
```

## 注意事项

1. **数据归档**：
   - 创建档案时会自动归档最近30天数据
   - 归档是增量式的，不会重复归档
   - 可以手动调用归档服务更新数据

2. **AI分析**：
   - 分析任务在后台执行，可能需要较长时间
   - 分析结果会保存到数据库
   - 可以基于档案数据生成更准确的分析

3. **性能优化**：
   - 大数据量时建议使用分页查询
   - 快照可以用于快速查看历史状态
   - 定期清理过期数据

4. **数据完整性**：
   - 档案数据支持JSON格式存储
   - 新闻数据支持全文搜索
   - 分析结果支持结构化存储

## 扩展功能

### 定时归档任务
可以创建定时任务，定期归档数据：

```python
# 在定时任务中调用
from joestock.web.modules.company_profile.services.data_archiver import CompanyProfileDataArchiver

archiver = CompanyProfileDataArchiver()
# 归档所有活跃档案的数据
profiles = get_all_active_profiles()
for profile in profiles:
    archiver.archive_all_data(profile['code'], days=7)  # 归档最近7天
```

### 自定义数据归档
可以添加自定义数据类型：

```python
# 添加自定义数据
POST /joestock/api/company-profile/data
{
  "code": "000001",
  "date": "2024-12-12",
  "data_type": "custom",
  "data_category": "自定义分类",
  "data_key": "custom_key",
  "data_value": {"key": "value"},
  "data_source": "自定义来源"
}
```

## 故障排查

### 问题1：档案创建失败
- 检查股票代码是否正确
- 检查数据库连接是否正常
- 查看后端日志

### 问题2：数据归档失败
- 检查源数据表是否存在数据
- 检查档案是否已创建
- 查看归档服务日志

### 问题3：AI分析失败
- 检查AI服务是否可用
- 检查档案是否有足够的数据
- 查看分析任务状态

## 后续优化

1. **数据同步**：实现实时数据同步
2. **批量操作**：支持批量创建、归档
3. **数据导出**：支持导出档案数据
4. **权限控制**：支持多用户、权限管理
5. **数据可视化**：添加图表展示
