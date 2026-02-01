<template>
  <div class="stock-detail-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-info-circle banner-icon"></i>
          股票详情
        </h1>
        <p class="banner-subtitle">
          股票代码：{{ stockCode || '-' }}
        </p>
      </div>
    </el-card>

    <!-- 操作按钮栏 -->
    <el-card shadow="hover" class="action-card">
      <div class="action-buttons">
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
          :loading="klineLoading"
          @click="fetchKlineRecentYear"
        >
          <i class="fa fa-line-chart"></i> 获取近一年K线
        </el-button>
        <el-button
          :disabled="!stockCode"
          :loading="klineLoading"
          @click="refreshKline"
        >
          <i class="fa fa-refresh"></i> 刷新
        </el-button>
      </div>
    </el-card>

    <!-- Tab导航栏 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs">
        <el-tab-pane name="baidu">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-external-link tab-icon"></i>
              <span>百度股市通</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="kline">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-bar-chart tab-icon"></i>
              <span>K线图</span>
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 内容区域 -->
    <el-card shadow="hover" class="content-card">
      <div class="tab-content">
        <template v-if="activeTab === 'baidu'">
          <iframe
            v-if="stockCode"
            class="baidu-gushitong-iframe"
            :src="baiduGushitongUrl"
            frameborder="0"
            width="100%"
            height="800"
          />
          <el-empty v-else description="请先选择股票" />
        </template>
        <template v-else-if="activeTab === 'kline'">
          <div v-loading="klineLoading" class="kline-chart-wrap">
            
            <!-- 仅在没有拉取到任何 K 线数据且未在加载时显示空状态；有数据则隐藏，由图表或加载态占位 -->
            <el-empty
              v-if="klineData.length === 0 && !klineLoading"
              description="点击「获取近一年K线」加载近一年K线数据"
            />
            <!-- 容器在 K 线 Tab 下始终挂载（v-show）以便 ref 可用 -->
            <div
              v-else
              ref="klineChartRef"
              class="kline-chart"
              style="width: 100%; height: 600px;"
            />
          </div>
        </template>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import http from '@/api/http';
import { getStockKlineRecentYear, type KlineItem } from '@/api/modules/stockData';
import * as echarts from 'echarts';

const klineChartRef = ref<HTMLElement | null>(null);
let klineChartInstance: echarts.ECharts | null = null;

const route = useRoute();
const router = useRouter();
const activeTab = ref('baidu');
const isFavorite = ref(false);
const favoriteLoading = ref(false);
const refreshLoading = ref(false);
const klineData = ref<KlineItem[]>([]);
const klineLoading = ref(false);

const stockCode = computed(() => {
  return (route.params.code as string) || (route.query.code as string) || '';
});

const baiduGushitongUrl = computed(() => {
  if (!stockCode.value) return '';
  // 与顶部按钮保持同一跳转规则
  return `https://gushitong.baidu.com/stock/ab-${stockCode.value}`;
});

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

// 进入页面和股票代码变化时，检查收藏状态
onMounted(() => {
  if (stockCode.value) {
    checkFavoriteStatus();
  }
});

watch(stockCode, (newCode, oldCode) => {
  if (newCode && newCode !== oldCode) {
    checkFavoriteStatus();
  }
});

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


// 跳转到 AI 分析（仅路由跳转）
const goToAIAnalysis = () => {
  if (!stockCode.value) {
    ElMessage.warning('请先选择股票');
    return;
  }

  router.push({
    path: '/ai-analysis',
    query: {
      code: stockCode.value,
      ...(route.query.name ? { name: route.query.name as string } : {})
    }
  });
};

// 内部：拉取近一年 K 线并写入 klineData，返回是否成功
async function fetchKlineData(forceRefresh = false): Promise<boolean> {
  if (!stockCode.value) return false;
  klineLoading.value = true;
  try {
    const res = await getStockKlineRecentYear(stockCode.value, forceRefresh);
    const list = res?.data?.klineInfo;
    if (list && Array.isArray(list) && list.length > 0) {
      klineData.value = list;
      return true;
    }
    klineData.value = [];
    return false;
  } catch {
    klineData.value = [];
    return false;
  } finally {
    klineLoading.value = false;
  }
}

// 进入 K 线 Tab 时自动拉取（优先从数据库），并触发生成图表
async function loadKlineWhenEnterTab() {
  const ok = await fetchKlineData(false);
  if (ok) {
    scheduleKlineChartInit();
    ElMessage.success(`已加载 ${klineData.value.length} 条K线数据`);
  }
}

// 获取近一年K线 - 按钮点击：拉取后切到 K 线 Tab 并生成图表
const fetchKlineRecentYear = async () => {
  if (!stockCode.value) return;
  const ok = await fetchKlineData(false);
  if (ok) {
    activeTab.value = 'kline';
    ElMessage.success(`已加载 ${klineData.value.length} 条K线数据`);
    scheduleKlineChartInit();
  } else {
    ElMessage.warning('暂无K线数据');
  }
};

// 刷新：重新从网络拉取近一年K线并更新图表
const refreshKline = async () => {
  if (!stockCode.value) return;
  const ok = await fetchKlineData(true);
  if (ok) {
    if (activeTab.value !== 'kline') activeTab.value = 'kline';
    scheduleKlineChartInit();
    ElMessage.success(`已刷新，共 ${klineData.value.length} 条K线数据`);
  } else {
    ElMessage.warning('刷新失败或暂无K线数据');
  }
};

// 均线计算
function calculateMA(period: number, closes: (number | null)[]): (number | null)[] {
  const result: (number | null)[] = [];
  for (let i = 0; i < closes.length; i++) {
    if (i < period - 1) {
      result.push(null);
    } else {
      const slice = closes.slice(i - period + 1, i + 1).filter((v): v is number => v != null);
      if (slice.length === period) {
        result.push(slice.reduce((a, b) => a + b, 0) / period);
      } else {
        result.push(null);
      }
    }
  }
  return result;
}

// 将单条 K 线转为可用的数值（后端可能返回字符串或 null）
function toNum(v: unknown): number | null {
  if (v == null || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

// 格式化日期为 YYYY-MM-DD（后端可能是 date 或 datetime 字符串）
function formatDate(v: unknown): string {
  if (v == null) return '';
  if (typeof v === 'string') {
    const part = v.split('T')[0].split(' ')[0];
    return part || v;
  }
  if (typeof v === 'object' && 'getFullYear' in (v as Date)) {
    const d = v as Date;
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  return String(v);
}

// 后端可能返回 open/close 或 open_price/new_price 等，统一从 row 里解析 OHLC（尝试多种字段名）
function getOhlc(row: Record<string, unknown>): { open: number | null; high: number | null; low: number | null; close: number | null } {
  const open = toNum(row.open ?? row.open_price ?? row.Open);
  const high = toNum(row.high ?? row.high_price ?? row.High);
  const low = toNum(row.low ?? row.low_price ?? row.Low);
  const close = toNum(row.close ?? row.new_price ?? row.Close ?? row.close_price);
  return { open, high, low, close };
}

// K线图 ECharts 配置
const klineOption = computed(() => {
  if (!klineData.value || klineData.value.length === 0) return {};
  const validRows: { date: string; open: number; high: number; low: number; close: number }[] = [];
  for (const d of klineData.value) {
    const row = d as Record<string, unknown>;
    const { open, high, low, close } = getOhlc(row);
    if (open == null || high == null || low == null || close == null) continue;
    validRows.push({
      date: formatDate(row.date ?? row.trade_date ?? row.date_time),
      open,
      high,
      low,
      close
    });
  }
  if (validRows.length === 0) return {};
  const dates = validRows.map(d => d.date);
  // ECharts 蜡烛图数据顺序：[open, close, low, high]
  const candlestickData = validRows.map(d => [d.open, d.close, d.low, d.high]);
  const closes = validRows.map(d => d.close);
  const ma5 = calculateMA(5, closes);
  const ma10 = calculateMA(10, closes);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);
  return {
    title: {
      text: `${stockCode.value} 历史K线图（近一年）`,
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['K线', 'MA5', 'MA10', 'MA20', 'MA60'],
      top: 30
    },
    grid: {
      left: '10%',
      right: '10%',
      bottom: '18%'
    },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: true,
      axisLabel: { rotate: 0 }
    },
    yAxis: {
      type: 'value',
      scale: true,
      splitArea: { show: true }
    },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { show: true, type: 'slider', bottom: '2%', start: 0, end: 100 }
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: candlestickData,
        itemStyle: {
          color: '#ef5350',
          color0: '#26a69a',
          borderColor: '#ef5350',
          borderColor0: '#26a69a'
        }
      },
      { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1 } }
    ]
  };
});

/** 是否有 K 线数据（有数据即触发生成图表，与 option 是否解析成功无关） */
const hasKlineData = computed(() => (klineData.value?.length ?? 0) > 0);

/** 从原始 kline 数据宽松解析出可用的 option（与 klineOption 使用同一套 getOhlc，后端字段名不一时的兜底） */
function buildKlineOptionFromRawData(list: KlineItem[] | Record<string, unknown>[]): Record<string, unknown> | null {
  if (!list?.length) return null;
  const validRows: { date: string; open: number; high: number; low: number; close: number }[] = [];
  for (const d of list) {
    const row = d as Record<string, unknown>;
    const { open, high, low, close } = getOhlc(row);
    if (open == null || high == null || low == null || close == null) continue;
    validRows.push({
      date: formatDate(row.date ?? row.trade_date ?? row.date_time),
      open,
      high,
      low,
      close
    });
  }
  if (validRows.length === 0) return null;
  const dates = validRows.map(d => d.date);
  const candlestickData = validRows.map(d => [d.open, d.close, d.low, d.high]);
  const closes = validRows.map(d => d.close);
  const ma5 = calculateMA(5, closes);
  const ma10 = calculateMA(10, closes);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);
  return {
    title: { text: `${stockCode.value} 历史K线图（近一年）`, left: 'center' },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['K线', 'MA5', 'MA10', 'MA20', 'MA60'], top: 30 },
    grid: { left: '10%', right: '10%', bottom: '18%' },
    xAxis: { type: 'category', data: dates, boundaryGap: true, axisLabel: { rotate: 0 } },
    yAxis: { type: 'value', scale: true, splitArea: { show: true } },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { show: true, type: 'slider', bottom: '2%', start: 0, end: 100 }
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: candlestickData,
        itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' }
      },
      { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1 } }
    ]
  };
}

function initOrUpdateKlineChart() {
  const el = klineChartRef.value;
  if (!el || activeTab.value !== 'kline') return;
  let option = klineOption.value;
  if (!option || Object.keys(option).length === 0) {
    if (klineData.value?.length) {
      option = buildKlineOptionFromRawData(klineData.value) as Record<string, unknown>;
    }
    if (!option || Object.keys(option).length === 0) return;
  }

  if (!klineChartInstance) {
    klineChartInstance = echarts.init(el);
  }
  klineChartInstance.setOption(option, { notMerge: true });
  setTimeout(() => {
    klineChartInstance?.resize();
  }, 50);
}

function scheduleKlineChartInit() {
  if (activeTab.value !== 'kline' || !hasKlineData.value) return;
  // 等 DOM 更新后，再延迟一帧确保容器已显示并有尺寸
  nextTick(() => {
    const run = () => {
      if (activeTab.value !== 'kline' || !hasKlineData.value) return;
      const el = klineChartRef.value;
      if (el) initOrUpdateKlineChart();
    };
    run();
    setTimeout(run, 120);
    setTimeout(run, 300);
  });
}

// 进入 K 线 Tab 时：有数据则直接生成图表，无数据则自动从数据库/网络拉取并生成
watch(activeTab, (newVal) => {
  if (newVal !== 'kline') return;
  if (hasKlineData.value) {
    scheduleKlineChartInit();
    return;
  }
  if (stockCode.value && klineData.value.length === 0 && !klineLoading.value) {
    loadKlineWhenEnterTab();
  }
});

// 数据就绪后触发生成图表（含从 Tab 进入后自动加载完成的情况）
watch(hasKlineData, (val) => {
  if (val && activeTab.value === 'kline') scheduleKlineChartInit();
}, { flush: 'post' });

watch(
  () => [activeTab.value, hasKlineData.value] as const,
  () => {
    scheduleKlineChartInit();
  }
);

watch(klineOption, () => {
  if (activeTab.value === 'kline' && klineChartInstance) {
    const option = klineOption.value;
    if (option && Object.keys(option).length > 0) {
      klineChartInstance.setOption(option, { notMerge: true });
    }
  }
}, { deep: true });

onBeforeUnmount(() => {
  if (klineChartInstance) {
    klineChartInstance.dispose();
    klineChartInstance = null;
  }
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

.baidu-gushitong-iframe {
  border: none;
  width: 100%;
  min-height: 800px;
}

.kline-chart-wrap {
  min-height: 600px;
}

.kline-chart {
  width: 100%;
  height: 600px;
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
