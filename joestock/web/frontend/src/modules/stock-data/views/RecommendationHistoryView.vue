<template>
  <!--
    RecommendationHistoryView - 推荐记录视图
    
    用途：查看和管理历史股票推荐记录，支持筛选、排序、批量操作和AI分析
    功能：展示推荐记录列表、查看详情、批量AI分析、删除记录等
  -->
  <div class="recommendation-history-view">
    <!-- 顶部横幅：显示页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-history banner-icon"></i>
          推荐记录
        </h1>
        <p class="banner-subtitle">
          查看历史股票推荐记录和分析结果
        </p>
      </div>
    </el-card>

    <!-- 筛选条件 -->
    <el-card shadow="hover" class="filter-card">
      <el-form :model="filters" label-width="120px" inline>
        <el-form-item label="分析日期">
          <el-date-picker
            v-model="filters.date"
            type="date"
            placeholder="选择日期（留空显示全部）"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 200px"
            clearable
          />
        </el-form-item>
        <el-form-item label="推荐类型">
          <el-select
            v-model="filters.recommendation"
            placeholder="选择推荐类型"
            style="width: 150px"
            clearable
          >
            <el-option label="强烈买入" value="strong_buy" />
            <el-option label="买入" value="buy" />
            <el-option label="持有" value="hold" />
            <el-option label="卖出" value="sell" />
            <el-option label="强烈卖出" value="strong_sell" />
          </el-select>
        </el-form-item>
        <el-form-item label="风险等级">
          <el-select
            v-model="filters.riskLevel"
            placeholder="选择风险等级"
            style="width: 150px"
            clearable
          >
            <el-option label="低风险" value="low" />
            <el-option label="中等风险" value="medium" />
            <el-option label="高风险" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="false" label="AI建议">
          <el-select
            v-model="filters.aiDecisionAction"
            placeholder="选择AI建议动作"
            style="width: 150px"
            clearable
          >
            <el-option label="买入" value="买入" />
            <el-option label="持有" value="持有" />
            <el-option label="卖出" value="卖出" />
          </el-select>
        </el-form-item>
        <el-form-item label="显示数量">
          <el-input-number
            v-model="filters.limit"
            :min="10"
            :max="500"
            :step="10"
            style="width: 120px"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="loadRecommendations">
            <i class="fa fa-search"></i> 查询
          </el-button>
          <el-button @click="resetFilters">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
          <el-button 
            v-if="filters.date" 
            type="danger" 
            :disabled="!filters.date || loading"
            @click="handleBatchDeleteByDate"
          >
            <i class="fa fa-trash"></i> 删除该日期所有记录
          </el-button>
        </el-form-item>
      </el-form>
      
      <!-- 批量操作区域 -->
      <div v-if="recommendations.length > 0" class="batch-actions" style="margin-top: 16px; padding-top: 16px; border-top: 1px solid #EBEEF5;">
        <el-tag type="info">已选 {{ selectedStocks.length }} 项</el-tag>
        <el-button
          v-if="false"
          type="primary"
          :disabled="selectedStocks.length === 0"
          @click="openBatchDialog"
        >
          <i class="fa fa-rocket"></i> 批量AI分析
        </el-button>
        <el-button
          :disabled="selectedStocks.length === 0"
          @click="clearSelection"
        >
          清除选择
        </el-button>
      </div>
    </el-card>

    <!-- 统计信息 -->
    <el-row v-if="statistics" :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-value">{{ statistics.total || 0 }}</div>
            <div class="stat-label">总记录数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-value">{{ statistics.strongBuy || 0 }}</div>
            <div class="stat-label">强烈买入</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-value">{{ statistics.buy || 0 }}</div>
            <div class="stat-label">买入</div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-value">{{ statistics.avgScore ? statistics.avgScore.toFixed(1) : 0 }}</div>
            <div class="stat-label">平均评分</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 推荐记录表格 -->
    <el-card shadow="hover" class="table-card">
      <el-table
        ref="tableRef"
        v-loading="loading"
        :data="recommendations"
        stripe
        border
        style="width: 100%"
        :default-sort="{ prop: 'date', order: 'descending' }"
        @sort-change="handleSortChange"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="date" label="日期" width="120" sortable="custom" fixed="left">
          <template #default="{ row }">
            {{ formatDate(row.date) }}
          </template>
        </el-table-column>
        <el-table-column prop="code" label="代码" width="100" fixed="left">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click="viewStockDetail(row.code, row.name)">
              {{ row.code }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="120" fixed="left" />
        <el-table-column prop="total_score" label="总分" width="120" sortable="custom">
          <template #default="{ row }">
            <el-progress
              :percentage="formatPercentage((row.total_score / 120) * 100)"
              :color="getScoreColor(row.total_score)"
              :stroke-width="20"
              :format="() => row.total_score.toFixed(2)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="fundamental_score" label="基本面" width="100" sortable="custom">
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.fundamental_score, 30) }">
              {{ row.fundamental_score.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="technical_score" label="技术面" width="100" sortable="custom">
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.technical_score, 60) }">
              {{ row.technical_score.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="capital_score" label="资金面" width="100" sortable="custom">
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.capital_score, 15) }">
              {{ row.capital_score.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="market_score" label="市场" width="100" sortable="custom">
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.market_score, 15) }">
              {{ row.market_score.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="recommendation_cn" label="推荐" width="120">
          <template #default="{ row }">
            <el-tag :type="getRecommendationType(row.recommendation)" size="large">
              {{ row.recommendation_cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="risk_level_cn" label="风险" width="100">
          <template #default="{ row }">
            <el-tag :type="getRiskType(row.risk_level)" size="small">
              {{ row.risk_level_cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="false" prop="ai_reasoning" label="AI建议" min-width="300" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.ai_decision_action || row.ai_reasoning" class="ai-reasoning-cell">
              <div v-if="row.ai_decision_action" class="ai-decision-tag-wrapper">
                <el-tag :type="getAIDecisionType(row.ai_decision_action) as any" size="small" class="ai-decision-tag">
                  {{ formatAIDecision(row.ai_decision_action) }}
                </el-tag>
              </div>
              <div v-if="row.ai_reasoning" class="ai-reasoning-text-wrapper">
                <el-tooltip
                  :content="row.ai_reasoning"
                  placement="top"
                  :disabled="row.ai_reasoning.length <= 50"
                >
                  <span class="reasoning-text">{{ getAIReasoningSummary(row.ai_reasoning) }}</span>
                </el-tooltip>
              </div>
              <span v-if="!row.ai_decision_action && !row.ai_reasoning" class="no-reasoning">-</span>
            </div>
            <span v-else class="no-reasoning">-</span>
          </template>
        </el-table-column>

        <el-table-column prop="create_time" label="创建时间" width="180" sortable="custom">
          <template #default="{ row }">
            {{ formatDateTime(row.create_time) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="viewDetails(row)"
            >
              <i class="fa fa-eye"></i> 详情
            </el-button>
            <el-button
              type="success"
              size="small"
              @click="goToAIAnalysis(row.code, row.name)"
            >
              <i class="fa fa-chart-line"></i> 分析
            </el-button>
            <el-button
              type="danger"
              size="small"
              @click="handleDelete(row)"
            >
              <i class="fa fa-trash"></i> 删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="评分详情"
      width="80%"
      :close-on-click-modal="false"
      modal-append-to-body="true"
      :append-to-body="true"
      :lock-scroll="true"
    >
      <div v-if="selectedStock" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="股票代码">{{ selectedStock.code }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ selectedStock.name }}</el-descriptions-item>
          <el-descriptions-item label="分析日期">{{ formatDate(selectedStock.date) }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(selectedStock.create_time) }}</el-descriptions-item>
          <el-descriptions-item label="总分" :span="2">
            {{ selectedStock.total_score.toFixed(2) }} / 120
            <el-progress
              :percentage="formatPercentage((selectedStock.total_score / 112) * 100)"
              :color="getScoreColor(selectedStock.total_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="基本面评分">
            {{ selectedStock.fundamental_score.toFixed(2) }} / 30
            <el-progress
              :percentage="formatPercentage((selectedStock.fundamental_score / 30) * 100)"
              :color="getScoreColor(selectedStock.fundamental_score, 30)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="技术面评分">
            {{ selectedStock.technical_score.toFixed(2) }} / 55
            <el-progress
              :percentage="formatPercentage((selectedStock.technical_score / 55) * 100)"
              :color="getScoreColor(selectedStock.technical_score, 55)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="资金面评分">
            {{ selectedStock.capital_score.toFixed(2) }} / 15
            <el-progress
              :percentage="formatPercentage((selectedStock.capital_score / 15) * 100)"
              :color="getScoreColor(selectedStock.capital_score, 15)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="市场环境评分">
            {{ selectedStock.market_score.toFixed(2) }} / 15
            <el-progress
              :percentage="formatPercentage((selectedStock.market_score / 15) * 100)"
              :color="getScoreColor(selectedStock.market_score, 15)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="推荐等级">
            <el-tag :type="getRecommendationType(selectedStock.recommendation)" size="large">
              {{ selectedStock.recommendation_cn }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getRiskType(selectedStock.risk_level)" size="large">
              {{ selectedStock.risk_level_cn }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="推荐理由" :span="2">
            <div class="recommendation-reason">
              {{ selectedStock.recommendation_reason || '暂无推荐理由' }}
            </div>
          </el-descriptions-item>
          
          <!-- AI决策和分析 -->
          <el-descriptions-item v-if="selectedStock.ai_decision_action || selectedStock.ai_reasoning || selectedStock.ai_analysis" label="AI决策" :span="2">
            <div v-if="selectedStock.ai_decision_action" class="ai-decision-section">
              <el-tag :type="getAIDecisionType(selectedStock.ai_decision_action) as any" size="large">
                {{ formatAIDecision(selectedStock.ai_decision_action) }}
              </el-tag>
              <span v-if="selectedStock.ai_decision_confidence" class="ai-confidence">
                置信度: {{ (selectedStock.ai_decision_confidence * 100).toFixed(1) }}%
              </span>
            </div>
            <span v-else class="no-ai-data">-</span>
          </el-descriptions-item>
          
          <el-descriptions-item v-if="selectedStock.ai_reasoning" label="AI建议" :span="2">
            <div class="ai-reasoning-section">
              {{ selectedStock.ai_reasoning }}
            </div>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <!-- 批量AI分析对话框 -->
    <el-dialog
      v-model="batchDialogVisible"
      title="批量AI分析"
      width="720px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form label-width="100px">
        <el-form-item label="市场类型">
          <el-select v-model="batchForm.market_type" style="width: 200px">
            <el-option key="batch_a_stock" label="A股" value="A股" />
            <el-option key="batch_hk_stock" label="港股" value="港股" />
            <el-option key="batch_us_stock" label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM提供商">
          <el-select v-model="batchForm.llm_provider" style="width: 220px">
            <el-option key="batch_deepseek" label="DeepSeek" value="deepseek" />
            <el-option key="batch_dashscope" label="DashScope" value="dashscope" />
            <el-option key="batch_google" label="Google" value="google" />
            <el-option key="batch_anthropic" label="Anthropic" value="anthropic" />
            <el-option key="batch_openai" label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM模型">
          <el-input v-model="batchForm.llm_model" placeholder="留空使用默认模型" style="width: 300px" />
        </el-form-item>
        <el-form-item label="研究深度">
          <el-select v-model="batchForm.research_depth" style="width: 220px">
            <el-option key="batch_depth_1" :value="1" label="快速 (1级)" />
            <el-option key="batch_depth_2" :value="2" label="标准 (2级)" />
            <el-option key="batch_depth_3" :value="3" label="深度 (3级)" />
          </el-select>
        </el-form-item>
        <el-form-item label="分析师">
          <el-checkbox-group v-model="batchForm.analysts">
            <el-checkbox label="market">市场</el-checkbox>
            <el-checkbox label="social">社交</el-checkbox>
            <el-checkbox label="news">新闻</el-checkbox>
            <el-checkbox label="fundamentals">基本面</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>

      <div v-if="batchAnalysisLoading || batchResults.length > 0" class="batch-progress">
        <div class="progress-header">
          <el-tag type="info">进度 {{ batchProgress.current }}/{{ batchProgress.total }}</el-tag>
          <el-tag :type="batchErrorCount > 0 ? 'danger' : 'success'">
            成功 {{ batchSuccessCount }} | 失败 {{ batchErrorCount }}
          </el-tag>
        </div>
        <el-table :data="batchResults" size="small" style="width: 100%">
          <el-table-column prop="code" label="代码" width="90" />
          <el-table-column prop="name" label="名称" width="120" />
          <el-table-column label="建议" width="120">
            <template #default="{ row }">
              <el-tag v-if="row.decision?.action" :type="getAIDecisionTypeForBatch(row.decision.action) as any" size="small">
                {{ formatAIDecisionForBatch(row.decision.action) }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="信心度" width="120">
            <template #default="{ row }">
              <el-progress
                v-if="row.decision?.confidence !== undefined"
                :percentage="Math.round(row.decision.confidence * 100)"
                :color="getScoreColor(row.decision.confidence * 100)"
                :stroke-width="8"
              />
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
                {{ row.status === 'success' ? '成功' : '失败' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="message" label="说明" />
        </el-table>
      </div>

      <template #footer>
        <el-button :disabled="batchAnalysisLoading" @click="batchDialogVisible = false">关闭</el-button>
        <el-button type="primary" :loading="batchAnalysisLoading" :disabled="selectedStocks.length === 0" @click="startBatchAnalysis">
          开始分析
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
/**
 * RecommendationHistoryView 推荐记录视图组件
 *
 * 功能说明：
 * 本组件用于查看和管理历史股票推荐记录。支持多种筛选条件、排序、批量操作和AI分析功能。
 *
 * 核心功能：
 * 1. 推荐记录列表：展示历史推荐记录，支持分页和排序
 * 2. 筛选功能：支持按日期、推荐类型、风险等级、AI决策等条件筛选
 * 3. 批量操作：支持多选股票进行批量AI分析
 * 4. 详情查看：点击记录查看详细信息
 * 5. 删除功能：支持删除单条或批量删除推荐记录
 * 6. 统计分析：实时计算并展示推荐记录的统计数据
 *
 * 数据流向：
 * 1. 组件挂载时调用loadRecommendations获取推荐记录列表
 * 2. 用户修改筛选条件后重新加载数据
 * 3. 选择记录后可进行批量AI分析
 * 4. 分析结果实时更新到batchResults中展示
 *
 * 使用场景：
 * - 查看历史AI选股推荐结果
 * - 对历史推荐进行批量重新分析
 * - 管理和清理推荐记录
 *
 * 依赖API：
 * - getStockRecommendationHistory: 获取推荐历史列表
 * - deleteStockRecommendation: 删除推荐记录
 * - analyzeSingleStock: 单只股票AI分析
 * - saveAIAnalysis: 保存AI分析结果
 */

import { ref, reactive, onMounted, computed } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { getStockRecommendationHistory, deleteStockRecommendation } from '@/api/modules/stockData';
import { analyzeSingleStock, saveAIAnalysis } from '@/api/modules/aiAnalysis';
import { useRouter } from 'vue-router';

const router = useRouter();

// 数据状态
const loading = ref(false);
const recommendations = ref<any[]>([]);
const selectedStock = ref<any>(null);
const detailDialogVisible = ref(false);
const selectedStocks = ref<any[]>([]);
const tableRef = ref<any>(null);

// 筛选条件
const filters = reactive({
  date: null as string | null,
  recommendation: null as string | null,
  riskLevel: null as string | null,
  aiDecisionAction: null as string | null,
  limit: 50
});

// 统计信息
const statistics = computed(() => {
  if (!recommendations.value || recommendations.value.length === 0) {
    return null;
  }
  
  const stats = {
    total: recommendations.value.length,
    strongBuy: 0,
    buy: 0,
    hold: 0,
    sell: 0,
    strongSell: 0,
    avgScore: 0
  };
  
  let totalScore = 0;
  recommendations.value.forEach((rec: any) => {
    totalScore += rec.total_score || 0;
    switch (rec.recommendation) {
      case 'strong_buy':
        stats.strongBuy++;
        break;
      case 'buy':
        stats.buy++;
        break;
      case 'hold':
        stats.hold++;
        break;
      case 'sell':
        stats.sell++;
        break;
      case 'strong_sell':
        stats.strongSell++;
        break;
    }
  });
  
  stats.avgScore = totalScore / recommendations.value.length;
  
  return stats;
});

// 加载推荐记录
const loadRecommendations = async () => {
  loading.value = true;
  try {
    const params: any = {
      limit: filters.limit
    };
    
    if (filters.date) {
      params.date = filters.date;
    }
    if (filters.aiDecisionAction) {
      params.aiDecisionAction = filters.aiDecisionAction;
    }
    
    const response = await getStockRecommendationHistory(params);
    
    // http 拦截器已经返回了 response.data，所以这里 response 就是后端返回的 JSON 数据
    if (response && response.status === 'success') {
      const raw = response.data?.recommendations;
      let data = Array.isArray(raw) ? raw : [];
      
      // 前端过滤推荐类型和风险等级
      if (filters.recommendation) {
        data = data.filter((item: any) => item.recommendation === filters.recommendation);
      }
      
      if (filters.riskLevel) {
        data = data.filter((item: any) => item.risk_level === filters.riskLevel);
      }
      
      recommendations.value = data;
      
      if (data.length === 0) {
        ElMessage.info('未找到符合条件的推荐记录');
      }
    } else {
      ElMessage.error(response?.message || '获取推荐记录失败');
    }
  } catch (error: any) {
    console.error('加载推荐记录失败:', error);
    ElMessage.error('加载推荐记录失败: ' + (error.message || '未知错误'));
  } finally {
    loading.value = false;
  }
};

// 重置筛选条件
const resetFilters = () => {
  filters.date = null;
  filters.recommendation = null;
  filters.riskLevel = null;
  filters.aiDecisionAction = null;
  filters.limit = 50;
  loadRecommendations();
};

// 查看详情
const viewDetails = (row: any) => {
  selectedStock.value = row;
  detailDialogVisible.value = true;
};

// 查看股票详情
const viewStockDetail = (code: string, name: string) => {
  router.push({
    path: `/stock-data/detail/${code}`,
    query: { name }
  });
};

// 查看股票分析
const goToAIAnalysis = (code: string, name: string) => {
  // 在新标签页打开AI分析页面，并传递当前股票信息
  router.push({
    path: '/ai-analysis',
    query: {
      code: code,
      name: name
    }
  });
};

// 删除单条记录
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除股票 ${row.code} ${row.name} 在 ${row.date} 的推荐记录吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    );
    
    const response = await deleteStockRecommendation({
      date: row.date,
      code: row.code
    });
    
    if (response && response.status === 'success') {
      ElMessage.success(response.message || '删除成功');
      // 重新加载数据
      loadRecommendations();
    } else {
      ElMessage.error(response?.message || '删除失败');
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除推荐记录失败:', error);
      ElMessage.error('删除失败: ' + (error.message || '未知错误'));
    }
  }
};

// 批量删除（按日期删除所有记录）
const handleBatchDeleteByDate = async () => {
  if (!filters.date) {
    ElMessage.warning('请先选择日期');
    return;
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除日期 ${filters.date} 的所有推荐记录吗？此操作不可恢复！`,
      '确认批量删除',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false
      }
    );
    
    const response = await deleteStockRecommendation({
      date: filters.date
    });
    
    if (response && response.status === 'success') {
      ElMessage.success(response.message || `成功删除 ${response.deleted_count || 0} 条记录`);
      // 重新加载数据
      loadRecommendations();
    } else {
      ElMessage.error(response?.message || '删除失败');
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error);
      ElMessage.error('删除失败: ' + (error.message || '未知错误'));
    }
  }
};

// 排序变化
const handleSortChange = ({ prop, order }: any) => {
  if (!order) {
    return;
  }
  
  recommendations.value.sort((a: any, b: any) => {
    const aVal = a[prop];
    const bVal = b[prop];
    
    if (order === 'ascending') {
      return aVal > bVal ? 1 : -1;
    } else {
      return aVal < bVal ? 1 : -1;
    }
  });
};

// 格式化日期
const formatDate = (dateStr: string) => {
  if (!dateStr) return '-';
  return dateStr;
};

// 格式化日期时间
const formatDateTime = (dateTimeStr: string) => {
  if (!dateTimeStr) return '-';
  return dateTimeStr;
};

// 格式化百分比
const formatPercentage = (value: number): number => {
  return Math.round(value * 100) / 100;
};

// 获取评分颜色
const getScoreColor = (score: number, max: number = 100): string => {
  const percentage = (score / max) * 100;
  if (percentage >= 80) return '#67C23A';
  if (percentage >= 60) return '#E6A23C';
  if (percentage >= 40) return '#F56C6C';
  return '#909399';
};

// 获取推荐类型标签
const getRecommendationType = (recommendation: string): string => {
  const typeMap: Record<string, string> = {
    'strong_buy': 'success',
    'buy': 'success',
    'hold': 'info',
    'sell': 'warning',
    'strong_sell': 'danger'
  };
  return typeMap[recommendation] || 'info';
};

// 获取AI建议类型标签
const getAIDecisionType = (action?: string): string => {
  if (action === '买入') return 'success';
  if (action === '卖出') return 'danger';
  if (action === '持有') return 'info';
  return 'info';
};

// 格式化AI建议动作
const formatAIDecision = (action?: string): string => {
  return action || '无';
};

// 获取AI建议摘要（截断到50个字符）
const getAIReasoningSummary = (reasoning: string): string => {
  if (!reasoning) {
    return '-';
  }
  // 如果长度超过50，截断并添加省略号
  if (reasoning.length > 50) {
    return reasoning.substring(0, 50) + '...';
  }
  return reasoning;
};


// 获取风险类型标签
const getRiskType = (riskLevel: string): string => {
  const typeMap: Record<string, string> = {
    'low': 'success',
    'medium': 'warning',
    'high': 'danger'
  };
  return typeMap[riskLevel] || 'info';
};

// 批量AI分析
const batchDialogVisible = ref(false);
const batchForm = reactive({
  market_type: 'A股',
  llm_provider: 'deepseek',
  llm_model: '',
  research_depth: 2,
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[]
});
const batchAnalysisLoading = ref(false);
const batchResults = ref<any[]>([]);
const batchProgress = ref({ current: 0, total: 0 });
const batchSuccessCount = ref(0);
const batchErrorCount = ref(0);

const handleSelectionChange = (rows: any[]) => {
  selectedStocks.value = rows;
};

const clearSelection = () => {
  selectedStocks.value = [];
  // 清除表格选择
  if (tableRef.value) {
    tableRef.value.clearSelection();
  }
};

const openBatchDialog = () => {
  batchDialogVisible.value = true;
  batchResults.value = [];
  batchProgress.value = { current: 0, total: selectedStocks.value.length };
  batchSuccessCount.value = 0;
  batchErrorCount.value = 0;
};

const startBatchAnalysis = async () => {
  if (selectedStocks.value.length === 0) {
    ElMessage.warning('请先选择股票');
    return;
  }
  batchAnalysisLoading.value = true;
  batchResults.value = [];
  batchProgress.value = { current: 0, total: selectedStocks.value.length };
  batchSuccessCount.value = 0;
  batchErrorCount.value = 0;
  
  for (const item of selectedStocks.value) {
    // 先标记为分析中
    try {
      item.ai_analysis = {}; 
      const baseIdx = recommendations.value.findIndex(r => r.code === item.code && r.date === item.date);
      if (baseIdx !== -1) {
        recommendations.value[baseIdx].ai_analysis = item.ai_analysis;
      }
    } catch {}
    
    batchProgress.value.current += 1;
    
    try {
      const params: any = {
        code: item.code,
        name: item.name,
        market_type: batchForm.market_type,
        llm_provider: batchForm.llm_provider,
        llm_model: batchForm.llm_model || undefined,
        research_depth: String(batchForm.research_depth),
        analysts: batchForm.analysts.join(',')
      };
      
      // 如果有日期，使用推荐记录的日期
      if (item.date) {
        params.date = item.date;
      }
      
      const res: any = await analyzeSingleStock(params);
      
      if (res && res.status === 'success') {
        batchSuccessCount.value += 1;
        const decision = res.decision || {};
        batchResults.value.push({
          code: item.code,
          name: item.name,
          decision,
          status: 'success',
          message: ''
        });
        
        // 将分析结果写入列表
        try {
          item.ai_analysis = res;
          const baseIdx2 = recommendations.value.findIndex(r => r.code === item.code && r.date === item.date);
          if (baseIdx2 !== -1) {
            recommendations.value[baseIdx2].ai_analysis = res;
            // 更新AI建议字段
            if (decision.action) {
              recommendations.value[baseIdx2].ai_decision_action = decision.action;
            }
          }
        } catch {}
        
        // 保存分析结果到数据库
        const saveBody: any = {
          code: item.code,
          name: item.name,
          date: res?.date || item.date || new Date().toISOString().slice(0, 10),
          market_type: batchForm.market_type,
          llm_provider: batchForm.llm_provider,
          llm_model: batchForm.llm_model || undefined,
          research_depth: batchForm.research_depth,
          analysts: batchForm.analysts,
          result: res
        };
        saveAIAnalysis(saveBody).catch(() => {});
      } else {
        batchErrorCount.value += 1;
        batchResults.value.push({
          code: item.code,
          name: item.name,
          status: 'error',
          message: res?.message || '分析失败'
        });
      }
    } catch (e: any) {
      batchErrorCount.value += 1;
      batchResults.value.push({
        code: item.code,
        name: item.name,
        status: 'error',
        message: e?.message || '分析异常'
      });
    }
  }
  
  batchAnalysisLoading.value = false;
  ElMessage.success('批量分析已完成');
  // 重新加载推荐记录以更新AI分析结果
  loadRecommendations();
};

// 批量分析专用的AI决策格式化函数
const formatAIDecisionForBatch = (action: string) => {
  const actionMap: Record<string, string> = {
    'strong_buy': '强烈买入',
    'buy': '买入',
    'hold': '持有',
    'sell': '卖出',
    'strong_sell': '强烈卖出'
  };
  return actionMap[action] || action;
};

const getAIDecisionTypeForBatch = (action: string) => {
  const typeMap: Record<string, string> = {
    'strong_buy': 'success',
    'buy': 'success',
    'hold': 'info',
    'sell': 'warning',
    'strong_sell': 'danger'
  };
  return typeMap[action] || 'info';
};

// 初始化
onMounted(() => {
  loadRecommendations();
});
</script>

<style scoped lang="scss">
.recommendation-history-view {
  padding: 20px;
  
  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    
    .hero-content {
      text-align: center;
      color: white;
      
      .banner-title {
        font-size: 32px;
        font-weight: bold;
        margin: 0 0 10px 0;
        
        .banner-icon {
          margin-right: 10px;
        }
      }
      
      .banner-subtitle {
        font-size: 16px;
        margin: 0;
        opacity: 0.9;
      }
    }
  }
  
  .filter-card {
    margin-bottom: 20px;
  }
  
  .stats-row {
    margin-bottom: 20px;
    
    .stat-card {
      .stat-content {
        text-align: center;
        
        .stat-value {
          font-size: 32px;
          font-weight: bold;
          color: #409EFF;
          margin-bottom: 8px;
        }
        
        .stat-label {
          font-size: 14px;
          color: #666;
        }
      }
    }
  }
  
  .table-card {
    .el-table {
      font-size: 14px;
    }
  }
  
  .detail-content {
    padding: 20px 0;
    
    .recommendation-reason {
      padding: 12px;
      background-color: #f5f7fa;
      border-radius: 4px;
      line-height: 1.6;
      color: #606266;
      font-size: 14px;
      word-break: break-word;
      white-space: pre-wrap;
    }
  }
  
  .ai-reasoning-cell {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    
    .ai-decision-tag-wrapper {
      flex-shrink: 0;
    }
    
    .ai-reasoning-text-wrapper {
      flex: 1;
      min-width: 0;
      
      .reasoning-text {
        color: #606266;
        line-height: 1.5;
        word-break: break-word;
      }
    }
  }
  
  .no-reasoning {
    color: #c0c4cc;
  }
  
  .ai-decision-section {
    display: flex;
    align-items: center;
    gap: 12px;
    
    .ai-confidence {
      color: #909399;
      font-size: 12px;
    }
  }
  
  .ai-reasoning-section {
    padding: 12px;
    background-color: #f5f7fa;
    border-radius: 4px;
    line-height: 1.6;
    color: #606266;
    font-size: 14px;
    word-break: break-word;
    white-space: pre-wrap;
  }
  
  .no-ai-data {
    color: #c0c4cc;
  }
  
  .batch-actions {
    display: flex;
    align-items: center;
    gap: 12px;
    
    .el-tag {
      margin-right: 8px;
    }
  }
}

.batch-progress {
  margin-top: 20px;
  
  .progress-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    gap: 12px;
  }
}
</style>

