<template>
  <el-card shadow="hover" class="history-trend-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-line-chart"></i>
          <span class="panel-title">历史趋势分析</span>
        </div>
        <div class="header-right">
          <el-radio-group v-model="dateMode" size="small" @change="handleDateModeChange" style="margin-right: 10px;">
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
            :disabled-date="disabledDate"
            @change="handleDateRangeChange"
            size="small"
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
              <el-table-column prop="name" label="股票" show-overflow-tooltip />
              <el-table-column prop="appearance_count" label="上榜次数" align="center">
                <template #default="{ row }">
                  <el-tag type="danger" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="total_net_amount" label="累计净额" align="right">
                <template #default="{ row }">
                  <span :class="row.total_net_amount >= 0 ? 'positive' : 'negative'">
                    {{ formatAmount(row.total_net_amount) }}
                  </span>
                </template>
              </el-table-column>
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
              <el-table-column prop="name" label="股票" show-overflow-tooltip />
              <el-table-column prop="appearance_count" label="上榜次数" align="center">
                <template #default="{ row }">
                  <el-tag type="warning" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_fund_amount" label="平均流入" align="right">
                <template #default="{ row }">
                  {{ formatAmount(row.avg_fund_amount) }}
                </template>
              </el-table-column>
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
              <el-table-column prop="name" label="行业" show-overflow-tooltip />
              <el-table-column prop="appearance_count" label="上榜次数" align="center">
                <template #default="{ row }">
                  <el-tag type="primary" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_net_inflow" label="平均流入" align="right">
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
              <el-table-column prop="name" label="概念" show-overflow-tooltip />
              <el-table-column prop="appearance_count" label="上榜次数" align="center">
                <template #default="{ row }">
                  <el-tag type="success" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_net_inflow" label="平均流入" align="right">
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
              <el-table-column prop="name" label="ETF" show-overflow-tooltip />
              <el-table-column prop="appearance_count" label="上榜次数" align="center">
                <template #default="{ row }">
                  <el-tag type="info" size="small">{{ row.appearance_count }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="avg_change_rate" label="平均涨跌" align="right">
                <template #default="{ row }">
                  <span :class="row.avg_change_rate >= 0 ? 'positive' : 'negative'">
                    {{ row.avg_change_rate }}%
                  </span>
                </template>
              </el-table-column>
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
import { getHistoryTrend, type HistoryTrendItem, type FrequentItems } from '@/api/modules/dailyOverview';
import { formatAmount } from '@/utils/formatters';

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
    let params: any = {};

    // 根据日期模式构建参数
    if (dateMode.value === 'custom' && dateRange.value) {
      params = {
        start_date: dateRange.value[0],
        end_date: dateRange.value[1]
      };
    } else {
      params = {
        days: selectedDays.value
      };
    }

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
  } catch (err: any) {
    ElMessage.error(err.message || '网络请求失败');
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

// 初始化市场涨跌趋势图
const initMarketTrendChart = () => {
  if (!marketTrendChart.value) return;

  if (marketChartInstance) {
    marketChartInstance.dispose();
  }

  marketChartInstance = echarts.init(marketTrendChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const upCounts = historyData.value.map(item => Number(item.up_count) || 0);
  const downCounts = historyData.value.map(item => Number(item.down_count) || 0);
  const avgChangeRates = historyData.value.map(item => Number(item.avg_change_rate) || 0);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['上涨家数', '下跌家数', '平均涨跌幅']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: [
      {
        type: 'value',
        name: '家数',
        position: 'left'
      },
      {
        type: 'value',
        name: '涨跌幅(%)',
        position: 'right'
      }
    ],
    series: [
      {
        name: '上涨家数',
        type: 'line',
        data: upCounts,
        smooth: true,
        itemStyle: {
          color: '#f56c6c'
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(245, 108, 108, 0.3)' },
            { offset: 1, color: 'rgba(245, 108, 108, 0.1)' }
          ])
        }
      },
      {
        name: '下跌家数',
        type: 'line',
        data: downCounts,
        smooth: true,
        itemStyle: {
          color: '#67c23a'
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
            { offset: 1, color: 'rgba(103, 194, 58, 0.1)' }
          ])
        }
      },
      {
        name: '平均涨跌幅',
        type: 'line',
        yAxisIndex: 1,
        data: avgChangeRates,
        smooth: true,
        itemStyle: {
          color: '#409eff'
        }
      }
    ]
  };

  marketChartInstance.setOption(option);
};

// 初始化资金流向趋势图
const initFundFlowChart = () => {
  if (!fundFlowChart.value) return;

  if (fundChartInstance) {
    fundChartInstance.dispose();
  }

  fundChartInstance = echarts.init(fundFlowChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const mainInflows = historyData.value.map(item => Number((Number(item.main_inflow) / 100000000).toFixed(2)));
  const retailInflows = historyData.value.map(item => Number((Number(item.retail_inflow) / 100000000).toFixed(2)));

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['主力资金', '散户资金']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: {
      type: 'value',
      name: '资金流向(亿元)'
    },
    series: [
      {
        name: '主力资金',
        type: 'line',
        data: mainInflows,
        smooth: true,
        itemStyle: {
          color: '#e6a23c'
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(230, 162, 60, 0.3)' },
            { offset: 1, color: 'rgba(230, 162, 60, 0.1)' }
          ])
        }
      },
      {
        name: '散户资金',
        type: 'line',
        data: retailInflows,
        smooth: true,
        itemStyle: {
          color: '#909399'
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(144, 147, 153, 0.3)' },
            { offset: 1, color: 'rgba(144, 147, 153, 0.1)' }
          ])
        }
      }
    ]
  };

  fundChartInstance.setOption(option);
};

// 初始化涨停跌停趋势图
const initLimitTrendChart = () => {
  if (!limitTrendChart.value) return;

  if (limitChartInstance) {
    limitChartInstance.dispose();
  }

  limitChartInstance = echarts.init(limitTrendChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const limitUpCounts = historyData.value.map(item => Number(item.limit_up_count) || 0);
  const limitDownCounts = historyData.value.map(item => Number(item.limit_down_count) || 0);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    legend: {
      data: ['涨停', '跌停']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates
    },
    yAxis: {
      type: 'value',
      name: '家数'
    },
    series: [
      {
        name: '涨停',
        type: 'bar',
        data: limitUpCounts,
        itemStyle: {
          color: '#f56c6c'
        }
      },
      {
        name: '跌停',
        type: 'bar',
        data: limitDownCounts,
        itemStyle: {
          color: '#67c23a'
        }
      }
    ]
  };

  limitChartInstance.setOption(option);
};

// 初始化成交量趋势图
const initVolumeTrendChart = () => {
  if (!volumeTrendChart.value) return;

  if (volumeChartInstance) {
    volumeChartInstance.dispose();
  }

  volumeChartInstance = echarts.init(volumeTrendChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const volumes = historyData.value.map(item => Number((Number(item.total_volume) / 100000000).toFixed(2)));
  const amounts = historyData.value.map(item => Number((Number(item.total_amount) / 100000000).toFixed(2)));

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['成交量', '成交额']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: [
      {
        type: 'value',
        name: '成交量(亿股)',
        position: 'left'
      },
      {
        type: 'value',
        name: '成交额(亿元)',
        position: 'right'
      }
    ],
    series: [
      {
        name: '成交量',
        type: 'bar',
        data: volumes,
        itemStyle: {
          color: '#409eff'
        }
      },
      {
        name: '成交额',
        type: 'line',
        yAxisIndex: 1,
        data: amounts,
        smooth: true,
        itemStyle: {
          color: '#e6a23c'
        }
      }
    ]
  };

  volumeChartInstance.setOption(option);
};

// 初始化ETF市场趋势图
const initEtfTrendChart = () => {
  if (!etfTrendChart.value) return;

  if (etfChartInstance) {
    etfChartInstance.dispose();
  }

  etfChartInstance = echarts.init(etfTrendChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const etfCounts = historyData.value.map(item => Number(item.etf_count) || 0);
  const etfAvgChangeRates = historyData.value.map(item => Number(item.etf_avg_change_rate) || 0);
  const etfAmounts = historyData.value.map(item => Number((Number(item.etf_total_amount) / 100000000).toFixed(2)));

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['ETF数量', 'ETF平均涨跌幅', 'ETF成交额']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: [
      {
        type: 'value',
        name: 'ETF数量',
        position: 'left'
      },
      {
        type: 'value',
        name: '涨跌幅(%)',
        position: 'right'
      },
      {
        type: 'value',
        name: '成交额(亿元)',
        position: 'right',
        offset: 60
      }
    ],
    series: [
      {
        name: 'ETF数量',
        type: 'line',
        data: etfCounts,
        smooth: true,
        itemStyle: {
          color: '#409eff'
        }
      },
      {
        name: 'ETF平均涨跌幅',
        type: 'line',
        yAxisIndex: 1,
        data: etfAvgChangeRates,
        smooth: true,
        itemStyle: {
          color: '#e6a23c'
        }
      },
      {
        name: 'ETF成交额',
        type: 'line',
        yAxisIndex: 2,
        data: etfAmounts,
        smooth: true,
        itemStyle: {
          color: '#67c23a'
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
            { offset: 1, color: 'rgba(103, 194, 58, 0.1)' }
          ])
        }
      }
    ]
  };

  etfChartInstance.setOption(option);
};

// 初始化龙虎榜趋势图
const initDragonTrendChart = () => {
  if (!dragonTrendChart.value) return;

  if (dragonChartInstance) {
    dragonChartInstance.dispose();
  }

  dragonChartInstance = echarts.init(dragonTrendChart.value);

  const dates = historyData.value.map(item => (item.date && typeof item.date === 'string') ? item.date : String(item.date ?? ''));
  const dragonTotalCounts = historyData.value.map(item => Number(item.dragon_total_count) || 0);
  const dragonNetBuyCounts = historyData.value.map(item => Number(item.dragon_net_buy_count) || 0);
  const dragonNetSellCounts = historyData.value.map(item => Number(item.dragon_net_sell_count) || 0);
  const dragonTotalNets = historyData.value.map(item => Number((Number(item.dragon_total_net) / 100000000).toFixed(2)));

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['上榜总数', '净买入数', '净卖出数', '总净额']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: [
      {
        type: 'value',
        name: '股票数量',
        position: 'left'
      },
      {
        type: 'value',
        name: '净额(亿元)',
        position: 'right'
      }
    ],
    series: [
      {
        name: '上榜总数',
        type: 'line',
        data: dragonTotalCounts,
        smooth: true,
        itemStyle: {
          color: '#409eff'
        }
      },
      {
        name: '净买入数',
        type: 'line',
        data: dragonNetBuyCounts,
        smooth: true,
        itemStyle: {
          color: '#f56c6c'
        }
      },
      {
        name: '净卖出数',
        type: 'line',
        data: dragonNetSellCounts,
        smooth: true,
        itemStyle: {
          color: '#67c23a'
        }
      },
      {
        name: '总净额',
        type: 'bar',
        yAxisIndex: 1,
        data: dragonTotalNets,
        itemStyle: {
          color: '#e6a23c'
        }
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

@media (max-width: 1200px) {
  .charts-container {
    grid-template-columns: 1fr;
  }

  .frequent-cards {
    grid-template-columns: 1fr;
  }
}
</style>
