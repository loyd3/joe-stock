<template>
  <div class="ai-analysis-view">
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="section-header">
          <span>AI 智能分析</span>
          <el-tag type="info" effect="plain">
            数据来源：/joestock/api/ai/analysis
          </el-tag>
        </div>
      </template>
      
      <el-form label-width="100px" :inline="true" class="query-form">
        <el-form-item label="股票代码">
          <el-input v-model="query.code" placeholder="如 000001" style="width: 150px" />
        </el-form-item>
        <el-form-item label="股票名称">
          <el-input v-model="query.name" placeholder="可选" style="width: 150px" />
        </el-form-item>
        <el-form-item label="分析日期">
          <el-date-picker
            v-model="query.date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="可选，默认今天"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="query.marketType" style="width: 120px">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM 提供商">
          <el-select v-model="query.llmProvider" style="width: 150px">
            <el-option label="DashScope (通义千问)" value="dashscope" />
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="Google AI" value="google" />
            <el-option label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="研究深度">
          <el-select v-model="query.researchDepth" style="width: 120px">
            <el-option label="快速 (1级)" :value="1" />
            <el-option label="基础 (2级)" :value="2" />
            <el-option label="标准 (3级)" :value="3" />
            <el-option label="深度 (4级)" :value="4" />
            <el-option label="全面 (5级)" :value="5" />
          </el-select>
        </el-form-item>
        <el-form-item label="分析师">
          <el-checkbox-group v-model="query.analysts">
            <el-checkbox label="market">市场</el-checkbox>
            <el-checkbox label="social">社交</el-checkbox>
            <el-checkbox label="news">新闻</el-checkbox>
            <el-checkbox label="fundamentals">基本面</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="startAnalysis">
            <i class="fa fa-brain" /> 开始分析
          </el-button>
          <el-button @click="resetQuery">重置</el-button>
        </el-form-item>
      </el-form>
      
      <el-descriptions :column="3" border size="small">
        <el-descriptions-item label="代码">{{ query.code || '-' }}</el-descriptions-item>
        <el-descriptions-item label="名称">{{ query.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ query.date || '-' }}</el-descriptions-item>
        <el-descriptions-item label="市场">{{ query.marketType || '-' }}</el-descriptions-item>
        <el-descriptions-item label="LLM">{{ query.llmProvider || '-' }}</el-descriptions-item>
        <el-descriptions-item label="深度">{{ query.researchDepth || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never" v-if="!analysisResult && !loading && !error">
      <el-empty description="请输入股票代码并点击开始分析" />
    </el-card>

    <el-skeleton v-if="loading" :rows="10" animated />

    <el-alert
      v-if="error"
      type="error"
      show-icon
      :closable="false"
      class="error-alert"
    >
      <template #default>
        <div style="line-height: 1.6;">
          <p style="margin: 0 0 8px 0; font-weight: 500;">{{ error }}</p>
        </div>
      </template>
    </el-alert>

    <div v-if="analysisResult && analysisResult.status === 'success'" class="results-container">
      <!-- 投资决策卡片 -->
      <el-card shadow="hover" class="decision-card">
        <template #header>
          <div class="card-header">
            <span>🎯 投资决策</span>
          </div>
        </template>
        <div class="decision-content">
          <div class="decision-action" :class="getActionClass(analysisResult.decision.action)">
            <span class="action-label">建议操作</span>
            <span class="action-value">{{ analysisResult.decision.action }}</span>
          </div>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="置信度">
              <el-progress
                :percentage="Math.round(analysisResult.decision.confidence * 100)"
                :color="getConfidenceColor(analysisResult.decision.confidence)"
              />
            </el-descriptions-item>
            <el-descriptions-item label="风险评分">
              <el-progress
                :percentage="Math.round(analysisResult.decision.risk_score * 100)"
                :color="getRiskColor(analysisResult.decision.risk_score)"
                :format="() => `${Math.round(analysisResult.decision.risk_score * 100)}%`"
              />
            </el-descriptions-item>
            <el-descriptions-item label="目标价格" v-if="analysisResult.decision.target_price">
              {{ analysisResult.decision.target_price }}
            </el-descriptions-item>
            <el-descriptions-item label="分析推理" :span="2">
              <div v-html="formatMarkdown(analysisResult.decision.reasoning)"></div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-card>

      <!-- 分析报告 -->
      <el-card
        v-for="(report, key) in analysisReports"
        :key="key"
        shadow="hover"
        class="report-card"
      >
        <template #header>
          <div class="card-header">
            <span>{{ getReportTitle(key) }}</span>
          </div>
        </template>
        <div class="report-content" v-html="formatMarkdown(report)"></div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus';
import { computed, onMounted, reactive, ref } from 'vue';
import { useRoute } from 'vue-router';
import http from '@/api/http';

const route = useRoute();

const query = reactive({
  code: '',
  name: '',
  date: '',
  marketType: 'A股',
  llmProvider: 'dashscope',
  llmModel: 'qwen-plus',
  researchDepth: 3,
  analysts: ['market', 'social', 'news', 'fundamentals']
});

const loading = ref(false);
const error = ref('');
const analysisResult = ref<any>(null);

// 从路由参数初始化
onMounted(() => {
  const params = route.query;
  if (params.code) {
    query.code = params.code as string;
  }
  if (params.name) {
    query.name = params.name as string;
  }
  if (params.date) {
    query.date = params.date as string;
  }
});

// 计算分析报告列表
const analysisReports = computed(() => {
  if (!analysisResult.value || !analysisResult.value.state) {
    return {};
  }
  
  const state = analysisResult.value.state;
  const reports: Record<string, any> = {};
  
  // 提取各种报告
  if (state.market_report) reports.market_report = state.market_report;
  if (state.fundamentals_report) reports.fundamentals_report = state.fundamentals_report;
  if (state.sentiment_report) reports.sentiment_report = state.sentiment_report;
  if (state.news_report) reports.news_report = state.news_report;
  if (state.risk_assessment) reports.risk_assessment = state.risk_assessment;
  if (state.investment_plan) reports.investment_plan = state.investment_plan;
  
  // 处理辩论状态
  if (state.investment_debate_state) {
    const debate = state.investment_debate_state;
    if (debate.bull_history || debate.bear_history || debate.judge_decision) {
      reports.investment_debate = {
        bull: debate.bull_history,
        bear: debate.bear_history,
        judge: debate.judge_decision
      };
    }
  }
  
  if (state.risk_debate_state) {
    const riskDebate = state.risk_debate_state;
    if (riskDebate.risky_history || riskDebate.safe_history || riskDebate.neutral_history || riskDebate.judge_decision) {
      reports.risk_debate = {
        risky: riskDebate.risky_history,
        safe: riskDebate.safe_history,
        neutral: riskDebate.neutral_history,
        judge: riskDebate.judge_decision
      };
    }
  }
  
  if (state.trader_investment_plan) reports.trader_plan = state.trader_investment_plan;
  if (state.final_trade_decision) reports.final_decision = state.final_trade_decision;
  
  return reports;
});

const getReportTitle = (key: string): string => {
  const titles: Record<string, string> = {
    market_report: '📈 市场分析报告',
    fundamentals_report: '💰 基本面分析报告',
    sentiment_report: '💭 市场情绪分析',
    news_report: '📰 新闻事件分析',
    risk_assessment: '⚠️ 风险评估报告',
    investment_plan: '📋 投资计划',
    investment_debate: '🔍 研究团队辩论',
    risk_debate: '⚖️ 风险管理团队',
    trader_plan: '💼 交易团队计划',
    final_decision: '🎯 最终投资决策'
  };
  return titles[key] || key;
};

const getActionClass = (action: string): string => {
  if (action === '买入') return 'action-buy';
  if (action === '卖出') return 'action-sell';
  return 'action-hold';
};

const getConfidenceColor = (confidence: number) => {
  if (confidence >= 0.7) return '#67c23a';
  if (confidence >= 0.5) return '#e6a23c';
  return '#f56c6c';
};

const getRiskColor = (risk: number) => {
  if (risk <= 0.3) return '#67c23a';
  if (risk <= 0.6) return '#e6a23c';
  return '#f56c6c';
};

// 使用简单的 Markdown 渲染
const formatMarkdownSimple = (text: string): string => {
  if (!text) return '';
  return text
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/^## (.*$)/gim, '<h2>$1</h2>')
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/gim, '<em>$1</em>')
    .replace(/\n/gim, '<br>');
};

const formatMarkdown = (text: string | any): string => {
  if (!text) return '';
  if (typeof text !== 'string') {
    if (typeof text === 'object') {
      // 处理对象类型（如辩论状态）
      let result = '';
      if (text.bull) result += `<h3>📈 多头研究员观点</h3>${formatMarkdownSimple(text.bull)}<br><br>`;
      if (text.bear) result += `<h3>📉 空头研究员观点</h3>${formatMarkdownSimple(text.bear)}<br><br>`;
      if (text.risky) result += `<h3>🚀 激进分析师观点</h3>${formatMarkdownSimple(text.risky)}<br><br>`;
      if (text.safe) result += `<h3>🛡️ 保守分析师观点</h3>${formatMarkdownSimple(text.safe)}<br><br>`;
      if (text.neutral) result += `<h3>⚖️ 中性分析师观点</h3>${formatMarkdownSimple(text.neutral)}<br><br>`;
      if (text.judge) result += `<h3>🎯 最终决策</h3>${formatMarkdownSimple(text.judge)}`;
      return result || JSON.stringify(text, null, 2);
    }
    text = JSON.stringify(text, null, 2);
  }
  return formatMarkdownSimple(text);
};

const startAnalysis = async () => {
  if (!query.code) {
    ElMessage.warning('请输入股票代码');
    return;
  }
  
  if (query.analysts.length === 0) {
    ElMessage.warning('请至少选择一个分析师');
    return;
  }
  
  loading.value = true;
  error.value = '';
  analysisResult.value = null;
  
  try {
    const params: any = {
      code: query.code,
      market_type: query.marketType,
      llm_provider: query.llmProvider,
      llm_model: query.llmModel,
      research_depth: query.researchDepth,
      analysts: query.analysts.join(',')
    };
    
    if (query.name) params.name = query.name;
    if (query.date) params.date = query.date;
    params.format = 'json';
    
    const res = await http.get('/joestock/api/ai/analysis', { params });
    
    if (res.status === 'success') {
      analysisResult.value = res;
      ElMessage.success('分析完成');
    } else {
      error.value = res.message || '分析失败';
      ElMessage.error(error.value);
    }
  } catch (err: any) {
    error.value = err.response?.data?.message || err.message || '分析失败，请稍后重试';
    ElMessage.error(error.value);
  } finally {
    loading.value = false;
  }
};

const resetQuery = () => {
  query.code = '';
  query.name = '';
  query.date = '';
  query.marketType = 'A股';
  query.llmProvider = 'dashscope';
  query.researchDepth = 3;
  query.analysts = ['market', 'social', 'news', 'fundamentals'];
  analysisResult.value = null;
  error.value = '';
};
</script>

<style scoped>
.ai-analysis-view {
  padding: 20px;
}

.controls-card {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.query-form {
  margin-bottom: 20px;
}

.decision-card {
  margin-bottom: 20px;
}

.decision-content {
  padding: 20px;
}

.decision-action {
  text-align: center;
  padding: 30px;
  margin-bottom: 20px;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.decision-action.action-buy {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
}

.decision-action.action-sell {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
}

.decision-action.action-hold {
  background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
}

.action-label {
  display: block;
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
  margin-bottom: 10px;
}

.action-value {
  display: block;
  color: #fff;
  font-size: 36px;
  font-weight: bold;
}

.report-card {
  margin-bottom: 20px;
}

.report-content {
  padding: 20px;
  line-height: 1.8;
}

.report-content :deep(h1),
.report-content :deep(h2),
.report-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 10px;
  color: #303133;
}

.report-content :deep(ul),
.report-content :deep(ol) {
  margin: 10px 0;
  padding-left: 30px;
}

.report-content :deep(li) {
  margin: 5px 0;
}

.error-alert {
  margin-bottom: 20px;
}
</style>

