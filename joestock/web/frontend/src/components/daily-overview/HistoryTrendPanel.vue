<template>
  <el-card shadow="hover" class="history-trend-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-line-chart"></i>
          <span class="panel-title">历史趋势分析</span>
        </div>
        <div class="header-right">
          <el-radio-group v-model="dateMode" size="small" style="margin-right: 10px;" @change="handleDateModeChange">
            <el-radio-button label="quick">快捷选择</el-radio-button>
            <el-radio-button label="custom">自定义日期</el-radio-button>
          </el-radio-group>

          <el-radio-group v-if="dateMode === 'quick'" v-model="selectedDays" size="small" @change="handleDaysChange">
            <el-radio-button :label="7">近7天</el-radio-button>
            <el-radio-button :label="30">近30天</el-radio-button>
            <el-radio-button :label="90">近90天</el-radio-button>
          </el-radio-group>

          <el-date-picker
            v-else
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            size="small"
            :disabled-date="disabledDate"
            @change="handleDateRangeChange"
          />
        </div>
      </div>
    </template>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- 数据展示：有历史趋势或高频统计任一即展示 -->
    <div v-show="!loading && hasAnyData">
      <!-- 高频项统计 -->
      <div v-if="hasFrequentItems" class="frequent-items-section">
        <div class="section-header">
          <i class="fa fa-star"></i>
          <span class="section-title">高频统计（期间内出现次数最多）</span>
        </div>

        <div class="frequent-cards">
          <!-- 高频龙虎榜股票 -->
          <el-card shadow="hover" class="frequent-card">
            <template #header>
              <div class="card-header">
                <i class="fa fa-trophy" style="color: #f56c6c;"></i>
                <span>高频龙虎榜股票</span>
              </div>
            </template>
            <el-table :data="(frequentItems?.dragon_stocks || [])" size="small" :show-header="true">
              <el-table-column prop="name" label="股票" show-overflow-tooltip sortable min-width="120">
                <template #default="{ row }">
                  <span class="stock-link" @click="goToDetail(row.code)">{{ row.name }}</span>
                  <!-- <span class="stock-code-small">{{ formatStockCode(row.code) }}</span> -->
                </template>
              </el-table-column>
              <el-table-column prop="appearance_count" label="上榜次数" align="center" sortable width="100" />
              <el-table-column prop="total_net_amount" label="累计净额" align="right" sortable>
                <template #default="{ row }">
                  <span :class="row.total_net_amount >= 0 ? 'positive' : 'negative'">
                    {{ formatAmount(row.total_net_amount) }}
                  </span>
                </template>
              </el-table-column>
              <!-- <el-table-column label="操作" align="center" width="70">
                <template #default="{ row }">
                  <el-button type="primary" size="small" text @click="goToDetail(row.code)">详情</el-button>
                </template>
              </el-table-column> -->
            </el-table>
          </el-card>

          <!-- 高频资金流入股票 -->
          <el-card shadow="hover" class="frequent-card">
            <template #header>
              <div class="card-header">
                <i class="fa fa-line-chart" style="color: #e6a23c;"></i>
                <span>高频资金流入股票</span>
              </div>
            </template>
            <el-table :data="(frequentItems?.fund_flow_stocks || [])" size="small" :show-header="true">
              <el-table-column prop="name" label="股票" show-overflow-tooltip sortable min-width="120">
                <template #default="{ row }">
                  <span class="stock-link" @click="goToDetail(row.code)">{{ row.name }}</span>
                  <!-- <span class="stock-code-small">{{ formatStockCode(row.code) }}</span> -->
                </template>
              </el-table-column>
              <el-table-column prop="appearance_count" label="上榜次数" align="center" sortable width="100" />
              <el-table-column prop="avg_fund_amount" label="平均流入" align="right" sortable>
                <template #default="{ row }">
                  {{ formatAmount(row.avg_fund_amount) }}
                </template>
              </el-table-column>
              <!-- <el-table-column label="操作" align="center" width="70">
                <template #default="{ row }">
                  <el-button type="primary" size="small" text @click="goToDetail(row.code)">详情</el-button>
                </template>
              </el-table-column> -->
            </el-table>
          </el-card>

          <!-- 高频行业 -->
          <el-card shadow="hover" class="frequent-card">
            <template #header>
              <div class="card-header">
                <i class="fa fa-industry" style="color: #409eff;"></i>
                <span>高频热门行业</span>
              </div>
            </template>
            <el-table :data="(frequentItems?.industries || [])" size="small" :show-header="true">
              <el-table-column prop="name" label="行业" show-overflow-tooltip sortable />
              <el-table-column prop="appearance_count" label="上榜次数" align="center" sortable>
                <template #default="{ row }">
                  <el-tag type="primary" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_net_inflow" label="平均流入" align="right" sortable>
                <template #default="{ row }">
                  {{ formatAmount(row.avg_net_inflow) }}
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <!-- 高频概念 -->
          <el-card shadow="hover" class="frequent-card">
            <template #header>
              <div class="card-header">
                <i class="fa fa-lightbulb-o" style="color: #67c23a;"></i>
                <span>高频热门概念</span>
              </div>
            </template>
            <el-table :data="(frequentItems?.concepts || [])" size="small" :show-header="true">
              <el-table-column prop="name" label="概念" show-overflow-tooltip sortable />
              <el-table-column prop="appearance_count" label="上榜次数" align="center" sortable>
                <template #default="{ row }">
                  <el-tag type="success" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_net_inflow" label="平均流入" align="right" sortable>
                <template #default="{ row }">
                  {{ formatAmount(row.avg_net_inflow) }}
                </template>
              </el-table-column>
            </el-table>
          </el-card>

          <!-- 高频ETF -->
          <el-card shadow="hover" class="frequent-card">
            <template #header>
              <div class="card-header">
                <i class="fa fa-cubes" style="color: #909399;"></i>
                <span>高频活跃ETF</span>
              </div>
            </template>
            <el-table :data="(frequentItems?.etfs || [])" size="small" :show-header="true">
              <el-table-column prop="name" label="ETF" show-overflow-tooltip sortable min-width="120">
                <template #default="{ row }">
                  <span class="stock-link" @click="goToDetail(row.code)">{{ row.name }}</span>
                  <!-- <span class="stock-code-small">{{ formatStockCode(row.code) }}</span> -->
                </template>
              </el-table-column>
              <el-table-column prop="appearance_count" label="上榜次数" align="center" sortable width="100" />
              <el-table-column prop="avg_change_rate" label="平均涨跌" align="right" sortable>
                <template #default="{ row }">
                  <span :class="row.avg_change_rate >= 0 ? 'positive' : 'negative'">
                    {{ row.avg_change_rate }}%
                  </span>
                </template>
              </el-table-column>
              <!-- <el-table-column label="操作" align="center" width="70">
                <template #default="{ row }">
                  <el-button type="primary" size="small" text @click="goToDetail(row.code)">详情</el-button>
                </template>
              </el-table-column> -->
            </el-table>
          </el-card>
        </div>
      </div>

      <!-- 图表展示：仅在有历史数据时显示 -->
      <div v-if="historyData && historyData.length > 0" class="charts-container">
      <!-- 市场涨跌趋势图 -->
      <div class="chart-item">
        <div class="chart-title">市场涨跌趋势</div>
        <div ref="marketTrendChart" class="chart"></div>
      </div>

      <!-- 资金流向趋势图 -->
      <div class="chart-item">
        <div class="chart-title">资金流向趋势</div>
        <div ref="fundFlowChart" class="chart"></div>
      </div>

      <!-- 涨停跌停趋势图 -->
      <div class="chart-item">
        <div class="chart-title">涨停/跌停趋势</div>
        <div ref="limitTrendChart" class="chart"></div>
      </div>

      <!-- 成交量趋势图 -->
      <div class="chart-item">
        <div class="chart-title">成交量趋势</div>
        <div ref="volumeTrendChart" class="chart"></div>
      </div>

      <!-- ETF市场趋势图 -->
      <div class="chart-item">
        <div class="chart-title">ETF市场趋势</div>
        <div ref="etfTrendChart" class="chart"></div>
      </div>

      <!-- 龙虎榜趋势图 -->
      <div class="chart-item">
        <div class="chart-title">龙虎榜趋势</div>
        <div ref="dragonTrendChart" class="chart"></div>
      </div>
      </div>
    </div>

    <!-- 无数据提示：仅当既无历史也无高频统计时显示 -->
    <el-empty v-show="!loading && !hasAnyData" description="暂无历史数据" />
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue';
import { ElMessage } from 'element-plus';
import * as echarts from 'echarts';
import { useRouter } from 'vue-router';
import { getHistoryTrend, type HistoryTrendItem, type FrequentItems, type GetHistoryTrendParams } from '@/api/modules/dailyOverview';
import { formatAmount, formatStockCode } from '@/utils/formatters';

const router = useRouter();
const goToDetail = (code: string) => {
  router.push(`/stock-data/detail/${formatStockCode(code)}`);
};

// 趋势图移动平均周期（突出趋势、弱化日波动）
const MA_PERIOD = 5;

/** 计算简单移动平均，前 (period-1) 项为 null，便于图表只绘制有效段 */
function movingAverage(values: number[], period: number): (number | null)[] {
  if (period < 1 || values.length === 0) return values.map(() => null);
  const result: (number | null)[] = [];
  for (let i = 0; i < values.length; i++) {
    if (i < period - 1) {
      result.push(null);
    } else {
      let sum = 0;
      for (let j = 0; j < period; j++) sum += values[i - j];
      result.push(Number((sum / period).toFixed(4)));
    }
  }
  return result;
}

/** 计算累计和（用于资金等累计趋势） */
function cumulativeSum(values: number[]): number[] {
  const result: number[] = [];
  let sum = 0;
  for (const v of values) {
    sum += v;
    result.push(Number(sum.toFixed(2)));
  }
  return result;
}

/** 日期显示格式：超过 20 个点用 MM-dd，否则用 YYYY-MM-DD */
function formatChartDate(dateStr: string, total: number): string {
  if (!dateStr) return '';
  const d = dateStr.slice(0, 10);
  if (total > 20) return d.slice(5); // MM-DD
  return d;
}

// 是否有高频统计数据（无 history 时也可仅展示高频统计）
const hasFrequentItems = computed(() => {
  const fi = frequentItems.value;
  if (!fi || typeof fi !== 'object') return false;
  return (
    (fi.dragon_stocks?.length ?? 0) > 0 ||
    (fi.fund_flow_stocks?.length ?? 0) > 0 ||
    (fi.industries?.length ?? 0) > 0 ||
    (fi.concepts?.length ?? 0) > 0 ||
    (fi.etfs?.length ?? 0) > 0
  );
});

// 是否有可展示内容（历史趋势或高频统计任一即可）
const hasAnyData = computed(() => (historyData.value?.length ?? 0) > 0 || hasFrequentItems.value);

// 响应式数据
const dateMode = ref<'quick' | 'custom'>('quick');
const selectedDays = ref<number>(30);
const dateRange = ref<[string, string] | null>(null);
const loading = ref(false);
const historyData = ref<HistoryTrendItem[]>([]);
const frequentItems = ref<FrequentItems | null>(null);

// 图表实例
const marketTrendChart = ref<HTMLElement>();
const fundFlowChart = ref<HTMLElement>();
const limitTrendChart = ref<HTMLElement>();
const volumeTrendChart = ref<HTMLElement>();
const etfTrendChart = ref<HTMLElement>();
const dragonTrendChart = ref<HTMLElement>();

let marketChartInstance: echarts.ECharts | null = null;
let fundChartInstance: echarts.ECharts | null = null;
let limitChartInstance: echarts.ECharts | null = null;
let volumeChartInstance: echarts.ECharts | null = null;
let etfChartInstance: echarts.ECharts | null = null;
let dragonChartInstance: echarts.ECharts | null = null;

// 加载历史趋势数据
const loadHistoryTrend = async () => {
  loading.value = true;

  try {
    const params: GetHistoryTrendParams = dateMode.value === 'custom' && dateRange.value
      ? { start_date: dateRange.value[0], end_date: dateRange.value[1] }
      : { days: selectedDays.value };

    const response = await getHistoryTrend(params);

    if (response.status === 'success') {
      const data = response.data ?? {};
      historyData.value = Array.isArray(data.history) ? data.history : [];
      frequentItems.value = data.frequent_items && typeof data.frequent_items === 'object'
        ? {
            dragon_stocks: data.frequent_items.dragon_stocks ?? [],
            fund_flow_stocks: data.frequent_items.fund_flow_stocks ?? [],
            industries: data.frequent_items.industries ?? [],
            concepts: data.frequent_items.concepts ?? [],
            etfs: data.frequent_items.etfs ?? []
          }
        : { dragon_stocks: [], fund_flow_stocks: [], industries: [], concepts: [], etfs: [] };

      // 先关闭 loading，让图表容器所在区域变为可见，否则容器宽高为 0，ECharts 无法正确渲染
      loading.value = false;
      // 等待 DOM 更新且图表容器已参与布局后再初始化
      await nextTick();
      if (historyData.value.length > 0) {
        initCharts();
        // 布局稳定后再 resize 一次，确保尺寸正确
        setTimeout(handleResize, 200);
      }
    } else {
      ElMessage.error(response.message || '加载历史趋势数据失败');
    }
  } catch (err: unknown) {
    ElMessage.error(err instanceof Error ? err.message : '网络请求失败');
  } finally {
    loading.value = false;
  }
};

// 禁用未来日期
const disabledDate = (date: Date) => {
  return date > new Date();
};

// 处理日期模式变化
const handleDateModeChange = () => {
  if (dateMode.value === 'custom') {
    // 切换到自定义日期模式时，初始化日期范围为最近30天
    const endDate = new Date();
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - 30);

    dateRange.value = [
      startDate.toISOString().split('T')[0],
      endDate.toISOString().split('T')[0]
    ];

    loadHistoryTrend();
  } else {
    // 切换回快捷选择模式
    loadHistoryTrend();
  }
};

// 处理天数变化
const handleDaysChange = () => {
  loadHistoryTrend();
};

// 处理日期范围变化
const handleDateRangeChange = () => {
  if (dateRange.value && dateRange.value.length === 2) {
    loadHistoryTrend();
  }
};

const initCharts = () => {
  if (!historyData.value || historyData.value.length === 0) return;

  initMarketTrendChart();
  initFundFlowChart();
  initLimitTrendChart();
  initVolumeTrendChart();
  initEtfTrendChart();
  initDragonTrendChart();
};

// 初始化市场涨跌趋势图：净涨家数 + 平均涨跌幅，突出 5 日趋势线
const initMarketTrendChart = () => {
  if (!marketTrendChart.value) return;

  if (marketChartInstance) {
    marketChartInstance.dispose();
  }

  marketChartInstance = echarts.init(marketTrendChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const upCounts = raw.map(item => Number(item.up_count) || 0);
  const downCounts = raw.map(item => Number(item.down_count) || 0);
  const netUp = upCounts.map((u, i) => u - downCounts[i]); // 净涨家数：正=偏多
  const avgChangeRates = raw.map(item => Number(item.avg_change_rate) || 0);

  const netUpMA = movingAverage(netUp, MA_PERIOD);
  const avgRateMA = movingAverage(avgChangeRates, MA_PERIOD);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (items: Array<{ dataIndex?: number; seriesName?: string; marker?: string; value?: number | string }>) => {
        const i = items?.[0]?.dataIndex;
        if (i == null) return '';
        const d = raw[i]?.date ?? dates[i];
        let s = `${d}<br/>`;
        items.forEach((it) => { s += `${it.marker} ${it.seriesName}: ${it.value ?? '-'}<br/>`; });
        return s;
      }
    },
    legend: {
      data: ['净涨家数', '净涨家数(5日均)', '平均涨跌幅(%)', '平均涨跌幅(5日均)'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '净涨家数', position: 'left', axisLine: { show: true }, splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '涨跌幅(%)', position: 'right', axisLine: { show: true }, splitLine: { show: false } }
    ],
    series: [
      {
        name: '净涨家数',
        type: 'bar',
        data: netUp,
        itemStyle: {
          color: (p: { value?: number }) => ((p.value ?? 0) >= 0 ? 'rgba(245,108,108,0.5)' : 'rgba(103,194,58,0.5)')
        }
      },
      {
        name: '净涨家数(5日均)',
        type: 'line',
        data: netUpMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#f56c6c' },
        itemStyle: { color: '#f56c6c' }
      },
      {
        name: '平均涨跌幅(%)',
        type: 'line',
        yAxisIndex: 1,
        data: avgChangeRates,
        smooth: true,
        symbol: 'circle',
        symbolSize: 4,
        itemStyle: { color: '#409eff' },
        lineStyle: { width: 1, opacity: 0.7 }
      },
      {
        name: '平均涨跌幅(5日均)',
        type: 'line',
        yAxisIndex: 1,
        data: avgRateMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#409eff' },
        itemStyle: { color: '#409eff' }
      }
    ]
  };

  marketChartInstance.setOption(option);
};

// 初始化资金流向趋势图：每日主力/散户 + 5日均线 + 累计主力净流入（趋势）
const initFundFlowChart = () => {
  if (!fundFlowChart.value) return;

  if (fundChartInstance) {
    fundChartInstance.dispose();
  }

  fundChartInstance = echarts.init(fundFlowChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const mainInflows = raw.map(item => Number((Number(item.main_inflow) / 100000000).toFixed(2)));
  const retailInflows = raw.map(item => Number((Number(item.retail_inflow) / 100000000).toFixed(2)));
  const mainMA = movingAverage(mainInflows, MA_PERIOD);
  const retailMA = movingAverage(retailInflows, MA_PERIOD);
  const mainCumulative = cumulativeSum(mainInflows);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (items: Array<{ dataIndex?: number; seriesName?: string; marker?: string; value?: number | string }>) => {
        const i = items?.[0]?.dataIndex;
        if (i == null) return '';
        let s = `${raw[i]?.date ?? dates[i]}<br/>`;
        items.forEach((it) => { s += `${it.marker} ${it.seriesName}: ${it.value != null ? it.value + ' 亿元' : '-'}<br/>`; });
        return s;
      }
    },
    legend: {
      data: ['主力净流入(日)', '主力(5日均)', '散户净流入(日)', '散户(5日均)', '累计主力净流入'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '18%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '当日(亿元)', position: 'left', splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '累计(亿元)', position: 'right', splitLine: { show: false } }
    ],
    series: [
      {
        name: '主力净流入(日)',
        type: 'bar',
        data: mainInflows,
        itemStyle: { color: (p: { value?: number }) => ((p.value ?? 0) >= 0 ? 'rgba(230,162,60,0.6)' : 'rgba(230,162,60,0.3)') }
      },
      {
        name: '主力(5日均)',
        type: 'line',
        data: mainMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#e6a23c' }
      },
      {
        name: '散户净流入(日)',
        type: 'line',
        data: retailInflows,
        smooth: true,
        symbol: 'circle',
        symbolSize: 3,
        lineStyle: { width: 1, opacity: 0.6 },
        itemStyle: { color: '#909399' }
      },
      {
        name: '散户(5日均)',
        type: 'line',
        data: retailMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 2, color: '#909399' }
      },
      {
        name: '累计主力净流入',
        type: 'line',
        yAxisIndex: 1,
        data: mainCumulative,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 2, type: 'dashed', color: '#b8860b' },
        itemStyle: { color: '#b8860b' }
      }
    ]
  };

  fundChartInstance.setOption(option);
};

// 初始化涨停跌停趋势图：柱状 + 涨停-跌停 情绪线及 5 日均线
const initLimitTrendChart = () => {
  if (!limitTrendChart.value) return;

  if (limitChartInstance) {
    limitChartInstance.dispose();
  }

  limitChartInstance = echarts.init(limitTrendChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const limitUpCounts = raw.map(item => Number(item.limit_up_count) || 0);
  const limitDownCounts = raw.map(item => Number(item.limit_down_count) || 0);
  const limitDiff = limitUpCounts.map((u, i) => u - limitDownCounts[i]);
  const limitDiffMA = movingAverage(limitDiff, MA_PERIOD);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['涨停', '跌停', '涨停-跌停(情绪)', '情绪(5日均)'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '家数', position: 'left', splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '情绪(正=偏多)', position: 'right', splitLine: { show: false } }
    ],
    series: [
      { name: '涨停', type: 'bar', data: limitUpCounts, itemStyle: { color: '#f56c6c' } },
      { name: '跌停', type: 'bar', data: limitDownCounts, itemStyle: { color: '#67c23a' } },
      {
        name: '涨停-跌停(情绪)',
        type: 'line',
        yAxisIndex: 1,
        data: limitDiff,
        symbol: 'circle',
        symbolSize: 4,
        lineStyle: { width: 1, opacity: 0.7 },
        itemStyle: { color: '#909399' }
      },
      {
        name: '情绪(5日均)',
        type: 'line',
        yAxisIndex: 1,
        data: limitDiffMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#303133' },
        itemStyle: { color: '#303133' }
      }
    ]
  };

  limitChartInstance.setOption(option);
};

// 初始化成交量趋势图：成交量柱状 + 成交量/成交额 5 日均线突出趋势
const initVolumeTrendChart = () => {
  if (!volumeTrendChart.value) return;

  if (volumeChartInstance) {
    volumeChartInstance.dispose();
  }

  volumeChartInstance = echarts.init(volumeTrendChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const volumes = raw.map(item => Number((Number(item.total_volume) / 100000000).toFixed(2)));
  const amounts = raw.map(item => Number((Number(item.total_amount) / 100000000).toFixed(2)));
  const volumeMA = movingAverage(volumes, MA_PERIOD);
  const amountMA = movingAverage(amounts, MA_PERIOD);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['成交量(亿股)', '成交量(5日均)', '成交额(亿元)', '成交额(5日均)'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '成交量(亿股)', position: 'left', splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '成交额(亿元)', position: 'right', splitLine: { show: false } }
    ],
    series: [
      {
        name: '成交量(亿股)',
        type: 'bar',
        data: volumes,
        itemStyle: { color: 'rgba(64,158,255,0.6)' }
      },
      {
        name: '成交量(5日均)',
        type: 'line',
        data: volumeMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#409eff' }
      },
      {
        name: '成交额(亿元)',
        type: 'line',
        yAxisIndex: 1,
        data: amounts,
        symbol: 'circle',
        symbolSize: 3,
        lineStyle: { width: 1, opacity: 0.6 },
        itemStyle: { color: '#e6a23c' }
      },
      {
        name: '成交额(5日均)',
        type: 'line',
        yAxisIndex: 1,
        data: amountMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#e6a23c' }
      }
    ]
  };

  volumeChartInstance.setOption(option);
};

// 初始化ETF市场趋势图：平均涨跌幅 + 5日均线（主趋势），成交额 5 日均线（右轴）
const initEtfTrendChart = () => {
  if (!etfTrendChart.value) return;

  if (etfChartInstance) {
    etfChartInstance.dispose();
  }

  etfChartInstance = echarts.init(etfTrendChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const etfAvgChangeRates = raw.map(item => Number(item.etf_avg_change_rate) || 0);
  const etfAmounts = raw.map(item => Number((Number(item.etf_total_amount) / 100000000).toFixed(2)));
  const rateMA = movingAverage(etfAvgChangeRates, MA_PERIOD);
  const amountMA = movingAverage(etfAmounts, MA_PERIOD);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['ETF平均涨跌幅(%)', '涨跌幅(5日均)', 'ETF成交额(亿元)', '成交额(5日均)'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '涨跌幅(%)', position: 'left', splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '成交额(亿元)', position: 'right', splitLine: { show: false } }
    ],
    series: [
      {
        name: 'ETF平均涨跌幅(%)',
        type: 'line',
        data: etfAvgChangeRates,
        symbol: 'circle',
        symbolSize: 3,
        lineStyle: { width: 1, opacity: 0.7 },
        itemStyle: { color: '#e6a23c' }
      },
      {
        name: '涨跌幅(5日均)',
        type: 'line',
        data: rateMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#e6a23c' }
      },
      {
        name: 'ETF成交额(亿元)',
        type: 'line',
        yAxisIndex: 1,
        data: etfAmounts,
        symbol: 'circle',
        symbolSize: 3,
        lineStyle: { width: 1, opacity: 0.6 },
        itemStyle: { color: '#67c23a' }
      },
      {
        name: '成交额(5日均)',
        type: 'line',
        yAxisIndex: 1,
        data: amountMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#67c23a' }
      }
    ]
  };

  etfChartInstance.setOption(option);
};

// 初始化龙虎榜趋势图：总净额柱状 + 5日均线；净买-净卖 情绪线 + 5日均线
const initDragonTrendChart = () => {
  if (!dragonTrendChart.value) return;

  if (dragonChartInstance) {
    dragonChartInstance.dispose();
  }

  dragonChartInstance = echarts.init(dragonTrendChart.value);

  const raw = historyData.value;
  const dates = raw.map(item => formatChartDate(String(item?.date ?? ''), raw.length));
  const dragonTotalNets = raw.map(item => Number((Number(item.dragon_total_net) / 100000000).toFixed(2)));
  const dragonNetBuyCounts = raw.map(item => Number(item.dragon_net_buy_count) || 0);
  const dragonNetSellCounts = raw.map(item => Number(item.dragon_net_sell_count) || 0);
  const netBuySellDiff = dragonNetBuyCounts.map((b, i) => b - dragonNetSellCounts[i]);
  const netAmountMA = movingAverage(dragonTotalNets, MA_PERIOD);
  const netBuySellMA = movingAverage(netBuySellDiff, MA_PERIOD);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['总净额(亿元)', '总净额(5日均)', '净买-净卖(家数)', '净买-净卖(5日均)'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '15%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: { rotate: raw.length > 25 ? 35 : 0, interval: raw.length > 30 ? Math.ceil(raw.length / 10) : 0 }
    },
    yAxis: [
      { type: 'value', name: '净额(亿元)', position: 'left', splitLine: { lineStyle: { type: 'dashed', opacity: 0.4 } } },
      { type: 'value', name: '净买-净卖(家)', position: 'right', splitLine: { show: false } }
    ],
    series: [
      {
        name: '总净额(亿元)',
        type: 'bar',
        data: dragonTotalNets,
        itemStyle: { color: (p: { value?: number }) => ((p.value ?? 0) >= 0 ? 'rgba(230,162,60,0.7)' : 'rgba(103,194,58,0.5)') }
      },
      {
        name: '总净额(5日均)',
        type: 'line',
        data: netAmountMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 3, color: '#e6a23c' }
      },
      {
        name: '净买-净卖(家数)',
        type: 'line',
        yAxisIndex: 1,
        data: netBuySellDiff,
        symbol: 'circle',
        symbolSize: 3,
        lineStyle: { width: 1, opacity: 0.6 },
        itemStyle: { color: '#909399' }
      },
      {
        name: '净买-净卖(5日均)',
        type: 'line',
        yAxisIndex: 1,
        data: netBuySellMA,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 2, color: '#303133' }
      }
    ]
  };

  dragonChartInstance.setOption(option);
};

// 窗口大小变化时重新调整图表大小
const handleResize = () => {
  marketChartInstance?.resize();
  fundChartInstance?.resize();
  limitChartInstance?.resize();
  volumeChartInstance?.resize();
  etfChartInstance?.resize();
  dragonChartInstance?.resize();
};

// 组件挂载时加载数据
onMounted(() => {
  loadHistoryTrend();
  window.addEventListener('resize', handleResize);
});

// 组件卸载时销毁图表实例
onUnmounted(() => {
  marketChartInstance?.dispose();
  fundChartInstance?.dispose();
  limitChartInstance?.dispose();
  volumeChartInstance?.dispose();
  etfChartInstance?.dispose();
  dragonChartInstance?.dispose();
  window.removeEventListener('resize', handleResize);
});
</script>

<style scoped>
.history-trend-panel {
  margin-bottom: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.panel-title {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}

.loading-container {
  padding: 20px;
}

.charts-container {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.chart-item {
  min-height: 300px;
}

.chart-title {
  font-size: 14px;
  font-weight: bold;
  color: #606266;
  margin-bottom: 10px;
  padding-left: 10px;
  border-left: 3px solid #409eff;
}

.chart {
  width: 100%;
  height: 280px;
}

/* 高频项统计区域 */
.frequent-items-section {
  margin-bottom: 30px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 2px solid #e4e7ed;
}

.section-title {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}

.frequent-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 15px;
}

.frequent-card {
  transition: transform 0.3s;
}

.frequent-card:hover {
  transform: translateY(-3px);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: bold;
  color: #606266;
}

.positive {
  color: #f56c6c;
  font-weight: bold;
}

.negative {
  color: #67c23a;
  font-weight: bold;
}

/* 股票/ETF 可点击跳转详情 */
.stock-link {
  color: #409eff;
  cursor: pointer;
}
.stock-link:hover {
  text-decoration: underline;
}
.stock-code-small {
  margin-left: 6px;
  font-size: 12px;
  color: #909399;
}

@media (max-width: 1200px) {
  .charts-container {
    grid-template-columns: 1fr;
  }

  .frequent-cards {
    grid-template-columns: 1fr;
  }
}
</style>
