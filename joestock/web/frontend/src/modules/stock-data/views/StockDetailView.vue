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
          :loading="loadingStates.ai"
          @click="runAIAnalysis"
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
          :loading="savingData"
          @click="saveStockDetailData"
        >
          <i class="fa fa-save"></i> 保存数据
        </el-button>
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
              <span>技术指标</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="kline">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-bar-chart tab-icon"></i>
              <span>K线形态</span>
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
        </div>
        <el-empty v-else description="暂无数据" />
      </div>

      <!-- 技术指标 -->
      <div v-else-if="activeTab === 'indicators'" class="tab-content">
        <el-skeleton v-if="loadingStates.indicators" :rows="10" animated />
        <div v-else-if="indicatorsData" class="indicators-content">
          <el-descriptions title="主要技术指标" :column="2" border>
            <el-descriptions-item label="MACD">
              <span>{{ formatNumber(indicatorsData.macd) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="MACD信号">
              <span>{{ formatNumber(indicatorsData.macds) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="MACD柱">
              <span>{{ formatNumber(indicatorsData.macdh) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="KDJ-K">
              <span>{{ formatNumber(indicatorsData.kdjk) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="KDJ-D">
              <span>{{ formatNumber(indicatorsData.kdjd) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="KDJ-J">
              <span>{{ formatNumber(indicatorsData.kdjj) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="RSI">
              <span>{{ formatNumber(indicatorsData.rsi) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="RSI-6">
              <span>{{ formatNumber(indicatorsData.rsi_6) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="RSI-12">
              <span>{{ formatNumber(indicatorsData.rsi_12) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="RSI-24">
              <span>{{ formatNumber(indicatorsData.rsi_24) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="BOLL上轨">
              <span>{{ formatNumber(indicatorsData.boll_ub) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="BOLL中轨">
              <span>{{ formatNumber(indicatorsData.boll) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="BOLL下轨">
              <span>{{ formatNumber(indicatorsData.boll_lb) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="ADX">
              <span>{{ formatNumber(indicatorsData.adx) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="+DI">
              <span>{{ formatNumber(indicatorsData.pdi) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="-DI">
              <span>{{ formatNumber(indicatorsData.mdi) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="CCI">
              <span>{{ formatNumber(indicatorsData.cci) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="WR-6">
              <span>{{ formatNumber(indicatorsData.wr_6) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="OBV">
              <span>{{ formatNumber(indicatorsData.obv) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="VR">
              <span>{{ formatNumber(indicatorsData.vr) }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="ATR">
              <span>{{ formatNumber(indicatorsData.atr) }}</span>
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <el-empty v-else description="暂无技术指标数据" />
      </div>

      <!-- K线形态 -->
      <div v-else-if="activeTab === 'kline'" class="tab-content">
        <IndicatorsView :code="stockCode" :name="stockInfo?.name" :source="'db'" />
      </div>

      <!-- AI分析 -->
      <div v-else-if="activeTab === 'ai-analysis'" class="tab-content">
        <el-skeleton v-if="loadingStates.ai" :rows="10" animated />
        <div v-else-if="aiAnalysisData" class="ai-analysis-content">
          <el-descriptions title="AI分析结果" :column="1" border>
            <el-descriptions-item label="投资建议">
              <el-tag :type="getActionTagType(aiAnalysisData.decision?.action)" size="large">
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
              <div class="reasoning-text" v-html="formatReasoning(aiAnalysisData.decision?.reasoning)"></div>
            </el-descriptions-item>
            <el-descriptions-item label="基本面分析报告" :span="2" v-if="aiAnalysisData.state?.fundamentals_report">
              <div class="report-text" v-html="formatReasoning(aiAnalysisData.state.fundamentals_report)"></div>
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
import { ElMessage } from 'element-plus';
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
const isFavorite = ref(false);
const savingData = ref(false);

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
    // 首先尝试从实时数据源获取
    let row = await requestWithRetry(async () => {
      const response = await http.get('/joestock/api/data/table', {
        params: {
          table_name: 'cn_stock_spot',
          code: stockCode.value,
          limit: 1,
          order_by: 'date',
          order: 'desc',
          source: 'live'
        }
      });
      return extractRow(response);
    });

    // 如果实时数据获取失败，回退到数据库查询
    if (!row) {
      row = await requestWithRetry(async () => {
        const dbResp = await http.get('/joestock/api/data/table', {
          params: {
            table_name: 'cn_stock_spot',
            code: stockCode.value,
            limit: 1,
            order_by: 'date',
            order: 'desc'
          }
        });
        return extractRow(dbResp);
      });
    }

    if (row) {
      stockInfo.value = row;
      setCachedData(cacheKey, row);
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
    if (stockInfo.value?.date) params.date = stockInfo.value.date;

    const resp: any = await requestWithRetry(async () => {
      return await aiAnalysisHttp.get('/api/ai/analysis/existing', { params });
    });

    if (resp && resp.status === 'success' && resp.data) {
      // keep same structure as runAIAnalysis sets
      aiAnalysisData.value = resp.data;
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
      }
      setCachedData(cacheKey, aiAnalysisData.value);
    }
  } catch (e) {
    // silent
    console.log('未找到已有 AI 分析');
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
    loadExistingAIAnalysis(useCache),
    checkFavoriteStatus()
  ];

  try {
    await Promise.allSettled(promises);
    
    // 所有数据加载完成后，自动保存到数据库
    if (stockInfo.value) {
      setTimeout(() => {
        saveStockDetailData();
      }, 1000);
    }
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
    const response = await requestWithRetry(async () => {
      return await http.get('/joestock/api/data/table', {
        params: {
          table_name: 'cn_stock_indicators',
          code: stockCode.value,
          limit: 1,
          order_by: 'date',
          order: 'desc'
        }
      });
    });

    if (response && response.status === 'success' && response.data && response.data.rows && response.data.rows.length > 0) {
      indicatorsData.value = response.data.rows[0];
      setCachedData(cacheKey, indicatorsData.value);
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
    const response = await requestWithRetry(async () => {
      return await http.get('/joestock/api/data/table', {
        params: {
          table_name: 'cn_stock_spot',
          code: stockCode.value,
          limit: days,
          order_by: 'date',
          order: 'desc'
        }
      });
    });

    if (response && response.status === 'success' && response.data && response.data.rows) {
      // 转换为K线数据格式
      klineData.value = response.data.rows.map((row: any) => ({
        date: row.date,
        open: row.open_price || row.open,
        high: row.high_price || row.high,
        low: row.low_price || row.low,
        close: row.new_price || row.close,
        volume: row.volume,
        amount: row.deal_amount || row.amount,
        change_rate: row.change_rate,
        ups_downs: row.ups_downs
      })).reverse(); // 反转，使日期从早到晚
      
      setCachedData(cacheKey, klineData.value);
      console.log(`加载K线数据成功: code=${stockCode.value}, 记录数=${klineData.value.length}`);
    }
  } catch (error: any) {
    console.error('加载K线数据失败:', error);
  } finally {
    loadingStates.kline = false;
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

    const response = await http.post('/joestock/api/stock-detail/save', dataToSave);

    if (response && response.status === 'success') {
      ElMessage.success('股票详情数据保存成功');
    } else {
      ElMessage.error(response?.message || '保存失败');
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

    if (response && response.status === 'success') {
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

// 跳转到AI分析
const runAIAnalysis = async () => {
  if (!stockCode.value) return;

  aiAnalysisLoading.value = true;
  try {
    const params: any = {
      code: stockCode.value,
      market_type: 'A股',
      llm_provider: 'deepseek',
      research_depth: 2,
      analysts: 'market,fundamentals',
      format: 'json'
    };

    if (stockInfo.value?.name) {
      params.name = stockInfo.value.name;
    }

    const response = await aiAnalysisHttp.get('/api/ai/analysis', { params });

    if (response && response.status === 'success') {
      aiAnalysisData.value = response;
      activeTab.value = 'ai-analysis';
      ElMessage.success('AI分析完成');
      
      // 确保基本面分析报告被正确保存到数据库
      // 后端会自动保存，这里只是确认
      console.log('AI分析完成，基本面分析报告:', response.state?.fundamentals_report ? '已生成' : '未生成');
    } else {
      ElMessage.error(response?.message || 'AI分析失败');
    }
  } catch (error: any) {
    console.error('AI分析失败:', error);
    ElMessage.error('AI分析失败: ' + (error.message || '未知错误'));
  } finally {
    aiAnalysisLoading.value = false;
  }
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

    if (response && response.status === 'success') {
      ElMessage.success('数据刷新任务已提交，正在重新加载数据...');
      // 等待一段时间后重新加载数据（不使用缓存）
      setTimeout(() => {
        loadAllData(false); // 不使用缓存，强制刷新
      }, 5000);
    } else {
      ElMessage.error(response?.message || '数据刷新失败');
    }
  } catch (error: any) {
    console.error('刷新数据失败:', error);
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
  return reasoning.replace(/\n/g, '<br>');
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
  white-space: pre-wrap;
  word-wrap: break-word;
  max-height: 600px;
  overflow-y: auto;
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
}
</style>
