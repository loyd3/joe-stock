# 财务报告模块 (financial-report)

基于 BettaFish-Lite 的深度研究引擎，在 joe-stock 中作为独立模块提供「主题/公司深度研究报告」生成能力。

## 功能

- **深度研究 API**：根据自然语言 query（如公司名、行业、主题）生成多段落 Markdown 报告。
- **流程**：报告结构生成 → 各段落检索（Tavily 新闻）→ 首次总结 → 反思与补充检索 → 反思总结 → 最终报告格式化。

## 接口

- **POST** `/joestock/api/financial-report/research`
  - Body: `{"query": "某公司/某行业 财务分析", "save_report": true, "llm_provider": "deepseek"}`
  - `llm_provider` 可选，指定 LLM 提供商（如 deepseek、openai），不传则使用默认
  - 成功: `{"status": "success", "report": "# ... Markdown ..."}`
  - 失败: `{"status": "error", "message": "..."}`

- **POST** `/joestock/api/financial-report/stock-report`（股票高级分析）
  - Body: `{"code": "000001", "name": "平安银行"}`
  - 根据股票生成深度研究报告，转为 PDF 并写入表 `stock_financial_report`，返回下载链接
  - 成功: `{"status": "success", "report_id": 1, "download_url": "https://.../download/1", "message": "..."}`

- **GET** `/joestock/api/financial-report/download/<report_id>`
  - 根据 `report_id` 下载已保存的 PDF 报告

## 配置（AI 配置）

LLM 与 Tavily 均从 **AI 配置**（`ai_config` 表 / 配置管理页面）读取，支持用户级与全局配置。

| 配置键 | 说明 |
|--------|------|
| `api_key_deepseek` | DeepSeek API Key（或使用默认 LLM 提供商对应 key） |
| `deepseek_base_url` | DeepSeek Base URL |
| `llm_model_deepseek` | DeepSeek 模型名 |
| `api_key_tavily` | Tavily 搜索 API Key（必填） |

可在「AI 配置」→「使用模板」→「财务报告 - Tavily 搜索」中快速添加 `api_key_tavily`。

其他可选环境变量（仅作回退或覆盖）：

| 变量 | 说明 | 默认 |
|------|------|------|
| `SEARCH_CONTENT_MAX_LENGTH` | 检索内容截断长度 | `20000` |
| `MAX_REFLECTIONS` | 每段落反思轮数（0=不反思，更快） | `0` |
| `MAX_PARAGRAPHS` | 报告最大段落数 | `2` |
| `SEARCH_CONTENT_MAX_LENGTH` | 送入 LLM 的检索内容截断长度 | `8000` |
| `MAX_SEARCH_RESULTS_PER_QUERY` | 每次检索保留条数 | `5` |
| `FINANCIAL_REPORT_OUTPUT_DIR` | 报告与中间状态输出目录 | 项目下 `financial_report_output/...` |
| `SAVE_INTERMEDIATE_STATES` | 是否保存中间状态 JSON | `1` / `true` |

## 依赖

- `tavily-python`（需在 joe-stock 的 requirements 或本模块说明中声明）
- 兼容 OpenAI 的 LLM 客户端（已在 `agent/core/llms.py` 中实现）
- PDF 导出（股票高级分析）：`markdown`、`xhtml2pdf`（`pip install markdown xhtml2pdf`）
- 数据库：需执行 `database/stock_financial_report.sql` 创建表 `stock_financial_report`

## 目录结构

```
financial_report/
├── README.md           # 本说明
├── __init__.py
├── module.py           # 模块定义与路由注册
├── handlers/           # Tornado Handler
│   └── financial_report_handler.py
└── agent/              # 深度研究引擎（BettaFish-Lite 迁移）
    ├── config.py       # 配置
    ├── core/           # 状态、LLM、节点基类
    ├── engine/         # 节点、Agent、Prompt、工具
    └── utils/          # 重试、文本处理
```
