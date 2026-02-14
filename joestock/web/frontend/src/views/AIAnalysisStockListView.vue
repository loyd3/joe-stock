<template>
  <!--
    AIAnalysisStockListView - AI分析记录列表视图

    用途：展示和管理AI分析记录，包括股票分析和市场分析
    功能：
    - 股票分析记录列表（股票代码、名称、最新决策、AI建议、分析次数）
    - 市场分析记录列表（市场类型、分析日期、LLM提供商、研究深度）
    - 搜索和筛选功能
    - 批量AI分析功能
    - 查看分析详情
    - 删除分析记录
  -->
  <div class="ai-analysis-stock-list-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-list banner-icon"></i>
          AI 分析记录
        </h1>
        <p class="banner-subtitle">
          查看所有 AI 分析记录（股票分析 & 市场分析）
        </p>
      </div>
    </el-card>

    <!-- 标签页切换 -->
    <el-card shadow="hover" class="tabs-card">
      <el-tabs v-model="activeTab" @tab-change="(name: string | number) => handleTabChange(String(name))">
        <el-tab-pane label="股票分析记录" name="stock">
          <template #label>
            <span>
              <i class="fa fa-line-chart"></i>
              股票分析记录
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane label="市场分析记录" name="market">
          <template #label>
            <span>
              <i class="fa fa-bar-chart"></i>
              市场分析记录
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 搜索和筛选 -->
    <el-card shadow="hover" class="search-card">
      <el-form :inline="true" class="search-form">
        <el-form-item :label="activeTab === 'stock' ? '搜索股票代码' : '搜索市场类型/日期'">
          <el-input
            v-model="searchCode"
            :placeholder="activeTab === 'stock' ? '输入股票代码搜索' : '输入市场类型或日期搜索'"
            clearable
            style="width: 300px"
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <i class="fa fa-search"></i>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item v-if="activeTab === 'market'" label="市场类型">
          <el-select
            v-model="marketTypeFilter"
            placeholder="全部"
            clearable
            style="width: 150px"
          >
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <i class="fa fa-search"></i> 搜索
          </el-button>
          <el-button @click="handleReset">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 股票列表 -->
    <el-card v-if="activeTab === 'stock'" shadow="hover" class="list-card">
      <template #header>
        <div class="card-header">
          <span>
            <i class="fa fa-list"></i>
            股票列表
            <el-tag type="info" style="margin-left: 10px">
              共 {{ total }} 只股票
            </el-tag>
          </span>
          <div class="header-actions">
            <el-button text size="small" @click="loadStockList">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-skeleton v-if="loading" :rows="10" animated />

      <el-empty
        v-else-if="stockList.length === 0"
        description="暂无 AI 分析记录"
      >
        <template #image>
          <i class="fa fa-inbox empty-icon"></i>
        </template>
      </el-empty>

      <div v-else class="stock-list">
        <el-table
          :data="stockList"
          stripe
          :style="{ width: '100%' }"
          @row-click="handleRowClick"
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="code" label="股票代码" fixed="left">
            <template #default="{ row }">
              <el-link type="primary" :underline="false" @click.stop="viewAnalysis(row)">
                {{ row.code }}
              </el-link>
            </template>
          </el-table-column>

          <el-table-column prop="name" label="股票名称">
            <template #default="{ row }">
              <span>{{ row.name || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="latest_action" label="最新决策" align="center" width="100">
            <template #default="{ row }">
              <el-tag
                :type="getActionTagType(row.latest_action) as any"
                size="small"
              >
                {{ row.latest_action || '-' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="latest_reasoning" label="AI建议" min-width="300" show-overflow-tooltip>
            <template #default="{ row }">
              <div v-if="row.latest_reasoning" class="ai-reasoning-cell">
                <el-tooltip
                  :content="row.latest_reasoning"
                  placement="top"
                  :disabled="row.latest_reasoning.length <= 50"
                >
                  <span class="reasoning-text">{{ row.latest_reasoning }}</span>
                </el-tooltip>
              </div>
              <span v-else class="no-reasoning">-</span>
            </template>
          </el-table-column>

          <el-table-column prop="analysis_count" label="分析次数" align="center" width="100">
            <template #default="{ row }">
              <el-tag type="info" size="small">
                {{ row.analysis_count }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="latest_date" label="最新分析日期" align="center">
            <template #default="{ row }">
              <span>{{ row.latest_date || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="latest_updated_at" label="最后更新时间" align="center">
            <template #default="{ row }">
              <span>{{ formatDateTime(row.latest_updated_at) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="操作" fixed="right" align="center">
            <template #default="{ row }">
              <div class="action-buttons">
                <el-button
                  type="primary"
                  size="small"
                  @click.stop="viewAnalysis(row)"
                >
                  查看分析
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  @click.stop="handleDelete(row, false)"
                >
                  删除
                </el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <div class="batch-actions">
          <el-tag type="info">已选 {{ selectedStocks.length }} 项</el-tag>
          <el-button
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

        <!-- 分页 -->
        <div v-if="total > 0" class="pagination-container">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50, 100]"
            :total="total"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="handleSizeChange"
            @current-change="handlePageChange"
          />
        </div>
      </div>
    </el-card>

    <el-dialog v-model="batchDialogVisible" title="批量AI分析" width="720px">
      <el-form label-width="100px">
        <el-form-item label="市场类型">
          <el-select v-model="batchForm.market_type" style="width: 200px">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM提供商">
          <el-select v-model="batchForm.llm_provider" style="width: 220px">
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="DashScope" value="dashscope" />
            <el-option label="Google" value="google" />
            <el-option label="Anthropic" value="anthropic" />
            <el-option label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM模型">
          <el-input v-model="batchForm.llm_model" placeholder="留空使用默认模型" style="width: 300px" />
        </el-form-item>
        <el-form-item label="研究深度">
          <el-select v-model="batchForm.research_depth" style="width: 220px">
            <el-option :value="1" label="快速 (1级)" />
            <el-option :value="2" label="标准 (2级)" />
            <el-option :value="3" label="深度 (3级)" />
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
              <el-tag v-if="row.decision?.action" :type="getActionTagType(row.decision.action) as any" size="small">
                {{ row.decision.action }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="信心度" width="120">
            <template #default="{ row }">
              <el-progress
                v-if="row.decision?.confidence !== undefined"
                :percentage="Math.round(row.decision.confidence * 100)"
                :color="getConfidenceColor(row.decision.confidence)"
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

  <!-- 市场分析列表 -->
  <el-card v-if="activeTab === 'market'" shadow="hover" class="list-card">
      <template #header>
        <div class="card-header">
          <span>
            <i class="fa fa-bar-chart"></i>
            市场分析记录
            <el-tag type="info" style="margin-left: 10px">
              共 {{ marketTotal }} 条记录
            </el-tag>
          </span>
          <div class="header-actions">
            <el-button text size="small" @click="loadMarketList">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-skeleton v-if="marketLoading" :rows="10" animated />

      <el-empty
        v-else-if="marketList.length === 0"
        description="暂无市场分析记录"
      >
        <template #image>
          <i class="fa fa-inbox empty-icon"></i>
        </template>
      </el-empty>

      <div v-else class="market-list">
        <el-table
          :data="marketList"
          stripe
          :style="{ width: '100%' }"
          @row-click="handleMarketRowClick"
          @expand-change="handleMarketExpand"
        >
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="market-expand">
                <div class="expand-header">
                  <div class="trend-badge" :class="getTrendClass(marketDetails[row.id]?.analysis?.trend)">
                    <i :class="getTrendIcon(marketDetails[row.id]?.analysis?.trend)"></i>
                    <span>趋势：{{ getTrendText(marketDetails[row.id]?.analysis?.trend) }}</span>
                  </div>
                  <el-tag v-if="marketDetails[row.id]?.analysis?.risk_assessment" type="warning" size="small">
                    风险：{{ getRiskText(marketDetails[row.id]?.analysis?.risk_assessment) }}
                  </el-tag>
                </div>
                <div v-if="marketDetails[row.id]" class="expand-content markdown-content" v-html="formatMarkdown(marketDetails[row.id]?.analysis?.summary || '')"></div>
                <div v-else class="expand-loading">
                  <el-skeleton :rows="3" animated />
                </div>
                <div v-if="marketDetails[row.id]?.analysis?.reports?.sentiment_report" class="expand-social">
                  <el-divider content-position="left">
                    <i class="fa fa-comments"></i> 社媒报告（雪球/股吧/微博/知乎）
                  </el-divider>
                  <div class="markdown-content" v-html="formatMarkdown(marketDetails[row.id].analysis.reports.sentiment_report)"></div>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="market_type" label="市场类型" fixed="left" width="120">
            <template #default="{ row }">
              <el-tag :type="getMarketTypeTagType(row.market_type) as any" size="small">
                {{ row.market_type }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="date" label="分析日期" align="center" width="120">
            <template #default="{ row }">
              <span>{{ row.date || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="llm_provider" label="LLM提供商" align="center" width="120">
            <template #default="{ row }">
              <el-tag type="info" size="small">
                {{ row.llm_provider || '-' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="llm_model" label="LLM模型" align="center" width="150">
            <template #default="{ row }">
              <span>{{ row.llm_model || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="research_depth" label="研究深度" align="center" width="100">
            <template #default="{ row }">
              <el-tag type="warning" size="small">
                {{ row.research_depth || '-' }}级
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="updated_at" label="最后更新时间" align="center" width="180">
            <template #default="{ row }">
              <span>{{ formatDateTime(row.updated_at) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="操作" fixed="right" align="center" width="200">
            <template #default="{ row }">
              <div class="action-buttons">
                <el-button
                  type="primary"
                  size="small"
                  @click.stop="viewMarketAnalysis(row)"
                >
                  查看分析
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  @click.stop="handleDeleteMarket(row)"
                >
                  删除
                </el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div v-if="marketTotal > 0" class="pagination-container">
          <el-pagination
            v-model:current-page="marketCurrentPage"
            v-model:page-size="marketPageSize"
            :page-sizes="[10, 20, 50, 100]"
            :total="marketTotal"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="handleMarketSizeChange"
            @current-change="handleMarketPageChange"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * AIAnalysisStockListView AI分析记录列表视图组件
 *
 * 功能说明：
 * 本组件用于展示和管理AI分析记录，支持股票分析和市场分析两种类型。
 *
 * 核心功能：
 * 1. 股票分析记录：
 *    - 展示股票代码、名称、最新决策、AI建议、分析次数
 *    - 支持搜索股票代码
 *    - 批量选择和分析
 *    - 分页展示
 *
 * 2. 市场分析记录：
 *    - 展示市场类型、分析日期、LLM提供商、研究深度
 *    - 支持搜索市场类型/日期
 *    - 展开查看详细分析
 *    - 分页展示
 *
 * 3. 批量AI分析：
 *    - 选择多个股票进行批量分析
 *    - 配置分析参数（市场类型、LLM提供商、研究深度、分析师）
 *    - 实时显示分析进度和结果
 *
 * 4. 记录管理：
 *    - 查看分析详情
 *    - 删除分析记录
 *
 * 数据流向：
 * 1. 组件挂载时加载股票分析列表
 * 2. 切换标签页时加载对应类型数据
 * 3. 搜索和筛选时重新加载数据
 * 4. 批量分析时逐个提交分析请求
 *
 * 依赖API：
 * - getAIAnalysisStockList: 获取股票分析列表
 * - getMarketAnalysisList: 获取市场分析列表
 * - deleteAIAnalysis: 删除股票分析
 * - deleteMarketAnalysis: 删除市场分析
 * - analyzeSingleStock: 单股票分析
 */

import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { 
  getAIAnalysisStockList, 
  deleteAIAnalysis, 
  type AIAnalysisStockItem,
  getMarketAnalysisList,
  deleteMarketAnalysis,
  type MarketAnalysisItem
} from '@/api/modules/aiAnalysis';
import { analyzeSingleStock, saveAIAnalysis } from '@/api/modules/aiAnalysis';
import { aiAnalysisHttp } from '@/api/http';

const router = useRouter();

// 标签页
const activeTab = ref('stock');

// 股票分析数据
const loading = ref(false);
const stockList = ref<AIAnalysisStockItem[]>([]);
const selectedStocks = ref<AIAnalysisStockItem[]>([]);
const total = ref(0);
const currentPage = ref(1);
const pageSize = ref(20);
const searchCode = ref('');

const batchDialogVisible = ref(false);
const batchForm = ref({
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

const handleSelectionChange = (rows: AIAnalysisStockItem[]) => {
  selectedStocks.value = rows;
};

const clearSelection = () => {
  selectedStocks.value = [];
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
    batchProgress.value.current += 1;
    try {
      const params: any = {
        code: item.code,
        name: item.name,
        market_type: batchForm.value.market_type,
        llm_provider: batchForm.value.llm_provider,
        llm_model: batchForm.value.llm_model || undefined,
        research_depth: String(batchForm.value.research_depth),
        analysts: batchForm.value.analysts.join(',')
      };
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
        const saveBody: any = {
          code: item.code,
          name: item.name,
          date: res?.date || new Date().toISOString().slice(0, 10),
          market_type: batchForm.value.market_type,
          llm_provider: batchForm.value.llm_provider,
          llm_model: batchForm.value.llm_model || undefined,
          research_depth: batchForm.value.research_depth,
          analysts: batchForm.value.analysts,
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
  loadStockList();
};

// 市场分析数据
const marketLoading = ref(false);
const marketList = ref<MarketAnalysisItem[]>([]);
const marketTotal = ref(0);
const marketCurrentPage = ref(1);
const marketPageSize = ref(20);
const marketTypeFilter = ref('');
const marketDetails = ref<Record<number, any>>({});

// 加载股票列表
const loadStockList = async () => {
  loading.value = true;
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value
    };
    
    if (searchCode.value) {
      params.search = searchCode.value;
    }

    const response = await getAIAnalysisStockList(params);
    
    if (response.status === 'success') {
      stockList.value = response.data.list;
      total.value = response.data.total;
    } else {
      ElMessage.error(response.message || '加载失败');
    }
  } catch (error: any) {
    console.error('加载股票列表失败:', error);
    ElMessage.error('加载股票列表失败: ' + (error.message || '未知错误'));
  } finally {
    loading.value = false;
  }
};

// 搜索
const handleStockSearch = () => {
  currentPage.value = 1;
  loadStockList();
};

// 重置
const handleStockReset = () => {
  searchCode.value = '';
  currentPage.value = 1;
  loadStockList();
};

// 分页变化
const handlePageChange = (page: number) => {
  currentPage.value = page;
  loadStockList();
};

const handleSizeChange = (size: number) => {
  pageSize.value = size;
  currentPage.value = 1;
  loadStockList();
};

// 行点击
const handleRowClick = (row: AIAnalysisStockItem) => {
  viewAnalysis(row);
};

// 查看分析
const viewAnalysis = (stock: AIAnalysisStockItem) => {
  router.push({
    path: '/ai-analysis',
    query: {
      code: stock.code,
      name: stock.name,
      date: stock.latest_date
    }
  });
};

// 格式化日期时间
const formatDateTime = (dateTime: string) => {
  if (!dateTime) return '-';
  try {
    const date = new Date(dateTime);
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return dateTime;
  }
};

// 获取决策标签类型
const getActionTagType = (action: string) => {
  const actionMap: Record<string, string> = {
    '买入': 'success',
    '持有': 'warning',
    '卖出': 'danger',
    '观望': 'info'
  };
  return actionMap[action] || 'info';
};



// 删除记录
const handleDelete = async (stock: AIAnalysisStockItem, deleteAll: boolean = false) => {
  try {
    const confirmMessage = deleteAll
      ? `确定要删除股票 ${stock.code} (${stock.name || '未知'}) 的所有 ${stock.analysis_count} 条分析记录吗？\n\n此操作不可恢复！`
      : `确定要删除股票 ${stock.code} (${stock.name || '未知'}) 在 ${stock.latest_date} 的分析记录吗？`;
    
    await ElMessageBox.confirm(
      confirmMessage,
      '确认删除',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false,
        center: true
      }
    );

    // 验证股票代码
    if (!stock.code) {
      ElMessage.error('股票代码不能为空');
      return;
    }

    // 执行删除
    const params: any = {
      code: stock.code,
      delete_all: deleteAll ? 'true' : 'false'
    };
    
    if (!deleteAll && stock.latest_date) {
      params.date = stock.latest_date;
    }

    const response = await deleteAIAnalysis(params);
    
    if (response.status === 'success') {
      ElMessage.success({
        message: response.message || '删除成功',
        type: 'success',
        duration: 2000
      });
      // 重新加载列表
      loadStockList();
    } else {
      ElMessage.error({
        message: response.message || '删除失败',
        duration: 3000
      });
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除失败:', error);
      ElMessage.error({
        message: '删除失败: ' + (error.message || '未知错误'),
        duration: 3000
      });
    }
  }
};


// 标签页切换
const handleTabChange = (tabName: string) => {
  if (tabName === 'stock') {
    loadStockList();
  } else if (tabName === 'market') {
    loadMarketList();
  }
};

// 加载市场分析列表
const loadMarketList = async () => {
  marketLoading.value = true;
  try {
    const params: any = {
      page: marketCurrentPage.value,
      page_size: marketPageSize.value
    };
    
    if (searchCode.value) {
      params.search = searchCode.value;
    }
    
    if (marketTypeFilter.value) {
      params.market_type = marketTypeFilter.value;
    }

    const response = await getMarketAnalysisList(params);
    
    if (response.status === 'success') {
      marketList.value = response.data.list;
      marketTotal.value = response.data.total;
    } else {
      ElMessage.error(response.message || '加载失败');
    }
  } catch (error: any) {
    console.error('加载市场分析列表失败:', error);
    ElMessage.error('加载市场分析列表失败: ' + (error.message || '未知错误'));
  } finally {
    marketLoading.value = false;
  }
};

// 市场分析搜索
const handleMarketSearch = () => {
  marketCurrentPage.value = 1;
  loadMarketList();
};

// 市场分析重置
const handleMarketReset = () => {
  searchCode.value = '';
  marketTypeFilter.value = '';
  marketCurrentPage.value = 1;
  loadMarketList();
};

// 市场分析分页变化
const handleMarketPageChange = (page: number) => {
  marketCurrentPage.value = page;
  loadMarketList();
};

const handleMarketSizeChange = (size: number) => {
  marketPageSize.value = size;
  marketCurrentPage.value = 1;
  loadMarketList();
};

// 市场分析行点击
const handleMarketRowClick = (row: MarketAnalysisItem) => {
  viewMarketAnalysis(row);
};

// 查看市场分析
const viewMarketAnalysis = (analysis: MarketAnalysisItem) => {
  router.push({
    path: '/ai-analysis/market-trend',
    query: {
      market_type: analysis.market_type,
      date: analysis.date
    }
  });
};

const handleMarketExpand = async (row: MarketAnalysisItem, expandedRows: any[]) => {
  const isExpanded = expandedRows.some((r: any) => r.id === row.id);
  if (isExpanded && !marketDetails.value[row.id]) {
    try {
      const res: any = await aiAnalysisHttp.get('/api/ai/market-trend/existing', {
        params: { market_type: row.market_type, date: row.date }
      });
      if (res && res.status === 'success') {
        marketDetails.value[row.id] = res.data;
      }
    } catch (e: any) {
    }
  }
};

// 删除市场分析记录
const handleDeleteMarket = async (analysis: MarketAnalysisItem) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除市场类型 ${analysis.market_type} 在 ${analysis.date} 的分析记录吗？\n\n此操作不可恢复！`,
      '确认删除',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        center: true
      }
    );

    const response = await deleteMarketAnalysis({
      id: analysis.id
    });
    
    if (response.status === 'success') {
      ElMessage.success({
        message: response.message || '删除成功',
        duration: 2000
      });
      loadMarketList();
    } else {
      ElMessage.error({
        message: response.message || '删除失败',
        duration: 3000
      });
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除失败:', error);
      ElMessage.error({
        message: '删除失败: ' + (error.message || '未知错误'),
        duration: 3000
      });
    }
  }
};

// 获取市场类型标签类型
const getMarketTypeTagType = (marketType: string) => {
  const typeMap: Record<string, string> = {
    'A股': 'success',
    '港股': 'warning',
    '美股': 'danger'
  };
  return typeMap[marketType] || 'info';
};

const getTrendClass = (trend: string | undefined) => {
  if (!trend) return 'trend-neutral';
  if (trend.includes('上涨') || trend.includes('bull')) return 'trend-up';
  if (trend.includes('下跌') || trend.includes('bear')) return 'trend-down';
  return 'trend-neutral';
};

const getTrendIcon = (trend: string | undefined) => {
  if (!trend) return 'fa fa-minus';
  if (trend.includes('上涨') || trend.includes('bull')) return 'fa fa-arrow-up';
  if (trend.includes('下跌') || trend.includes('bear')) return 'fa fa-arrow-down';
  return 'fa fa-arrows-h';
};

const getTrendText = (trend: string | undefined) => {
  if (!trend) return '震荡';
  if (trend.includes('上涨') || trend.includes('bull')) return '上涨';
  if (trend.includes('下跌') || trend.includes('bear')) return '下跌';
  return '震荡';
};

const getRiskText = (risk: string | undefined) => {
  if (!risk) return '-';
  const map: Record<string, string> = { '低': '低风险', '中': '中等风险', '高': '高风险' };
  return map[risk] || risk;
};

// 搜索和重置（根据当前标签页）
const handleSearch = () => {
  if (activeTab.value === 'stock') {
    handleStockSearch();
  } else {
    handleMarketSearch();
  }
};

const handleReset = () => {
  if (activeTab.value === 'stock') {
    handleStockReset();
  } else {
    handleMarketReset();
  }
};

// 初始化
onMounted(() => {
  loadStockList();
});

const escapeHtml = (str: string) => {
  const map: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return str.replace(/[&<>"']/g, (m) => map[m]);
};

const formatMarkdown = (text: string): string => {
  if (!text) return '';
  let html = escapeHtml(text);
  html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  html = html.replace(/^###### (.*$)/gim, '<h6>$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5>$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img alt="$1" src="$2">');
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  html = html.replace(/(^|[\s>])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  html = html.replace(/^---$/gim, '<hr>');
  html = html.replace(/^\*\*\*$/gim, '<hr>');
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote>$1</blockquote>');
  html = html.replace(/\n\n/g, '</p><p>');
  html = html.replace(/\n/g, '<br>');
  if (!html.startsWith('<')) {
    html = '<p>' + html + '</p>';
  }
  return html;
};
</script>

<style scoped lang="scss">
.ai-analysis-stock-list-view {
  padding: 20px;
  min-height: calc(100vh - 100px);
  background: #f5f7fa;

  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border: none;
    border-radius: 8px;
    overflow: hidden;

    :deep(.el-card__body) {
      padding: 30px 20px;
    }

    .hero-content {
      text-align: center;
      color: white;

      .banner-title {
        font-size: 32px;
        font-weight: bold;
        margin: 0 0 10px 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 15px;

        .banner-icon {
          font-size: 36px;
        }
      }

      .banner-subtitle {
        font-size: 16px;
        margin: 0;
        opacity: 0.9;
      }
    }
  }

  .tabs-card {
    margin-bottom: 20px;
    border-radius: 8px;

    :deep(.el-card__body) {
      padding: 0;
    }

    :deep(.el-tabs__header) {
      margin: 0;
      padding: 20px;
    }

    :deep(.el-tabs__item) {
      font-size: 16px;
      font-weight: 500;
    }
  }

  .search-card {
    margin-bottom: 20px;
    border-radius: 8px;

    :deep(.el-card__body) {
      padding: 20px;
    }

    .search-form {
      margin: 0;

      .el-form-item {
        margin-bottom: 0;
      }
    }
  }

  .list-card {
    border-radius: 8px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

    :deep(.el-card__header) {
      background: #fff;
      border-bottom: 1px solid #ebeef5;
      padding: 18px 20px;
    }

    :deep(.el-card__body) {
      padding: 20px;
    }

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 600;
      font-size: 16px;
      color: #303133;

      i {
        margin-right: 8px;
        color: #409eff;
      }

      .header-actions {
        display: flex;
        gap: 10px;
        align-items: center;
      }
    }

    .market-expand {
      padding: 1rem 1.25rem;
      background: rgba(102, 126, 234, 0.03);
      border-radius: 12px;
    }
    .expand-header {
      display: flex;
      align-items: center;
      gap: 1rem;
      margin-bottom: 0.75rem;
    }
    .trend-badge {
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      padding: 0.25rem 0.5rem;
      border-radius: 999px;
      font-size: 0.9rem;
      border: 1px solid #e4e7ed;
    }
    .trend-up { color: #67c23a; border-color: #c2e7b0; }
    .trend-down { color: #f56c6c; border-color: #fbc4c4; }
    .trend-neutral { color: #909399; border-color: #dcdfe6; }
    .markdown-content {
      line-height: 1.8;
      color: #606266;
    }
    .markdown-content :deep(h1),
    .markdown-content :deep(h2),
    .markdown-content :deep(h3) {
      color: #2c3e50;
    }
    .markdown-content :deep(a) {
      color: #667eea;
      text-decoration: none;
      border-bottom: 1px solid transparent;
    }
    .markdown-content :deep(a:hover) {
      border-bottom-color: #667eea;
    }

    .stock-list {
      .el-table {
        border-radius: 4px;
        overflow: hidden;

        :deep(.el-table__header) {
          background: #fafafa;
          
          th {
            background: #fafafa;
            color: #606266;
            font-weight: 600;
          }
        }

        :deep(.el-table__row) {
          cursor: pointer;
          transition: all 0.3s;

          &:hover {
            background-color: #f5f7fa;
            transform: translateY(-1px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
          }

          &.el-table__row--striped {
            background-color: #fafafa;
          }
        }

        :deep(.el-table__cell) {
          padding: 12px 0;
        }

        :deep(.el-link) {
          font-weight: 500;
          
          &:hover {
            text-decoration: underline;
          }
        }

        :deep(.el-progress) {
          .el-progress__text {
            font-size: 12px;
            color: #606266;
          }
        }

        .action-buttons {
          display: flex;
          gap: 8px;
          justify-content: center;
          align-items: center;
          flex-wrap: wrap;

          .el-button {
            margin: 0;
          }
        }
      }

      .pagination-container {
        margin-top: 20px;
        padding: 20px 0;
        display: flex;
        justify-content: center;
        background: #fff;
        border-radius: 4px;
      }
      .batch-actions {
        margin-top: 16px;
        display: flex;
        gap: 10px;
        align-items: center;
      }
    }
  }

  .empty-icon {
    font-size: 64px;
    color: #c0c4cc;
    margin-bottom: 20px;
  }

  // 响应式设计
  @media (max-width: 768px) {
    padding: 10px;

    .hero-banner {
      .hero-content {
        .banner-title {
          font-size: 24px;
          flex-direction: column;
          gap: 10px;

          .banner-icon {
            font-size: 28px;
          }
        }

        .banner-subtitle {
          font-size: 14px;
        }
      }
    }

    .search-card {
      :deep(.el-card__body) {
        padding: 15px;
      }

      .search-form {
        .el-form-item {
          width: 100%;
          margin-bottom: 10px;

          .el-form-item__content {
            width: 100%;

            .el-input {
              width: 100% !important;
            }
          }
        }
      }
    }

    .list-card {
      .stock-list {
        .el-table {
          font-size: 12px;

          :deep(.el-table__cell) {
            padding: 8px 0;
            
            .ai-reasoning-cell {
              .reasoning-text {
                color: #606266;
                line-height: 1.5;
                display: -webkit-box;
                -webkit-line-clamp: 2;
                -webkit-box-orient: vertical;
                overflow: hidden;
                text-overflow: ellipsis;
                word-break: break-word;
              }
            }
            
            .no-reasoning {
              color: #c0c4cc;
            }
          }
        }
      }
    }
  }
}
</style>

