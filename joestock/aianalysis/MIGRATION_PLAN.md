# 迁移计划：tradingagents -> aianalysis

## 迁移策略

### 阶段1: 服务层迁移（已完成）
- [x] 创建 `aianalysis/services/` 目录
- [x] 从 `tradingagents/services/` 复制服务层代码
- [x] 确保服务层功能完整

### 阶段2: 核心模块重构
- [ ] 创建分析师基类 `core/analyst/base.py`
- [ ] 重构新闻分析师 `core/analyst/news_analyst.py`
- [ ] 重构社交媒体分析师 `core/analyst/social_analyst.py`
- [ ] 重构市场分析师 `core/analyst/market_analyst.py`
- [ ] 重构基本面分析师 `core/analyst/fundamentals_analyst.py`
- [ ] 重构量化分析师 `core/analyst/quantitative_analyst.py`

### 阶段3: 工作流重构
- [ ] 创建状态管理 `core/workflow/state.py`
- [ ] 创建工作流节点 `core/workflow/nodes.py`
- [ ] 重构主工作流图 `core/workflow/graph.py`

### 阶段4: 管理模块迁移
- [ ] 迁移研究管理器 `core/manager/research_manager.py`
- [ ] 迁移风险管理器 `core/manager/risk_manager.py`

### 阶段5: 工具函数迁移
- [ ] 迁移股票工具 `utils/stock_utils.py`
- [ ] 迁移验证器 `utils/validators.py`

## 迁移原则

1. **保持核心功能**：确保所有核心分析功能都迁移
2. **简化接口**：提供更简洁的 API
3. **统一服务**：使用统一的数据和 AI 服务
4. **向后兼容**：tradingagents 保留，提供迁移路径

## 文件映射

| tradingagents | aianalysis | 说明 |
|--------------|-----------|------|
| `agents/analysts/news_analyst.py` | `core/analyst/news_analyst.py` | 新闻分析师 |
| `agents/analysts/social_media_analyst.py` | `core/analyst/social_analyst.py` | 社交媒体分析师 |
| `agents/analysts/market_analyst.py` | `core/analyst/market_analyst.py` | 市场分析师 |
| `agents/analysts/fundamentals_analyst.py` | `core/analyst/fundamentals_analyst.py` | 基本面分析师 |
| `agents/analysts/quantitative_analyst.py` | `core/analyst/quantitative_analyst.py` | 量化分析师 |
| `graph/trading_graph.py` | `core/workflow/graph.py` | 主工作流图 |
| `agents/managers/research_manager.py` | `core/manager/research_manager.py` | 研究管理器 |
| `agents/managers/risk_manager.py` | `core/manager/risk_manager.py` | 风险管理器 |
| `services/` | `services/` | 服务层（直接迁移） |
| `utils/stock_utils.py` | `utils/stock_utils.py` | 股票工具 |

## 实施步骤

1. **创建目录结构** ✅
2. **迁移服务层** - 从 tradingagents/services 复制
3. **创建分析师基类** - 定义统一接口
4. **逐个迁移分析师** - 重构并简化
5. **重构工作流** - 简化工作流逻辑
6. **迁移管理模块** - 保持功能完整
7. **编写测试** - 确保功能正确
8. **更新文档** - 完善使用说明

