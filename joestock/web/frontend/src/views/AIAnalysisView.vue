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

    <!-- 模式选择 -->
    <el-card shadow="hover" class="mode-selector-card">
      <el-radio-group v-model="analysisMode" class="mode-selector" size="large">
        <el-radio-button label="single">
          <i class="fa fa-search"></i>
          <span>单个股票分析</span>
        </el-radio-button>
        <el-radio-button label="screening">
          <i class="fa fa-filter"></i>
          <span>策略筛选</span>
        </el-radio-button>
      </el-radio-group>
    </el-card>

    <!-- 单个股票分析配置 -->
    <el-card v-if="analysisMode === 'single'" shadow="hover" class="controls-card">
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
                <el-option label="Google AI" value="google">
                  <span class="option-content">
                    <i class="fa fa-google option-icon"></i>
                    <span>Google AI</span>
                  </span>
                </el-option>
                <el-option label="OpenAI" value="openai">
                  <span class="option-content">
                    <i class="fa fa-openai option-icon"></i>
                    <span>OpenAI</span>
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
          </el-checkbox-group>
        </el-form-item>
        
        <el-form-item class="action-buttons-wrapper">
          <el-button 
            type="primary" 
            :loading="loading" 
            @click="startAnalysis"
            class="action-button primary-action"
            size="large"
          >
            <i class="fa fa-rocket"></i> 
            <span>开始分析</span>
          </el-button>
          <el-button 
            @click="resetQuery" 
            size="large"
            class="secondary-action"
          >
            <i class="fa fa-refresh"></i> 
            <span>重置</span>
          </el-button>
          <el-button 
            @click="scrollToResults" 
            size="large"
            class="secondary-action"
            :disabled="!analysisResult || analysisResult.status !== 'success'"
            v-if="analysisResult && analysisResult.status === 'success'"
          >
            <i class="fa fa-arrow-down"></i> 
            <span>查看结果</span>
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

    <!-- 策略筛选配置 -->
    <el-card v-if="analysisMode === 'screening'" shadow="hover" class="controls-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-filter"></i>
          <span>策略筛选配置</span>
        </div>
      </template>
      
      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 20px"
      >
        <template #default>
          <span>请先到<strong>股票数据</strong>模块进行数据整合，然后将整合后的数据用于策略筛选</span>
        </template>
      </el-alert>

      <el-form label-width="120px" class="screening-form">
        <el-form-item label="整合数据">
          <el-input
            v-model="screeningDataJson"
            type="textarea"
            :rows="6"
            placeholder="请粘贴从数据整合页面导出的JSON数据，或从数据整合页面点击'发送给AI分析'按钮"
            class="data-input"
          />
          <div class="form-item-hint">
            <el-button
              type="primary"
              link
              @click="loadFromIntegration"
              style="padding: 0"
            >
              <i class="fa fa-link"></i>
              从数据整合页面获取数据
            </el-button>
          </div>
        </el-form-item>

        <el-form-item label="选择策略" required>
          <el-checkbox-group v-model="selectedStrategies" class="strategy-group">
            <el-row :gutter="20">
              <el-col :xs="24" :sm="12" :md="8" v-for="strategy in allStrategies" :key="strategy.name">
                <el-checkbox :label="strategy.name" class="strategy-checkbox">
                  <div class="strategy-content">
                    <i class="fa fa-check-square-o strategy-icon"></i>
                    <span class="strategy-name">{{ strategy.cn }}</span>
                  </div>
                </el-checkbox>
              </el-col>
            </el-row>
          </el-checkbox-group>
          <div class="form-item-hint">
            <el-button
              type="primary"
              link
              @click="selectAllStrategies"
              style="padding: 0; margin-right: 10px"
            >
              全选
            </el-button>
            <el-button
              type="primary"
              link
              @click="clearAllStrategies"
              style="padding: 0"
            >
              清空
            </el-button>
          </div>
        </el-form-item>

        <el-form-item label="分析日期">
          <el-date-picker
            v-model="screeningDate"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="可选，默认使用整合数据中的日期"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="AI分析">
          <el-switch
            v-model="enableAIAnalysis"
            active-text="对筛选结果进行AI分析"
            inactive-text="仅筛选"
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            :loading="screeningLoading"
            @click="startScreening"
            size="large"
            :disabled="!screeningDataJson || selectedStrategies.length === 0"
            class="action-button"
          >
            <i class="fa fa-filter"></i>
            <span>开始筛选</span>
          </el-button>
          <el-button
            @click="resetScreening"
            size="large"
            class="secondary-action"
          >
            <i class="fa fa-refresh"></i>
            <span>重置</span>
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 策略筛选结果 -->
    <el-card v-if="screeningResult && screeningResult.status === 'success'" shadow="hover" class="screening-results-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-list"></i>
          <span>筛选结果</span>
          <el-tag type="success" style="margin-left: 10px">
            匹配 {{ screeningResult.data.matchedStocks }} / {{ screeningResult.data.totalStocks }} 只股票
          </el-tag>
        </div>
      </template>

      <el-descriptions :column="4" border size="small" style="margin-bottom: 20px">
        <el-descriptions-item label="分析日期">
          {{ screeningResult.data.analysisDate }}
        </el-descriptions-item>
        <el-descriptions-item label="总股票数">
          {{ screeningResult.data.totalStocks }}
        </el-descriptions-item>
        <el-descriptions-item label="匹配股票数">
          <el-tag type="success">{{ screeningResult.data.matchedStocks }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="选中策略">
          {{ screeningResult.data.selectedStrategies.join('、') }}
        </el-descriptions-item>
      </el-descriptions>

      <el-table
        :data="screeningResult.data.results"
        border
        stripe
        max-height="600"
        style="width: 100%"
      >
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="code" label="代码" width="100" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="date" label="日期" width="120" />
        <el-table-column label="匹配策略" min-width="200">
          <template #default="{ row }">
            <el-tag
              v-for="strategy in row.matchedStrategies"
              :key="strategy.name"
              type="primary"
              style="margin-right: 5px; margin-bottom: 5px"
            >
              {{ strategy.cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="strategyCount" label="策略数" width="100" align="center">
          <template #default="{ row }">
            <el-tag type="success">{{ row.strategyCount }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="analyzeStock(row.code, row.name, row.date)"
            >
              <i class="fa fa-magic"></i>
              AI分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 空状态 -->
    <el-card shadow="never" v-if="!analysisResult && !loading && !error" class="empty-card">
      <el-empty description="请输入股票代码并点击开始分析">
        <template #image>
          <i class="fa fa-line-chart empty-icon"></i>
        </template>
      </el-empty>
    </el-card>

    <!-- 加载状态 -->
    <el-card shadow="hover" v-if="loading" class="loading-card">
      <el-skeleton :rows="10" animated />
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
            <el-col :xs="24" :sm="12" :md="6">
              <div class="metric-item">
                <div class="metric-label">
                  <i class="fa fa-check-circle"></i>
                  <span>置信度</span>
                </div>
                <el-progress
                  type="dashboard"
                  :percentage="Math.round(analysisResult.decision.confidence * 100)"
                  :color="getConfidenceColor(analysisResult.decision.confidence)"
                  :width="120"
                />
                <div class="metric-value">{{ Math.round(analysisResult.decision.confidence * 100) }}%</div>
              </div>
            </el-col>
            <el-col :xs="24" :sm="12" :md="6">
              <div class="metric-item">
                <div class="metric-label">
                  <i class="fa fa-exclamation-triangle"></i>
                  <span>风险评分</span>
                </div>
                <el-progress
                  type="dashboard"
                  :percentage="Math.round(analysisResult.decision.risk_score * 100)"
                  :color="getRiskColor(analysisResult.decision.risk_score)"
                  :width="120"
                />
                <div class="metric-value">{{ Math.round(analysisResult.decision.risk_score * 100) }}%</div>
              </div>
            </el-col>
            <el-col :xs="24" :sm="12" :md="6" v-if="analysisResult.decision.target_price">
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
          
          <div class="action-buttons-section">
            <el-button
              type="success"
              size="default"
              @click="saveAnalysis"
              :loading="saving"
              class="save-btn"
            >
              <i class="fa fa-save"></i> 保存到数据库
            </el-button>
            <el-button
              type="primary"
              size="default"
              @click="exportAnalysis"
              class="export-btn"
            >
              <i class="fa fa-download"></i> 导出文件
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- 分析报告标签页 -->
      <el-card shadow="hover" class="reports-card" v-if="Object.keys(analysisReports).length > 0" id="analysis-reports">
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
              @click="exportAnalysis"
              class="export-btn"
            >
              <i class="fa fa-download"></i> 导出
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
import { ElMessage } from 'element-plus';
import { computed, onMounted, reactive, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import http, { aiAnalysisHttp } from '@/api/http';
import { strategyScreening, getAllStrategies } from '@/api/modules/aiAnalysis';

const route = useRoute();

// 分析模式：single（单个股票分析）或 screening（策略筛选）
const analysisMode = ref<'single' | 'screening'>('single');

// 策略筛选相关
const allStrategies = getAllStrategies();
const selectedStrategies = ref<string[]>([]);
const screeningDataJson = ref('');
const screeningDate = ref('');
const enableAIAnalysis = ref(false);
const screeningLoading = ref(false);
const screeningResult = ref<any>(null);

// 提供商默认模型映射
const providerDefaultModels: Record<string, string> = {
  'dashscope': 'qwen-plus',
  'alibaba': 'qwen-plus',
  'deepseek': 'deepseek-chat',
  'openai': 'gpt-4',
  'anthropic': 'claude-3-opus-20240229',
  'google': 'gemini-pro',
};

const query = reactive({
  code: '',
  name: '',
  date: '',
  marketType: 'A股',
  llmProvider: 'deepseek',
  llmModel: 'deepseek-chat',
  researchDepth: 3,
  analysts: ['market', 'social', 'news', 'fundamentals']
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
      'deepseek': ['deepseek-', 'deepseek'],
      'openai': ['gpt-', 'gpt'],
      'anthropic': ['claude-', 'claude'],
      'google': ['gemini-', 'gemini'],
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

// 研究深度选项
const depthOptions = [
  { value: 1, label: '快速 (1级)', desc: '快速分析', icon: 'fa fa-bolt' },
  { value: 2, label: '基础 (2级)', desc: '基础分析', icon: 'fa fa-chart-line' },
  { value: 3, label: '标准 (3级)', desc: '标准分析', icon: 'fa fa-chart-bar' },
  { value: 4, label: '深度 (4级)', desc: '深度分析', icon: 'fa fa-chart-area' },
  { value: 5, label: '全面 (5级)', desc: '全面分析', icon: 'fa fa-chart-pie' }
];

// 从路由参数初始化
onMounted(() => {
  const params = route.query;
  
  // 检查是否从数据整合页面跳转过来
  if (params.integratedData) {
    analysisMode.value = 'screening';
    try {
      const data = JSON.parse(params.integratedData as string);
      screeningDataJson.value = JSON.stringify(data, null, 2);
      // 从数据中提取日期
      if (data.basicData && data.basicData.length > 0) {
        const dates = data.basicData.map((item: any) => item.date).filter(Boolean);
        if (dates.length > 0) {
          screeningDate.value = dates[0];
        }
      }
    } catch (e) {
      ElMessage.error('数据格式错误');
    }
  } else if (params.mode === 'screening') {
    analysisMode.value = 'screening';
  }
  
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
});

// 计算分析报告列表（使用新的结构化数据格式）
const analysisReports = computed(() => {
  if (!analysisResult.value || !analysisResult.value.state) {
    return {};
  }
  
  const state = analysisResult.value.state;
  const reports: Record<string, any> = {};
  
  // 1. 提取报告（reports）
  if (state.reports) {
    Object.assign(reports, state.reports);
  }
  
  // 2. 提取投资计划（plans）
  if (state.plans) {
    Object.assign(reports, state.plans);
  }
  
  // 3. 提取辩论内容（debates），但排除 investment_debate 和 risk_debate
  if (state.debates) {
    const filteredDebates: Record<string, any> = {};
    for (const [key, value] of Object.entries(state.debates)) {
      if (key !== 'investment_debate' && key !== 'risk_debate') {
        filteredDebates[key] = value;
      }
    }
    Object.assign(reports, filteredDebates);
  }
  
  // 兼容旧格式：如果没有新格式，尝试从 raw_state 提取
  if (Object.keys(reports).length === 0 && state.raw_state) {
    const rawState = state.raw_state;
    
    // 提取各种报告
    if (rawState.market_report) reports.market_report = rawState.market_report;
    if (rawState.fundamentals_report) reports.fundamentals_report = rawState.fundamentals_report;
    if (rawState.sentiment_report) reports.sentiment_report = rawState.sentiment_report;
    if (rawState.news_report) reports.news_report = rawState.news_report;
    if (rawState.risk_assessment) reports.risk_assessment = rawState.risk_assessment;
    if (rawState.investment_plan) reports.investment_plan = rawState.investment_plan;
    
    // 不处理 investment_debate_state 和 risk_debate_state（已移除）
    
    if (rawState.trader_investment_plan) reports.trader_plan = rawState.trader_investment_plan;
    if (rawState.final_trade_decision) reports.final_decision = rawState.final_trade_decision;
  }
  
  // 过滤掉 investment_debate 和 risk_debate
  const filteredReports: Record<string, any> = {};
  for (const [key, value] of Object.entries(reports)) {
    if (key !== 'investment_debate' && key !== 'risk_debate') {
      filteredReports[key] = value;
    }
  }
  
  return filteredReports;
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
  
  // 处理新的结构化格式
  if (typeof text === 'object' && text !== null) {
    // 如果是新的结构化格式（包含 title, content, raw）
    if (text.title && text.content !== undefined) {
      return formatMarkdownSimple(text.content);
    }
    
    // 处理辩论内容格式
    if (text.content && typeof text.content === 'object') {
      const content = text.content;
      let result = '';
      if (content.bull) result += `<h3>📈 多头研究员观点</h3>${formatMarkdownSimple(content.bull)}<br><br>`;
      if (content.bear) result += `<h3>📉 空头研究员观点</h3>${formatMarkdownSimple(content.bear)}<br><br>`;
      if (content.risky) result += `<h3>🚀 激进分析师观点</h3>${formatMarkdownSimple(content.risky)}<br><br>`;
      if (content.safe) result += `<h3>🛡️ 保守分析师观点</h3>${formatMarkdownSimple(content.safe)}<br><br>`;
      if (content.neutral) result += `<h3>⚖️ 中性分析师观点</h3>${formatMarkdownSimple(content.neutral)}<br><br>`;
      if (content.judge) result += `<h3>🎯 最终决策</h3>${formatMarkdownSimple(content.judge)}`;
      return result || formatMarkdownSimple(JSON.stringify(text, null, 2));
    }
    
    // 处理旧的辩论状态格式（兼容）
    if (text.bull || text.bear || text.risky || text.safe || text.neutral || text.judge) {
      let result = '';
      if (text.bull) result += `<h3>📈 多头研究员观点</h3>${formatMarkdownSimple(text.bull)}<br><br>`;
      if (text.bear) result += `<h3>📉 空头研究员观点</h3>${formatMarkdownSimple(text.bear)}<br><br>`;
      if (text.risky) result += `<h3>🚀 激进分析师观点</h3>${formatMarkdownSimple(text.risky)}<br><br>`;
      if (text.safe) result += `<h3>🛡️ 保守分析师观点</h3>${formatMarkdownSimple(text.safe)}<br><br>`;
      if (text.neutral) result += `<h3>⚖️ 中性分析师观点</h3>${formatMarkdownSimple(text.neutral)}<br><br>`;
      if (text.judge) result += `<h3>🎯 最终决策</h3>${formatMarkdownSimple(text.judge)}`;
      return result || formatMarkdownSimple(JSON.stringify(text, null, 2));
    }
    
    // 其他对象类型，转换为 JSON
    text = JSON.stringify(text, null, 2);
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
    
    // 使用专用的 AI 分析 HTTP 客户端，超时时间更长（10 分钟）
    const res: any = await aiAnalysisHttp.get('/api/ai/analysis', { params });
    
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
    
    if (err.response) {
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
        errorMessage = '请求超时（已设置 10 分钟超时）。如果分析时间较长，请稍后重试或降低研究深度';
      } else if (errorMessage.includes('ECONNABORTED')) {
        errorMessage = '请求超时。AI 分析可能需要较长时间，请稍后重试或降低研究深度';
      }
    }
    
    error.value = errorMessage;
    ElMessage.error(errorMessage);
    console.error('AI分析请求失败:', err);
  } finally {
    loading.value = false;
  }
};

// 策略筛选相关函数
const selectAllStrategies = () => {
  selectedStrategies.value = allStrategies.map(s => s.name);
};

const clearAllStrategies = () => {
  selectedStrategies.value = [];
};

const loadFromIntegration = () => {
  // 从路由参数中获取整合数据（如果从数据整合页面跳转过来）
  const params = route.query;
  if (params.integratedData) {
    try {
      const data = JSON.parse(params.integratedData as string);
      screeningDataJson.value = JSON.stringify(data, null, 2);
      ElMessage.success('已从数据整合页面加载数据');
    } catch (e) {
      ElMessage.error('数据格式错误，请重新整合数据');
    }
  } else {
    ElMessage.info('请先到数据整合页面进行数据整合，然后点击"发送给AI分析"按钮');
  }
};

const startScreening = async () => {
  if (!screeningDataJson.value) {
    ElMessage.warning('请先输入整合数据');
    return;
  }

  if (selectedStrategies.value.length === 0) {
    ElMessage.warning('请至少选择一个策略');
    return;
  }

  screeningLoading.value = true;
  screeningResult.value = null;

  try {
    // 解析JSON数据
    let integratedData;
    try {
      integratedData = JSON.parse(screeningDataJson.value);
    } catch (e) {
      throw new Error('整合数据格式错误，请检查JSON格式');
    }

    // 调用策略筛选API（获取策略信息和提示词）
    const result = await strategyScreening({
      data: integratedData,
      strategies: selectedStrategies.value,
      date: screeningDate.value || undefined,
      llmProvider: query.llmProvider,
      llmModel: query.llmModel,
      researchDepth: query.researchDepth
    });

    if (result.status === 'success') {
      // 如果启用了AI分析，调用AI分析接口
      if (enableAIAnalysis.value) {
        ElMessage.info('正在调用AI进行分析，请稍候...');
        // 这里可以调用AI分析，但目前先显示策略信息
        // TODO: 实现批量AI分析功能
        screeningResult.value = {
          status: 'success',
          data: {
            ...result.data,
            aiAnalysisNote: 'AI分析功能开发中，当前显示策略信息'
          }
        };
      } else {
        // 仅显示策略信息
        screeningResult.value = result;
      }
      
      ElMessage.success(`策略信息已准备完成！共 ${result.data.totalStocks} 只股票，参考策略: ${result.data.selectedStrategies.join('、')}`);
    } else {
      throw new Error(result.message || '策略筛选失败');
    }
  } catch (error: any) {
    ElMessage.error(error.message || '策略筛选失败');
    screeningResult.value = null;
  } finally {
    screeningLoading.value = false;
  }
};

const resetScreening = () => {
  selectedStrategies.value = [];
  screeningDataJson.value = '';
  screeningDate.value = '';
  enableAIAnalysis.value = false;
  screeningResult.value = null;
};

const analyzeStock = (code: string, name: string, date: string) => {
  // 切换到单个股票分析模式
  analysisMode.value = 'single';
  query.code = code;
  query.name = name;
  query.date = date;
  // 自动开始分析
  setTimeout(() => {
    startAnalysis();
  }, 100);
};

const analyzeStockWithStrategy = (code: string, name: string, date: string, strategyData: any) => {
  // 切换到单个股票分析模式，并携带策略信息
  analysisMode.value = 'single';
  query.code = code;
  query.name = name;
  query.date = date;
  
  // 将策略信息存储到本地，供AI分析时参考
  // 注意：这里需要在AI分析时能够访问策略信息
  // 可以通过路由参数或全局状态传递
  ElMessage.info(`将对 ${name}(${code}) 进行AI分析，参考策略: ${strategyData.selectedStrategies.join('、')}`);
  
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
  padding: 24px;
  min-height: 100vh;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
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

.depth-select.depth-4 :deep(.el-input__wrapper::before),
.depth-select[data-depth="4"] :deep(.el-input__wrapper::before) {
  content: '\f1fe'; /* fa-chart-area */
}

.depth-select.depth-5 :deep(.el-input__wrapper::before),
.depth-select[data-depth="5"] :deep(.el-input__wrapper::before) {
  content: '\f200'; /* fa-chart-pie */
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
  padding: 0 2rem;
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

/* 模式选择器样式 */
.mode-selector-card {
  margin-bottom: 24px;
}

.mode-selector {
  width: 100%;
  display: flex;
  justify-content: center;
  gap: 20px;
}

.mode-selector :deep(.el-radio-button) {
  flex: 1;
  max-width: 300px;
}

.mode-selector :deep(.el-radio-button__inner) {
  width: 100%;
  padding: 20px;
  font-size: 1rem;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

/* 策略筛选表单样式 */
.screening-form {
  padding: 20px 0;
}

.strategy-group {
  width: 100%;
}

.strategy-checkbox {
  width: 100%;
  margin-bottom: 10px;
}

.strategy-content {
  display: flex;
  align-items: center;
  gap: 8px;
}

.strategy-icon {
  color: #409eff;
}

.strategy-name {
  font-size: 0.95rem;
}

.form-item-hint {
  margin-top: 8px;
  font-size: 0.85rem;
  color: #909399;
}

.data-input {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
}

/* 筛选结果样式 */
.screening-results-card {
  margin-top: 24px;
}
</style>


