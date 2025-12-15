<template>
  <div class="stock-detail-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-info-circle banner-icon"></i>
          股票详情
        </h1>
        <p class="banner-subtitle">
          {{ stockInfo?.name || stockCode }} - 查看股票详细信息和技术指标
        </p>
      </div>
    </el-card>

    <!-- 操作按钮栏 -->
    <el-card shadow="hover" class="action-card">
      <div class="action-buttons">
        <el-button
          type="info"
          :disabled="!stockCode"
          @click="openBaiduGushitong"
        >
          <i class="fa fa-external-link"></i> 百度股市通
        </el-button>
        <el-button
          type="primary"
          :disabled="!stockCode"
          @click="goToAIAnalysis"
        >
          <i class="fa fa-magic"></i> AI分析
        </el-button>
        <el-button
          :type="isFavorite ? 'success' : 'warning'"
          :disabled="!stockCode"
          :loading="favoriteLoading"
          @click="toggleFavorite"
        >
          <i class="fa" :class="isFavorite ? 'fa-star' : 'fa-star-o'"></i>
          {{ isFavorite ? '已收藏' : '收藏' }}
        </el-button>
        <el-button
          type="primary"
          :disabled="!stockCode"
          :loading="refreshLoading"
          @click="refreshStockData"
        >
          <i class="fa fa-refresh"></i> 刷新数据
        </el-button>
        <el-button
          type="success"
          :disabled="!stockCode"
          :loading="creatingProfile"
          @click="oneClickCreateProfile"
        >
          <i class="fa fa-folder-open"></i> 一键建档
        </el-button>
        <!-- <el-button
          type="success"
          :disabled="!stockCode"
          :loading="savingData"
          @click="saveStockDetailData"
        >
          <i class="fa fa-save"></i> 保存数据
        </el-button> -->
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs">
        
        <el-tab-pane name="basic">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-database tab-icon"></i>
              <span>基本信息</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="indicators">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-line-chart tab-icon"></i>
              <span>技术指标/K线形态</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="ai-analysis">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-magic tab-icon"></i>
              <span>AI分析</span>
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 内容区域 -->
    <el-card shadow="hover" class="content-card">
      <!-- 基本信息 -->
      <div v-if="activeTab === 'basic'" class="tab-content">
        <el-skeleton v-if="loadingStates.basic" :rows="10" animated />
      <div v-else-if="stockInfo">
        <el-descriptions title="股票基本信息" :column="2" border>
          <el-descriptions-item label="股票代码">{{ stockInfo.code || stockCode }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ stockInfo.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前价格">
            <span :class="getPriceClass(stockInfo.new_price, stockInfo.pre_close_price)">
              {{ formatPrice(stockInfo.new_price) }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="涨跌幅">
            <span :class="getChangeRateClass(stockInfo.change_rate)">
              {{ formatChangeRate(stockInfo.change_rate) }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="涨跌额">
            <span :class="getChangeRateClass(stockInfo.change_rate)">
              {{ formatPrice(stockInfo.ups_downs) }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="成交量">{{ formatVolume(stockInfo.volume) }}</el-descriptions-item>
          <el-descriptions-item label="成交额">{{ formatAmount(stockInfo.deal_amount) }}</el-descriptions-item>
          <el-descriptions-item label="换手率">{{ formatPercent(stockInfo.turnoverrate) }}</el-descriptions-item>
          <el-descriptions-item label="振幅">{{ formatPercent(stockInfo.amplitude) }}</el-descriptions-item>
          <el-descriptions-item label="量比">{{ formatNumber(stockInfo.volume_ratio) }}</el-descriptions-item>
          <el-descriptions-item label="市盈率">{{ formatNumber(stockInfo.pe9 || stockInfo.pe) }}</el-descriptions-item>
          <el-descriptions-item label="市净率">{{ formatNumber(stockInfo.pbnewmrq || stockInfo.pb) }}</el-descriptions-item>
          <el-descriptions-item label="ROE">{{ formatPercent(stockInfo.roe_weight || stockInfo.roe) }}</el-descriptions-item>
          <el-descriptions-item label="行业">{{ stockInfo.industry || '-' }}</el-descriptions-item>
          <el-descriptions-item label="上市日期">{{ formatDate(stockInfo.listing_date) }}</el-descriptions-item>
          <el-descriptions-item label="数据日期">{{ formatDate(stockInfo.date) }}</el-descriptions-item>
        </el-descriptions>
        <el-divider />
        <el-card shadow="never" class="content-card">
          <template #header>
            <div class="chart-header">
              <span>最近一周基础数据</span>
            </div>
          </template>
          <el-table :data="basicSeries.slice(-7)" size="small" style="width: 100%">
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column prop="new_price" label="收盘" width="100">
              <template #default="scope">
                {{ formatPrice(scope.row?.new_price) }}
              </template>
            </el-table-column>
            <el-table-column prop="change_rate" label="涨跌幅" width="100">
              <template #default="scope">
                {{ formatChangeRate(scope.row?.change_rate) }}
              </template>
            </el-table-column>
            <el-table-column prop="volume" label="成交量" width="120">
              <template #default="scope">
                {{ formatVolume(scope.row?.volume) }}
              </template>
            </el-table-column>
            <el-table-column prop="deal_amount" label="成交额" width="140">
              <template #default="scope">
                {{ formatAmount(scope.row?.deal_amount) }}
              </template>
            </el-table-column>
            <el-table-column prop="turnoverrate" label="换手率" width="100">
              <template #default="scope">
                {{ formatPercent(scope.row?.turnoverrate) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>
      <el-empty v-else description="暂无数据" />
    </div>

    <!-- 技术指标/K线形态 -->
    <div v-else-if="activeTab === 'indicators'" class="tab-content">
        <el-card shadow="never" class="content-card" style="margin-bottom: 16px;">
          <template #header>
            <div class="chart-header">
              <span>最近一周K线</span>
            </div>
          </template>
          <el-table :data="klineData.slice(-7)" size="small" style="width: 100%">
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column prop="open" label="开盘" width="90">
              <template #default="scope">
                {{ formatPrice(scope.row?.open) }}
              </template>
            </el-table-column>
            <el-table-column prop="close" label="收盘" width="90">
              <template #default="scope">
                {{ formatPrice(scope.row?.close) }}
              </template>
            </el-table-column>
            <el-table-column prop="low" label="最低" width="90">
              <template #default="scope">
                {{ formatPrice(scope.row?.low) }}
              </template>
            </el-table-column>
            <el-table-column prop="high" label="最高" width="90">
              <template #default="scope">
                {{ formatPrice(scope.row?.high) }}
              </template>
            </el-table-column>
            <el-table-column prop="change_rate" label="涨跌幅" width="100">
              <template #default="scope">
                {{ formatChangeRate(scope.row?.change_rate) }}
              </template>
            </el-table-column>
            <el-table-column prop="volume" label="成交量" width="120">
              <template #default="scope">
                {{ formatVolume(scope.row?.volume) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
        <el-card shadow="never" class="content-card" style="margin-bottom: 16px;">
          <template #header>
            <div class="chart-header">
              <span>最近一周指标</span>
            </div>
          </template>
          <el-table :data="indicatorsSeries.slice(-7)" size="small" style="width: 100%">
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column prop="close" label="收盘" width="90">
              <template #default="scope">
                {{ formatPrice(scope.row?.close) }}
              </template>
            </el-table-column>
            <el-table-column prop="macd" label="MACD" width="100">
              <template #default="scope">
                {{ formatNumber(scope.row?.macd) }}
              </template>
            </el-table-column>
            <el-table-column prop="kdjk" label="KDJ-K" width="100">
              <template #default="scope">
                {{ formatNumber(scope.row?.kdjk) }}
              </template>
            </el-table-column>
            <el-table-column prop="rsi" label="RSI" width="100">
              <template #default="scope">
                {{ formatNumber(scope.row?.rsi) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
        <IndicatorsView 
          :code="stockCode" 
          :name="stockInfo?.name" 
          :date="stockInfo?.date"
          :source="'db'" 
        />
      </div>

      <!-- AI分析 -->
      <div v-else-if="activeTab === 'ai-analysis'" class="tab-content">
        <el-skeleton v-if="loadingStates.ai" :rows="10" animated />
        <div v-else-if="aiAnalysisData" class="ai-analysis-content">
          <el-descriptions title="AI分析结果" :column="1" border>
            <el-descriptions-item label="投资建议">
              <el-tag :type="(getActionTagType(aiAnalysisData.decision?.action) as any)" size="large">
                {{ getActionText(aiAnalysisData.decision?.action) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="置信度">
              <el-progress
                :percentage="Math.round((aiAnalysisData.decision?.confidence || 0) * 100)"
                :color="getConfidenceColor(aiAnalysisData.decision?.confidence)"
                :stroke-width="20"
              />
            </el-descriptions-item>
            <el-descriptions-item label="风险评分">
              <span>{{ formatNumber(aiAnalysisData.decision?.risk_score) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="分析理由" :span="2">
              <div class="reasoning-text markdown-content" v-html="formatReasoning(aiAnalysisData.decision?.reasoning)"></div>
            </el-descriptions-item>
            <el-descriptions-item v-if="aiAnalysisData.state?.fundamentals_report" label="基本面分析报告" :span="2">
              <div class="report-text markdown-content" v-html="formatReasoning(aiAnalysisData.state.fundamentals_report)"></div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <el-empty v-else description="暂无AI分析数据，点击上方'AI分析'按钮开始分析" />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch, reactive } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import IndicatorsView from '@/views/IndicatorsView.vue';
import http, { aiAnalysisHttp } from '@/api/http';

const route = useRoute();
const router = useRouter();
const activeTab = ref('basic');
const loading = ref(false);
const indicatorsLoading = ref(false);
const aiAnalysisLoading = ref(false);
const favoriteLoading = ref(false);
const refreshLoading = ref(false);
const stockInfo = ref<any>(null);
const indicatorsData = ref<any>(null);
const aiAnalysisData = ref<any>(null);
const klineData = ref<any[]>([]);
const basicSeries = ref<any[]>([]);
const indicatorsSeries = ref<any[]>([]);
const isFavorite = ref(false);
const savingData = ref(false);
const creatingProfile = ref(false);

// 数据缓存（避免重复请求）
const dataCache = ref<Map<string, { data: any; timestamp: number }>>(new Map());
const CACHE_DURATION = 5 * 60 * 1000; // 5分钟缓存

// 加载状态管理
const loadingStates = reactive({
  basic: false,
  indicators: false,
  kline: false,
  ai: false
});

const stockCode = computed(() => {
  return (route.params.code as string) || (route.query.code as string) || '';
});

// 统一的响应数据提取函数
const extractRow = (resp: any): any => {
      if (!resp) return null;
      // axios interceptor returns resp.data already, so resp is the body
      if (resp.status === 'success') {
        // common structure: { status: 'success', data: { rows: [...] } }
        if (resp.data && Array.isArray(resp.data.rows)) {
          return resp.data.rows.length > 0 ? resp.data.rows[0] : null;
        }
        // older: { status: 'success', data: [...] }
        if (Array.isArray(resp.data)) {
          return resp.data.length > 0 ? resp.data[0] : null;
        }
        // our live helper returns { status:'success', data: { ... }, tableName:... }
        if (resp.data && Array.isArray(resp.data)) {
          return resp.data.length > 0 ? resp.data[0] : null;
        }
      }
      // sometimes backend returns plain array directly
      if (Array.isArray(resp)) {
        return resp.length > 0 ? resp[0] : null;
      }
      // fallback null
      return null;
    };

// 带重试的请求函数
const requestWithRetry = async <T>(
  requestFn: () => Promise<T>,
  maxRetries: number = 2,
  retryDelay: number = 500
): Promise<T | null> => {
  for (let i = 0; i <= maxRetries; i++) {
    try {
      return await requestFn();
    } catch (error: any) {
      if (i === maxRetries) {
        console.error(`请求失败，已重试${maxRetries}次:`, error);
        return null;
      }
      await new Promise(resolve => setTimeout(resolve, retryDelay * (i + 1)));
    }
  }
  return null;
};

// 检查缓存
const getCachedData = (key: string): any => {
  const cached = dataCache.value.get(key);
  if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
    return cached.data;
  }
  return null;
};

// 设置缓存
const setCachedData = (key: string, data: any): void => {
  dataCache.value.set(key, { data, timestamp: Date.now() });
};

// 加载股票基本信息（优化版）
const loadStockInfo = async (useCache: boolean = true) => {
  if (!stockCode.value) {
    ElMessage.error('股票代码不能为空');
    return;
  }

  const cacheKey = `stock_info_${stockCode.value}`;
  
  // 检查缓存
  if (useCache) {
    const cached = getCachedData(cacheKey);
    if (cached) {
      stockInfo.value = cached;
      return;
    }
  }

  loadingStates.basic = true;
  try {
    // 使用后端封装的接口获取股票基本信息
    const response = await requestWithRetry(async () => {
      return await http.get('/api/stock-detail/save', {
        params: {
          code: stockCode.value,
          type: 'basic',
          source: 'live'  // 优先尝试实时数据
          }
        });
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success' && (response as any).data && (response as any).data.basicInfo) {
      stockInfo.value = (response as any).data.basicInfo;
      setCachedData(cacheKey, stockInfo.value);
    } else {
      ElMessage.warning('未找到股票信息');
    }
  } catch (error: any) {
    console.error('加载股票信息失败:', error);
    ElMessage.error('加载股票信息失败: ' + (error.message || '未知错误'));
  } finally {
    loadingStates.basic = false;
  }
};

// 加载已存在的 AI 分析（优化版）
const loadExistingAIAnalysis = async (useCache: boolean = true) => {
  if (!stockCode.value) return;
  
  const cacheKey = `ai_analysis_${stockCode.value}_${stockInfo.value?.date || ''}`;
  
  // 检查缓存
  if (useCache) {
    const cached = getCachedData(cacheKey);
    if (cached) {
      aiAnalysisData.value = cached;
      return;
    }
  }

  loadingStates.ai = true;
  try {
    const params: any = { code: stockCode.value };
    // 如果有日期，传递日期参数；如果没有，后端会使用今天的日期
    // 但为了获取最新的分析结果，也可以不传日期，让后端返回最新的
    if (stockInfo.value?.date) {
      params.date = stockInfo.value.date;
    }
    // 如果不传日期，后端会使用今天的日期，但数据库中可能没有今天的数据
    // 所以最好还是传递日期，或者让后端返回最新的分析结果（按日期倒序）

    const resp: any = await requestWithRetry(async () => {
      return await aiAnalysisHttp.get('/api/ai/analysis/existing', { params });
    });

    // 注意：后端返回的格式是 { status: 'success', decision: {...}, state: {...}, ... }
    // 不是嵌套在 data 字段中，所以直接使用 resp
    if (resp && resp.status === 'success') {
      // 直接使用整个响应作为分析数据（与 AIAnalysisView.vue 保持一致）
      aiAnalysisData.value = resp;
      
      // 确保基本面分析报告能被正确访问
      if (aiAnalysisData.value) {
        if (!aiAnalysisData.value.state) {
          aiAnalysisData.value.state = {};
        }
        // 如果 state 中没有 fundamentals_report，尝试从 reports 中获取
        if (aiAnalysisData.value.state && !aiAnalysisData.value.state.fundamentals_report) {
          if (aiAnalysisData.value.state.reports?.fundamentals_report) {
            const report = aiAnalysisData.value.state.reports.fundamentals_report;
            aiAnalysisData.value.state.fundamentals_report = 
              (typeof report === 'object' && report.content) ? report.content : 
              (typeof report === 'object' && report.raw) ? report.raw :
              report;
          }
        }
        // 如果 state 中仍然没有，尝试从 state.reports 中直接获取
        if (aiAnalysisData.value.state && !aiAnalysisData.value.state.fundamentals_report) {
          if (aiAnalysisData.value.state.reports && typeof aiAnalysisData.value.state.reports === 'object') {
            const reports = aiAnalysisData.value.state.reports;
            if (reports.fundamentals_report) {
              const report = reports.fundamentals_report;
              aiAnalysisData.value.state.fundamentals_report = 
                (typeof report === 'object' && report.content) ? report.content : 
                (typeof report === 'object' && report.raw) ? report.raw :
                report;
            }
          }
        }
      }
      setCachedData(cacheKey, aiAnalysisData.value);
    } else if (resp && resp.status === 'error') {
      // 如果没有找到数据，不显示错误（这是正常的，可能确实没有分析数据）
      aiAnalysisData.value = null;
    }
  } catch (e) {
    // silent
  } finally {
    loadingStates.ai = false;
  }
};

// 并行加载所有数据
const loadAllData = async (useCache: boolean = true) => {
  if (!stockCode.value) return;

  // 并行加载所有数据，提升加载速度
  const promises = [
    loadStockInfo(useCache),
    loadIndicators(useCache),
    loadKlineData(useCache),
    loadWeeklySeries(),
    loadExistingAIAnalysis(useCache),
    checkFavoriteStatus()
  ];

  try {
    await Promise.allSettled(promises);
    
    // 所有数据加载完成后，自动保存到数据库
    // if (stockInfo.value) {
    //   setTimeout(() => {
    //     saveStockDetailData();
    //   }, 1000);
    // }
    
  } catch (error: any) {
    console.error('加载数据失败:', error);
  }
};

// 加载技术指标数据（优化版）
const loadIndicators = async (useCache: boolean = true) => {
  if (!stockCode.value) return;

  const cacheKey = `indicators_${stockCode.value}`;
  
  // 检查缓存
  if (useCache) {
    const cached = getCachedData(cacheKey);
    if (cached) {
      indicatorsData.value = cached;
      return;
    }
  }

  loadingStates.indicators = true;
  try {
    // 使用后端封装的接口获取股票指标数据
    const response = await requestWithRetry(async () => {
      return await http.get('/api/stock-detail/save', {
      params: {
        code: stockCode.value,
          type: 'indicators'
      }
    });
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success' && (response as any).data && (response as any).data.indicatorsInfo) {
      indicatorsData.value = (response as any).data.indicatorsInfo;
      setCachedData(cacheKey, indicatorsData.value);
    }
    if (response && (response as any).data && (response as any).data.indicatorsInfoSeries) {
      indicatorsSeries.value = (response as any).data.indicatorsInfoSeries || [];
    }
  } catch (error: any) {
    console.error('加载技术指标失败:', error);
  } finally {
    loadingStates.indicators = false;
  }
};

// 加载K线数据（优化版）
const loadKlineData = async (useCache: boolean = true, days: number = 360) => {
  if (!stockCode.value) return;

  const cacheKey = `kline_${stockCode.value}_${days}`;
  
  // 检查缓存
  if (useCache) {
    const cached = getCachedData(cacheKey);
    if (cached) {
      klineData.value = cached;
      return;
    }
  }

  loadingStates.kline = true;
  try {
    // 使用后端封装的接口获取K线数据
    const response = await requestWithRetry(async () => {
      return await http.get('/api/stock-detail/save', {
        params: {
          code: stockCode.value,
          type: 'kline',
          days: days
        }
      });
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success' && (response as any).data && (response as any).data.klineInfo) {
      // 后端已经返回格式化的K线数据
      klineData.value = (response as any).data.klineInfo;
      setCachedData(cacheKey, klineData.value);
    }
  } catch (error: any) {
    console.error('加载K线数据失败:', error);
  } finally {
    loadingStates.kline = false;
  }
};

// 加载最近一周序列（基础、指标、K线）
const loadWeeklySeries = async () => {
  if (!stockCode.value) return;
  try {
    const response = await http.get('/api/stock-detail/save', {
      params: {
        code: stockCode.value,
        type: 'all',
        days: 7
      }
    });
    if (response && (response as any).status === 'success' && (response as any).data) {
      const d: any = (response as any).data;
      if (d.basicInfo) {
        stockInfo.value = d.basicInfo;
      }
      basicSeries.value = d.basicInfoSeries || [];
      indicatorsSeries.value = d.indicatorsInfoSeries || [];
      if (Array.isArray(d.klineInfo) && d.klineInfo.length > 0) {
        klineData.value = d.klineInfo;
      }
    }
  } catch (error: any) {
    console.error('加载最近一周序列失败:', error);
  }
};
// 保存股票详情数据到数据库
const saveStockDetailData = async () => {
  if (!stockCode.value) {
    ElMessage.error('股票代码不能为空');
    return;
  }

  savingData.value = true;
  try {
    const dataToSave: any = {
      code: stockCode.value
    };

    // 保存基本信息
    if (stockInfo.value) {
      dataToSave.basicInfo = {
        ...stockInfo.value,
        date: stockInfo.value.date || new Date().toISOString().split('T')[0]
      };
    }

    // 保存K线数据（最近30天）
    if (klineData.value && klineData.value.length > 0) {
      dataToSave.klineData = klineData.value.slice(-30); // 只保存最近30天
    }

    // 保存指标数据
    if (indicatorsData.value) {
      dataToSave.indicatorsData = {
        ...indicatorsData.value,
        date: indicatorsData.value.date || stockInfo.value?.date || new Date().toISOString().split('T')[0]
      };
    }

    // 保存关联信息
    dataToSave.relatedInfo = {
      isFavorite: isFavorite.value
    };

    const response = await http.post('/api/stock-detail/save', dataToSave);

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success') {
      ElMessage.success('股票详情数据保存成功');
    } else {
      ElMessage.error((response as any)?.message || '保存失败');
    }
  } catch (error: any) {
    console.error('保存股票详情数据失败:', error);
    ElMessage.error('保存股票详情数据失败: ' + (error.message || '未知错误'));
  } finally {
    savingData.value = false;
  }
};

// 检查收藏状态
const checkFavoriteStatus = async () => {
  if (!stockCode.value) return;

  try {
    const response = await http.get('/api/favorites');
    if (response) {
      // response may be an array or an object with .data
      if (Array.isArray(response)) {
        isFavorite.value = response.some((fav: any) => fav.code === stockCode.value);
      } else if (response.data && Array.isArray(response.data)) {
        isFavorite.value = response.data.some((fav: any) => fav.code === stockCode.value);
      } else {
        isFavorite.value = false;
      }
    }
  } catch (error: any) {
    console.error('检查收藏状态失败:', error);
  }
};

// 切换收藏状态
const toggleFavorite = async () => {
  if (!stockCode.value) return;

  favoriteLoading.value = true;
  try {
    const otype = isFavorite.value ? '1' : '0';
    const response = await http.get('/control/attention', {
      params: {
        code: stockCode.value,
        otype
      }
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success') {
      isFavorite.value = !isFavorite.value;
      ElMessage.success(isFavorite.value ? '已收藏' : '已取消收藏');
    } else {
      ElMessage.error('操作失败');
    }
  } catch (error: any) {
    console.error('收藏操作失败:', error);
    ElMessage.error('收藏操作失败: ' + (error.message || '未知错误'));
  } finally {
    favoriteLoading.value = false;
  }
};

const params = reactive({
  code: (route.params.code as string) || '',
  name: (route.query.name as string) || ''
});

// 跳转到AI分析
const goToAIAnalysis = () => {
  if (!params.code) {
    ElMessage.warning('请先选择股票');
    return;
    }

  // 跳转到AI分析页面，并传递当前股票信息
  router.push({
    path: '/ai-analysis',
    query: {
      code: params.code,
      ...(params.name ? { name: params.name } : {})
    }
  });
};

// 刷新股票数据（优化版）
const refreshStockData = async () => {
  if (!stockCode.value) return;

  refreshLoading.value = true;
  try {
    // 清除缓存，强制重新加载
    dataCache.value.clear();
    
    // 触发数据获取任务
    const response = await http.post('/api/task/execute', {
      task_type: 'all'
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success') {
      ElMessage.success('数据刷新任务已提交，正在重新加载数据...');
      // 等待一段时间后重新加载数据（不使用缓存）
      setTimeout(() => {
        loadAllData(false); // 不使用缓存，强制刷新
      }, 5000);
    } else {
      ElMessage.error((response as any)?.message || '数据刷新失败');
    }
  } catch (error: any) {
    ElMessage.error('刷新数据失败: ' + (error.message || '未知错误'));
  } finally {
    refreshLoading.value = false;
  }
};

// 打开百度股市通
const openBaiduGushitong = () => {
  if (!stockCode.value) return;
  const url = `https://gushitong.baidu.com/stock/ab-${stockCode.value}`;
  window.open(url, '_blank');
};

// 格式化价格
const formatPrice = (price: number | null | undefined): string => {
  if (price === null || price === undefined) return '-';
  return price.toFixed(2);
};

// 格式化涨跌幅
const formatChangeRate = (rate: number | null | undefined): string => {
  if (rate === null || rate === undefined) return '-';
  const sign = rate >= 0 ? '+' : '';
  return `${sign}${rate.toFixed(2)}%`;
};

// 格式化百分比
const formatPercent = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  return `${value.toFixed(2)}%`;
};

// 格式化数字
const formatNumber = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  if (Number.isInteger(value)) {
    return value.toString();
  }
  return value.toFixed(2);
};

// 格式化成交量
const formatVolume = (volume: number | null | undefined): string => {
  if (volume === null || volume === undefined) return '-';
  if (volume >= 100000000) {
    return `${(volume / 100000000).toFixed(2)}亿手`;
  } else if (volume >= 10000) {
    return `${(volume / 10000).toFixed(2)}万手`;
  }
  return `${volume}手`;
};

// 格式化成交额
const formatAmount = (amount: number | null | undefined): string => {
  if (amount === null || amount === undefined) return '-';
  if (amount >= 100000000) {
    return `${(amount / 100000000).toFixed(2)}亿元`;
  } else if (amount >= 10000) {
    return `${(amount / 10000).toFixed(2)}万元`;
  }
  return `${amount}元`;
};

// 格式化日期
const formatDate = (date: string | null | undefined): string => {
  if (!date) return '-';
  return date;
};

// 格式化AI分析理由
const formatReasoning = (reasoning: string | null | undefined): string => {
  if (!reasoning) return '-';
  return formatMarkdownSimple(reasoning);
};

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

const formatMarkdownSimple = (text: string | any): string => {
  if (!text && text !== 0) return '';
  if (typeof text !== 'string') {
    if (typeof text === 'object') {
      text = JSON.stringify(text, null, 2);
    } else {
      text = String(text);
    }
  }
  let html = text;
  const codeBlockPlaceholder = '___CODE_BLOCK_PLACEHOLDER___';
  const codeBlocks: string[] = [];
  html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, (_match: string, lang: string | undefined, code: string) => {
    const language = lang || 'text';
    const placeholder = `${codeBlockPlaceholder}${codeBlocks.length}___`;
    codeBlocks.push(`<pre class="markdown-code-block"><code class="language-${language}">${escapeHtml(code.trim())}</code></pre>`);
    return placeholder;
  });
  html = html.replace(/`([^`\n]+)`/g, '<code class="markdown-inline-code">$1</code>');
  html = html.replace(/^###### (.*$)/gim, '<h6>$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5>$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
  html = html.replace(/\*(?!\*)(.*?)\*(?!\*)/g, '<em>$1</em>');
  html = html.replace(/_(?!_)(.*?)_(?!_)/g, '<em>$1</em>');
  html = html.replace(/~~(.*?)~~/g, '<del>$1</del>');
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" class="markdown-image" />');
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
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote class="markdown-quote">$1</blockquote>');
  html = html.replace(/^(\*{3,}|-{3,})$/gim, '<hr class="markdown-hr" />');
  const processUnorderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    lines.forEach((line: string) => {
      const listMatch = line.match(/^[\*\-\+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) inList = true;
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
  const processOrderedList = (text: string): string => {
    const lines = text.split('\n');
    let inList = false;
    let listItems: string[] = [];
    let result: string[] = [];
    lines.forEach((line: string) => {
      const listMatch = line.match(/^\d+\.\s+(.+)$/);
      if (listMatch) {
        if (!inList) inList = true;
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
  const lines = html.split('\n');
  let processedLines: string[] = [];
  let currentParagraph: string[] = [];
  lines.forEach((line: string) => {
    const trimmed = line.trim();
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
    currentParagraph.push(trimmed);
  });
  if (currentParagraph.length > 0) {
    const paraText = currentParagraph.join(' ').trim();
    if (paraText && !paraText.match(/^<(h[1-6]|p|div|ul|ol|table|blockquote|hr|pre)/)) {
      processedLines.push(`<p class="markdown-paragraph">${paraText}</p>`);
    } else if (paraText) {
      processedLines.push(paraText);
    }
  }
  html = processedLines.join('\n');
  codeBlocks.forEach((codeBlock, index) => {
    html = html.replace(`${codeBlockPlaceholder}${index}___`, codeBlock);
  });
  return html;
};

// 获取价格样式类
const getPriceClass = (current: number | null | undefined, previous: number | null | undefined): string => {
  if (!current || !previous) return '';
  if (current > previous) return 'price-positive';
  if (current < previous) return 'price-negative';
  return '';
};

// 获取涨跌幅样式类
const getChangeRateClass = (rate: number | null | undefined): string => {
  if (rate === null || rate === undefined) return '';
  if (rate > 0) return 'change-rate-positive';
  if (rate < 0) return 'change-rate-negative';
  return '';
};

// 获取操作标签类型
const getActionTagType = (action: string | null | undefined): string => {
  if (!action) return 'info';
  const actionMap: Record<string, string> = {
    '买入': 'success',
    'BUY': 'success',
    'buy': 'success',
    '持有': 'warning',
    'HOLD': 'warning',
    'hold': 'warning',
    '卖出': 'danger',
    'SELL': 'danger',
    'sell': 'danger'
  };
  return actionMap[action] || 'info';
};

// 获取操作文本
const getActionText = (action: string | null | undefined): string => {
  if (!action) return '-';
  const actionMap: Record<string, string> = {
    'BUY': '买入',
    'buy': '买入',
    'SELL': '卖出',
    'sell': '卖出',
    'HOLD': '持有',
    'hold': '持有'
  };
  return actionMap[action] || action;
};

// 获取置信度颜色
const getConfidenceColor = (confidence: number | null | undefined): string => {
  if (!confidence) return '#409eff';
  if (confidence >= 0.7) return '#67c23a';
  if (confidence >= 0.5) return '#e6a23c';
  return '#f56c6c';
};

// 监听股票代码变化，自动重新加载数据
watch(() => stockCode.value, (newCode, oldCode) => {
  if (newCode && newCode !== oldCode) {
    // 清除旧数据的缓存
    dataCache.value.clear();
    // 加载新股票的数据
    loadAllData();
  }
});

onMounted(() => {
  // 使用并行加载，提升加载速度
  loadAllData();
});

// 一键建档：创建档案并把能获取到的数据写入档案
const oneClickCreateProfile = async () => {
  if (!stockCode.value) {
    ElMessage.warning('股票代码不能为空');
    return;
  }

  try {
    await ElMessageBox.confirm(
      `确定为 ${stockInfo.value?.name || stockCode.value} 创建档案并将当前可用数据写入吗？`,
      '确认一键建档',
      { confirmButtonText: '确认', cancelButtonText: '取消', type: 'warning' }
    );
  } catch {
    return; // user canceled
  }

  creatingProfile.value = true;
  try {
    // Use background mode to avoid long blocking operations
    const profileResp: any = await http.post('/api/company-profile', {
      code: stockCode.value,
      name: stockInfo.value?.name || '',
      background: true
    });

    if (!profileResp || profileResp.status !== 'success' || !profileResp.data) {
      ElMessage.error((profileResp && profileResp.message) || '创建档案失败');
      return;
    }

    const profileId = profileResp.data.id;

    // quick snapshot (fire-and-forget)
    try {
      const snapshotDate = (stockInfo.value && stockInfo.value.date) || new Date().toISOString().split('T')[0];
      const dataSummary = stockInfo.value ? JSON.stringify({ code: stockCode.value, name: stockInfo.value.name, price: stockInfo.value.new_price }) : '';
      http.post('/api/company-profile/snapshot', {
        code: stockCode.value,
        profile_id: profileId,
        snapshot_date: snapshotDate,
        data_summary: dataSummary
      });
    } catch (e) {
      // ignore
    }

    // upload immediate UI data in background (non-blocking)
    const tasks: Promise<any>[] = [];
    if (stockInfo.value) {
      const date = stockInfo.value.date || new Date().toISOString().split('T')[0];
      tasks.push(http.post('/api/company-profile/data', {
        code: stockCode.value,
        profile_id: profileId,
        date,
        data_type: 'basic',
        data_category: '基础信息',
        data_key: 'basic_info',
        data_value: stockInfo.value,
        data_source: 'ui',
        background: true
      }));
    }

    if (indicatorsData.value) {
      const date = indicatorsData.value.date || stockInfo.value?.date || new Date().toISOString().split('T')[0];
      tasks.push(http.post('/api/company-profile/data', {
        code: stockCode.value,
        profile_id: profileId,
        date,
        data_type: 'indicators',
        data_category: '技术指标',
        data_key: 'indicators',
        data_value: indicatorsData.value,
        data_source: 'ui',
        background: true
      }));
    }

    if (klineData.value && klineData.value.length > 0) {
      const date = stockInfo.value?.date || new Date().toISOString().split('T')[0];
      tasks.push(http.post('/api/company-profile/data', {
        code: stockCode.value,
        profile_id: profileId,
        date,
        data_type: 'kline',
        data_category: 'K线',
        data_key: 'kline_30',
        data_value: klineData.value.slice(-30),
        data_source: 'ui',
        background: true
      }));
    }

    if (aiAnalysisData.value) {
      const date = (aiAnalysisData.value?.date) || new Date().toISOString().split('T')[0];
      tasks.push(http.post('/api/company-profile/data', {
        code: stockCode.value,
        profile_id: profileId,
        date,
        data_type: 'ai_analysis',
        data_category: 'AI分析',
        data_key: 'ai_result',
        data_value: aiAnalysisData.value,
        data_source: 'ui',
        background: true
      }));
    }

    // fire-and-forget the data uploads, but try to run them
    Promise.allSettled(tasks).catch(() => {});

    ElMessage.success('一键建档已触发（后台执行），稍后可在公司档案中查看结果');

    // redirect to company profile list and open created profile
    router.push({ path: '/company-profile', query: { code: stockCode.value } });
  } catch (error: any) {
    console.error('一键建档失败', error);
    ElMessage.error('一键建档失败: ' + (error?.message || '未知错误'));
  } finally {
    creatingProfile.value = false;
  }
};
</script>

<style scoped>
.stock-detail-view {
  padding: 20px;
  margin: 0 auto;
}

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.action-card {
  margin-top: 24px;
  margin-bottom: 0;
}

.action-buttons {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

/* Tab容器 - 独立显示 */
.tabs-container {
  margin-top: 24px;
  margin-bottom: 0;
}

.content-card {
  margin-top: -1px;
  border-top: 1px solid #e4e7ed;
  border-left: 1px solid #e4e7ed;
  border-right: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
  border-radius: 0 0 8px 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

/* 独立的Tab样式 */
.standalone-tabs {
  background: #ffffff;
  border-radius: 8px 8px 0 0;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  padding: 20px 20px 0 20px;
  border: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
}


.tab-content {
  padding: 20px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.tab-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}

.price-positive {
  color: #f56c6c;
  font-weight: 600;
}

.price-negative {
  color: #67c23a;
  font-weight: 600;
}

.change-rate-positive {
  color: #f56c6c;
  font-weight: 600;
}

.change-rate-negative {
  color: #67c23a;
  font-weight: 600;
}

.indicators-content {
  padding: 10px 0;
}

.ai-analysis-content {
  padding: 10px 0;
}

.reasoning-text {
  line-height: 1.8;
  color: #606266;
}

.report-text {
  line-height: 1.8;
  color: #606266;
  max-height: 600px;
  overflow-y: auto;
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.markdown-content {
  line-height: 1.8;
  color: #606266;
}
.markdown-content :deep(h1) {
  font-size: 1.8rem;
  font-weight: 700;
  margin: 1.5rem 0 1rem 0;
  color: #2c3e50;
  border-bottom: 2px solid #e4e7ed;
  padding-bottom: 0.5rem;
}
.markdown-content :deep(h2) {
  font-size: 1.5rem;
  font-weight: 600;
  margin: 1.5rem 0 1rem 0;
  color: #2c3e50;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 0.3rem;
}
.markdown-content :deep(h3) {
  font-size: 1.2rem;
  font-weight: 600;
  margin: 1.2rem 0 0.8rem 0;
  color: #2c3e50;
}
.markdown-content :deep(p) {
  margin: 1rem 0;
  color: #606266;
}
.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 1rem 0;
  padding-left: 2rem;
}
.markdown-content :deep(li) {
  margin: 0.5rem 0;
  color: #606266;
}
.markdown-content :deep(strong) {
  color: #2c3e50;
  font-weight: 600;
}
.markdown-content :deep(em) {
  font-style: italic;
  color: #606266;
}
.markdown-content :deep(code) {
  background: rgba(102, 126, 234, 0.1);
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
  color: #667eea;
}
.markdown-content :deep(pre) {
  background: #f5f7fa;
  padding: 1rem;
  border-radius: 8px;
  overflow-x: auto;
  margin: 1rem 0;
  border-left: 4px solid #667eea;
}
.markdown-content :deep(pre code) {
  background: transparent;
  padding: 0;
  color: #2c3e50;
}
.markdown-content :deep(blockquote) {
  border-left: 4px solid #667eea;
  padding-left: 1rem;
  margin: 1rem 0;
  color: #909399;
  font-style: italic;
}
.markdown-content :deep(a) {
  color: #667eea;
  text-decoration: none;
  border-bottom: 1px solid transparent;
  transition: all 0.3s;
}
.markdown-content :deep(a:hover) {
  border-bottom-color: #667eea;
}
.markdown-content :deep(hr) {
  border: none;
  border-top: 2px solid #e4e7ed;
  margin: 2rem 0;
}
.markdown-content :deep(del) {
  text-decoration: line-through;
  color: #909399;
}
.markdown-code-block {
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
.markdown-inline-code {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9em;
  font-weight: 500;
}
.markdown-list {
  margin: 1rem 0;
  padding-left: 2rem;
}
.markdown-quote {
  border-left: 4px solid #667eea;
  padding: 0.5rem 1rem;
  margin: 1rem 0;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 4px;
  color: #606266;
  font-style: italic;
}
.markdown-hr {
  border: none;
  border-top: 2px solid #e4e7ed;
  margin: 2rem 0;
}
.markdown-table {
  width: 100%;
  border-collapse: collapse;
  margin: 1.5rem 0;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  border-radius: 8px;
  overflow: hidden;
}
.markdown-table th {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  padding: 0.75rem 1rem;
  text-align: left;
  font-weight: 600;
  border-bottom: 2px solid rgba(255, 255, 255, 0.2);
}
.markdown-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #e4e7ed;
  color: #606266;
}
.markdown-table tr:last-child td {
  border-bottom: none;
}
</style>
