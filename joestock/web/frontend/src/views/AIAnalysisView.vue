<template>
  <div class="ai-analysis-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-magic banner-icon"></i>
          AI 智能股票分析
        </h1>
        <p class="banner-subtitle">
          基于大语言模型的深度股票分析系统 | 市场分析 · 基本面研究 · 情绪评估 · 风险评估
        </p>
      </div>
    </el-card>

    <!-- 分析配置 -->
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-cog"></i>
          <span>分析配置</span>
        </div>
      </template>
      
      <el-form label-width="100px" :inline="true" class="query-form">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="股票代码">
              <el-input 
                v-model="query.code" 
                placeholder="如 000001" 
                clearable
                @keyup.enter="startAnalysis"
              >
                <template #prefix>
                  <i class="fa fa-barcode"></i>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="股票名称">
              <el-input v-model="query.name" placeholder="可选" clearable>
                <template #prefix>
                  <i class="fa fa-tag"></i>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="分析日期">
              <el-date-picker
                v-model="query.date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="可选，默认今天"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="市场类型">
              <el-select 
                v-model="query.marketType" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择市场类型"
                clearable
                :class="['market-select', `market-${getMarketClass(query.marketType)}`]"
              >
                <el-option label="A股" value="A股">
                  <span class="option-content">
                    <i class="fa fa-cny option-icon"></i>
                    <span>A股</span>
                  </span>
                </el-option>
                <el-option label="港股" value="港股">
                  <span class="option-content">
                    <i class="fa fa-hkd option-icon"></i>
                    <span>港股</span>
                  </span>
                </el-option>
                <el-option label="美股" value="美股">
                  <span class="option-content">
                    <i class="fa fa-usd option-icon"></i>
                    <span>美股</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="LLM 提供商">
              <el-select 
                v-model="query.llmProvider" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择 LLM 提供商"
                clearable
              >
                <el-option label="DashScope (通义千问)" value="dashscope">
                  <span class="option-content">
                    <i class="fa fa-cloud option-icon"></i>
                    <span>DashScope (通义千问)</span>
                  </span>
                </el-option>
                <el-option label="DeepSeek" value="deepseek">
                  <span class="option-content">
                    <i class="fa fa-magic option-icon"></i>
                    <span>DeepSeek</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="研究深度">
              <el-select 
                v-model="query.researchDepth" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择研究深度"
                clearable
                :class="['depth-select', `depth-${query.researchDepth || ''}`]"
                :data-depth="query.researchDepth"
              >
                <el-option 
                  v-for="depth in depthOptions" 
                  :key="depth.value"
                  :label="depth.label" 
                  :value="depth.value"
                >
                  <span class="option-content">
                    <i :class="depth.icon" class="option-icon"></i>
                    <span>{{ depth.label }}</span>
                    <span class="option-desc">{{ depth.desc }}</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="分析师团队">
          <el-checkbox-group v-model="query.analysts" class="analyst-group">
            <el-checkbox label="market" class="analyst-checkbox" size="large">
              <i class="fa fa-line-chart"></i> 
              <span>市场分析师</span>
              <span class="analyst-desc">技术面分析</span>
            </el-checkbox>
            <el-checkbox label="social" class="analyst-checkbox" size="large">
              <i class="fa fa-comments"></i> 
              <span>社交媒体分析师</span>
              <span class="analyst-desc">情绪分析</span>
            </el-checkbox>
            <el-checkbox label="news" class="analyst-checkbox" size="large">
              <i class="fa fa-newspaper-o"></i> 
              <span>新闻分析师</span>
              <span class="analyst-desc">事件分析</span>
            </el-checkbox>
            <el-checkbox label="fundamentals" class="analyst-checkbox" size="large">
              <i class="fa fa-dollar"></i> 
              <span>基本面分析师</span>
              <span class="analyst-desc">财务分析</span>
            </el-checkbox>
            <el-checkbox label="quantitative" class="analyst-checkbox" size="large">
              <i class="fa fa-calculator"></i>
              <span>量化分析师</span>
              <span class="analyst-desc">数据分析</span>
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        
        <el-form-item class="action-buttons-wrapper">
          <el-button 
            type="primary" 
            :loading="loading" 
            class="action-button primary-action"
            size="large"
            @click="startAnalysis"
          >
            <i class="fa fa-rocket"></i> 
            <span>{{ analysisResult && analysisResult.status === 'success' ? '重新分析' : '开始分析' }}</span>
          </el-button>
          <el-button 
            size="large" 
            class="secondary-action"
            @click="resetQuery"
          >
            <i class="fa fa-refresh"></i> 
            <span>重置</span>
          </el-button>
          <el-button 
            v-if="analysisResult && analysisResult.status === 'success'" 
            size="large"
            class="secondary-action"
            :disabled="!analysisResult || analysisResult.status !== 'success'"
            @click="scrollToResults"
          >
            <i class="fa fa-arrow-down"></i> 
            <span>查看结果</span>
          </el-button>
          <el-button
            v-if="analysisResult && analysisResult.status === 'success'"
            type="success"
            size="large"
            class="secondary-action"
            :loading="creatingProfile"
            @click="createProfileFromAnalysis"
          >
            <i class="fa fa-folder-open"></i>
            <span>一键建档</span>
          </el-button>
        </el-form-item>
      </el-form>
      
      <el-divider />
      
      <el-descriptions :column="3" border size="small" class="summary-descriptions">
        <el-descriptions-item label="代码">
          <el-tag v-if="query.code" type="primary">{{ query.code }}</el-tag>
          <span v-else class="empty-text">-</span>
        </el-descriptions-item>
        <el-descriptions-item label="名称">
          <span v-if="query.name">{{ query.name }}</span>
          <span v-else class="empty-text">-</span>
        </el-descriptions-item>
        <el-descriptions-item label="日期">
          <span v-if="query.date">{{ query.date }}</span>
          <span v-else class="empty-text">-</span>
        </el-descriptions-item>
        <el-descriptions-item label="市场">
          <el-tag type="info">{{ query.marketType }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="LLM">
          <el-tag type="success">{{ query.llmProvider }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="深度">
          <el-tag type="warning">{{ query.researchDepth }}级</el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 空状态 -->
    <el-card v-if="!analysisResult && !loading && !error" shadow="never" class="empty-card">
      <el-empty description="请输入股票代码并点击开始分析">
        <template #image>
          <i class="fa fa-line-chart empty-icon"></i>
        </template>
      </el-empty>
    </el-card>

    <!-- 加载状态 -->
    <el-card v-if="loading" shadow="hover" class="loading-card">
      <div class="loading-container">
        <div class="loading-spinner">
          <i class="fa fa-spinner fa-spin fa-3x"></i>
        </div>
        <div class="loading-content">
          <p class="loading-title">
            <i class="fa fa-magic"></i>
            AI 正在分析中，请稍候...
          </p>
          <p class="loading-hint">分析可能需要几分钟时间，请耐心等待</p>
          <p class="loading-tip">
            <i class="fa fa-lightbulb-o"></i>
            提示：如果分析时间过长，可以尝试降低研究深度
          </p>
          <p class="loading-timeout">
            <i class="fa fa-clock-o"></i>
            超时倒计时：{{ formatTimeRemaining(timeRemaining) }}
          </p>
          <div class="loading-actions">
            <el-button type="warning" @click="cancelAnalysis">
              <i class="fa fa-times"></i>
              取消分析
            </el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 错误状态 -->
    <el-alert
      v-if="error"
      type="error"
      show-icon
      :closable="false"
      class="error-alert"
    >
      <template #default>
        <div class="error-content">
          <p class="error-title">{{ error }}</p>
          <p class="error-hint">提示：请检查股票代码是否正确，或稍后重试</p>
        </div>
      </template>
    </el-alert>

    <!-- 分析结果 -->
    <div v-if="analysisResult && analysisResult.status === 'success'" class="results-container">
      <!-- 投资决策卡片 -->
      <el-card shadow="hover" class="decision-card">
        <template #header>
          <div class="card-header">
            <i class="fa fa-bullseye"></i>
            <span>投资决策</span>
          </div>
        </template>
        <div class="decision-content">
          <div class="decision-action" :class="getActionClass(analysisResult.decision.action)">
            <div class="action-icon-wrapper">
              <i :class="getActionIcon(analysisResult.decision.action)" class="action-icon"></i>
            </div>
            <span class="action-label">建议操作</span>
            <span class="action-value">{{ analysisResult.decision.action }}</span>
          </div>
          
          <el-row :gutter="20" class="metrics-row">
            <el-col v-if="analysisResult.decision.target_price" :xs="24" :sm="12" :md="6">
              <div class="metric-item">
                <div class="metric-label">
                  <i class="fa fa-tag"></i>
                  <span>目标价格</span>
                </div>
                <div class="metric-value-large">{{ analysisResult.decision.target_price }}</div>
              </div>
            </el-col>
          </el-row>

          <el-divider />
          
          <div class="reasoning-section">
            <h3 class="reasoning-title">
              <i class="fa fa-lightbulb-o"></i>
              分析推理
            </h3>
            <div class="reasoning-content" v-html="formatMarkdown(analysisResult.decision.reasoning)"></div>
          </div>
          
          
        </div>
      </el-card>

      <!-- 分析报告标签页 -->
      <el-card v-if="Object.keys(analysisReports).length > 0" id="analysis-reports" shadow="hover" class="reports-card">
        <template #header>
          <div class="card-header">
            <div class="card-header-left">
              <i class="fa fa-file-text-o"></i>
              <span>详细分析报告</span>
              <el-badge :value="Object.keys(analysisReports).length" class="report-badge" />
            </div>
            <el-button
              type="primary"
              size="small"
              class="export-btn"
              @click="exportAnalysis"
            >
              导出
            </el-button>
          </div>
        </template>
        <el-tabs v-model="activeTab" type="card" class="report-tabs" tab-position="top">
          <el-tab-pane
            v-for="(report, key) in analysisReports"
            :key="key"
            :label="getReportTitle(key, report)"
            :name="key"
          >
            <template #label>
              <span class="tab-label-content">
                {{ getReportTitle(key, report) }}
              </span>
            </template>
            <div class="report-content" v-html="formatMarkdown(report)"></div>
          </el-tab-pane>
        </el-tabs>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus';
import { computed, onMounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import http, { aiAnalysisHttp } from '@/api/http';

const route = useRoute();
const router = useRouter();

// 提供商默认模型映射
const providerDefaultModels: Record<string, string> = {
  'dashscope': 'qwen-plus',
  'alibaba': 'qwen-plus',
  'deepseek': 'deepseek-chat',
};

const query = reactive({
  code: '',
  name: '',
  date: '',
  marketType: 'A股',
  llmProvider: 'deepseek',
  llmModel: 'deepseek-chat',
  researchDepth: 3,
  analysts: ['market', 'social', 'news', 'fundamentals', 'quantitative']
});

// 监听提供商变化，自动更新模型
watch(() => query.llmProvider, (newProvider) => {
  if (newProvider && providerDefaultModels[newProvider]) {
    const defaultModel = providerDefaultModels[newProvider];
    // 只有当当前模型不匹配新提供商时才更新
    const currentModel = query.llmModel || '';
    const modelPrefixes: Record<string, string[]> = {
      'dashscope': ['qwen-', 'qwen'],
      'alibaba': ['qwen-', 'qwen'],
      'deepseek': ['deepseek-', 'deepseek']
    };
    const prefixes = modelPrefixes[newProvider] || [];
    const matches = prefixes.some(prefix => currentModel.toLowerCase().startsWith(prefix.toLowerCase()));
    if (!matches) {
      query.llmModel = defaultModel;
    }
  }
});

const loading = ref(false);
const saving = ref(false);
const error = ref('');
const analysisResult = ref<any>(null);
const activeTab = ref('');
const creatingProfile = ref(false);

// 超时处理相关变量
const timeRemaining = ref<number>(1800); // 默认30分钟（1800秒）
const timeoutInterval = ref<number | null>(null);
const cancelTokenSource = ref<any>(null);

// 研究深度选项（3级）
const depthOptions = [
  { value: 1, label: '快速 (1级)', desc: '快速分析，适合快速了解', icon: 'fa fa-bolt' },
  { value: 2, label: '标准 (2级)', desc: '标准分析，平衡速度与深度', icon: 'fa fa-chart-line' },
  { value: 3, label: '深度 (3级)', desc: '深度分析，全面深入研究', icon: 'fa fa-chart-bar' }
];

// 格式化剩余时间
const formatTimeRemaining = (seconds: number): string => {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}分${remainingSeconds}秒`;
};

// 开始倒计时
const startTimeoutCountdown = () => {
  // 重置倒计时为30分钟
  timeRemaining.value = 1800;
  
  // 清除之前的定时器
  if (timeoutInterval.value) {
    clearInterval(timeoutInterval.value);
  }
  
  // 创建新的定时器
  timeoutInterval.value = window.setInterval(() => {
    timeRemaining.value--;
    if (timeRemaining.value <= 0) {
      if (timeoutInterval.value) {
        clearInterval(timeoutInterval.value);
        timeoutInterval.value = null;
      }
    }
  }, 1000);
};

// 取消分析
const cancelAnalysis = () => {
  if (cancelTokenSource.value) {
    cancelTokenSource.value.cancel('用户取消了分析');
    cancelTokenSource.value = null;
  }
  
  // 清除定时器
  if (timeoutInterval.value) {
    clearInterval(timeoutInterval.value);
    timeoutInterval.value = null;
  }
  
  loading.value = false;
  error.value = '分析已取消';
  ElMessage.info('分析已取消');
};

// 加载已有的分析结果
const loadExistingAnalysis = async () => {
  if (!query.code) return;
  
  try {
    const params: any = {
      code: query.code
    };
    if (query.date) {
      params.date = query.date;
    }
    
    const res: any = await aiAnalysisHttp.get('/api/ai/analysis/existing', { params });
    
    if (res && res.status === 'success') {
      // 找到已有的分析结果，直接显示
      analysisResult.value = res;
      // 等待下一个 tick 后设置默认激活的标签页
      setTimeout(() => {
        const reportKeys = Object.keys(analysisReports.value);
        if (reportKeys.length > 0) {
          activeTab.value = reportKeys[0];
        }
      }, 100);
    }
    // 如果没有找到数据，不显示任何内容（不报错）
  } catch (err: any) {
    // 静默失败，不显示错误（因为可能确实没有数据）
  }
};

// 从路由参数初始化
onMounted(async () => {
  const params = route.query;
  
  // 单个股票分析参数
  if (params.code) {
    query.code = params.code as string;
  }
  if (params.name) {
    query.name = params.name as string;
  }
  if (params.date) {
    query.date = params.date as string;
  }
  
  // 如果有股票代码，尝试加载已有的分析结果
  if (query.code) {
    await loadExistingAnalysis();
  }
});

// 从分析结果创建档案并把分析结果存为档案数据
const createProfileFromAnalysis = async () => {
  if (!query.code) {
    ElMessage.warning('股票代码不能为空');
    return;
  }

  try {
    await ElMessageBox.confirm(
      `确定为 ${query.name || query.code} 创建档案并保存当前AI分析结果吗？`,
      '确认一键建档',
      { confirmButtonText: '确认', cancelButtonText: '取消', type: 'warning' }
    );
  } catch {
    return;
  }

  creatingProfile.value = true;
  try {
    const resp: any = await http.post('/api/company-profile', {
      code: query.code,
      name: query.name || '',
      background: true
    });

    if (!resp || resp.status !== 'success' || !resp.data) {
      ElMessage.error((resp && resp.message) || '创建档案失败');
      return;
    }

    const profileId = resp.data.id;

    // 保存AI分析结果到档案数据（后台标志）
    if (analysisResult.value) {
      try {
        const date = query.date || (analysisResult.value.date || new Date().toISOString().split('T')[0]);
        http.post('/api/company-profile/data', {
          code: query.code,
          profile_id: profileId,
          date,
          data_type: 'ai_analysis',
          data_category: 'AI分析',
          data_key: 'ai_result',
          data_value: analysisResult.value,
          data_source: 'ai',
          background: true
        });
      } catch (e) {
        // ignore
      }
    }

    ElMessage.success('一键建档已触发（后台执行），稍后可在公司档案中查看结果');
    router.push({ path: '/company-profile', query: { code: query.code } });
  } catch (e: any) {
    console.error('创建档案失败', e);
    ElMessage.error('一键建档失败: ' + (e?.message || '未知错误'));
  } finally {
    creatingProfile.value = false;
  }
};

// 解析原始的辩论状态对象
const parseDebateState = (debateState: any, type: 'investment' | 'risk'): any => {
  if (!debateState || typeof debateState !== 'object') {
    return null;
  }
  
  const result: any = {
    title: type === 'investment' ? '研究团队辩论' : '风险管理团队辩论',
    content: {}
  };
  
  if (type === 'investment') {
    // 处理研究团队辩论：bull_history, bear_history, judge_decision
    if (debateState.bull_history) {
      result.content.bull = formatDebateHistory(debateState.bull_history);
    }
    if (debateState.bear_history) {
      result.content.bear = formatDebateHistory(debateState.bear_history);
    }
    if (debateState.judge_decision) {
      result.content.judge = String(debateState.judge_decision);
    }
    // 兼容：如果有 current_response，也显示
    if (debateState.current_response && !result.content.judge) {
      result.content.judge = String(debateState.current_response);
    }
  } else {
    // 处理风险管理团队辩论：risky_history, safe_history, neutral_history, judge_decision
    if (debateState.risky_history) {
      result.content.risky = formatDebateHistory(debateState.risky_history);
    }
    if (debateState.safe_history) {
      result.content.safe = formatDebateHistory(debateState.safe_history);
    }
    if (debateState.neutral_history) {
      result.content.neutral = formatDebateHistory(debateState.neutral_history);
    }
    if (debateState.judge_decision) {
      result.content.judge = String(debateState.judge_decision);
    }
  }
  
  // 如果没有任何内容，返回 null
  if (Object.keys(result.content).length === 0) {
    return null;
  }
  
  return result;
};

// 格式化辩论历史（处理列表、字符串、对象等格式）
const formatDebateHistory = (history: any): string => {
  if (!history) return '';
  
  if (Array.isArray(history)) {
    // 如果是数组，合并所有内容
    return history.filter(item => item).map(item => String(item)).join('\n\n');
  } else if (typeof history === 'string') {
    return history;
  } else if (typeof history === 'object') {
    // 如果是对象，尝试提取有意义的内容
    if (history.content) return String(history.content);
    if (history.text) return String(history.text);
    if (history.message) return String(history.message);
    // 否则转换为 JSON
    return JSON.stringify(history, null, 2);
  }
  
  return String(history);
};

// 计算分析报告列表（使用新的结构化数据格式）
const analysisReports = computed(() => {
  if (!analysisResult.value || !analysisResult.value.state) {
    return {};
  }
  
  const state = analysisResult.value.state;
  const reports: Record<string, any> = {};
  
  // 1. 提取报告（reports）
  if (state.reports) {
    // 处理结构化的报告格式（包含 title, content, raw）
    for (const [key, report] of Object.entries(state.reports)) {
      if (report && typeof report === 'object' && 'content' in report) {
        // 如果是结构化格式，提取 content 或 raw
        const structuredReport = report as { content?: any; raw?: any; title?: string };
        reports[key] = structuredReport.content || structuredReport.raw || report;
      } else {
        // 如果是直接的内容，直接使用
        reports[key] = report;
      }
    }
  }
  
  // 2. 提取投资计划和决策分析（plans）
  if (state.plans) {
    // 优先提取统一的决策分析
    if (state.plans.decision_analysis) {
      reports.decision_analysis = state.plans.decision_analysis;
    }
    // 提取投资计划
    if (state.plans.investment_plan) {
      reports.investment_plan = state.plans.investment_plan;
    }
    // 兼容旧格式：如果有 final_decision，也作为决策分析
    if (state.plans.final_decision && !reports.decision_analysis) {
      reports.decision_analysis = state.plans.final_decision;
    }
  }
  
  // 3. 提取辩论内容（debates）- 优先使用已格式化的
  if (state.debates) {
    Object.assign(reports, state.debates);
  }
  
  // 4. 处理统一的决策分析（合并研究团队辩论、风险管理团队辩论和最终决策）
  if (state.decision_analysis && !reports.decision_analysis) {
    reports.decision_analysis = state.decision_analysis;
  }
  
  // 兼容旧格式：如果没有统一的决策分析，尝试从旧字段构建
  if (!reports.decision_analysis) {
    const parts: string[] = [];
    
    // 研究团队辩论
    if (state.investment_debate_state && !reports.investment_debate) {
      const parsed = parseDebateState(state.investment_debate_state, 'investment');
      if (parsed) {
        reports.investment_debate = parsed;
        // 构建研究团队辩论部分
        let debatePart = '## 研究团队辩论\n\n';
        if (parsed.bull) debatePart += `### 看涨观点\n\n${parsed.bull}\n\n`;
        if (parsed.bear) debatePart += `### 看跌观点\n\n${parsed.bear}\n\n`;
        if (parsed.judge) debatePart += `### 研究经理决策\n\n${parsed.judge}\n\n`;
        parts.push(debatePart);
      }
    }
    
    // 风险管理团队辩论
    if (state.risk_debate_state && !reports.risk_debate) {
      const parsed = parseDebateState(state.risk_debate_state, 'risk');
      if (parsed) {
        reports.risk_debate = parsed;
        // 构建风险管理团队辩论部分
        let riskPart = '## 风险管理团队辩论\n\n';
        if (parsed.risky) riskPart += `### 激进观点\n\n${parsed.risky}\n\n`;
        if (parsed.safe) riskPart += `### 保守观点\n\n${parsed.safe}\n\n`;
        if (parsed.neutral) riskPart += `### 中性观点\n\n${parsed.neutral}\n\n`;
        if (parsed.judge) riskPart += `### 风险经理决策\n\n${parsed.judge}\n\n`;
        parts.push(riskPart);
      }
    }
    
    // 最终决策
    if (state.final_trade_decision && !reports.final_decision) {
      reports.final_decision = state.final_trade_decision;
      parts.push(`## 最终投资决策\n\n${state.final_trade_decision}`);
    }
    
    if (parts.length > 0) {
      reports.decision_analysis = parts.join('\n\n');
    }
  }
  
  // 兼容旧格式：如果没有新格式，尝试从 raw_state 提取
  // 同时，即使有新格式，也要确保从 raw_state 中提取 fundamentals_report（如果 reports 中没有）
  if (state.raw_state) {
    const rawState = state.raw_state;
    
    // 提取各种报告（如果 reports 中没有，则从 raw_state 提取）
    if (rawState.market_report && !reports.market_report) {
      reports.market_report = rawState.market_report;
    }
    // 特别处理基本面分析报告：优先从 raw_state 提取，确保能显示
    if (rawState.fundamentals_report) {
      // 如果 reports 中已有，检查是否为空或无效
      const existingReport = reports.fundamentals_report;
      const isEmpty = !existingReport || 
                      (typeof existingReport === 'string' && existingReport.trim() === '') ||
                      (typeof existingReport === 'object' && (!existingReport.content || existingReport.content.trim() === ''));
      
      // 如果 reports 中没有或为空，使用 raw_state 中的
      if (!reports.fundamentals_report || isEmpty) {
      reports.fundamentals_report = rawState.fundamentals_report;
      }
    }
    // 特别处理量化分析报告：优先从 raw_state 提取，确保能显示
    if (rawState.quantitative_report) {
      // 如果 reports 中已有，检查是否为空或无效
      const existingReport = reports.quantitative_report;
      const isEmpty = !existingReport || 
                      (typeof existingReport === 'string' && existingReport.trim() === '') ||
                      (typeof existingReport === 'object' && (!existingReport.content || existingReport.content.trim() === ''));
      
      // 如果 reports 中没有或为空，使用 raw_state 中的
      if (!reports.quantitative_report || isEmpty) {
        reports.quantitative_report = rawState.quantitative_report;
      }
    }
    if (rawState.sentiment_report && !reports.sentiment_report) {
      reports.sentiment_report = rawState.sentiment_report;
    }
    if (rawState.news_report && !reports.news_report) {
      reports.news_report = rawState.news_report;
    }
    if (rawState.quantitative_report && !reports.quantitative_report) {
      reports.quantitative_report = rawState.quantitative_report;
    }
    if (rawState.risk_assessment && !reports.risk_assessment) {
      reports.risk_assessment = rawState.risk_assessment;
    }
    if (rawState.investment_plan && !reports.investment_plan) {
      reports.investment_plan = rawState.investment_plan;
    }
    
    // 处理统一的决策分析（优先使用新字段）
    if (rawState.decision_analysis && !reports.decision_analysis) {
      reports.decision_analysis = rawState.decision_analysis;
    }
    
    // 兼容旧格式：如果没有统一的决策分析，尝试从旧字段构建
    if (!reports.decision_analysis) {
      const parts: string[] = [];
      
      // 研究团队辩论
      if (rawState.investment_debate_state && !reports.investment_debate) {
        const parsed = parseDebateState(rawState.investment_debate_state, 'investment');
        if (parsed) {
          reports.investment_debate = parsed;
          let debatePart = '## 研究团队辩论\n\n';
          if (parsed.bull) debatePart += `### 看涨观点\n\n${parsed.bull}\n\n`;
          if (parsed.bear) debatePart += `### 看跌观点\n\n${parsed.bear}\n\n`;
          if (parsed.judge) debatePart += `### 研究经理决策\n\n${parsed.judge}\n\n`;
          parts.push(debatePart);
        }
      }
      
      // 风险管理团队辩论
      if (rawState.risk_debate_state && !reports.risk_debate) {
        const parsed = parseDebateState(rawState.risk_debate_state, 'risk');
        if (parsed) {
          reports.risk_debate = parsed;
          let riskPart = '## 风险管理团队辩论\n\n';
          if (parsed.risky) riskPart += `### 激进观点\n\n${parsed.risky}\n\n`;
          if (parsed.safe) riskPart += `### 保守观点\n\n${parsed.safe}\n\n`;
          if (parsed.neutral) riskPart += `### 中性观点\n\n${parsed.neutral}\n\n`;
          if (parsed.judge) riskPart += `### 风险经理决策\n\n${parsed.judge}\n\n`;
          parts.push(riskPart);
        }
      }
      
      // 最终决策
      if (rawState.final_trade_decision && !reports.final_decision) {
        reports.final_decision = rawState.final_trade_decision;
        parts.push(`## 最终投资决策\n\n${rawState.final_trade_decision}`);
      }
      
      if (parts.length > 0) {
        reports.decision_analysis = parts.join('\n\n');
      }
    }
  }
  
  
  return reports;
});

const getReportTitle = (key: string, report?: any): string => {
  // 如果报告有 title 字段，优先使用
  if (report && report.title) {
    return report.title;
  }
  
  // 否则使用默认标题映射
  const titles: Record<string, string> = {
    market_report: '📈 市场分析报告',
    fundamentals_report: '💰 基本面分析报告',
    quantitative_report: '🧮 量化分析报告',
    sentiment_report: '💭 市场情绪分析',
    news_report: '📰 新闻事件分析',
    risk_assessment: '⚠️ 风险评估报告',
    investment_plan: '📋 投资计划',
    decision_analysis: '🎯 决策分析'
  };
  return titles[key] || key;
};

const getActionClass = (action: string): string => {
  if (action === '买入') return 'action-buy';
  if (action === '卖出') return 'action-sell';
  return 'action-hold';
};

const getActionIcon = (action: string): string => {
  if (action === '买入') return 'fa fa-arrow-up';
  if (action === '卖出') return 'fa fa-arrow-down';
  return 'fa fa-pause';
};

const getMarketIcon = (market: string): string => {
  if (market === 'A股') return 'fa fa-cny';
  if (market === '港股') return 'fa fa-hkd';
  if (market === '美股') return 'fa fa-usd';
  return 'fa fa-globe';
};

const getMarketClass = (market: string): string => {
  if (market === 'A股') return 'a';
  if (market === '港股') return 'hk';
  if (market === '美股') return 'us';
  return '';
};


// 完整的 Markdown 渲染函数
const formatMarkdownSimple = (text: string | any): string => {
  // 处理 null、undefined 或空值
  if (!text && text !== 0) return '';
  
  // 确保是字符串类型
  if (typeof text !== 'string') {
    // 如果是对象，转换为 JSON
    if (typeof text === 'object') {
      text = JSON.stringify(text, null, 2);
    } else {
      // 其他类型转换为字符串
      text = String(text);
    }
  }
  
  let html = text;
  
  // 先处理代码块（```code``` 或 ```language\ncode\n```），避免被其他规则影响
  const codeBlockPlaceholder = '___CODE_BLOCK_PLACEHOLDER___';
  const codeBlocks: string[] = [];
  html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, (_match: string, lang: string | undefined, code: string) => {
    const language = lang || 'text';
    const placeholder = `${codeBlockPlaceholder}${codeBlocks.length}___`;
    codeBlocks.push(`<pre class="markdown-code-block"><code class="language-${language}">${escapeHtml(code.trim())}</code></pre>`);
    return placeholder;
  });
  
  // 行内代码（`code`），但要排除代码块中的内容
  html = html.replace(/`([^`\n]+)`/g, '<code class="markdown-inline-code">$1</code>');
  
  // 标题（支持 1-6 级）
  html = html.replace(/^###### (.*$)/gim, '<h6>$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5>$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
  
  // 粗体（**text** 或 __text__）
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
  
  // 斜体（*text* 或 _text_）
  html = html.replace(/\*(?!\*)(.*?)\*(?!\*)/g, '<em>$1</em>');
  html = html.replace(/_(?!_)(.*?)_(?!_)/g, '<em>$1</em>');
  
  // 删除线（~~text~~）
  html = html.replace(/~~(.*?)~~/g, '<del>$1</del>');
  
  // 链接（[text](url) 或 [text](url "title")）
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  
  // 图片（![alt](url)）
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" class="markdown-image" />');
  
  // 表格（先处理表格，避免被其他规则影响）
  const tableRegex = /(\|.+\|(?:\n\|[:\-\s\|]+\|)?(?:\n\|.+\|)+)/g;
  html = html.replace(tableRegex, (match: string) => {
    const lines = match.trim().split('\n').filter((line: string) => line.trim());
    if (lines.length < 2) return match;
    
    const header = lines[0];
    const separator = lines[1];
    const rows = lines.slice(2);
    
    if (!separator.includes('-') && !separator.includes(':')) return match;
    
    const headerCells = header.split('|').filter((cell: string) => cell.trim()).map((cell: string) => cell.trim());
    let tableHtml = '<table class="markdown-table"><thead><tr>';
    headerCells.forEach((cell: string) => {
      tableHtml += `<th>${cell}</th>`;
    });
    tableHtml += '</tr></thead><tbody>';
    
    rows.forEach((row: string) => {
      const cells = row.split('|').filter((cell: string) => cell.trim()).map((cell: string) => cell.trim());
      tableHtml += '<tr>';
      cells.forEach((cell: string) => {
        tableHtml += `<td>${cell}</td>`;
      });
      tableHtml += '</tr>';
    });
    
    tableHtml += '</tbody></table>';
    return tableHtml;
  });
  
  // 代码块（在列表之前处理，避免冲突）
  // 已经在上面处理过了
  
  // 引用（> text，支持多行）
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote class="markdown-quote">$1</blockquote>');
  
  // 水平线（--- 或 ***）
  html = html.replace(/^(\*{3,}|-{3,})$/gim, '<hr class="markdown-hr" />');
  
  // 无序列表（- 或 * 开头，支持嵌套）
  const processUnorderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^[\*\-\+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          inList = true;
        }
        listItems.push(`<li>${listMatch[1]}</li>`);
      } else {
        if (inList && listItems.length > 0) {
          result.push(`<ul class="markdown-list">${listItems.join('')}</ul>`);
          listItems = [];
          inList = false;
        }
        result.push(line);
      }
    });
    
    if (inList && listItems.length > 0) {
      result.push(`<ul class="markdown-list">${listItems.join('')}</ul>`);
    }
    
    return result.join('\n');
  };
  html = processUnorderedList(html);
  
  // 有序列表（数字. 开头）
  const processOrderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    
    lines.forEach((line: string) => {
      const listMatch = line.match(/^\d+\.\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          inList = true;
        }
        listItems.push(`<li>${listMatch[1]}</li>`);
      } else {
        if (inList && listItems.length > 0) {
          result.push(`<ol class="markdown-list">${listItems.join('')}</ol>`);
          listItems = [];
          inList = false;
        }
        result.push(line);
      }
    });
    
    if (inList && listItems.length > 0) {
      result.push(`<ol class="markdown-list">${listItems.join('')}</ol>`);
    }
    
    return result.join('\n');
  };
  html = processOrderedList(html);
  
  // 段落处理（两个换行分隔段落）
  // 先处理已存在的 HTML 标签，避免重复包装
  const lines = html.split('\n');
  let processedLines: string[] = [];
  let currentParagraph: string[] = [];
  
  lines.forEach((line: string, _index: number) => {
    const trimmed = line.trim();
    
    // 如果是空行，结束当前段落
    if (!trimmed) {
      if (currentParagraph.length > 0) {
        const paraText = currentParagraph.join(' ').trim();
        if (paraText && !paraText.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre)/)) {
          processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
        } else if (paraText) {
          processedLines.push(paraText);
        }
        currentParagraph = [];
      }
      return;
    }
    
    // 如果已经是 HTML 标签，直接添加
    if (trimmed.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre|code)/)) {
      if (currentParagraph.length > 0) {
        const paraText = currentParagraph.join(' ').trim();
        if (paraText) {
          processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
        }
        currentParagraph = [];
      }
      processedLines.push(trimmed);
      return;
    }
    
    // 否则添加到当前段落
    currentParagraph.push(trimmed);
  });
  
  // 处理最后一个段落
  if (currentParagraph.length > 0) {
    const paraText = currentParagraph.join(' ').trim();
    if (paraText && !paraText.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre)/)) {
      processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
    } else if (paraText) {
      processedLines.push(paraText);
    }
  }
  
  html = processedLines.join('\n');
  
  // 恢复代码块
  codeBlocks.forEach((codeBlock, index) => {
    html = html.replace(`${codeBlockPlaceholder}${index}___`, codeBlock);
  });
  
  return html;
};

// HTML 转义函数
const escapeHtml = (text: string): string => {
  const map: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#039;'
  };
  return text.replace(/[&<>"']/g, (m) => map[m]);
};

const formatMarkdown = (text: string | any): string => {
  if (!text) return '';
  
  // 如果是字符串，尝试解析 JSON（处理 JSON 字符串格式的辩论内容）
  if (typeof text === 'string') {
    // 尝试解析 JSON 字符串
    try {
      const parsed = JSON.parse(text);
      // 如果解析成功，递归处理解析后的对象
      if (typeof parsed === 'object' && parsed !== null) {
        return formatMarkdown(parsed);
      }
    } catch (e) {
      // 不是有效的 JSON，继续作为普通字符串处理
    }
  }
  
  // 处理新的结构化格式
  if (typeof text === 'object' && text !== null) {
    // 如果是新的结构化格式（包含 title, content, raw）
    // 但 content 是字符串，直接显示
    if (text.title && typeof text.content === 'string') {
      return formatMarkdownSimple(text.content);
    }
    
    // 处理辩论内容格式（content 是对象，包含 bull, bear, risky, safe, neutral, judge）
    if (text.content && typeof text.content === 'object') {
      const content = text.content;
      let result = '<div class="debate-content">';
      if (content.bull) result += `<div class="debate-section debate-bull"><h3 class="debate-title">📈 多头研究员观点</h3><div class="debate-text">${formatMarkdownSimple(content.bull)}</div></div>`;
      if (content.bear) result += `<div class="debate-section debate-bear"><h3 class="debate-title">📉 空头研究员观点</h3><div class="debate-text">${formatMarkdownSimple(content.bear)}</div></div>`;
      if (content.risky) result += `<div class="debate-section debate-risky"><h3 class="debate-title">🚀 激进分析师观点</h3><div class="debate-text">${formatMarkdownSimple(content.risky)}</div></div>`;
      if (content.safe) result += `<div class="debate-section debate-safe"><h3 class="debate-title">🛡️ 保守分析师观点</h3><div class="debate-text">${formatMarkdownSimple(content.safe)}</div></div>`;
      if (content.neutral) result += `<div class="debate-section debate-neutral"><h3 class="debate-title">⚖️ 中性分析师观点</h3><div class="debate-text">${formatMarkdownSimple(content.neutral)}</div></div>`;
      if (content.judge) result += `<div class="debate-section debate-judge"><h3 class="debate-title">🎯 最终决策</h3><div class="debate-text">${formatMarkdownSimple(content.judge)}</div></div>`;
      result += '</div>';
      return result || formatMarkdownSimple(JSON.stringify(text, null, 2));
    }
    
    // 处理旧的辩论状态格式（兼容）- 直接包含 bull, bear, risky, safe, neutral, judge
    if (text.bull || text.bear || text.risky || text.safe || text.neutral || text.judge) {
      let result = '<div class="debate-content">';
      if (text.bull) result += `<div class="debate-section debate-bull"><h3 class="debate-title">📈 多头研究员观点</h3><div class="debate-text">${formatMarkdownSimple(text.bull)}</div></div>`;
      if (text.bear) result += `<div class="debate-section debate-bear"><h3 class="debate-title">📉 空头研究员观点</h3><div class="debate-text">${formatMarkdownSimple(text.bear)}</div></div>`;
      if (text.risky) result += `<div class="debate-section debate-risky"><h3 class="debate-title">🚀 激进分析师观点</h3><div class="debate-text">${formatMarkdownSimple(text.risky)}</div></div>`;
      if (text.safe) result += `<div class="debate-section debate-safe"><h3 class="debate-title">🛡️ 保守分析师观点</h3><div class="debate-text">${formatMarkdownSimple(text.safe)}</div></div>`;
      if (text.neutral) result += `<div class="debate-section debate-neutral"><h3 class="debate-title">⚖️ 中性分析师观点</h3><div class="debate-text">${formatMarkdownSimple(text.neutral)}</div></div>`;
      if (text.judge) result += `<div class="debate-section debate-judge"><h3 class="debate-title">🎯 最终决策</h3><div class="debate-text">${formatMarkdownSimple(text.judge)}</div></div>`;
      result += '</div>';
      return result || formatMarkdownSimple(JSON.stringify(text, null, 2));
    }
    
    // 处理原始辩论状态格式（包含 bull_history, bear_history, risky_history, safe_history, neutral_history, judge_decision）
    // 这种情况应该已经被 parseDebateState 处理了，但为了兼容性，这里也处理一下
    if (text.bull_history || text.bear_history || text.risky_history || text.safe_history || text.neutral_history || text.judge_decision) {
      // 尝试解析为格式化后的结构
      const parsed = parseDebateState(text, text.risky_history !== undefined ? 'risk' : 'investment');
      if (parsed && parsed.content) {
        return formatMarkdown(parsed);
      }
    }
    
    // 其他对象类型，转换为 JSON（但格式化为代码块）
    const jsonStr = JSON.stringify(text, null, 2);
    return `<pre class="json-display"><code>${escapeHtml(jsonStr)}</code></pre>`;
  }
  
  if (typeof text !== 'string') {
    text = String(text);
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
  
  // 创建取消令牌
  cancelTokenSource.value = new AbortController();
  
  // 开始倒计时
  startTimeoutCountdown();
  
  // 判断是否是重新分析（已有分析结果）
  const isReanalysis = analysisResult.value && analysisResult.value.status === 'success';
  
  // 如果是重新分析，先清空结果
  if (isReanalysis) {
    analysisResult.value = null;
  }
  
  try {
    // 确保基本面分析始终包含在分析师列表中
    const analystsList = [...query.analysts];
    if (!analystsList.includes('fundamentals')) {
      analystsList.push('fundamentals');
    }
    
    const params: any = {
      code: query.code,
      market_type: query.marketType,
      llm_provider: query.llmProvider,
      llm_model: query.llmModel,
      research_depth: query.researchDepth,
      analysts: analystsList.join(',')
    };
    
    if (query.name) params.name = query.name;
    if (query.date) params.date = query.date;
    params.format = 'json';
    
    // 如果是重新分析，传递 use_cache=false 强制重新分析
    if (isReanalysis) {
      params.use_cache = 'false';
    }
    
    // 使用专用的 AI 分析 HTTP 客户端，超时时间更长（30 分钟）
    const res: any = await aiAnalysisHttp.get('/api/ai/analysis', { 
      params,
      signal: cancelTokenSource.value.signal
    });
    
    if (res && res.status === 'success') {
      analysisResult.value = res;
      ElMessage.success('分析完成');
      // 等待下一个 tick 后设置默认激活的标签页
      setTimeout(() => {
        const reportKeys = Object.keys(analysisReports.value);
        if (reportKeys.length > 0) {
          activeTab.value = reportKeys[0];
        }
      }, 100);
    } else {
      error.value = (res && res.message) || '分析失败';
      ElMessage.error(error.value);
    }
  } catch (err: any) {
    // 处理各种错误情况
    let errorMessage = '分析失败，请稍后重试';
    
    // 处理用户取消的情况
    if (err.name === 'AbortError') {
      // 取消操作已经在 cancelAnalysis 函数中处理了，这里不再重复处理
      return;
    } else if (err.response) {
      // 服务器返回了响应
      const errorData = err.response.data;
      if (errorData && typeof errorData === 'object') {
        errorMessage = errorData.message || errorData.error || errorMessage;
      } else if (typeof errorData === 'string') {
        errorMessage = errorData;
      }
    } else if (err.message) {
      // 网络错误或其他错误
      errorMessage = err.message;
      if (errorMessage.includes('timeout') || errorMessage.includes('Network Error')) {
        errorMessage = '请求超时（已设置 30 分钟超时）。如果分析时间较长，请稍后重试或降低研究深度';
      } else if (errorMessage.includes('ECONNABORTED')) {
        errorMessage = '请求超时。AI 分析可能需要较长时间，请稍后重试或降低研究深度';
      }
    }
    
    error.value = errorMessage;
    ElMessage.error(errorMessage);
    console.error('AI分析请求失败:', err);
  } finally {
    // 清除定时器
    if (timeoutInterval.value) {
      clearInterval(timeoutInterval.value);
      timeoutInterval.value = null;
    }
    
    // 清除取消令牌
    cancelTokenSource.value = null;
    
    loading.value = false;
  }
};

const analyzeStock = (code: string, name: string, date: string) => {
  query.code = code;
  query.name = name;
  query.date = date;
  // 自动开始分析
  setTimeout(() => {
    startAnalysis();
  }, 100);
};

const resetQuery = () => {
  query.code = '';
  query.name = '';
  query.date = '';
  query.marketType = 'A股';
  query.llmProvider = 'deepseek';
  query.llmModel = 'deepseek-chat';
  query.researchDepth = 3;
  query.analysts = ['market', 'social', 'news', 'fundamentals'];
  analysisResult.value = null;
  error.value = '';
  activeTab.value = '';
  ElMessage.success('已重置所有配置');
};

// 导出分析结果
const exportAnalysis = () => {
  if (!analysisResult.value || analysisResult.value.status !== 'success') {
    ElMessage.warning('没有可导出的分析结果');
    return;
  }
  
  try {
    // 构建导出内容
    const exportData = {
      stock: {
        code: query.code,
        name: query.name,
        date: query.date,
        marketType: query.marketType
      },
      analysis: {
        llmProvider: query.llmProvider,
        llmModel: query.llmModel,
        researchDepth: query.researchDepth,
        analysts: query.analysts,
        timestamp: new Date().toISOString()
      },
      decision: analysisResult.value.decision,
      reports: analysisReports.value
    };
    
    // 转换为 JSON 字符串
    const jsonContent = JSON.stringify(exportData, null, 2);
    
    // 创建 Blob 对象
    const blob = new Blob([jsonContent], { type: 'application/json;charset=utf-8' });
    
    // 创建下载链接
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    
    // 生成文件名
    const fileName = `AI分析_${query.code || 'stock'}_${query.date || new Date().toISOString().split('T')[0]}.json`;
    link.download = fileName;
    
    // 触发下载
    document.body.appendChild(link);
    link.click();
    
    // 清理
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    ElMessage.success('导出成功');
  } catch (error) {
    console.error('导出失败:', error);
    ElMessage.error('导出失败，请重试');
  }
};

const scrollToResults = () => {
  const element = document.getElementById('analysis-reports');
  if (element) {
    element.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
};

// 手动保存分析结果到数据库
const saveAnalysis = async () => {
  if (!analysisResult.value || analysisResult.value.status !== 'success') {
    ElMessage.warning('没有可保存的分析结果');
    return;
  }
  
  if (!query.code) {
    ElMessage.warning('缺少股票代码');
    return;
  }
  
  saving.value = true;
  try {
    const saveData = {
      code: query.code,
      name: query.name || '',
      date: query.date || '',
      market_type: query.marketType || 'A股',
      llm_provider: query.llmProvider || '',
      llm_model: query.llmModel || '',
      research_depth: query.researchDepth || 3,
      analysts: query.analysts || [],
      result: analysisResult.value
    };
    
    const response: any = await http.post('/api/ai/save', saveData);
    
    if (response && response.status === 'success') {
      ElMessage.success('分析结果已保存到数据库');
    } else {
      ElMessage.error((response && response.message) || '保存失败');
    }
  } catch (err: any) {
    console.error('保存失败:', err);
    const errorMessage = err?.response?.data?.message || err?.message || '保存失败，请重试';
    ElMessage.error(errorMessage);
  } finally {
    saving.value = false;
  }
};
</script>

<style scoped>
.ai-analysis-view {
  padding: 20px;
  min-height: 100vh;
}

/* 顶部横幅 */
.hero-banner {
  margin-bottom: 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
}

.hero-banner :deep(.el-card__body) {
  padding: 2rem;
}

.hero-content {
  text-align: center;
  color: #fff;
}

.banner-title {
  font-size: 2rem;
  font-weight: 700;
  margin: 0 0 0.5rem 0;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  font-family: 'Inter', sans-serif;
}

.banner-icon {
  font-size: 2rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  margin: 0;
  opacity: 0.9;
  color: rgba(255, 255, 255, 0.95);
  line-height: 1.6;
  font-weight: 400;
  font-family: 'Inter', sans-serif;
}

/* 配置卡片 */
.controls-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.controls-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 600;
  font-size: 1.1rem;
  color: #2c3e50;
  font-family: 'Inter', sans-serif;
  border-left: 4px solid #667eea;
  padding-left: 1rem;
  justify-content: space-between;
}

.card-header-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.card-header i {
  color: #667eea;
  font-size: 1.2rem;
}

.data-source-tag {
  margin-left: auto;
}

.query-form {
  margin-bottom: 1.5rem;
}

.query-form :deep(.el-form-item) {
  margin-bottom: 1.5rem;
}

.query-form :deep(.el-input__wrapper) {
  min-height: 44px;
  padding: 0 12px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.query-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px rgba(102, 126, 234, 0.3) inset;
}

.query-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2) inset;
}

.query-form :deep(.el-select) {
  min-height: 44px;
}

.query-form :deep(.el-select .el-input__wrapper) {
  cursor: pointer;
}

.query-form :deep(.el-date-editor) {
  min-height: 44px;
  width: 100%;
}

.query-form :deep(.el-date-editor .el-input__wrapper) {
  cursor: pointer;
}

/* 下拉选择器样式优化 */
.query-form :deep(.el-select) {
  min-height: 44px;
}

.query-form :deep(.el-select .el-input__wrapper) {
  cursor: pointer;
}

.query-form :deep(.el-select__selected-item) {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 500;
  color: #2c3e50;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 市场类型选择器选中值显示图标 */
.market-select :deep(.el-select__selected-item) {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.market-select :deep(.el-input__inner) {
  padding-left: 2.5rem !important;
}

.market-select :deep(.el-input__wrapper) {
  position: relative;
}

/* 市场类型选择器选中值显示图标 */
.market-select.market-a :deep(.el-input__wrapper::before),
.market-select.market-hk :deep(.el-input__wrapper::before),
.market-select.market-us :deep(.el-input__wrapper::before) {
  content: '';
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-family: 'Font Awesome 5 Free';
  font-weight: 900;
  font-size: 14px;
  color: #667eea;
  z-index: 1;
  pointer-events: none;
  display: block;
}

.market-select.market-a :deep(.el-input__wrapper::before) {
  content: '\f157'; /* fa-cny */
}

.market-select.market-hk :deep(.el-input__wrapper::before) {
  content: '\f155'; /* fa-hkd */
}

.market-select.market-us :deep(.el-input__wrapper::before) {
  content: '\f155'; /* fa-usd */
}

/* 下拉选项样式 */
.option-content {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.5rem 0;
}

.option-icon {
  color: #667eea;
  font-size: 1.1rem;
  width: 20px;
  text-align: center;
  flex-shrink: 0;
}

.option-desc {
  margin-left: auto;
  font-size: 0.85rem;
  color: #909399;
  font-weight: normal;
}

.query-form :deep(.el-select-dropdown__item) {
  padding: 12px 20px;
  min-height: 48px;
  transition: all 0.2s ease;
}

.query-form :deep(.el-select-dropdown__item:hover) {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
}

.query-form :deep(.el-select-dropdown__item.is-selected) {
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%);
  color: #667eea;
  font-weight: 600;
}

.query-form :deep(.el-select-dropdown__item.is-selected::after) {
  content: '✓';
  position: absolute;
  right: 20px;
  color: #667eea;
  font-weight: bold;
  font-size: 1.2rem;
}

.query-form :deep(.el-select-dropdown__item) {
  position: relative;
}

/* 选择器下拉箭头样式 */
.query-form :deep(.el-select .el-input__suffix) {
  color: #667eea;
  transition: transform 0.3s ease;
}

.query-form :deep(.el-select.is-focus .el-input__suffix) {
  transform: rotate(180deg);
}

/* 选择器占位符样式 */
.query-form :deep(.el-select .el-input__inner::placeholder) {
  color: #c0c4cc;
  font-size: 0.95rem;
}

/* 研究深度选择器选中值显示图标 */
.depth-select :deep(.el-input__wrapper) {
  position: relative;
}

.depth-select :deep(.el-input__wrapper::before) {
  content: '';
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-family: 'Font Awesome 5 Free';
  font-weight: 900;
  font-size: 14px;
  color: #667eea;
  z-index: 1;
  pointer-events: none;
  display: block;
}

.depth-select :deep(.el-input__inner) {
  padding-left: 2.5rem !important;
}

/* 根据选中的深度值显示不同图标 */
.depth-select.depth-1 :deep(.el-input__wrapper::before),
.depth-select[data-depth="1"] :deep(.el-input__wrapper::before) {
  content: '\f0e7'; /* fa-bolt */
}

.depth-select.depth-2 :deep(.el-input__wrapper::before),
.depth-select[data-depth="2"] :deep(.el-input__wrapper::before) {
  content: '\f201'; /* fa-chart-line */
}

.depth-select.depth-3 :deep(.el-input__wrapper::before),
.depth-select[data-depth="3"] :deep(.el-input__wrapper::before) {
  content: '\f080'; /* fa-chart-bar */
}

/* 确保选中值正确显示 */
.depth-select :deep(.el-select__selected-item) {
  font-weight: 500;
  color: #2c3e50;
}

.analyst-group {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  width: 100%;
}

.analyst-checkbox {
  min-width: 180px;
  min-height: 60px;
  padding: 1rem 1.5rem;
  border-radius: 12px;
  transition: all 0.3s ease;
  border: 2px solid rgba(102, 126, 234, 0.2);
  background: rgba(102, 126, 234, 0.05);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  position: relative;
}

.analyst-checkbox:hover {
  background: rgba(102, 126, 234, 0.15);
  border-color: rgba(102, 126, 234, 0.4);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.analyst-checkbox.is-checked {
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%);
  border-color: #667eea;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.analyst-checkbox i {
  margin-right: 0.5rem;
  color: #667eea;
  font-size: 1.2rem;
  margin-bottom: 0.25rem;
}

.analyst-checkbox span:first-of-type {
  font-weight: 600;
  color: #2c3e50;
  font-size: 1rem;
  margin-bottom: 0.25rem;
}

.analyst-desc {
  font-size: 0.85rem;
  color: #909399;
  font-weight: normal;
  margin:0 0.5rem;
}

.analyst-checkbox :deep(.el-checkbox__input) {
  position: absolute;
  top: 0.75rem;
  right: 0.75rem;
}

.analyst-checkbox :deep(.el-checkbox__label) {
  padding-left: 0;
  width: 100%;
}

.action-buttons-wrapper {
  width: 100%;
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  margin-top: 1rem;
}

.action-button {
  min-width: 160px;
  min-height: 48px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  border: none !important;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
  transition: all 0.3s ease;
  font-size: 1.1rem !important;
  font-weight: 600 !important;
  padding: 0.75rem 2rem !important;
  cursor: pointer;
}

.action-button:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4) !important;
}

.action-button:active {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
}

.action-button i {
  margin-right: 0.5rem;
  font-size: 1.2rem;
}

.primary-action {
  flex: 1;
  min-width: 200px;
}

.secondary-action {
  min-width: 120px;
  min-height: 48px;
  padding: 0.75rem 1.5rem !important;
  font-size: 1rem !important;
  transition: all 0.3s ease;
  cursor: pointer;
}

.secondary-action:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15) !important;
}

.secondary-action:active {
  transform: translateY(0);
}

.secondary-action i {
  margin-right: 0.5rem;
}

.summary-descriptions {
  margin-top: 1rem;
}

.empty-text {
  color: #909399;
  font-style: italic;
}

/* 空状态 */
.empty-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
}

.empty-icon {
  font-size: 4rem;
  color: #c0c4cc;
}

/* 加载状态 */
.loading-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3rem 2rem;
  text-align: center;
}

.loading-spinner {
  margin-bottom: 2rem;
  color: #667eea;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.7;
    transform: scale(1.1);
  }
}

.loading-content {
  max-width: 600px;
}

.loading-title {
  font-size: 1.5rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
}

.loading-title i {
  color: #667eea;
  font-size: 1.8rem;
}

.loading-hint {
  font-size: 1rem;
  color: #606266;
  margin-bottom: 1rem;
  line-height: 1.6;
}

.loading-tip {
  font-size: 0.9rem;
  color: #909399;
  margin-top: 1.5rem;
  padding: 1rem;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.loading-tip i {
  color: #f39c12;
}

.loading-timeout {
  font-size: 1rem;
  color: #e6a23c;
  margin-top: 1.5rem;
  padding: 1rem;
  background: rgba(230, 162, 60, 0.05);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  font-weight: 500;
}

.loading-timeout i {
  color: #e6a23c;
  font-size: 1.2rem;
}

.loading-actions {
  margin-top: 2rem;
  display: flex;
  justify-content: center;
}

.loading-actions .el-button {
  font-size: 1rem;
  padding: 0.75rem 2rem;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.loading-actions .el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 15px rgba(230, 162, 60, 0.4);
}

/* 错误状态 */
.error-alert {
  margin-bottom: 2rem;
  border-radius: 12px;
}

.error-content {
  line-height: 1.6;
}

.error-title {
  margin: 0 0 8px 0;
  font-weight: 500;
  font-size: 1rem;
}

.error-hint {
  margin: 0;
  font-size: 0.9rem;
  color: #909399;
}

/* 结果容器 */
.results-container {
  animation: fadeIn 0.5s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 投资决策卡片 */
.decision-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.decision-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
}

.decision-content {
  padding: 2rem;
}

.decision-action {
  text-align: center;
  padding: 3rem 2rem;
  margin-bottom: 2rem;
  border-radius: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  box-shadow: 0 8px 30px rgba(102, 126, 234, 0.3);
  position: relative;
  overflow: hidden;
  transition: all 0.3s ease;
}

.decision-action::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
  animation: shimmer 3s infinite;
}

@keyframes shimmer {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.decision-action.action-buy {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
  box-shadow: 0 8px 30px rgba(103, 194, 58, 0.3);
}

.decision-action.action-sell {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
  box-shadow: 0 8px 30px rgba(245, 108, 108, 0.3);
}

.decision-action.action-hold {
  background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
  box-shadow: 0 8px 30px rgba(230, 162, 60, 0.3);
}

.action-icon-wrapper {
  margin-bottom: 1rem;
}

.action-icon {
  font-size: 3rem;
  color: rgba(255, 255, 255, 0.9);
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
}

.action-label {
  display: block;
  color: rgba(255, 255, 255, 0.9);
  font-size: 1rem;
  margin-bottom: 0.5rem;
  font-weight: 500;
}

.action-value {
  display: block;
  color: #fff;
  font-size: 3rem;
  font-weight: bold;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  font-family: 'Inter', sans-serif;
}

.metrics-row {
  margin-top: 2rem;
}

.metric-item {
  text-align: center;
  padding: 2rem 1.5rem;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 12px;
  transition: all 0.3s ease;
  cursor: pointer;
  border: 2px solid transparent;
  min-height: 200px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
}

.metric-item:hover {
  background: rgba(102, 126, 234, 0.1);
  transform: translateY(-5px);
  border-color: rgba(102, 126, 234, 0.3);
  box-shadow: 0 8px 20px rgba(102, 126, 234, 0.15);
}

.metric-item:active {
  transform: translateY(-2px);
}

.metric-label {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin-bottom: 1rem;
  font-size: 0.9rem;
  color: #606266;
  font-weight: 500;
}

.metric-label i {
  color: #667eea;
}

.metric-value {
  margin-top: 1rem;
  font-size: 1.5rem;
  font-weight: bold;
  color: #667eea;
}

.metric-value-large {
  font-size: 2.5rem;
  font-weight: bold;
  color: #667eea;
  margin-top: 1rem;
}

.reasoning-section {
  margin-top: 2rem;
}

.reasoning-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 1.2rem;
  color: #2c3e50;
  margin-bottom: 1rem;
  font-weight: 600;
}

.reasoning-title i {
  color: #667eea;
}

.reasoning-content {
  padding: 1.5rem;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 12px;
  line-height: 1.8;
}

/* 报告卡片 */
.reports-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
}

.report-tabs {
  margin-top: 1rem;
}

.report-tabs :deep(.el-tabs__header) {
  margin-bottom: 1.5rem;
  border-bottom: 2px solid #e4e7ed;
}

.report-tabs :deep(.el-tabs__nav-wrap) {
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
  scrollbar-color: rgba(102, 126, 234, 0.3) transparent;
}

.report-tabs :deep(.el-tabs__nav-wrap::-webkit-scrollbar) {
  height: 6px;
}

.report-tabs :deep(.el-tabs__nav-wrap::-webkit-scrollbar-thumb) {
  background: rgba(102, 126, 234, 0.3);
  border-radius: 3px;
}

.report-tabs :deep(.el-tabs__item) {
  font-size: 1rem;
  padding: 0 2rem!important;
  min-height: 56px;
  height: 56px;
  line-height: 56px;
  border-radius: 12px 12px 0 0;
  transition: all 0.3s ease;
  margin-right: 0.5rem;
  cursor: pointer;
  min-width: 120px;
  text-align: center;
  position: relative;
  user-select: none;
  -webkit-tap-highlight-color: transparent;
}

.report-tabs :deep(.el-tabs__item:hover) {
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
  transform: translateY(-2px);
}

.report-tabs :deep(.el-tabs__item.is-active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff !important;
  border-color: #667eea;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  transform: translateY(-2px);
}

.report-tabs :deep(.el-tabs__item.is-active::after) {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.tab-label-content {
  display: inline-block;
  padding: 0.25rem 0;
  white-space: nowrap;
}

.report-badge {
  margin-left: 0.5rem;
}

.report-badge :deep(.el-badge__content) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: 2px solid #fff;
  font-weight: 600;
}

.action-buttons-section {
  display: flex;
  gap: 1rem;
  margin-top: 2rem;
  padding-top: 1.5rem;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  justify-content: center;
}

.save-btn {
  min-width: 150px;
}

.export-btn {
  margin-left: auto;
}

.report-content {
  padding: 2rem;
  line-height: 1.8;
  min-height: 300px;
  background: rgba(102, 126, 234, 0.02);
  border-radius: 12px;
}

.report-content :deep(h1) {
  font-size: 1.8rem;
  margin-top: 2rem;
  margin-bottom: 1rem;
  color: #2c3e50;
  border-bottom: 2px solid #667eea;
  padding-bottom: 0.5rem;
}

.report-content :deep(h2) {
  font-size: 1.5rem;
  margin-top: 1.5rem;
  margin-bottom: 1rem;
  color: #2c3e50;
}

.report-content :deep(h3) {
  font-size: 1.2rem;
  margin-top: 1.2rem;
  margin-bottom: 0.8rem;
  color: #606266;
}

.report-content :deep(p) {
  margin: 1rem 0;
  color: #606266;
}

.report-content :deep(ul),
.report-content :deep(ol) {
  margin: 1rem 0;
  padding-left: 2rem;
}

.report-content :deep(li) {
  margin: 0.5rem 0;
  color: #606266;
}

.report-content :deep(strong) {
  color: #2c3e50;
  font-weight: 600;
}

/* Markdown 样式 */
.report-content :deep(.markdown-paragraph),
.reasoning-content :deep(.markdown-paragraph) {
  margin: 1rem 0;
  line-height: 1.8;
  color: #606266;
}

.report-content :deep(.markdown-code-block),
.reasoning-content :deep(.markdown-code-block) {
  background: #f5f5f5;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  padding: 1rem;
  margin: 1.5rem 0;
  overflow-x: auto;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
  line-height: 1.6;
}

.report-content :deep(.markdown-code-block code),
.reasoning-content :deep(.markdown-code-block code) {
  background: transparent;
  padding: 0;
  color: #333;
}

.report-content :deep(.markdown-inline-code),
.reasoning-content :deep(.markdown-inline-code) {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9em;
  font-weight: 500;
}

.report-content :deep(.markdown-list),
.reasoning-content :deep(.markdown-list) {
  margin: 1rem 0;
  padding-left: 2rem;
}

.report-content :deep(.markdown-list li),
.reasoning-content :deep(.markdown-list li) {
  margin: 0.5rem 0;
  line-height: 1.8;
  color: #606266;
}

.report-content :deep(.markdown-quote),
.reasoning-content :deep(.markdown-quote) {
  border-left: 4px solid #667eea;
  padding: 0.5rem 1rem;
  margin: 1rem 0;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 4px;
  color: #606266;
  font-style: italic;
}

.report-content :deep(.markdown-hr),
.reasoning-content :deep(.markdown-hr) {
  border: none;
  border-top: 2px solid #e4e7ed;
  margin: 2rem 0;
}

.report-content :deep(.markdown-table),
.reasoning-content :deep(.markdown-table) {
  width: 100%;
  border-collapse: collapse;
  margin: 1.5rem 0;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  border-radius: 8px;
  overflow: hidden;
}

.report-content :deep(.markdown-table th),
.reasoning-content :deep(.markdown-table th) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  padding: 0.75rem 1rem;
  text-align: left;
  font-weight: 600;
  border-bottom: 2px solid rgba(255, 255, 255, 0.2);
}

.report-content :deep(.markdown-table td),
.reasoning-content :deep(.markdown-table td) {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #e4e7ed;
  color: #606266;
}

.report-content :deep(.markdown-table tr:last-child td),
.reasoning-content :deep(.markdown-table tr:last-child td) {
  border-bottom: none;
}

.report-content :deep(.markdown-table tr:hover),
.reasoning-content :deep(.markdown-table tr:hover) {
  background: rgba(102, 126, 234, 0.05);
}

.report-content :deep(.markdown-image),
.reasoning-content :deep(.markdown-image) {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  margin: 1rem 0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s ease;
}

.report-content :deep(.markdown-image:hover),
.reasoning-content :deep(.markdown-image:hover) {
  transform: scale(1.02);
}

.report-content :deep(a),
.reasoning-content :deep(a) {
  color: #667eea;
  text-decoration: none;
  border-bottom: 1px solid transparent;
  transition: all 0.3s ease;
}

.report-content :deep(a:hover),
.reasoning-content :deep(a:hover) {
  color: #764ba2;
  border-bottom-color: #764ba2;
}

.report-content :deep(del),
.reasoning-content :deep(del) {
  text-decoration: line-through;
  color: #909399;
  opacity: 0.7;
}

.report-content :deep(code) {
  background: rgba(102, 126, 234, 0.1);
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .ai-analysis-view {
    padding: 16px;
  }

  .banner-title {
    font-size: 1.6rem;
    flex-direction: column;
    gap: 0.5rem;
  }

  .banner-icon {
    font-size: 1.6rem;
  }

  .banner-subtitle {
    font-size: 0.9rem;
  }

  .action-value {
    font-size: 2rem;
  }

  .metric-value-large {
    font-size: 2rem;
  }

  .report-content {
    padding: 1rem;
  }

  .analyst-checkbox {
    min-width: 100%;
    min-height: 70px;
  }

  .action-buttons-wrapper {
    flex-direction: column;
  }

  .action-button,
  .secondary-action {
    width: 100%;
    min-width: 100%;
  }

  .report-tabs :deep(.el-tabs__item) {
    min-height: 60px;
    height: 60px;
    line-height: 60px;
    padding: 0 1.5rem;
    font-size: 0.9rem;
  }

  .metric-item {
    min-height: 180px;
    padding: 1.5rem 1rem;
  }

  .query-form :deep(.el-form-item) {
    margin-bottom: 1.25rem;
  }
}

/* 辩论内容样式 */
.debate-content {
  padding: 1rem 0;
}

.debate-section {
  margin-bottom: 2rem;
  padding: 1.5rem;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  border-left: 4px solid transparent;
}

.debate-section:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.debate-section.debate-bull {
  border-left-color: #67c23a;
  background: linear-gradient(to right, rgba(103, 194, 58, 0.05), #fff);
}

.debate-section.debate-bear {
  border-left-color: #f56c6c;
  background: linear-gradient(to right, rgba(245, 108, 108, 0.05), #fff);
}

.debate-section.debate-risky {
  border-left-color: #e6a23c;
  background: linear-gradient(to right, rgba(230, 162, 60, 0.05), #fff);
}

.debate-section.debate-safe {
  border-left-color: #409eff;
  background: linear-gradient(to right, rgba(64, 158, 255, 0.05), #fff);
}

.debate-section.debate-neutral {
  border-left-color: #909399;
  background: linear-gradient(to right, rgba(144, 147, 153, 0.05), #fff);
}

.debate-section.debate-judge {
  border-left-color: #667eea;
  background: linear-gradient(to right, rgba(102, 126, 234, 0.1), #fff);
  font-weight: 500;
}

.debate-title {
  margin: 0 0 1rem 0;
  padding-bottom: 0.75rem;
  border-bottom: 2px solid rgba(0, 0, 0, 0.08);
  font-size: 1.2rem;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.debate-bull .debate-title {
  color: #67c23a;
  border-bottom-color: rgba(103, 194, 58, 0.2);
}

.debate-bear .debate-title {
  color: #f56c6c;
  border-bottom-color: rgba(245, 108, 108, 0.2);
}

.debate-risky .debate-title {
  color: #e6a23c;
  border-bottom-color: rgba(230, 162, 60, 0.2);
}

.debate-safe .debate-title {
  color: #409eff;
  border-bottom-color: rgba(64, 158, 255, 0.2);
}

.debate-neutral .debate-title {
  color: #909399;
  border-bottom-color: rgba(144, 147, 153, 0.2);
}

.debate-judge .debate-title {
  color: #667eea;
  border-bottom-color: rgba(102, 126, 234, 0.3);
  font-size: 1.3rem;
}

.debate-text {
  line-height: 1.8;
  color: #606266;
  font-size: 0.95rem;
}

.debate-text :deep(p) {
  margin: 0.75rem 0;
}

.debate-text :deep(h1),
.debate-text :deep(h2),
.debate-text :deep(h3),
.debate-text :deep(h4),
.debate-text :deep(h5),
.debate-text :deep(h6) {
  margin-top: 1.5rem;
  margin-bottom: 0.75rem;
  font-weight: 600;
}

.debate-text :deep(ul),
.debate-text :deep(ol) {
  margin: 0.75rem 0;
  padding-left: 1.5rem;
}

.debate-text :deep(li) {
  margin: 0.5rem 0;
}

.debate-text :deep(strong) {
  color: #303133;
  font-weight: 600;
}

.debate-text :deep(code) {
  background: rgba(0, 0, 0, 0.05);
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
}

.debate-text :deep(blockquote) {
  border-left: 4px solid #667eea;
  padding: 0.75rem 1rem;
  margin: 1rem 0;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 4px;
  font-style: italic;
  color: #606266;
}

</style>


