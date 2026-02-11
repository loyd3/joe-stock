<template>
  <div class="stock-tracking-detail-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <div class="banner-left">
          <h1 class="banner-title">
            <i class="fa fa-eye banner-icon"></i>
            {{ displayStockName }} ({{ stockCode }})
          </h1>
          <p class="banner-subtitle">
            股票追踪详情 - K线图与技术指标买卖点信号
          </p>
        </div>
        <div class="banner-actions">
          <el-button type="primary" @click="goToAIAnalysis">
            <i class="fa fa-magic"></i> AI分析
          </el-button>
          <el-button type="primary" @click="openViewReportList">
            <i class="fa fa-list-alt"></i> 查看报告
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
          <el-button @click="goBack">
            <i class="fa fa-arrow-left"></i> 返回
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 股票基本信息 -->
    <el-card shadow="hover" class="info-card">
      <el-descriptions :column="4" border size="small">
        <el-descriptions-item label="当前价格">
          <span :class="getPriceClass(stockInfo?.new_price, stockInfo?.pre_close_price)">
            {{ formatPrice(stockInfo?.new_price) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="涨跌幅">
          <span :class="getChangeRateClass(stockInfo?.change_rate)">
            {{ formatChangeRate(stockInfo?.change_rate) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="成交量">{{ formatVolume(stockInfo?.volume) }}</el-descriptions-item>
        <el-descriptions-item label="成交额">{{ formatAmount(stockInfo?.deal_amount) }}</el-descriptions-item>
        <el-descriptions-item label="市盈率">{{ formatNumber(stockInfo?.pe9) }}</el-descriptions-item>
        <el-descriptions-item label="市净率">{{ formatNumber(stockInfo?.pbnewmrq) }}</el-descriptions-item>
        <el-descriptions-item label="ROE">{{ formatPercent(stockInfo?.roe_weight) }}</el-descriptions-item>
        <el-descriptions-item label="行业">{{ stockInfo?.industry || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- K线图和买卖点 -->
    <el-card shadow="hover" class="chart-card">
      <template #header>
        <div class="chart-header">
          <span>K线图与买卖点信号（近{{ klineDays }}天）</span>
          <div class="header-actions">
            <span class="signal-filters">
              <el-checkbox v-model="signalFilterMomentum" size="small">动量三线</el-checkbox>
              <el-checkbox v-model="signalFilterBasic" size="small">基本信号</el-checkbox>
            </span>
            <span class="ai-signal-options">
              <el-checkbox v-model="useAiSignal" size="small">启用AI建议</el-checkbox>
              <span class="ai-weight-wrap">
                <span class="ai-weight-label">AI权重</span>
                <el-slider
                  v-model="aiSignalWeight"
                  :min="0.1"
                  :max="0.2"
                  :step="0.01"
                  :show-tooltip="true"
                  size="small"
                  class="ai-weight-slider"
                />
                <span class="ai-weight-pct">{{ Math.round(aiSignalWeight * 100) }}%</span>
              </span>
            </span>
            <el-select v-model="klineDays" size="small" style="width: 120px; margin-right: 10px" @change="loadData">
              <el-option label="30天" :value="30" />
              <el-option label="60天" :value="60" />
              <el-option label="90天" :value="90" />
              <el-option label="180天" :value="180" />
              <el-option label="360天" :value="360" />
            </el-select>
            <el-button size="small" :loading="klineLoading" @click="loadData(true)">
              <i class="fa fa-refresh"></i> 刷新并重新获取
            </el-button>
            <el-button
              type="success"
              size="small"
              :disabled="!stockCode || !klineData.length"
              :loading="backtestLoading"
              @click="runBacktest"
            >
              <i class="fa fa-line-chart"></i> 信号回测
            </el-button>
          </div>
        </div>
      </template>
      <div v-if="klineOption && Object.keys(klineOption).length > 0" class="kline-zoom-toolbar">
        <span class="kline-zoom-label">图表缩放：</span>
        <el-button size="small" :disabled="!canZoomIn" @click="klineZoomIn">
          <i class="fa fa-search-plus"></i> 放大
        </el-button>
        <el-button size="small" :disabled="!canZoomOut" @click="klineZoomOut">
          <i class="fa fa-search-minus"></i> 缩小
        </el-button>
        <el-button size="small" @click="klineZoomReset">
          <i class="fa fa-compress"></i> 还原
        </el-button>
      </div>
      <div v-loading="klineLoading" class="chart-container">
        <v-chart
          v-if="klineOption && Object.keys(klineOption).length > 0"
          class="kline-chart"
          :option="klineOption"
          :autoload="true"
        />
        <el-empty v-else description="暂无K线数据" />
      </div>
    </el-card>

    <!-- 趋势图 -->
    <el-card shadow="hover" class="trend-card">
      <template #header>
        <div class="chart-header">
          <span>价格趋势与技术指标</span>
          <div class="header-actions">
            <el-radio-group v-model="trendType" size="small" @change="updateTrendChart">
              <el-radio-button label="price">价格趋势</el-radio-button>
              <el-radio-button label="volume">成交量趋势</el-radio-button>
              <el-radio-button label="indicators">技术指标</el-radio-button>
            </el-radio-group>
          </div>
        </div>
      </template>
      <div v-loading="trendLoading" class="chart-container">
        <v-chart
          v-if="trendOption && Object.keys(trendOption).length > 0"
          class="trend-chart"
          :option="trendOption"
          :autoload="true"
        />
        <el-empty v-else description="暂无趋势数据" />
      </div>
    </el-card>

    <!-- AI分析记录 -->
    <el-card shadow="hover" class="ai-analysis-card">
      <template #header>
        <div class="chart-header">
          <span>
            <i class="fa fa-magic"></i> AI分析记录
          </span>
          <div class="header-actions">
            <el-button type="primary" size="small" @click="goToAIAnalysis">
              <i class="fa fa-plus"></i> 一键AI分析
            </el-button>
            <el-button size="small" :loading="analysisLoading" @click="loadAnalysisRecords">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>
      <div v-loading="analysisLoading">
        <el-table v-if="analysisRecords.length > 0" :data="analysisRecords" stripe border size="small">
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="analysis-expand">
                <div v-if="row.reasoning" class="reasoning-text">{{ row.reasoning }}</div>
                <div v-else class="text-muted">暂无详细分析内容</div>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="analysis_date" label="分析日期" width="110" />
          <el-table-column prop="decision" label="决策" width="80">
            <template #default="{ row }">
              <el-tag :type="getDecisionTagType(row.decision)" size="small">
                {{ row.decision || '-' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="confidence" label="置信度" width="90">
            <template #default="{ row }">
              {{ row.confidence != null ? ((row.confidence > 1 ? row.confidence : row.confidence * 100).toFixed(0) + '%') : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="信号" width="120">
            <template #default="{ row }">
              <el-tag v-if="row.buy_signal" type="success" size="small">买</el-tag>
              <el-tag v-if="row.hold_signal" type="info" size="small" style="margin-left: 4px">持</el-tag>
              <el-tag v-if="row.sell_signal" type="danger" size="small" style="margin-left: 4px">卖</el-tag>
              <span v-if="!row.buy_signal && !row.hold_signal && !row.sell_signal">-</span>
            </template>
          </el-table-column>
          <el-table-column prop="current_price" label="当时价" width="90">
            <template #default="{ row }">{{ formatPrice(row.current_price) }}</template>
          </el-table-column>
          <el-table-column prop="risk_level" label="风险" width="80" />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="goToAIAnalysisWithDate(row.analysis_date)">
                查看详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无AI分析记录，点击「一键AI分析」开始分析" />
      </div>
    </el-card>

    <!-- 高级分析 -->
    <el-card shadow="hover" class="advanced-report-card">
      <template #header>
        <div class="chart-header">
          <span>
            <i class="fa fa-file-text-o"></i> 高级分析
          </span>
          <div class="header-actions">
            <el-button type="primary" size="small" :loading="advancedReportLoading" @click="runAdvancedReport">
              <i class="fa fa-plus"></i> 进行高级分析
            </el-button>
            <el-button size="small" :loading="advancedReportListLoading" @click="loadAdvancedReports">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>
      <div v-loading="advancedReportListLoading">
        <el-table v-if="advancedReportList.length > 0" :data="advancedReportList" stripe border size="small">
          <el-table-column prop="created_at" label="生成时间" width="160" />
          <el-table-column prop="name" label="报告名称" min-width="150" show-overflow-tooltip />
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="openReportContent(row)">
                查看
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无高级分析报告，点击「进行高级分析」生成财务深度报告" />
      </div>
    </el-card>

    <!-- 买卖点信号列表 -->
    <el-card shadow="hover" class="signals-card">
      <template #header>
        <div class="chart-header">
          <span>买卖点信号</span>
          <el-tag type="success" size="small">买入: {{ filteredBuySignals.length }}</el-tag>
          <el-tag type="danger" size="small" style="margin-left: 8px">卖出: {{ filteredSellSignals.length }}</el-tag>
        </div>
      </template>
      <el-table :data="allSignals" stripe border size="small">
        <el-table-column prop="date" label="日期" width="120" />
        <el-table-column prop="type" label="信号类型" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.type === 'buy'" type="success" size="small">买入</el-tag>
            <el-tag v-else type="danger" size="small">卖出</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="price" label="价格" width="100">
          <template #default="{ row }">
            {{ formatPrice(row.price) }}
          </template>
        </el-table-column>
        <el-table-column prop="indicator" label="触发指标" width="150" />
        <el-table-column prop="reason" label="信号原因" min-width="200" />
        <el-table-column prop="strength" label="信号强度" width="100">
          <template #default="{ row }">
            <el-rate v-model="row.strength" disabled show-score :max="5" />
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 高级分析：生成中 / 报告展示 -->
    <el-dialog
      v-model="advancedReportDialogVisible"
      class="advanced-report-dialog"
      :title="advancedReportResult ? '高级分析 - 报告' : '高级分析'"
      :width="advancedReportResult ? 'min(90vw, 1100px)' : '420px'"
      :close-on-click-modal="!advancedReportLoading"
      :close-on-press-escape="!advancedReportLoading"
      destroy-on-close
      @close="advancedReportResult = null"
    >
      <div v-if="advancedReportLoading" class="advanced-report-progress">
        <i class="fa fa-spinner fa-spin progress-icon"></i>
        <p class="progress-text">正在生成财务深度报告…</p>
        <p class="progress-hint">预计需要数分钟，请勿关闭页面</p>
      </div>
      <template v-else-if="advancedReportResult">
        <div class="advanced-report-toolbar">
          <el-button v-if="advancedReportResult.download_url" type="primary" size="small" @click="downloadReportPdf(advancedReportResult.download_url)">
            <i class="fa fa-download"></i> 下载 PDF
          </el-button>
        </div>
        <div class="advanced-report-body markdown-content" v-html="formatReportMarkdown(advancedReportResult.report)"></div>
      </template>
    </el-dialog>

    <!-- 查看报告：历史报告列表（与股票详情一致） -->
    <el-dialog
      v-model="viewReportListDialogVisible"
      title="查看报告"
      width="560px"
      destroy-on-close
    >
      <div v-loading="viewReportListLoading" class="view-report-list">
        <el-empty v-if="!viewReportListLoading && viewReportList.length === 0" description="暂无该股票的报告" />
        <el-table v-else :data="viewReportList" stripe max-height="360" @row-click="openReportContentFromList">
          <el-table-column prop="created_at" label="生成时间" width="160" />
          <el-table-column prop="name" label="报告名称" min-width="150" show-overflow-tooltip />
        </el-table>
      </div>
    </el-dialog>

    <!-- 查看报告内容 -->
    <el-dialog
      v-model="viewReportContentDialogVisible"
      title="财务深度报告"
      width="min(90vw, 1100px)"
      destroy-on-close
    >
      <div v-loading="viewReportContentLoading" class="view-report-content">
        <template v-if="!viewReportContentLoading && currentViewReport">
          <div class="advanced-report-actions">
            <span class="report-meta">{{ currentViewReport.name }} · {{ currentViewReport.created_at }}</span>
          </div>
          <div class="advanced-report-body markdown-content" v-html="formatReportMarkdown(currentViewReport.report)"></div>
        </template>
      </div>
    </el-dialog>

    <!-- 信号组合回测结果（与股票详情一致） -->
    <el-dialog
      v-model="backtestDialogVisible"
      title="信号组合回测结果"
      width="520px"
      destroy-on-close
    >
      <template v-if="backtestResult">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="标的">{{ backtestResult.code || stockCode }}</el-descriptions-item>
          <el-descriptions-item label="回测区间">{{ backtestResult.start_date }} ~ {{ backtestResult.end_date }}</el-descriptions-item>
          <el-descriptions-item label="总交易次数">{{ backtestResult.total_trades }}</el-descriptions-item>
          <el-descriptions-item label="胜率(%)">{{ backtestResult.win_rate_pct }}</el-descriptions-item>
          <el-descriptions-item label="盈亏比">{{ backtestResult.risk_reward_ratio }}</el-descriptions-item>
          <el-descriptions-item label="总收益率(%)">{{ backtestResult.total_return_pct }}</el-descriptions-item>
          <el-descriptions-item label="最大回撤(%)">{{ backtestResult.max_drawdown_pct }}</el-descriptions-item>
          <el-descriptions-item label="最终资金">{{ backtestResult.final_capital }}</el-descriptions-item>
          <template v-if="backtestResult.signal_breakdown">
            <el-descriptions-item label="VIP 买入">{{ backtestResult.signal_breakdown.vip_buy_count }} 次</el-descriptions-item>
            <el-descriptions-item label="VIP 买点2（大仓位）">{{ backtestResult.signal_breakdown.vip_buy2_count }} 次</el-descriptions-item>
            <el-descriptions-item label="动量卖出">{{ backtestResult.signal_breakdown.momentum_sell_count }} 次</el-descriptions-item>
            <el-descriptions-item label="清仓信号（破通道中线）">{{ backtestResult.signal_breakdown.momentum_sell_step3_count }} 次</el-descriptions-item>
          </template>
        </el-descriptions>
        <p class="backtest-tip">策略：以 VIP 分批买 + 动量三线卖出为主，辅以基本信号与 AI 建议（权重 10%-20%），顺势/RSI 过滤，仅供参考。</p>
      </template>
    </el-dialog>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import VChart from 'vue-echarts';
import http, { aiAnalysisHttp } from '@/api/http';
import { getStockSignals, getStockBacktest, type BacktestResult } from '@/api/modules/stockData';

interface Signal {
  date: string;
  type: 'buy' | 'sell';
  price: number;
  indicator: string;
  reason: string;
  strength: number;
  /** 信号类型：momentum=动量三线，basic=基本信号，medium_term=中期信号 */
  signal_type?: 'momentum' | 'basic' | 'medium_term';
  /** 动量三线买点1/2/3 */
  buy_point?: number | null;
  /** 动量三线卖点1/2/3 */
  sell_step?: number | null;
}

interface KlineData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  amount: number;
}

const route = useRoute();
const router = useRouter();

const stockCode = ref<string>('');
const stockInfo = ref<any>(null);
const klineData = ref<KlineData[]>([]);
const klineLoading = ref(false);
const klineDays = ref(180);
const buySignals = ref<Signal[]>([]);
const sellSignals = ref<Signal[]>([]);
const trendType = ref('price');
/** 信号显示开关 */
const signalFilterMomentum = ref(true);
const signalFilterBasic = ref(true);
/** 启用 AI 建议（与股票详情一致，参与统一信号计算） */
const useAiSignal = ref(false);
const aiSignalWeight = ref(0.15);
const trendLoading = ref(false);
const indicatorsData = ref<any[]>([]);
const analysisRecords = ref<any[]>([]);
const analysisLoading = ref(false);
/** 高级分析 */
const advancedReportList = ref<{ id: number; code: string; name: string; created_at: string }[]>([]);
const advancedReportListLoading = ref(false);
const advancedReportLoading = ref(false);
const advancedReportDialogVisible = ref(false);
const advancedReportResult = ref<{ report: string; download_url: string | null } | null>(null);
const viewReportContentDialogVisible = ref(false);
const currentViewReport = ref<{ report: string; name: string; created_at: string; download_url: string | null } | null>(null);
const viewReportContentLoading = ref(false);
/** 查看报告列表（与股票详情一致） */
const viewReportListDialogVisible = ref(false);
const viewReportList = ref<{ id: number; code: string; name: string; created_at: string }[]>([]);
const viewReportListLoading = ref(false);
/** 收藏 */
const isFavorite = ref(false);
const favoriteLoading = ref(false);
/** 信号回测 */
const backtestLoading = ref(false);
const backtestDialogVisible = ref(false);
const backtestResult = ref<BacktestResult | null>(null);
/** K线图表缩放（与股票详情一致） */
const klineZoomStart = ref(50);
const klineZoomEnd = ref(100);

/** 展示用股票名：优先 stockInfo.name，其次路由 query.name（从追踪列表带入），最后代码 */
const displayStockName = computed(() =>
  stockInfo.value?.name || (route.query.name as string) || stockCode.value || ''
);

const showSignalByType = (st: string | undefined) => {
  if (st === 'momentum') return signalFilterMomentum.value;
  return signalFilterBasic.value;
};
const filteredBuySignals = computed(() =>
  buySignals.value.filter(s => showSignalByType(s.signal_type))
);
const filteredSellSignals = computed(() =>
  sellSignals.value.filter(s => showSignalByType(s.signal_type))
);
// 所有信号（已过滤）
const allSignals = computed(() => {
  return [...filteredBuySignals.value, ...filteredSellSignals.value].sort((a, b) =>
    new Date(b.date).getTime() - new Date(a.date).getTime()
  );
});

// 趋势图配置
const trendOption = computed(() => {
  if (!klineData.value || klineData.value.length === 0) {
    return {};
  }

  const dates = klineData.value.map(d => d.date);
  
  if (trendType.value === 'price') {
    // 价格趋势图（含动量三线 7/13/40 日）
    const closes = klineData.value.map(d => d.close);
    const ma5 = calculateMA(5, closes);
    const ma7 = calculateMA(7, closes);
    const ma10 = calculateMA(10, closes);
    const ma13 = calculateMA(13, closes);
    const ma20 = calculateMA(20, closes);
    const ma40 = calculateMA(40, closes);
    const ma60 = calculateMA(60, closes);
    
    return {
      title: {
        text: `价格趋势图（近${klineDays.value}天）`,
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: ['收盘价', 'MA5', 'MA7', 'MA10', 'MA13', 'MA20', 'MA40', 'MA60'],
        top: 30
      },
      grid: {
        left: '10%',
        right: '10%',
        bottom: '15%'
      },
      xAxis: {
        type: 'category',
        data: dates,
        boundaryGap: false
      },
      yAxis: {
        type: 'value',
        scale: true
      },
      dataZoom: [
        { type: 'inside', start: 50, end: 100 },
        { show: true, type: 'slider', top: '90%', start: 50, end: 100 }
      ],
      series: [
        {
          name: '收盘价',
          type: 'line',
          data: closes,
          smooth: true,
          lineStyle: { width: 2, color: '#409EFF' },
          itemStyle: { color: '#409EFF' }
        },
        {
          name: 'MA5',
          type: 'line',
          data: ma5,
          smooth: true,
          lineStyle: { width: 1, color: '#FF9800' }
        },
        {
          name: 'MA7',
          type: 'line',
          data: ma7,
          smooth: true,
          lineStyle: { width: 1, color: '#E91E63' }
        },
        {
          name: 'MA10',
          type: 'line',
          data: ma10,
          smooth: true,
          lineStyle: { width: 1, color: '#9C27B0' }
        },
        {
          name: 'MA13',
          type: 'line',
          data: ma13,
          smooth: true,
          lineStyle: { width: 1, color: '#673AB7' }
        },
        {
          name: 'MA20',
          type: 'line',
          data: ma20,
          smooth: true,
          lineStyle: { width: 1, color: '#4CAF50' }
        },
        {
          name: 'MA40',
          type: 'line',
          data: ma40,
          smooth: true,
          lineStyle: { width: 1, color: '#2196F3' }
        },
        {
          name: 'MA60',
          type: 'line',
          data: ma60,
          smooth: true,
          lineStyle: { width: 1, color: '#F44336' }
        }
      ]
    };
  } else if (trendType.value === 'volume') {
    // 成交量趋势图：成交量柱状 + 成交额 + 成交量均线
    const volumes = klineData.value.map(d => d.volume || 0);
    const amounts = klineData.value.map(d => d.amount || 0);
    const volMA5 = calculateMA(5, volumes);
    const volMA10 = calculateMA(10, volumes);

    return {
      title: {
        text: '成交量趋势图',
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        formatter: (params: any) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const idx = params[0]?.dataIndex ?? 0;
          const vol = volumes[idx] ?? 0;
          const amt = amounts[idx] ?? 0;
          const volStr = vol >= 100000000 ? (vol / 100000000).toFixed(2) + '亿'
            : vol >= 10000 ? (vol / 10000).toFixed(2) + '万' : String(vol);
          const amtStr = amt >= 100000000 ? (amt / 100000000).toFixed(2) + '亿'
            : amt >= 10000 ? (amt / 10000).toFixed(2) + '万' : String(amt);
          const lines = params.map((p: any) => {
            if (p.seriesName === '成交量') return `${p.marker}${p.seriesName}: ${volStr}`;
            if (p.seriesName === '成交额') return `${p.marker}${p.seriesName}: ${amtStr}`;
            const v = p.value;
            const vStr = (typeof v === 'number' && v >= 10000) ? (v >= 100000000 ? (v / 100000000).toFixed(2) + '亿' : (v / 10000).toFixed(2) + '万') : String(v);
            return `${p.marker}${p.seriesName}: ${vStr}`;
          });
          return [params[0]?.axisValue, ...lines].join('<br/>');
        }
      },
      legend: {
        data: ['成交量', '成交额', '成交均线5', '成交均线10'],
        top: 30
      },
      grid: {
        left: '10%',
        right: '10%',
        bottom: '15%'
      },
      xAxis: {
        type: 'category',
        data: dates,
        boundaryGap: false
      },
      yAxis: [
        {
          type: 'value',
          name: '成交量',
          position: 'left',
          axisLabel: { formatter: (v: number) => v >= 100000000 ? (v / 100000000).toFixed(0) + '亿' : v >= 10000 ? (v / 10000).toFixed(0) + '万' : String(v) }
        },
        {
          type: 'value',
          name: '成交额',
          position: 'right',
          axisLabel: { formatter: (v: number) => v >= 100000000 ? (v / 100000000).toFixed(1) + '亿' : v >= 10000 ? (v / 10000).toFixed(0) + '万' : String(v) }
        }
      ],
      dataZoom: [
        { type: 'inside', start: 50, end: 100 },
        { show: true, type: 'slider', top: '90%', start: 50, end: 100 }
      ],
      series: [
        {
          name: '成交量',
          type: 'bar',
          yAxisIndex: 0,
          data: volumes,
          itemStyle: {
            color: (params: any) => {
              const index = params.dataIndex;
              const item = klineData.value[index];
              return item.close >= item.open ? '#ef5350' : '#26a69a';
            }
          }
        },
        {
          name: '成交额',
          type: 'line',
          yAxisIndex: 1,
          data: amounts,
          smooth: true,
          lineStyle: { width: 2, color: '#FF9800' }
        },
        {
          name: '成交均线5',
          type: 'line',
          yAxisIndex: 0,
          data: volMA5,
          smooth: true,
          lineStyle: { width: 1, color: '#FF9800' },
          showSymbol: false
        },
        {
          name: '成交均线10',
          type: 'line',
          yAxisIndex: 0,
          data: volMA10,
          smooth: true,
          lineStyle: { width: 1, color: '#9C27B0' },
          showSymbol: false
        }
      ]
    };
  } else if (trendType.value === 'indicators') {
    // 技术指标趋势图：RSI/KDJ(0-100) + MACD(双轴)
    if (!indicatorsData.value || indicatorsData.value.length === 0) {
      return {};
    }

    const indicatorsMap = new Map<string, any>();
    indicatorsData.value.forEach(ind => {
      const d = ind.date != null ? String(ind.date).slice(0, 10) : null;
      if (d) indicatorsMap.set(d, ind);
    });

    const rsiData: number[] = [];
    const macdData: number[] = [];
    const macdsData: number[] = [];
    const macdhData: number[] = [];
    const kdjKData: number[] = [];
    const kdjDData: number[] = [];
    const kdjJData: number[] = [];

    dates.forEach(date => {
      const d = String(date).slice(0, 10);
      const ind = indicatorsMap.get(d);
      rsiData.push(ind?.rsi ?? ind?.rsi_6 ?? ind?.rsi_12 ?? 0);
      macdData.push(ind?.macd ?? 0);
      macdsData.push(ind?.macds ?? 0);
      macdhData.push(ind?.macdh ?? (ind?.macd != null && ind?.macds != null ? ind.macd - ind.macds : 0));
      kdjKData.push(ind?.kdjk ?? 0);
      kdjDData.push(ind?.kdjd ?? 0);
      kdjJData.push(ind?.kdjj ?? 0);
    });

    const legendItems = ['RSI', 'KDJ-K', 'KDJ-D', 'KDJ-J', 'MACD-DIF', 'MACD-DEA', 'MACD柱'];

    return {
      title: {
        text: '技术指标趋势图',
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: legendItems,
        top: 30,
        type: 'scroll'
      },
      grid: {
        left: '10%',
        right: '10%',
        bottom: '15%'
      },
      xAxis: {
        type: 'category',
        data: dates,
        boundaryGap: false
      },
      yAxis: [
        {
          type: 'value',
          name: 'RSI/KDJ',
          min: 0,
          max: 100,
          position: 'left',
          axisLine: { show: true },
          splitLine: { show: false }
        },
        {
          type: 'value',
          name: 'MACD',
          position: 'right',
          scale: true,
          axisLine: { show: true },
          splitLine: { show: false }
        }
      ],
      dataZoom: [
        { type: 'inside', start: 50, end: 100 },
        { show: true, type: 'slider', top: '90%', start: 50, end: 100 }
      ],
      series: [
        {
          name: 'RSI',
          type: 'line',
          yAxisIndex: 0,
          data: rsiData,
          smooth: true,
          lineStyle: { width: 2, color: '#409EFF' },
          markLine: {
            data: [
              { yAxis: 70, name: '超买' },
              { yAxis: 30, name: '超卖' }
            ],
            lineStyle: { type: 'dashed', opacity: 0.5 }
          }
        },
        {
          name: 'KDJ-K',
          type: 'line',
          yAxisIndex: 0,
          data: kdjKData,
          smooth: true,
          lineStyle: { width: 1, color: '#9C27B0' },
          showSymbol: false
        },
        {
          name: 'KDJ-D',
          type: 'line',
          yAxisIndex: 0,
          data: kdjDData,
          smooth: true,
          lineStyle: { width: 1, color: '#4CAF50' },
          showSymbol: false
        },
        {
          name: 'KDJ-J',
          type: 'line',
          yAxisIndex: 0,
          data: kdjJData,
          smooth: true,
          lineStyle: { width: 1, color: '#FF9800' },
          showSymbol: false
        },
        {
          name: 'MACD-DIF',
          type: 'line',
          yAxisIndex: 1,
          data: macdData,
          smooth: true,
          lineStyle: { width: 2, color: '#2196F3' },
          showSymbol: false
        },
        {
          name: 'MACD-DEA',
          type: 'line',
          yAxisIndex: 1,
          data: macdsData,
          smooth: true,
          lineStyle: { width: 1, color: '#FF9800' },
          showSymbol: false
        },
        {
          name: 'MACD柱',
          type: 'bar',
          yAxisIndex: 1,
          data: macdhData,
          itemStyle: {
            color: (params: any) => (params.value >= 0 ? '#ef5350' : '#26a69a')
          }
        }
      ]
    };
  }
  
  return {};
});

const updateTrendChart = () => {
  // 趋势图类型切换时，computed会自动更新
};

// K线图配置
const klineOption = computed(() => {
  if (!klineData.value || klineData.value.length === 0) {
    return {};
  }

  const dates = klineData.value.map(d => d.date);
  const candlestickData = klineData.value.map(d => [d.open, d.close, d.low, d.high]);

  // 计算均线（含动量三线 7/13/40 日）
  const ma5 = calculateMA(5, klineData.value.map(d => d.close));
  const ma7 = calculateMA(7, klineData.value.map(d => d.close));
  const ma10 = calculateMA(10, klineData.value.map(d => d.close));
  const ma13 = calculateMA(13, klineData.value.map(d => d.close));
  const ma20 = calculateMA(20, klineData.value.map(d => d.close));
  const ma40 = calculateMA(40, klineData.value.map(d => d.close));
  const ma60 = calculateMA(60, klineData.value.map(d => d.close));

  // 买卖点标注
  const buyMarkers: any[] = [];
  const sellMarkers: any[] = [];

  filteredBuySignals.value.forEach(signal => {
    const index = dates.indexOf(signal.date);
    if (index >= 0) {
      const isMomentum = signal.signal_type === 'momentum';
      const strLabel = isMomentum
        ? '买'
        : (signal.strength >= 1 ? `买(${signal.strength})` : '买');
      buyMarkers.push({
        coord: [index, signal.price],
        value: signal.price,
        itemStyle: {
          color: isMomentum ? '#389e0d' : '#67C23A',
          borderColor: isMomentum ? '#389e0d' : '#67C23A',
          borderWidth: isMomentum ? 2 : 1
        },
        symbol: isMomentum ? 'diamond' : 'triangle',
        symbolSize: isMomentum ? 20 : 18,
        label: {
          show: true,
          position: 'bottom',
          formatter: strLabel,
          color: isMomentum ? '#389e0d' : '#67C23A',
          fontSize: isMomentum ? 10 : 11,
          fontWeight: 'bold'
        }
      });
    }
  });

  filteredSellSignals.value.forEach(signal => {
    const index = dates.indexOf(signal.date);
    if (index >= 0) {
      const isMomentum = signal.signal_type === 'momentum';
      const strLabel = isMomentum
          ? '卖'
          : (signal.strength >= 1 ? `卖(${signal.strength})` : '卖');
      sellMarkers.push({
        coord: [index, signal.price],
        value: signal.price,
        itemStyle: {
          color: isMomentum ? '#cf1322' : '#F56C6C',
          borderColor: isMomentum ? '#cf1322' : '#F56C6C',
          borderWidth: isMomentum ? 2 : 1
        },
        symbol: isMomentum ? 'diamond' : 'triangle',
        symbolRotate: 180,
        symbolSize: isMomentum ? 20 : 18,
        label: {
          show: true,
          position: 'top',
          formatter: strLabel,
          color: isMomentum ? '#cf1322' : '#F56C6C',
          fontSize: isMomentum ? 10 : 11,
          fontWeight: 'bold'
        }
      });
    }
  });

  return {
    title: {
      text: `${stockCode.value} K线图（近${klineDays.value}天）`,
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['K线', 'MA5', 'MA7', 'MA10', 'MA13', 'MA20', 'MA40', 'MA60'],
      top: 30
    },
    grid: {
      left: '10%',
      right: '10%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: dates,
      scale: true,
      boundaryGap: false
    },
    yAxis: {
      type: 'value',
      scale: true,
      splitArea: { show: true }
    },
    dataZoom: [
      {
        type: 'inside',
        start: klineZoomStart.value,
        end: klineZoomEnd.value
      },
      {
        show: true,
        type: 'slider',
        top: '90%',
        start: klineZoomStart.value,
        end: klineZoomEnd.value
      }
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
        },
        markPoint: {
          data: [...buyMarkers, ...sellMarkers]
        }
      },
      {
        name: 'MA5',
        type: 'line',
        data: ma5,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA7',
        type: 'line',
        data: ma7,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA10',
        type: 'line',
        data: ma10,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA13',
        type: 'line',
        data: ma13,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA20',
        type: 'line',
        data: ma20,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA40',
        type: 'line',
        data: ma40,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA60',
        type: 'line',
        data: ma60,
        smooth: true,
        lineStyle: { width: 1 }
      }
    ]
  };
});

// 计算均线
function calculateMA(period: number, data: number[]): number[] {
  const result: number[] = [];
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(NaN);
    } else {
      const sum = data.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
      result.push(sum / period);
    }
  }
  return result;
}

// 统一加载：基本信息 + K线 + 技术指标（并行请求，减少等待时间）
// forceRefresh: true 时强制从网络重新获取数据并覆盖缓存
const loadData = async (forceRefresh = false) => {
  if (!stockCode.value) return;
  klineLoading.value = true;
  trendLoading.value = true;
  try {
    const today = new Date().toISOString().slice(0, 10);
    const startDate = new Date(Date.now() - klineDays.value * 24 * 3600 * 1000).toISOString().slice(0, 10);

    // 并行请求：股票详情 + 买卖点信号（刷新时传 refresh=true 强制重新拉取，并传 stock_name 供后端保存）
    const nameForRefresh = (stockInfo.value?.name || (route.query.name as string) || '').trim();
    const [res, sigRes] = await Promise.all([
      http.get('/api/stock-detail/save', {
        params: {
          code: stockCode.value,
          type: 'all',
          days: klineDays.value,
          refresh: forceRefresh ? 'true' : 'false',
          ...(forceRefresh && nameForRefresh ? { stock_name: nameForRefresh } : {})
        }
      }),
      getStockSignals({
        code: stockCode.value,
        start_date: startDate,
        end_date: today,
        signal_threshold: 1,
        strategy_mode: 'momentum_three_line',
        use_ai_signal: useAiSignal.value,
        ai_signal_weight: aiSignalWeight.value
      }).catch(() => null)
    ]);

    if (!res || (res as unknown as { status?: string })?.status !== 'success' || !res.data) {
      ElMessage.error('加载数据失败');
      return;
    }

    const d = res.data;

    // 基本信息（确保有 name：接口可能返回 stockName，或从路由 query 带入）
    const resData = d as { basicInfo?: { name?: string }; stockName?: string };
    if (resData.basicInfo) {
      const name = resData.basicInfo.name || resData.stockName || (route.query.name as string) || '';
      stockInfo.value = { ...resData.basicInfo, name: name || resData.basicInfo.name };
    } else if (resData.stockName || route.query.name) {
      stockInfo.value = { name: resData.stockName || (route.query.name as string) };
    }

    // K线（必选）
    const kline = d.klineInfo;
    if (kline && Array.isArray(kline) && kline.length > 0) {
      klineData.value = kline;
    } else {
      klineData.value = [];
      ElMessage.warning('暂无K线数据');
    }

    // 技术指标序列（用于信号计算，与K线天数一致）
    const series = d.indicatorsInfoSeries ?? d.indicatorsInfo;
    const indList = Array.isArray(series) ? series : (series ? [series] : []);
    indicatorsData.value = indList;

    // 统一信号：与回测一致，仅使用后端 API 结果；API 失败或无数据时用本地计算兜底
    const data = (sigRes as any)?.data;
    const backendBuy = (data?.buyPoints || []).map((p: { date: string; value: number; suggested_weight?: number | null; signal_type?: 'momentum' | 'basic'; buy_point?: number | null }) => ({
      date: p.date,
      type: 'buy' as const,
      price: p.value,
      indicator: p.signal_type === 'momentum' ? '买' : '基本信号',
      reason: '与回测一致的统一信号',
      strength: p.suggested_weight != null ? Math.min(5, Math.round(p.suggested_weight * 10)) : 2,
      signal_type: p.signal_type,
      buy_point: p.buy_point
    }));
    const backendSell = (data?.sellPoints || []).map((p: { date: string; value: number; suggested_weight?: number | null; signal_type?: 'momentum' | 'basic'; sell_step?: number | null }) => ({
      date: p.date,
      type: 'sell' as const,
      price: p.value,
      indicator: p.signal_type === 'momentum' ? '卖' : '基本信号',
      reason: '与回测一致的统一信号',
      strength: p.suggested_weight != null ? Math.min(5, Math.round(p.suggested_weight * 10)) : 2,
      signal_type: p.signal_type,
      sell_step: p.sell_step
    }));
    const hasBackendSignals = backendBuy.length > 0 || backendSell.length > 0;
    if (hasBackendSignals) {
      buySignals.value = backendBuy;
      sellSignals.value = backendSell;
    } else {
      if (indList.length >= 60) generateSignalsWithIndicators(indList);
      else generateSignals();
    }
  } catch (error: any) {
    ElMessage.error('加载数据失败: ' + (error?.message || '未知错误'));
  } finally {
    klineLoading.value = false;
    trendLoading.value = false;
  }
};

// 仅重新拉取买卖点信号（切换 AI 建议或权重时调用，不重载 K 线）
const refetchSignalsOnly = async () => {
  if (!stockCode.value || !klineData.value?.length) return;
  const today = new Date().toISOString().slice(0, 10);
  const startDate = new Date(Date.now() - klineDays.value * 24 * 3600 * 1000).toISOString().slice(0, 10);
  try {
    const sigRes = await getStockSignals({
      code: stockCode.value,
      start_date: startDate,
      end_date: today,
      signal_threshold: 1,
      strategy_mode: 'momentum_three_line',
      use_ai_signal: useAiSignal.value,
      ai_signal_weight: aiSignalWeight.value
    }).catch(() => null);
    const data = (sigRes as any)?.data;
    const backendBuy = (data?.buyPoints || []).map((p: { date: string; value: number; suggested_weight?: number | null; signal_type?: 'momentum' | 'basic'; buy_point?: number | null }) => ({
      date: p.date,
      type: 'buy' as const,
      price: p.value,
      indicator: p.signal_type === 'momentum' ? '买' : '基本信号',
      reason: '与回测一致的统一信号',
      strength: p.suggested_weight != null ? Math.min(5, Math.round(p.suggested_weight * 10)) : 2,
      signal_type: p.signal_type,
      buy_point: p.buy_point
    }));
    const backendSell = (data?.sellPoints || []).map((p: { date: string; value: number; suggested_weight?: number | null; signal_type?: 'momentum' | 'basic'; sell_step?: number | null }) => ({
      date: p.date,
      type: 'sell' as const,
      price: p.value,
      indicator: p.signal_type === 'momentum' ? '卖' : '基本信号',
      reason: '与回测一致的统一信号',
      strength: p.suggested_weight != null ? Math.min(5, Math.round(p.suggested_weight * 10)) : 2,
      signal_type: p.signal_type,
      sell_step: p.sell_step
    }));
    const hasBackendSignals = backendBuy.length > 0 || backendSell.length > 0;
    if (hasBackendSignals) {
      buySignals.value = backendBuy;
      sellSignals.value = backendSell;
    }
  } catch {
    // 静默失败，保留当前信号
  }
};

watch([useAiSignal, aiSignalWeight], () => {
  refetchSignalsOnly();
});

// 使用技术指标序列生成买卖点信号（更准确、更全）
const generateSignalsWithIndicators = (indicatorsSeries: any[]) => {
  if (!klineData.value || klineData.value.length < 60 || !indicatorsSeries || indicatorsSeries.length === 0) {
    generateSignals(); // 回退到基础方法
    return;
  }

  buySignals.value = [];
  sellSignals.value = [];

  // 将指标数据按日期建立索引
  const indicatorsMap = new Map<string, any>();
  indicatorsSeries.forEach((ind: any) => {
    if (ind && ind.date) {
      indicatorsMap.set(String(ind.date), ind);
    }
  });

  // 计算均线
  const closes = klineData.value.map(d => d.close);
  const ma5 = calculateMA(5, closes);
  const ma10 = calculateMA(10, closes);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);

  // 遍历数据生成信号
  for (let i = 60; i < klineData.value.length; i++) {
    const data = klineData.value[i];
    const date = data.date;
    const price = data.close;
    const prevData = klineData.value[i - 1];
    const indicators = indicatorsMap.get(String(date));
    const prevIndicators = prevData ? indicatorsMap.get(String(prevData.date)) : null;

    if (!indicators) continue;

    const rsi = indicators.rsi ?? indicators.rsi_6 ?? indicators.rsi_12;
    const wr = indicators.wr_14 ?? indicators.wr_10 ?? indicators.wr_6;

    // 买入信号
    const buyReasons: string[] = [];
    let buyStrength = 0;

    if (i >= 60 && ma5[i] > ma10[i] && ma10[i] > ma20[i] && ma20[i] > ma60[i]) {
      buyReasons.push('均线多头排列');
      buyStrength += 1;
    }
    if (price > ma20[i] && prevData && prevData.close <= ma20[i - 1]) {
      buyReasons.push('突破20日均线');
      buyStrength += 1;
    }
    if (rsi != null && rsi < 30 && rsi > 20) {
      buyReasons.push('RSI超卖');
      buyStrength += 1;
    }
    if (indicators.macd != null && indicators.macds != null && prevIndicators &&
        indicators.macd > indicators.macds && prevIndicators.macd <= prevIndicators.macds) {
      buyReasons.push('MACD金叉');
      buyStrength += 2;
    }
    if (indicators.kdjk != null && indicators.kdjd != null && prevIndicators &&
        indicators.kdjk < 30 && indicators.kdjd < 30 &&
        indicators.kdjk > indicators.kdjd && prevIndicators.kdjk <= prevIndicators.kdjd) {
      buyReasons.push('KDJ低位金叉');
      buyStrength += 1;
    }
    if (indicators.boll_lb != null && price <= indicators.boll_lb * 1.02) {
      buyReasons.push('触及布林带下轨');
      buyStrength += 1;
    }
    if (indicators.cci != null && indicators.cci < -100) {
      buyReasons.push('CCI超卖');
      buyStrength += 1;
    }
    if (wr != null && wr > 80) {
      buyReasons.push('WR超卖');
      buyStrength += 1;
    }

    if (buyReasons.length > 0 && buyStrength >= 2) {
      buySignals.value.push({
        date,
        type: 'buy',
        price,
        indicator: buyReasons.join('、'),
        reason: buyReasons.join('；'),
        strength: Math.min(5, buyStrength)
      });
    }

    // 卖出信号
    const sellReasons: string[] = [];
    let sellStrength = 0;

    if (i >= 60 && ma5[i] < ma10[i] && ma10[i] < ma20[i] && ma20[i] < ma60[i]) {
      sellReasons.push('均线空头排列');
      sellStrength += 1;
    }
    if (price < ma20[i] && prevData && prevData.close >= ma20[i - 1]) {
      sellReasons.push('跌破20日均线');
      sellStrength += 1;
    }
    if (rsi != null && rsi > 70 && rsi < 80) {
      sellReasons.push('RSI超买');
      sellStrength += 1;
    }
    if (indicators.macd != null && indicators.macds != null && prevIndicators &&
        indicators.macd < indicators.macds && prevIndicators.macd >= prevIndicators.macds) {
      sellReasons.push('MACD死叉');
      sellStrength += 2;
    }
    if (indicators.kdjk != null && indicators.kdjd != null && prevIndicators &&
        indicators.kdjk > 70 && indicators.kdjd > 70 &&
        indicators.kdjk < indicators.kdjd && prevIndicators.kdjk >= prevIndicators.kdjd) {
      sellReasons.push('KDJ高位死叉');
      sellStrength += 1;
    }
    if (indicators.boll_ub != null && price >= indicators.boll_ub * 0.98) {
      sellReasons.push('触及布林带上轨');
      sellStrength += 1;
    }
    if (indicators.cci != null && indicators.cci > 100) {
      sellReasons.push('CCI超买');
      sellStrength += 1;
    }
    if (wr != null && wr < 20) {
      sellReasons.push('WR超买');
      sellStrength += 1;
    }

    if (sellReasons.length > 0 && sellStrength >= 2) {
      sellSignals.value.push({
        date,
        type: 'sell',
        price,
        indicator: sellReasons.join('、'),
        reason: sellReasons.join('；'),
        strength: Math.min(5, sellStrength)
      });
    }
  }
};

// 生成买卖点信号（基础方法，不使用技术指标）
const generateSignals = () => {
  if (!klineData.value || klineData.value.length < 60) return;

  buySignals.value = [];
  sellSignals.value = [];

  // 计算技术指标
  const closes = klineData.value.map(d => d.close);
  const highs = klineData.value.map(d => d.high);
  const lows = klineData.value.map(d => d.low);
  const volumes = klineData.value.map(d => d.volume);

  // 计算均线
  const ma5 = calculateMA(5, closes);
  const ma10 = calculateMA(10, closes);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);

  // 计算RSI
  const rsi = calculateRSI(closes, 14);

  // 计算MACD
  const macd = calculateMACD(closes);

  // 计算KDJ
  const kdj = calculateKDJ(highs, lows, closes);

  // 遍历数据生成信号
  for (let i = 60; i < klineData.value.length; i++) {
    const data = klineData.value[i];
    const date = data.date;
    const price = data.close;

    // 买入信号
    const buyReasons: string[] = [];
    let buyStrength = 0;

    // 1. 均线多头排列
    if (i >= 60 && ma5[i] > ma10[i] && ma10[i] > ma20[i] && ma20[i] > ma60[i]) {
      buyReasons.push('均线多头排列');
      buyStrength += 1;
    }

    // 2. 价格突破均线
    if (price > ma20[i] && klineData.value[i-1].close <= ma20[i-1]) {
      buyReasons.push('突破20日均线');
      buyStrength += 1;
    }

    // 3. RSI超卖
    if (rsi[i] < 30 && rsi[i] > 20) {
      buyReasons.push('RSI超卖');
      buyStrength += 1;
    }

    // 4. MACD金叉
    if (macd.macd[i] > macd.signal[i] && macd.macd[i-1] <= macd.signal[i-1]) {
      buyReasons.push('MACD金叉');
      buyStrength += 2;
    }

    // 5. KDJ低位金叉
    if (kdj.k[i] < 30 && kdj.d[i] < 30 && kdj.k[i] > kdj.d[i] && kdj.k[i-1] <= kdj.d[i-1]) {
      buyReasons.push('KDJ低位金叉');
      buyStrength += 1;
    }

    // 6. 放量上涨
    if (i > 0 && data.volume > volumes.slice(Math.max(0, i-20), i).reduce((a, b) => a + b, 0) / 20 * 1.5) {
      if (data.close > klineData.value[i-1].close) {
        buyReasons.push('放量上涨');
        buyStrength += 1;
      }
    }

    if (buyReasons.length > 0 && buyStrength >= 2) {
      buySignals.value.push({
        date,
        type: 'buy',
        price,
        indicator: buyReasons.join('、'),
        reason: buyReasons.join('；'),
        strength: Math.min(5, buyStrength)
      });
    }

    // 卖出信号
    const sellReasons: string[] = [];
    let sellStrength = 0;

    // 1. 均线空头排列
    if (i >= 60 && ma5[i] < ma10[i] && ma10[i] < ma20[i] && ma20[i] < ma60[i]) {
      sellReasons.push('均线空头排列');
      sellStrength += 1;
    }

    // 2. 价格跌破均线
    if (price < ma20[i] && klineData.value[i-1].close >= ma20[i-1]) {
      sellReasons.push('跌破20日均线');
      sellStrength += 1;
    }

    // 3. RSI超买
    if (rsi[i] > 70 && rsi[i] < 80) {
      sellReasons.push('RSI超买');
      sellStrength += 1;
    }

    // 4. MACD死叉
    if (macd.macd[i] < macd.signal[i] && macd.macd[i-1] >= macd.signal[i-1]) {
      sellReasons.push('MACD死叉');
      sellStrength += 2;
    }

    // 5. KDJ高位死叉
    if (kdj.k[i] > 70 && kdj.d[i] > 70 && kdj.k[i] < kdj.d[i] && kdj.k[i-1] >= kdj.d[i-1]) {
      sellReasons.push('KDJ高位死叉');
      sellStrength += 1;
    }

    // 6. 放量下跌
    if (i > 0 && data.volume > volumes.slice(Math.max(0, i-20), i).reduce((a, b) => a + b, 0) / 20 * 1.5) {
      if (data.close < klineData.value[i-1].close) {
        sellReasons.push('放量下跌');
        sellStrength += 1;
      }
    }

    if (sellReasons.length > 0 && sellStrength >= 2) {
      sellSignals.value.push({
        date,
        type: 'sell',
        price,
        indicator: sellReasons.join('、'),
        reason: sellReasons.join('；'),
        strength: Math.min(5, sellStrength)
      });
    }
  }
};

// 计算RSI
function calculateRSI(prices: number[], period: number): number[] {
  const result: number[] = [];
  const gains: number[] = [];
  const losses: number[] = [];

  for (let i = 1; i < prices.length; i++) {
    const change = prices[i] - prices[i - 1];
    gains.push(change > 0 ? change : 0);
    losses.push(change < 0 ? -change : 0);
  }

  for (let i = 0; i < prices.length; i++) {
    if (i < period) {
      result.push(50);
    } else {
      const avgGain = gains.slice(i - period, i).reduce((a, b) => a + b, 0) / period;
      const avgLoss = losses.slice(i - period, i).reduce((a, b) => a + b, 0) / period;
      if (avgLoss === 0) {
        result.push(100);
      } else {
        const rs = avgGain / avgLoss;
        result.push(100 - (100 / (1 + rs)));
      }
    }
  }
  return result;
}

// 计算MACD
function calculateMACD(prices: number[]): { macd: number[], signal: number[], histogram: number[] } {
  const ema12 = calculateEMA(prices, 12);
  const ema26 = calculateEMA(prices, 26);
  const macd = ema12.map((v, i) => v - ema26[i]);
  const signal = calculateEMA(macd, 9);
  const histogram = macd.map((v, i) => v - signal[i]);
  return { macd, signal, histogram };
}

// 计算EMA
function calculateEMA(prices: number[], period: number): number[] {
  const result: number[] = [];
  const multiplier = 2 / (period + 1);
  let ema = prices[0];
  result.push(ema);
  
  for (let i = 1; i < prices.length; i++) {
    ema = (prices[i] - ema) * multiplier + ema;
    result.push(ema);
  }
  return result;
}

// 计算KDJ
function calculateKDJ(highs: number[], lows: number[], closes: number[]): { k: number[], d: number[], j: number[] } {
  const k: number[] = [];
  const d: number[] = [];
  const j: number[] = [];
  const period = 9;

  for (let i = 0; i < closes.length; i++) {
    if (i < period - 1) {
      k.push(50);
      d.push(50);
      j.push(50);
    } else {
      const high = Math.max(...highs.slice(i - period + 1, i + 1));
      const low = Math.min(...lows.slice(i - period + 1, i + 1));
      const rsv = ((closes[i] - low) / (high - low)) * 100;
      const kValue = (k[i - 1] * 2 + rsv) / 3;
      const dValue = (d[i - 1] * 2 + kValue) / 3;
      const jValue = 3 * kValue - 2 * dValue;
      k.push(kValue);
      d.push(dValue);
      j.push(jValue);
    }
  }
  return { k, d, j };
}

// 格式化函数
const formatPrice = (price?: number) => {
  if (price === null || price === undefined) return '-';
  return price.toFixed(2);
};

const formatChangeRate = (rate?: number) => {
  if (rate === null || rate === undefined) return '-';
  const sign = rate >= 0 ? '+' : '';
  return `${sign}${rate.toFixed(2)}%`;
};

const formatVolume = (volume?: number) => {
  if (!volume) return '-';
  if (volume >= 100000000) return (volume / 100000000).toFixed(2) + '亿';
  if (volume >= 10000) return (volume / 10000).toFixed(2) + '万';
  return volume.toString();
};

const formatAmount = (amount?: number) => {
  if (!amount) return '-';
  if (amount >= 100000000) return (amount / 100000000).toFixed(2) + '亿';
  if (amount >= 10000) return (amount / 10000).toFixed(2) + '万';
  return amount.toString();
};

const formatPercent = (value?: number) => {
  if (value === null || value === undefined) return '-';
  return value.toFixed(2) + '%';
};

const formatNumber = (value?: number) => {
  if (value === null || value === undefined) return '-';
  return value.toFixed(2);
};

const getPriceClass = (price?: number, preClose?: number) => {
  if (!price || !preClose) return '';
  return price >= preClose ? 'price-up' : 'price-down';
};

const getChangeRateClass = (rate?: number) => {
  if (rate === null || rate === undefined) return '';
  return rate >= 0 ? 'price-up' : 'price-down';
};

const goBack = () => {
  if (window.history.length > 1) {
    router.back();
  } else {
    router.push('/stock-tracking');
  }
};

// 一键进入 AI 分析页
const goToAIAnalysis = () => {
  if (!stockCode.value) {
    ElMessage.warning('请先选择股票');
    return;
  }
  router.push({
    path: '/ai-analysis',
    query: {
      code: stockCode.value,
      name: (route.query.name as string) || stockInfo.value?.name || ''
    }
  });
};

// 带日期进入 AI 分析页
const goToAIAnalysisWithDate = (date: string) => {
  if (!stockCode.value) return;
  router.push({
    path: '/ai-analysis',
    query: {
      code: stockCode.value,
      name: (route.query.name as string) || stockInfo.value?.name || '',
      date: date || ''
    }
  });
};

// 加载追踪分析记录
const loadAnalysisRecords = async () => {
  if (!stockCode.value) return;
  analysisLoading.value = true;
  try {
    const res: any = await http.get('/api/stock-tracking/analysis', {
      params: { code: stockCode.value, limit: 20 }
    });
    const data = (res as any)?.data;
    analysisRecords.value = Array.isArray(data) ? data : [];
  } catch {
    analysisRecords.value = [];
  } finally {
    analysisLoading.value = false;
  }
};

// 加载高级分析报告列表
const loadAdvancedReports = async () => {
  if (!stockCode.value) return;
  advancedReportListLoading.value = true;
  try {
    const res = await http.get('/api/financial-report/stock-reports', { params: { code: stockCode.value } }) as { status?: string; list?: typeof advancedReportList.value };
    if (res?.status === 'success' && Array.isArray(res?.list)) {
      advancedReportList.value = res.list;
    } else {
      advancedReportList.value = [];
    }
  } catch {
    advancedReportList.value = [];
    ElMessage.error('获取报告列表失败');
  } finally {
    advancedReportListLoading.value = false;
  }
};

// 进行高级分析
const runAdvancedReport = async () => {
  if (!stockCode.value) {
    ElMessage.warning('请先选择股票');
    return;
  }
  advancedReportLoading.value = true;
  advancedReportResult.value = null;
  advancedReportDialogVisible.value = true;
  try {
    const name = (route.query.name as string) || stockInfo.value?.name || '';
    const res = await aiAnalysisHttp.post('/api/financial-report/stock-report', {
      code: stockCode.value,
      name
    }) as { status?: string; report_id?: number; download_url?: string; report?: string; message?: string };
    if (res?.status === 'success') {
      advancedReportResult.value = {
        report: res?.report ?? '',
        download_url: res?.download_url ?? null
      };
      ElMessage.success(res?.message || '报告已生成');
      loadAdvancedReports();
    } else {
      ElMessage.error((res as any)?.message || '高级分析失败');
      advancedReportDialogVisible.value = false;
    }
  } catch (e: any) {
    const msg = e?.response?.data?.message || e?.message || '高级分析请求失败';
    ElMessage.error(msg);
    advancedReportDialogVisible.value = false;
  } finally {
    advancedReportLoading.value = false;
  }
};

// 查看报告：打开历史列表（与股票详情一致）
const openViewReportList = async () => {
  if (!stockCode.value) return;
  viewReportListDialogVisible.value = true;
  viewReportList.value = [];
  viewReportListLoading.value = true;
  try {
    const res = await http.get('/api/financial-report/stock-reports', { params: { code: stockCode.value } }) as { status?: string; list?: typeof viewReportList.value };
    if (res?.status === 'success' && Array.isArray(res?.list)) viewReportList.value = res.list;
  } catch {
    ElMessage.error('获取报告列表失败');
  } finally {
    viewReportListLoading.value = false;
  }
};
const openReportContentFromList = (row: { id: number }) => {
  openReportContent(row);
};

// 查看报告内容
const openReportContent = async (row: { id: number }) => {
  viewReportContentDialogVisible.value = true;
  currentViewReport.value = null;
  viewReportContentLoading.value = true;
  try {
    const res = await http.get(`/api/financial-report/report/${row.id}`) as { status?: string; report?: string; name?: string; created_at?: string; download_url?: string };
    if (res?.status === 'success') {
      currentViewReport.value = {
        report: res?.report ?? '',
        name: res?.name ?? '',
        created_at: res?.created_at ?? '',
        download_url: res?.download_url ?? null
      };
    } else {
      ElMessage.error('获取报告失败');
    }
  } catch {
    ElMessage.error('获取报告失败');
  } finally {
    viewReportContentLoading.value = false;
  }
};

function downloadReportPdf(url: string | null) {
  if (url) window.open(url, '_blank');
  else ElMessage.warning('暂无 PDF');
}

// 收藏（与股票详情一致）
const checkFavoriteStatus = async () => {
  if (!stockCode.value) return;
  try {
    const response = await http.get('/api/favorites');
    if (response) {
      if (Array.isArray(response)) {
        isFavorite.value = response.some((fav: any) => fav.code === stockCode.value);
      } else if ((response as any).data && Array.isArray((response as any).data)) {
        isFavorite.value = (response as any).data.some((fav: any) => fav.code === stockCode.value);
      } else {
        isFavorite.value = false;
      }
    }
  } catch {
    isFavorite.value = false;
  }
};
const toggleFavorite = async () => {
  if (!stockCode.value) return;
  favoriteLoading.value = true;
  try {
    const otype = isFavorite.value ? '1' : '0';
    await http.get('/control/attention', { params: { otype, code: stockCode.value } });
    isFavorite.value = !isFavorite.value;
    ElMessage.success(isFavorite.value ? '已收藏' : '已取消收藏');
  } catch {
    ElMessage.error('收藏操作失败');
  } finally {
    favoriteLoading.value = false;
  }
};

// 信号回测（与股票详情一致）
function getBacktestDates(): { start_date: string; end_date: string } {
  const end = new Date();
  const start = new Date(end);
  start.setDate(start.getDate() - klineDays.value);
  return {
    start_date: start.toISOString().slice(0, 10),
    end_date: end.toISOString().slice(0, 10)
  };
}
const runBacktest = async () => {
  if (!stockCode.value) return;
  backtestLoading.value = true;
  backtestResult.value = null;
  try {
    const { start_date, end_date } = getBacktestDates();
    const res = await getStockBacktest({
      code: stockCode.value,
      start_date,
      end_date,
      initial_capital: 100000,
      signal_threshold: 1,
      use_ai_signal: useAiSignal.value,
      ai_signal_weight: aiSignalWeight.value
    }) as { status?: string; data?: BacktestResult; message?: string };
    if (res?.status === 'ok' && res?.data) {
      backtestResult.value = res.data;
      backtestDialogVisible.value = true;
    } else {
      ElMessage.warning(res?.message || '回测无数据或失败');
    }
  } catch {
    ElMessage.error('回测请求失败');
  } finally {
    backtestLoading.value = false;
  }
};

// K线图表缩放（与股票详情一致）
const canZoomIn = computed(() => klineZoomEnd.value - klineZoomStart.value > 5);
const canZoomOut = computed(() => klineZoomStart.value > 0 || klineZoomEnd.value < 100);
function klineZoomIn() {
  if (!canZoomIn.value) return;
  const step = 8;
  klineZoomStart.value = Math.min(klineZoomStart.value + step, klineZoomEnd.value - 5);
  klineZoomEnd.value = Math.max(klineZoomEnd.value - step, klineZoomStart.value + 5);
}
function klineZoomOut() {
  if (!canZoomOut.value) return;
  const step = 8;
  klineZoomStart.value = Math.max(0, klineZoomStart.value - step);
  klineZoomEnd.value = Math.min(100, klineZoomEnd.value + step);
}
function klineZoomReset() {
  klineZoomStart.value = 50;
  klineZoomEnd.value = 100;
}

function escapeHtml(s: string): string {
  const map: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return s.replace(/[&<>"']/g, (m) => map[m]);
}

function formatReportMarkdown(md: string): string {
  if (!md) return '';
  let html = escapeHtml(md);
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre class="markdown-code-block"><code class="language-$1">$2</code></pre>');
  html = html.replace(/`([^`]+)`/g, '<code class="markdown-inline-code">$1</code>');
  html = html.replace(/^###### (.*)$/gm, '<h6>$1</h6>');
  html = html.replace(/^##### (.*)$/gm, '<h5>$1</h5>');
  html = html.replace(/^#### (.*)$/gm, '<h4>$1</h4>');
  html = html.replace(/^### (.*)$/gm, '<h3>$1</h3>');
  html = html.replace(/^## (.*)$/gm, '<h2>$1</h2>');
  html = html.replace(/^# (.*)$/gm, '<h1>$1</h1>');
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="markdown-link">$1</a>');
  html = html.replace(/^---$/gm, '<hr class="markdown-hr">');
  html = html.replace(/^>\s+(.+)$/gm, '<blockquote class="markdown-quote">$1</blockquote>');
  html = html.replace(/^[\s]*[-*+]\s+(.+)$/gm, '<li>$1</li>');
  html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');
  html = html.replace(/\n\n/g, '</p><p>');
  html = html.replace(/\n/g, '<br>');
  return '<div class="markdown-content">' + html + '</div>';
}

const getDecisionTagType = (decision: string) => {
  if (!decision) return 'info';
  const d = (decision || '').toLowerCase();
  if (d.includes('buy') || d === '买入') return 'success';
  if (d.includes('sell') || d === '卖出') return 'danger';
  return 'info';
};

// 自动触发 AI 分析：若该股票在追踪列表且今日未分析，则后台提交分析任务
const triggerAutoAnalysis = async () => {
  if (!stockCode.value) return;
  try {
    await http.post('/api/stock-tracking/analysis/trigger-one', {
      code: stockCode.value,
      name: (route.query.name as string) || stockInfo.value?.name || ''
    });
  } catch {
    // 静默失败，不阻塞用户操作
  }
};

onMounted(async () => {
  stockCode.value = (route.params.code as string) || (route.query.code as string) || '';
  if (stockCode.value) {
    checkFavoriteStatus();
    loadData();
    triggerAutoAnalysis();
    loadAnalysisRecords();
    loadAdvancedReports();
  } else {
    ElMessage.warning('请提供股票代码');
  }
});
</script>

<style scoped lang="scss">
.stock-tracking-detail-view {
  padding: 20px;

  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;

    .hero-content {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 20px;

      .banner-title {
        font-size: 28px;
        margin: 0 0 10px 0;
        color: white;

        .banner-icon {
          margin-right: 10px;
        }
      }

      .banner-subtitle {
        font-size: 14px;
        margin: 0;
        opacity: 0.9;
      }
    }
  }

  .info-card {
    margin-bottom: 20px;
  }

  .ai-analysis-card {
    margin-bottom: 20px;

    .analysis-expand {
      padding: 12px;
      max-height: 200px;
      overflow-y: auto;
    }
    .reasoning-text {
      white-space: pre-wrap;
      word-break: break-word;
      font-size: 13px;
      color: #606266;
    }
    .text-muted {
      color: #909399;
      font-size: 13px;
    }
  }

  .kline-zoom-toolbar {
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    gap: 8px;
    .kline-zoom-label {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .chart-card {
    margin-bottom: 20px;

    .signal-filters {
      margin-right: 12px;
      display: inline-flex;
      gap: 8px;
      align-items: center;
    }
    .ai-signal-options {
      display: inline-flex;
      align-items: center;
      gap: 12px;
      margin-right: 12px;
      .ai-weight-wrap {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        .ai-weight-label {
          font-size: 12px;
          color: var(--el-text-color-secondary);
        }
        .ai-weight-slider {
          width: 80px;
          display: inline-block;
        }
        .ai-weight-pct {
          font-size: 12px;
          min-width: 28px;
        }
      }
    }
    .chart-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .chart-container {
      height: 600px;
      width: 100%;

      .kline-chart {
        height: 100%;
        width: 100%;
      }
    }
  }

  .trend-card {
    margin-bottom: 20px;

    .chart-container {
      height: 500px;
      width: 100%;

      .trend-chart {
        height: 100%;
        width: 100%;
      }
    }
  }

  .signals-card {
    margin-bottom: 20px;
  }

  .price-up {
    color: #f56c6c;
    font-weight: bold;
  }

  .price-down {
    color: #67c23a;
    font-weight: bold;
  }

  .advanced-report-card {
    margin-bottom: 20px;
  }

  .advanced-report-progress {
    text-align: center;
    padding: 40px 20px;
  }
  .advanced-report-progress .progress-icon {
    font-size: 36px;
    color: #667eea;
  }
  .advanced-report-progress .progress-text {
    margin: 12px 0 8px 0;
    font-size: 16px;
  }
  .advanced-report-progress .progress-hint {
    margin: 0;
    font-size: 13px;
    color: #909399;
  }
  .advanced-report-toolbar {
    margin-bottom: 12px;
  }
  .advanced-report-body {
    max-height: 72vh;
    overflow-y: auto;
  }
  .advanced-report-actions .report-meta {
    font-size: 14px;
    color: #606266;
  }
  .markdown-content {
    line-height: 1.8;
    font-size: 14px;
  }
  .markdown-content :deep(h1) { font-size: 1.5rem; margin: 1rem 0; }
  .markdown-content :deep(h2) { font-size: 1.3rem; margin: 0.8rem 0; }
  .markdown-content :deep(h3) { font-size: 1.1rem; margin: 0.6rem 0; }
  .markdown-content :deep(p) { margin: 1rem 0; }
  .markdown-content :deep(ul), .markdown-content :deep(ol) { margin: 1rem 0; }
  .markdown-content :deep(li) { margin: 0.5rem 0; }
  .markdown-content :deep(code) { background: rgba(102, 126, 234, 0.1); padding: 2px 6px; border-radius: 4px; }
  .markdown-content :deep(pre) { background: #f5f7fa; padding: 12px; border-radius: 6px; overflow-x: auto; }
  .markdown-content :deep(blockquote) { border-left: 4px solid #667eea; padding-left: 12px; margin: 1rem 0; color: #606266; }
  .markdown-content :deep(a) { color: #667eea; }

  .backtest-tip {
    margin-top: 12px;
    font-size: 12px;
    color: #909399;
  }
  .view-report-list {
    min-height: 120px;
  }
}
</style>
