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
          type="primary"
          :disabled="!stockCode"
          :loading="advancedReportLoading"
          @click="runAdvancedReport"
        >
          <i class="fa fa-file-text-o"></i> 高级分析
        </el-button>
        <el-button
          type="info"
          :disabled="!stockCode"
          @click="openViewReportList"
        >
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
        <el-button
          type="primary"
          :disabled="!stockCode"
          :loading="klineLoading"
          @click="fetchKlineRecentYear"
        >
          <i class="fa fa-line-chart"></i> 获取近一年K线
        </el-button>
      </div>
    </el-card>

    <!-- 股票基本信息（与股票追踪一致） -->
    <el-card v-if="stockBasicInfo" shadow="hover" class="info-card">
      <el-descriptions :column="4" border size="small">
        <el-descriptions-item label="当前价格">
          <span :class="getBasicPriceClass(stockBasicInfo.new_price, stockBasicInfo.pre_close_price)">
            {{ formatBasicPrice(stockBasicInfo.new_price) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="涨跌幅">
          <span :class="getBasicChangeRateClass(stockBasicInfo.change_rate)">
            {{ formatBasicChangeRate(stockBasicInfo.change_rate) }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="成交量">{{ formatBasicVolume(stockBasicInfo.volume) }}</el-descriptions-item>
        <el-descriptions-item label="成交额">{{ formatBasicAmount(stockBasicInfo.deal_amount) }}</el-descriptions-item>
        <el-descriptions-item label="市盈率">{{ formatBasicNumber(stockBasicInfo.pe9) }}</el-descriptions-item>
        <el-descriptions-item label="市净率">{{ formatBasicNumber(stockBasicInfo.pbnewmrq) }}</el-descriptions-item>
        <el-descriptions-item label="ROE">{{ formatBasicPercent(stockBasicInfo.roe_weight) }}</el-descriptions-item>
        <el-descriptions-item label="行业">{{ stockBasicInfo.industry || '-' }}</el-descriptions-item>
      </el-descriptions>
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
            <div class="kline-toolbar">
              <div class="kline-toolbar-left">
                <span class="kline-range-label">时间区间：</span>
                <el-radio-group v-model="klineRangeDays" size="small" class="kline-range-group">
                  <el-radio-button
                    v-for="opt in KLINE_RANGE_OPTIONS"
                    :key="opt.value"
                    :label="opt.value"
                  >
                    {{ opt.label }}
                  </el-radio-button>
                </el-radio-group>
                <el-date-picker
                  v-if="klineRangeDays === -1"
                  v-model="klineCustomRange"
                  type="daterange"
                  range-separator="至"
                  start-placeholder="开始日期"
                  end-placeholder="结束日期"
                  value-format="YYYY-MM-DD"
                  size="small"
                  class="kline-custom-range-picker"
                  :clearable="true"
                />
              </div>
              <div v-if="hasKlineData && klineTrend" class="kline-trend-card">
                <span v-if="klineStockName" class="kline-stock-name">{{ klineStockName }}</span>
                <span class="kline-trend-label">当前趋势：</span>
                <span :class="['kline-trend-value', 'kline-trend-' + klineTrend.trend]">{{ klineTrend.label }}</span>
                <span class="kline-trend-desc">{{ klineTrend.desc }}</span>
                <el-tooltip placement="bottom" :show-after="300">
                  <template #content>
                    <div class="kline-signal-tooltip">
                      <p><strong>动量三线：</strong>◆ 菱形为买卖信号（金叉回踩7日线买、死叉破13日线破通道中线卖），仅供参考。</p>
                      <p><strong>符号区分：</strong>◆ 菱形=动量三线，▲ 三角=基本/中期信号</p>
                      <p><strong>买量建议：</strong>仅基本信号显示建议仓位百分比；动量三线不显示买卖量提示。</p>
                      <p><strong>同一天既有买又有卖：</strong>不同指标可能方向相反，可优先参考多信号共振再决策，仅供参考。</p>
                    </div>
                  </template>
                  <span class="kline-signal-tip">图例：◆ 动量三线；▲ 基本/中期；同天买卖为多指标分歧</span>
                </el-tooltip>
                <span class="kline-signal-filters">
                  <el-checkbox v-model="signalFilterMomentum" size="small">动量三线</el-checkbox>
                  <el-checkbox v-model="signalFilterBasic" size="small">基本信号</el-checkbox>
                </span>
              </div>
              <el-button
                type="primary"
                :disabled="!stockCode"
                :loading="klineLoading"
                size="small"
                @click="refreshKline"
              >
                <i class="fa fa-refresh"></i> 刷新
              </el-button>
              <span v-if="hasKlineData" class="kline-ai-options">
                <el-checkbox v-model="useAiSignal" size="small">启用AI建议</el-checkbox>
                <span class="kline-ai-weight-wrap">
                  <span class="kline-ai-weight-label">AI权重</span>
                  <el-slider
                    v-model="aiSignalWeight"
                    :min="0.1"
                    :max="0.2"
                    :step="0.01"
                    :show-tooltip="true"
                    size="small"
                    class="kline-ai-weight-slider"
                  />
                  <span class="kline-ai-weight-pct">{{ Math.round(aiSignalWeight * 100) }}%</span>
                </span>
              </span>
              <el-button
                type="success"
                :disabled="!stockCode"
                :loading="backtestLoading"
                size="small"
                @click="runBacktest"
              >
                <i class="fa fa-line-chart"></i> 信号回测
              </el-button>
            </div>
            <!-- 仅在没有拉取到任何 K 线数据且未在加载时显示空状态；有数据则隐藏，由图表或加载态占位 -->
            <el-empty
              v-if="klineData.length === 0 && !klineLoading"
              description="点击「获取近一年K线」加载近一年K线数据"
            />
            <!-- 有数据时：图表缩放工具栏 + 图表容器 -->
            <template v-else>
              <div class="kline-zoom-toolbar">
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
              <div
                ref="klineChartRef"
                class="kline-chart"
                style="width: 100%; height: 600px;"
              />
            </template>

            <!-- 趋势图（与股票追踪一致） -->
            <div v-if="hasKlineData && trendOption && Object.keys(trendOption).length > 0" class="detail-trend-section">
              <div class="detail-trend-title">价格趋势</div>
              <v-chart class="detail-trend-chart" :option="trendOption" :autoload="true" />
            </div>

            <!-- 买卖点信号列表（与股票追踪一致） -->
            <div v-if="hasKlineData" class="detail-signals-section">
              <div class="detail-section-title">买卖点信号</div>
              <el-table :data="detailSignalsList" stripe border size="small">
                <el-table-column prop="date" label="日期" width="120" />
                <el-table-column prop="type" label="类型" width="80">
                  <template #default="{ row }">
                    <el-tag v-if="row.type === 'buy'" type="success" size="small">买入</el-tag>
                    <el-tag v-else type="danger" size="small">卖出</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="value" label="价格" width="100" />
                <el-table-column prop="name" label="名称" min-width="120" show-overflow-tooltip />
                <el-table-column prop="signal_type" label="信号类型" width="100">
                  <template #default="{ row }">
                    {{ row.signal_type === 'momentum' ? '动量三线' : '基本信号' }}
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <!-- AI分析记录（与股票追踪一致） -->
            <div class="detail-analysis-section">
              <div class="detail-section-title">
                <i class="fa fa-magic"></i> AI分析记录
              </div>
              <div v-loading="analysisLoading">
                <el-table v-if="analysisRecords.length > 0" :data="analysisRecords" stripe border size="small">
                  <el-table-column prop="analysis_date" label="分析日期" width="110" />
                  <el-table-column prop="decision" label="决策" width="80">
                    <template #default="{ row }">
                      <el-tag :type="getDecisionTagType(row.decision)" size="small">{{ row.decision || '-' }}</el-tag>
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
                    <template #default="{ row }">{{ formatBasicPrice(row.current_price) }}</template>
                  </el-table-column>
                  <el-table-column prop="risk_level" label="风险" width="80" />
                </el-table>
                <el-empty v-else description="暂无AI分析记录" />
              </div>
            </div>
          </div>
        </template>
      </div>
    </el-card>
    <!-- 信号组合回测结果弹窗 -->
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
        <p class="backtest-tip">策略：以 VIP 分批买（7/13/40 回踩7日线，买点2大仓位）+ 动量三线卖出（7/13死叉、跌破13日线、跌破通道中线）为主，辅以 6 类基础信号与中长期信号 + AI 建议（权重 10%-20%），顺势/RSI 过滤，仅供参考。</p>
      </template>
    </el-dialog>

    <!-- 高级分析：进行中显示进度，完成后在弹窗内显示报告 -->
    <el-dialog
      v-model="advancedReportDialogVisible"
      :title="advancedReportResult ? '高级分析 - 报告' : '高级分析'"
      :width="advancedReportResult ? 'min(90vw, 1100px)' : '420px'"
      :close-on-click-modal="!advancedReportLoading"
      :close-on-press-escape="!advancedReportLoading"
      :show-close="true"
      class="advanced-report-dialog"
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

    <!-- 查看报告：历史报告列表 -->
    <el-dialog
      v-model="viewReportListDialogVisible"
      title="查看报告"
      width="480px"
    >
      <div v-loading="viewReportListLoading" class="view-report-list">
        <el-empty v-if="!viewReportListLoading && viewReportList.length === 0" description="暂无该股票的报告" />
        <el-table v-else :data="viewReportList" stripe max-height="360" @row-click="openReportContent">
          <el-table-column prop="created_at" label="生成时间" width="160" />
          <el-table-column prop="name" label="名称" min-width="120" show-overflow-tooltip />
        </el-table>
      </div>
    </el-dialog>

    <!-- 查看报告：单条报告内容 -->
    <el-dialog
      v-model="viewReportContentDialogVisible"
      title="财务深度报告"
      width="min(90vw, 1100px)"
      class="view-report-content-dialog"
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import http, { aiAnalysisHttp } from '@/api/http';
import { getStockKlineRecentYear, getStockBacktest, getStockSignals, type KlineItem, type BacktestResult, type SignalPointItem } from '@/api/modules/stockData';
import * as echarts from 'echarts';
import VChart from 'vue-echarts';

const klineChartRef = ref<HTMLElement | null>(null);
let klineChartInstance: echarts.ECharts | null = null;

const route = useRoute();
const router = useRouter();
const activeTab = ref('baidu');
const isFavorite = ref(false);
const favoriteLoading = ref(false);
const advancedReportLoading = ref(false);
const advancedReportDialogVisible = ref(false);
const advancedReportResult = ref<{ report: string; download_url: string | null } | null>(null);

const viewReportListDialogVisible = ref(false);
const viewReportList = ref<{ id: number; code: string; name: string; created_at: string }[]>([]);
const viewReportListLoading = ref(false);
const viewReportContentDialogVisible = ref(false);
const currentViewReport = ref<{ report: string; name: string; created_at: string; download_url: string | null } | null>(null);
const viewReportContentLoading = ref(false);
const refreshLoading = ref(false);
const klineData = ref<KlineItem[]>([]);
const klineLoading = ref(false);
/** 获取 K 线时后端附带的股票名称（随 K 线一起保存并展示） */
const klineStockName = ref('');

/** K线时间区间选项（市面常用：5日/12日/20日/60日/全部 + 自定义） */
const KLINE_RANGE_OPTIONS = [
  { label: '5日', value: 5 },
  { label: '12日', value: 12 },
  { label: '20日', value: 20 },
  { label: '60日', value: 60 },
  { label: '全部', value: 0 },
  { label: '自定义', value: -1 }
] as const;
/** 当前选中的时间区间（0 = 全部，-1 = 自定义，其余为最近 N 日） */
const klineRangeDays = ref(0);
/** 自定义时间区间 [开始日期, 结束日期] YYYY-MM-DD，仅在 klineRangeDays === -1 时生效 */
const klineCustomRange = ref<[string, string] | null>(null);
/** 图表缩放范围（dataZoom start/end 百分比，用于放大/缩小） */
const klineZoomStart = ref(0);
const klineZoomEnd = ref(100);

/** 信号组合回测 */
const backtestLoading = ref(false);
const backtestDialogVisible = ref(false);
const backtestResult = ref<BacktestResult | null>(null);
/** AI 建议：默认不勾选，权重限制在 10%-20% */
const useAiSignal = ref(false);
const aiSignalWeight = ref(0.15);

/** 统一信号：与回测同一套算法，图表优先使用后端信号点 */
const backendSignals = ref<{
  buyPoints: SignalPointItem[];
  sellPoints: SignalPointItem[];
}>({ buyPoints: [], sellPoints: [] });
const useBackendSignals = ref(true);

/** 信号显示开关：动量三线、基本信号 */
const signalFilterMomentum = ref(true);
const signalFilterBasic = ref(true);

/** 股票基本信息（与股票追踪一致，由 stock-detail/save type=all 拉取） */
const stockBasicInfo = ref<{
  new_price?: number; pre_close_price?: number; change_rate?: number;
  volume?: number; deal_amount?: number; pe9?: number; pbnewmrq?: number;
  roe_weight?: number; industry?: string;
} | null>(null);
/** AI分析记录（与股票追踪一致） */
const analysisRecords = ref<any[]>([]);
const analysisLoading = ref(false);

const stockCode = computed(() => {
  return (route.params.code as string) || (route.query.code as string) || '';
});

const baiduGushitongUrl = computed(() => {
  if (!stockCode.value) return '';
  // 与顶部按钮保持同一跳转规则
  return `https://gushitong.baidu.com/stock/ab-${stockCode.value}`;
});

// 股票基本信息（与股票追踪一致）
const fetchStockBasicInfo = async () => {
  if (!stockCode.value) return;
  try {
    const res = await http.get('/api/stock-detail/save', { params: { code: stockCode.value, type: 'all', days: '1' } }) as { data?: { basicInfo?: any } };
    stockBasicInfo.value = res?.data?.basicInfo ?? null;
  } catch {
    stockBasicInfo.value = null;
  }
};

// 买卖点信号列表（与股票追踪一致，来自后端信号）
const detailSignalsList = computed(() => {
  const backend = backendSignals.value;
  const buy = (backend.buyPoints ?? []).map(p => ({
    date: p.date,
    type: 'buy' as const,
    value: p.value,
    name: p.name,
    signal_type: p.signal_type
  }));
  const sell = (backend.sellPoints ?? []).map(p => ({
    date: p.date,
    type: 'sell' as const,
    value: p.value,
    name: p.name,
    signal_type: p.signal_type
  }));
  return [...buy, ...sell].sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
});

// 趋势图配置（与股票追踪一致，价格趋势）
const trendOption = computed(() => {
  const list = klineDataFiltered.value;
  if (!Array.isArray(list) || list.length === 0) return {};
  const validRows: { date: string; close: number }[] = [];
  for (const d of list) {
    if (d == null) continue;
    const row = d as Record<string, unknown>;
    const close = toNum(row.close ?? row.new_price ?? row.Close ?? row.close_price);
    if (close == null) continue;
    validRows.push({
      date: formatDate(row.date ?? row.trade_date ?? row.date_time),
      close
    });
  }
  if (validRows.length === 0) return {};
  const dates = validRows.map(d => d.date);
  const closes = validRows.map(d => d.close);
  const ma5 = calculateMA(5, closes);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['收盘价', 'MA5', 'MA20', 'MA60'], top: 8 },
    grid: { left: '10%', right: '10%', bottom: '15%', top: 40 },
    xAxis: { type: 'category', data: dates, boundaryGap: false },
    yAxis: { type: 'value', scale: true },
    series: [
      { name: '收盘价', type: 'line', data: closes, smooth: true, lineStyle: { width: 2 } },
      { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1 } }
    ]
  };
});

// AI分析记录
const loadAnalysisRecords = async () => {
  if (!stockCode.value) return;
  analysisLoading.value = true;
  try {
    const res: any = await http.get('/api/stock-tracking/analysis', { params: { code: stockCode.value, limit: 20 } });
    const data = res?.data;
    analysisRecords.value = Array.isArray(data) ? data : [];
  } catch {
    analysisRecords.value = [];
  } finally {
    analysisLoading.value = false;
  }
};

function getDecisionTagType(decision: string): 'success' | 'danger' | 'info' {
  if (decision === '买入') return 'success';
  if (decision === '卖出') return 'danger';
  if (decision === '持有') return 'info';
  return 'info';
}

// 基本信息展示用格式化（与股票追踪一致）
function getBasicPriceClass(newPrice: number | undefined, preClose: number | undefined): string {
  if (newPrice == null || preClose == null || preClose === 0) return '';
  return newPrice > preClose ? 'price-up' : newPrice < preClose ? 'price-down' : '';
}
function formatBasicPrice(v: number | undefined): string {
  if (v == null) return '-';
  return Number(v).toFixed(2);
}
function getBasicChangeRateClass(rate: number | undefined): string {
  if (rate == null) return '';
  return rate > 0 ? 'price-up' : rate < 0 ? 'price-down' : '';
}
function formatBasicChangeRate(rate: number | undefined): string {
  if (rate == null) return '-';
  return (Number(rate) * 100).toFixed(2) + '%';
}
function formatBasicVolume(v: number | undefined): string {
  if (v == null) return '-';
  const n = Number(v);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + '亿';
  if (n >= 1e4) return (n / 1e4).toFixed(2) + '万';
  return String(n);
}
function formatBasicAmount(v: number | undefined): string {
  if (v == null) return '-';
  const n = Number(v);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + '亿';
  if (n >= 1e4) return (n / 1e4).toFixed(2) + '万';
  return String(n);
}
function formatBasicNumber(v: number | undefined): string {
  if (v == null) return '-';
  return Number(v).toFixed(2);
}
function formatBasicPercent(v: number | undefined): string {
  if (v == null) return '-';
  return (Number(v) * 100).toFixed(2) + '%';
}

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

// 进入页面和股票代码变化时，检查收藏状态并拉取基本信息、AI分析记录
onMounted(() => {
  if (stockCode.value) {
    checkFavoriteStatus();
    fetchStockBasicInfo();
    loadAnalysisRecords();
  }
});

watch(stockCode, (newCode, oldCode) => {
  if (newCode && newCode !== oldCode) {
    checkFavoriteStatus();
    fetchStockBasicInfo();
    loadAnalysisRecords();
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

// 将报告 Markdown 转为安全 HTML 用于弹窗内展示
function escapeHtml(s: string): string {
  const map: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return s.replace(/[&<>"']/g, (m) => map[m]);
}
function formatReportMarkdown(md: string): string {
  if (!md) return '';
  let html = escapeHtml(md);
  // 代码块（优先处理，避免被其他规则破坏）
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre class="markdown-code-block"><code class="language-$1">$2</code></pre>');
  html = html.replace(/`([^`]+)`/g, '<code class="markdown-inline-code">$1</code>');
  // 标题
  html = html.replace(/^###### (.*)$/gm, '<h6>$1</h6>');
  html = html.replace(/^##### (.*)$/gm, '<h5>$1</h5>');
  html = html.replace(/^#### (.*)$/gm, '<h4>$1</h4>');
  html = html.replace(/^### (.*)$/gm, '<h3>$1</h3>');
  html = html.replace(/^## (.*)$/gm, '<h2>$1</h2>');
  html = html.replace(/^# (.*)$/gm, '<h1>$1</h1>');
  // 粗体、斜体
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
  html = html.replace(/_(.+?)_/g, '<em>$1</em>');
  // 链接、图片
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" class="markdown-image">');
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="markdown-link">$1</a>');
  // 分隔线
  html = html.replace(/^---$/gm, '<hr class="markdown-hr">');
  html = html.replace(/^\*\*\*$/gm, '<hr class="markdown-hr">');
  // 引用
  html = html.replace(/^>\s+(.+)$/gm, '<blockquote class="markdown-quote">$1</blockquote>');
  // Markdown 表格（支持 | 指标 | 2023A | 与 | :--- | :--- | 对齐行）
  const lines = html.split('\n');
  const out: string[] = [];
  let i = 0;
  // 分隔行：含 | 且含 -，且每格为 :--- / ---: / :---: / --- 等形式
  const isTableSep = (s: string) => {
    const t = s.trim();
    if (!t.includes('|') || !/-/.test(t)) return false;
    const cells = t.split('|').map((c) => c.trim()).filter((c) => c.length > 0);
    return cells.every((c) => /^:?-+:?$/.test(c));
  };
  const parseAlign = (t: string): string => {
    const s = t.trim();
    if (s.startsWith(':') && s.endsWith(':')) return 'center';
    if (s.endsWith(':')) return 'right';
    return 'left';
  };
  const parseTableRow = (row: string): string[] =>
    row.split('|').map((c) => c.trim()).filter(Boolean);
  while (i < lines.length) {
    const line = lines[i];
    const looksLikeTable = line.includes('|') && !line.trim().startsWith('>') && !/^<[h1-6]/.test(line.trim());
    if (looksLikeTable && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const headerCells = parseTableRow(line);
      const sepLine = lines[i + 1];
      const alignCells = parseTableRow(sepLine);
      const aligns = alignCells.map(parseAlign);
      let tableHtml = '<table class="markdown-table"><thead><tr>';
      headerCells.forEach((h, idx) => {
        tableHtml += `<th style="text-align:${aligns[idx] || 'left'}">${h}</th>`;
      });
      tableHtml += '</tr></thead><tbody>';
      let j = i + 2;
      while (j < lines.length && lines[j].includes('|')) {
        const cells = parseTableRow(lines[j]);
        if (cells.length === 0) break;
        tableHtml += '<tr>';
        cells.forEach((cell, idx) => {
          tableHtml += `<td style="text-align:${aligns[idx] || 'left'}">${cell}</td>`;
        });
        tableHtml += '</tr>';
        j++;
      }
      tableHtml += '</tbody></table>';
      out.push(tableHtml);
      i = j;
      continue;
    }
    out.push(line);
    i++;
  }
  html = out.join('\n');
  // 无序列表（- * + 开头）与有序列表（1. 2. 或 1) 2)）
  const listLines = html.split('\n');
  const listOut: string[] = [];
  let listType: 'ul' | 'ol' | null = null;
  for (const ln of listLines) {
    const ulMatch = ln.match(/^[\s]*[-*+]\s+(.+)$/);
    const olMatch = ln.match(/^[\s]*\d+[.)]\s+(.+)$/);
    if (ulMatch) {
      if (listType !== 'ul') {
        if (listType) listOut.push('</' + listType + '>');
        listOut.push('<ul class="markdown-list">');
        listType = 'ul';
      }
      listOut.push('<li>' + ulMatch[1] + '</li>');
    } else if (olMatch) {
      if (listType !== 'ol') {
        if (listType) listOut.push('</' + listType + '>');
        listOut.push('<ol class="markdown-list">');
        listType = 'ol';
      }
      listOut.push('<li>' + olMatch[1] + '</li>');
    } else {
      if (listType) {
        listOut.push('</' + listType + '>');
        listType = null;
      }
      listOut.push(ln);
    }
  }
  if (listType) listOut.push('</' + listType + '>');
  html = listOut.join('\n');
  // 段落
  html = html.replace(/\n\n+/g, '</p><p class="markdown-paragraph">');
  html = html.replace(/\n/g, '<br>');
  if (!html.trim().startsWith('<')) html = '<p class="markdown-paragraph">' + html + '</p>';
  return html;
}
function downloadReportPdf(url: string | null) {
  if (url) window.open(url, '_blank');
  else ElMessage.warning('暂无 PDF');
}

// 高级分析：生成报告后在弹窗内直接显示
const runAdvancedReport = async () => {
  if (!stockCode.value) {
    ElMessage.warning('请先选择股票');
    return;
  }
  advancedReportLoading.value = true;
  advancedReportResult.value = null;
  advancedReportDialogVisible.value = true;
  try {
    const name = (route.query.name as string) || klineStockName.value || '';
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

// 查看报告：打开历史列表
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
    } else ElMessage.error('获取报告失败');
  } catch {
    ElMessage.error('获取报告失败');
  } finally {
    viewReportContentLoading.value = false;
  }
};

// 内部：拉取近一年 K 线并写入 klineData，返回是否成功（刷新时传入当前公司名一并保存）
async function fetchKlineData(forceRefresh = false): Promise<boolean> {
  if (!stockCode.value) return false;
  klineLoading.value = true;
  try {
    const nameToSave = forceRefresh ? (klineStockName.value || (route.query.name as string) || '') : undefined;
    const res = await getStockKlineRecentYear(stockCode.value, forceRefresh, nameToSave);
    const raw = res?.data?.klineInfo;
    klineStockName.value = res?.data?.stockName ?? '';
    const list = Array.isArray(raw) ? raw.filter(item => item != null) : [];
    if (list.length > 0) {
      klineData.value = list;
      return true;
    }
    klineData.value = [];
    return false;
  } catch {
    klineData.value = [];
    klineStockName.value = '';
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

// 回测区间与图表显示一致：从当前 K 线过滤后的数据取起止日期
function getBacktestDatesFromChart(): { start_date: string; end_date: string } {
  const list = klineDataFiltered.value;
  if (!Array.isArray(list) || list.length === 0) {
    const end = new Date();
    const start = new Date(end);
    start.setFullYear(start.getFullYear() - 1);
    return {
      start_date: start.toISOString().slice(0, 10),
      end_date: end.toISOString().slice(0, 10)
    };
  }
  const dates = list.map((d: KlineItem) => getKlineRowDate(d)).filter(Boolean);
  if (dates.length === 0) {
    const end = new Date();
    const start = new Date(end);
    start.setFullYear(start.getFullYear() - 1);
    return { start_date: start.toISOString().slice(0, 10), end_date: end.toISOString().slice(0, 10) };
  }
  const sorted = [...dates].sort();
  return { start_date: sorted[0], end_date: sorted[sorted.length - 1] };
}

const runBacktest = async () => {
  if (!stockCode.value) return;
  backtestLoading.value = true;
  backtestResult.value = null;
  try {
    const { start_date, end_date } = getBacktestDatesFromChart();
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
      ElMessage.warning(res?.message || (res?.data as BacktestResult)?.error || '回测无数据或失败');
    }
  } catch (e) {
    ElMessage.error('回测请求失败');
    console.error(e);
  } finally {
    backtestLoading.value = false;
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

/** 线性回归：对收盘价序列求趋势线，返回斜率、截距及每条对应的趋势值（用于绘图） */
function linearRegressionTrendLine(closes: number[], useLastN = 60): { slope: number; intercept: number; trendLineData: (number | null)[] } {
  const trendLineData: (number | null)[] = [];
  if (!closes?.length) {
    return { slope: 0, intercept: 0, trendLineData };
  }
  const n = closes.length;
  if (n < 2) {
    return { slope: 0, intercept: (closes && closes[0]) ?? 0, trendLineData: closes ? closes.map(c => c) : [] };
  }
  const start = useLastN > 0 && n > useLastN ? n - useLastN : 0;
  const slice = closes.slice(start);
  const len = slice.length;
  let sumX = 0, sumY = 0, sumXY = 0, sumX2 = 0;
  for (let i = 0; i < len; i++) {
    sumX += i;
    sumY += slice[i];
    sumXY += i * slice[i];
    sumX2 += i * i;
  }
  const denom = len * sumX2 - sumX * sumX;
  const slope = denom !== 0 ? (len * sumXY - sumX * sumY) / denom : 0;
  const intercept = (sumY - slope * sumX) / len;
  // 趋势线延长到整段 K 线，便于观察斜率（前段为回归线的延长）
  for (let i = 0; i < n; i++) {
    const x = i - start;
    trendLineData.push(intercept + slope * x);
  }
  return { slope, intercept, trendLineData };
}

/** 趋势判断结果 */
type KlineTrendResult = { trend: 'up' | 'down' | 'side'; label: string; desc: string; trendLineData: (number | null)[] };

/** 根据收盘价与均线、线性回归判断当前趋势（市面常用：均线多头/空头 + 回归斜率） */
function getKlineTrendAndLine(validRows: { close: number }[], closes: number[], ma20: (number | null)[], ma60: (number | null)[]): KlineTrendResult {
  const n = closes?.length ?? 0;
  if (n === 0) {
    return { trend: 'side', label: '震荡', desc: '（数据不足）', trendLineData: [] };
  }
  const { slope, trendLineData } = linearRegressionTrendLine(closes, Math.min(60, n));
  const avgPrice = n > 0 ? closes.reduce((a, b) => a + b, 0) / n : 0;
  const threshold = avgPrice * 0.0003; // 斜率相对价格的阈值

  let trendByRegression: 'up' | 'down' | 'side' = 'side';
  if (slope > threshold) trendByRegression = 'up';
  else if (slope < -threshold) trendByRegression = 'down';

  const lastClose = closes[n - 1];
  const lastMa20 = ma20[n - 1];
  const lastMa60 = ma60[n - 1];
  let trendByMA: 'up' | 'down' | 'side' = 'side';
  if (lastMa20 != null && lastMa60 != null) {
    if (lastClose > lastMa20 && lastMa20 > lastMa60) trendByMA = 'up';
    else if (lastClose < lastMa20 && lastMa20 < lastMa60) trendByMA = 'down';
  }

  // 综合：两者一致取之，否则偏保守为震荡
  let trend: 'up' | 'down' | 'side' = 'side';
  if (trendByRegression === trendByMA) trend = trendByRegression;
  else if (trendByRegression !== 'side') trend = trendByRegression;
  else if (trendByMA !== 'side') trend = trendByMA;

  const label = trend === 'up' ? '上升趋势' : trend === 'down' ? '下降趋势' : '震荡';
  const desc = trend === 'up'
    ? '（收盘高于均线且均线多头排列，回归斜率向上）'
    : trend === 'down'
      ? '（收盘低于均线且均线空头排列，回归斜率向下）'
      : '（均线与回归方向不一致或斜率不明显）';

  return { trend, label, desc, trendLineData };
}

/** 买/卖点标记（用于 ECharts markPoint） */
type SignalPoint = { name: string; coord: [string, number]; value: string; itemStyle: { color: string }; symbol?: string; symbolRotate?: number };

/** 计算 RSI（period 默认 14） */
function calculateRSI(closes: number[], period = 14): (number | null)[] {
  const n = closes.length;
  const out: (number | null)[] = [];
  for (let i = 0; i < n; i++) {
    if (i < period) {
      out.push(null);
      continue;
    }
    let gainSum = 0;
    let lossSum = 0;
    for (let j = i - period + 1; j <= i; j++) {
      const d = closes[j]! - closes[j - 1]!;
      if (d > 0) gainSum += d;
      else lossSum -= d;
    }
    const avgGain = gainSum / period;
    const avgLoss = lossSum / period;
    const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
    out.push(100 - 100 / (1 + rs));
  }
  return out;
}

/** 计算 EMA */
function calculateEMA(closes: number[], span: number): (number | null)[] {
  const out: (number | null)[] = [];
  if (!closes?.length) return out;
  const k = 2 / (span + 1);
  for (let i = 0; i < closes.length; i++) {
    if (i === 0) {
      out.push(closes?.length ? (closes[0] ?? null) : null);
      continue;
    }
    const prev = out[i - 1];
    if (prev == null) {
      out.push(closes[i]);
      continue;
    }
    out.push(closes[i]! * k + prev * (1 - k));
  }
  return out;
}

/** 计算 MACD 与信号线（fast=12, slow=26, signal=9） */
function calculateMACD(
  closes: number[],
  fast = 12,
  slow = 26,
  signalPeriod = 9
): { macd: (number | null)[]; signalLine: (number | null)[] } {
  const emaFast = calculateEMA(closes, fast);
  const emaSlow = calculateEMA(closes, slow);
  const macd: (number | null)[] = [];
  for (let i = 0; i < closes.length; i++) {
    const f = emaFast[i];
    const s = emaSlow[i];
    if (f == null || s == null) macd.push(null);
    else macd.push(f - s);
  }
  const signalLine: (number | null)[] = [];
  let prevSig: number | null = null;
  const k = 2 / (signalPeriod + 1);
  for (let i = 0; i < macd.length; i++) {
    const m = macd[i];
    if (m == null) {
      signalLine.push(null);
      continue;
    }
    if (prevSig == null) {
      prevSig = m;
      signalLine.push(m);
      continue;
    }
    const sig: number = m * k + prevSig * (1 - k);
    signalLine.push(sig);
    prevSig = sig;
  }
  return { macd, signalLine };
}

/**
 * 基于文档 6 类技术指标与 K 线形态生成买卖信号（供参考，避免未来函数用 shift(1) 对比前一期）
 * 1. MA 金叉/死叉（短期上穿/下穿长期）
 * 2. RSI 超卖回升/超买回落
 * 3. MACD 金叉/死叉
 * 4. 看涨/看跌吞没
 * 5. 锤子线/上吊线
 * 6. 十字星反转（蜻蜓/墓碑）
 */
function getBuySellSignals(
  validRows: { date: string; open: number; high: number; low: number; close: number }[],
  ma5: (number | null)[],
  ma10: (number | null)[],
  ma20: (number | null)[],
  ma60: (number | null)[]
): { buyPoints: SignalPoint[]; sellPoints: SignalPoint[] } {
  const buyPoints: SignalPoint[] = [];
  const sellPoints: SignalPoint[] = [];
  const n = validRows.length;
  if (n < 3) return { buyPoints, sellPoints };

  const closes = validRows.map(r => r.close);
  const rsi = calculateRSI(closes, 14);
  const { macd, signalLine } = calculateMACD(closes, 12, 26, 9);

  const addBuy = (date: string, value: number, name: string, symbol = 'triangle') => {
    buyPoints.push({
      name,
      coord: [date, value],
      value: '买',
      itemStyle: { color: '#26a69a' },
      symbol: symbol as 'triangle' | 'circle',
      symbolRotate: 0
    });
  };
  const addSell = (date: string, value: number, name: string, symbol = 'triangle') => {
    sellPoints.push({
      name,
      coord: [date, value],
      value: '卖',
      itemStyle: { color: '#ef5350' },
      symbol: symbol as 'triangle' | 'circle',
      symbolRotate: 180
    });
  };

  for (let i = 1; i < n; i++) {
    const row = validRows[i]!;
    const prev = validRows[i - 1]!;
    const date = row.date;
    const { open, high, low, close } = row;
    const range = high - low || 1;
    const body = Math.abs(close - open);
    const upperShadow = high - Math.max(open, close);
    const lowerShadow = Math.min(open, close) - low;

    const p5_0 = ma5[i - 1];
    const p10_0 = ma10[i - 1];
    const p5 = ma5[i];
    const p10 = ma10[i];
    const p20_0 = ma20[i - 1];
    const p20 = ma20[i];
    const p60_0 = ma60[i - 1];
    const p60 = ma60[i];

    // 1. MA 金叉/死叉（短期 20 / 长期 60，与文档一致；并保留 5/10 快线信号）
    if (p5 != null && p10 != null && p5_0 != null && p10_0 != null) {
      if (p5_0 <= p10_0 && p5 > p10) addBuy(date, low, 'MA金叉');
      if (p5_0 >= p10_0 && p5 < p10) addSell(date, high, 'MA死叉');
    }
    if (p20 != null && p60 != null && p20_0 != null && p60_0 != null) {
      if (p20_0 <= p60_0 && p20 > p60 && !buyPoints.some(b => b.coord?.[0] === date && b.name === 'MA金叉'))
        addBuy(date, low, 'MA20金叉', 'circle');
      if (p20_0 >= p60_0 && p20 < p60 && !sellPoints.some(pt => pt.coord?.[0] === date && pt.name === 'MA死叉'))
        addSell(date, high, 'MA20死叉', 'circle');
    }

    // 2. RSI 超卖回升(买) / 超买回落(卖)，用前一期判断避免未来函数
    const r = rsi[i];
    const rPrev = rsi[i - 1];
    if (r != null && rPrev != null) {
      if (r < 30 && r > rPrev) addBuy(date, low, 'RSI超卖');
      if (r > 70 && r < rPrev) addSell(date, high, 'RSI超买');
    }

    // 3. MACD 金叉/死叉
    const m = macd[i];
    const s = signalLine[i];
    const mPrev = macd[i - 1];
    const sPrev = signalLine[i - 1];
    if (m != null && s != null && mPrev != null && sPrev != null) {
      if (mPrev <= sPrev && m > s) addBuy(date, low, 'MACD金叉', 'circle');
      if (mPrev >= sPrev && m < s) addSell(date, high, 'MACD死叉', 'circle');
    }

    // 4. 看涨/看跌吞没
    const prevBear = prev.close < prev.open;
    const prevBull = prev.close > prev.open;
    const currBull = close > open;
    const currBear = close < open;
    if (prevBear && currBull && open < prev.close && close > prev.open)
      addBuy(date, low, '吞没');
    if (prevBull && currBear && open > prev.close && close < prev.open)
      addSell(date, high, '吞没');

    // 5. 锤子线(买) / 上吊线(卖)，body_ratio=0.3
    const bodyRatio = body / range;
    const smallBody = bodyRatio < 0.3;
    const longLower = lowerShadow >= 2 * body;
    const shortUpper = upperShadow <= body;
    const ma20Prev = ma20[i - 1];
    const downtrend = ma20Prev != null && close < ma20Prev;
    const uptrend = ma20Prev != null && close > ma20Prev;
    if (smallBody && longLower && shortUpper) {
      if (downtrend) addBuy(date, low, '锤子线', 'circle');
      if (uptrend) addSell(date, high, '上吊线', 'circle');
    }

    // 6. 十字星反转：蜻蜓(买) / 墓碑(卖)，body_threshold=0.01
    const doji = range > 0 && body / range < 0.01;
    const isHigh = Math.abs(close - high) < 1e-6;
    const isLow = Math.abs(close - low) < 1e-6;
    if (doji) {
      if (isHigh && lowerShadow >= 2 * body && downtrend) addBuy(date, low, '十字星', 'circle');
      if (isLow && upperShadow >= 2 * body && uptrend) addSell(date, high, '十字星', 'circle');
    }
  }
  return { buyPoints, sellPoints };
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
    const first = v.split('T');
    const part = (first && first[0] ? first[0] : v).split(' ');
    return (part && part[0]) || v;
  }
  if (typeof v === 'object' && 'getFullYear' in (v as Date)) {
    const d = v as Date;
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  return String(v);
}

// 后端可能返回 open/close 或 open_price/new_price 等，统一从 row 里解析 OHLC（尝试多种字段名）
function getOhlc(row: Record<string, unknown> | null | undefined): { open: number | null; high: number | null; low: number | null; close: number | null } {
  if (row == null || typeof row !== 'object') return { open: null, high: null, low: null, close: null };
  const open = toNum(row.open ?? row.open_price ?? row.Open);
  const high = toNum(row.high ?? row.high_price ?? row.High);
  const low = toNum(row.low ?? row.low_price ?? row.Low);
  const close = toNum(row.close ?? row.new_price ?? row.Close ?? row.close_price);
  return { open, high, low, close };
}

// K线图 ECharts 配置（基于当前时间区间过滤后的数据）
const klineOption = computed(() => {
  const list = klineDataFiltered.value;
  if (!Array.isArray(list) || list.length === 0) return {};
  const validRows: { date: string; open: number; high: number; low: number; close: number }[] = [];
  for (const d of list) {
    if (d == null) continue;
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
  const ma7 = calculateMA(7, closes);
  const ma10 = calculateMA(10, closes);
  const ma13 = calculateMA(13, closes);
  const ma20 = calculateMA(20, closes);
  const ma40 = calculateMA(40, closes);
  const ma60 = calculateMA(60, closes);
  let trendLineData: (number | null)[] = [];
  let buyPoints: SignalPoint[] = [];
  let sellPoints: SignalPoint[] = [];
  const backend = backendSignals.value;
  let localBuyPoints: SignalPoint[] = [];
  let localSellPoints: SignalPoint[] = [];
  try {
    const signals = getBuySellSignals(validRows, ma5, ma10, ma20, ma60);
    localBuyPoints = signals.buyPoints ?? [];
    localSellPoints = signals.sellPoints ?? [];
  } catch {
    /* ignore */
  }
  const toBuyPoint = (p: { date: string; value: number; name: string; suggested_weight?: number | null; signal_type?: string }, isMomentum: boolean) => ({
    name: p.name,
    coord: [p.date, p.value] as [string, number],
    value: `${p.name}${p.suggested_weight != null ? ` ${(p.suggested_weight * 100).toFixed(0)}%` : ''}`,
    itemStyle: {
      color: isMomentum ? '#389e0d' : '#26a69a',
      borderColor: isMomentum ? '#389e0d' : '#26a69a',
      borderWidth: isMomentum ? 2 : 1
    },
    symbol: isMomentum ? ('diamond' as const) : ('triangle' as const),
    symbolSize: isMomentum ? 22 : 20,
    symbolRotate: 0
  });
  const toSellPoint = (p: { date: string; value: number; name: string; suggested_weight?: number | null; signal_type?: string }, isMomentum: boolean) => ({
    name: p.name,
    coord: [p.date, p.value] as [string, number],
    value: `${p.name}${p.suggested_weight != null ? ` ${(p.suggested_weight * 100).toFixed(0)}%` : ''}`,
    itemStyle: {
      color: isMomentum ? '#cf1322' : '#ef5350',
      borderColor: isMomentum ? '#cf1322' : '#ef5350',
      borderWidth: isMomentum ? 2 : 1
    },
    symbol: isMomentum ? ('diamond' as const) : ('triangle' as const),
    symbolSize: isMomentum ? 22 : 20,
    symbolRotate: 180
  });
  const showByType = (st: string | undefined) => {
    if (st === 'momentum') return signalFilterMomentum.value;
    return signalFilterBasic.value;
  };
  // 统一使用后端信号（与回测一致）；有后端数据时仅展示后端，不再合并本地点
  if (useBackendSignals.value && (backend.buyPoints?.length > 0 || backend.sellPoints?.length > 0)) {
    buyPoints = (backend.buyPoints ?? [])
      .filter(p => showByType(p.signal_type))
      .map(p => toBuyPoint(p, p.signal_type === 'momentum'));
    sellPoints = (backend.sellPoints ?? [])
      .filter(p => showByType(p.signal_type))
      .map(p => toSellPoint(p, p.signal_type === 'momentum'));
  } else {
    buyPoints = signalFilterBasic.value ? localBuyPoints : [];
    sellPoints = signalFilterBasic.value ? localSellPoints : [];
  }
  try {
    const trendResult = getKlineTrendAndLine(validRows, closes, ma20, ma60);
    trendLineData = trendResult.trendLineData ?? [];
  } catch {
    trendLineData = [];
  }
  const markPointData = [...buyPoints, ...sellPoints].filter(p => p?.coord && Array.isArray(p.coord) && p.coord.length >= 2);
  const titleName = klineStockName.value ? `${klineStockName.value} ` : '';
  return {
      title: {
        text: `${titleName}${stockCode.value} 历史K线图（${klineRangeTitle.value}）`,
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: ['K线', 'MA5', 'MA7', 'MA10', 'MA13', 'MA20', 'MA40', 'MA60', '趋势线'],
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
        { type: 'inside', start: klineZoomStart.value, end: klineZoomEnd.value },
        { show: true, type: 'slider', bottom: '2%', start: klineZoomStart.value, end: klineZoomEnd.value }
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
          markPoint: markPointData.length > 0 ? {
            data: markPointData,
            symbolSize: 28,
            label: { fontSize: 10, fontWeight: 'normal' },
            symbolOffset: [0, 0]
          } : undefined
        },
        { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA7', type: 'line', data: ma7, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA13', type: 'line', data: ma13, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA40', type: 'line', data: ma40, smooth: true, lineStyle: { width: 1 } },
        { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1 } },
        {
          name: '趋势线',
          type: 'line',
          data: trendLineData ?? [],
          smooth: false,
          symbol: 'none',
          lineStyle: { width: 2, type: 'dashed', color: '#909399' },
          z: 1
        }
      ]
    };
});

/** 是否有 K 线数据（有数据即触发生成图表，与 option 是否解析成功无关） */
const hasKlineData = computed(() => (klineData.value?.length ?? 0) > 0);

/** 从 K 线行取 YYYY-MM-DD 日期字符串 */
function getKlineRowDate(row: KlineItem): string {
  const r = row as unknown as Record<string, unknown>;
  return formatDate(r.date ?? r.trade_date ?? r.date_time).slice(0, 10);
}

/** 按当前时间区间过滤后的 K 线数据（用于图表与趋势判断） */
const klineDataFiltered = computed(() => {
  const list = klineData.value;
  if (!Array.isArray(list) || list.length === 0) return [];
  const days = klineRangeDays.value;
  if (days === -1) {
    const range = klineCustomRange.value;
    if (!range || range.length !== 2 || !range[0] || !range[1]) return list;
    const [start, end] = range;
    return list.filter((row) => {
      const d = getKlineRowDate(row);
      return d >= start && d <= end;
    });
  }
  if (days <= 0) return list;
  return list.slice(-days);
});

// K 线数据或代码变化时拉取统一信号点（与回测同一套算法，含 AI 建议），供图表买卖点使用
watch([klineDataFiltered, stockCode, useAiSignal, aiSignalWeight], async () => {
  if (!stockCode.value || !klineDataFiltered.value?.length || !useBackendSignals.value) return;
  const { start_date, end_date } = getBacktestDatesFromChart();
  try {
    const res = await getStockSignals({
      code: stockCode.value,
      start_date,
      end_date,
      signal_threshold: 1,
      use_ai_signal: useAiSignal.value,
      ai_signal_weight: aiSignalWeight.value
    }) as { status?: string; data?: { buyPoints: { date: string; value: number; name: string; suggested_weight?: number | null }[]; sellPoints: { date: string; value: number; name: string; suggested_weight?: number | null }[] } };
    if (res?.status === 'ok' && res?.data) {
      backendSignals.value = { buyPoints: res.data.buyPoints ?? [], sellPoints: res.data.sellPoints ?? [] };
    } else {
      backendSignals.value = { buyPoints: [], sellPoints: [] };
    }
  } catch {
    backendSignals.value = { buyPoints: [], sellPoints: [] };
  }
}, { immediate: false });

/** 当前区间标题文案（用于图表标题） */
const klineRangeTitle = computed(() => {
  const days = klineRangeDays.value;
  if (days === -1) {
    const range = klineCustomRange.value;
    if (range && range.length === 2 && range[0] && range[1]) return `${range[0]} ~ ${range[1]}`;
    return '自定义区间';
  }
  if (days <= 0) return '近一年';
  return `近${days}日`;
});

/** 图表放大：缩小显示范围（可继续放大的条件：区间至少保留 5%） */
const canZoomIn = computed(() => klineZoomEnd.value - klineZoomStart.value > 5);
/** 图表缩小：扩大显示范围（可继续缩小的条件：未到 0-100） */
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
  klineZoomStart.value = 0;
  klineZoomEnd.value = 100;
}

/** 当前K线趋势判断（上升/下降/震荡），基于当前时间区间过滤后的数据 */
const klineTrend = computed(() => {
  const list = klineDataFiltered.value;
  if (!list?.length) return { trend: 'side' as const, label: '震荡', desc: '' };
  const validRows: { date: string; close: number }[] = [];
  for (const d of list) {
    const row = d as Record<string, unknown>;
    const { close } = getOhlc(row);
    if (close == null) continue;
    validRows.push({
      date: formatDate(row.date ?? row.trade_date ?? row.date_time),
      close
    });
  }
  if (validRows.length < 2) return { trend: 'side' as const, label: '震荡', desc: '（数据不足）' };
  const closes = validRows.map(d => d.close);
  const ma20 = calculateMA(20, closes);
  const ma60 = calculateMA(60, closes);
  const res = getKlineTrendAndLine(validRows, closes, ma20, ma60);
  return { trend: res.trend, label: res.label, desc: res.desc };
});

/** 从原始 kline 数据宽松解析出可用的 option（与 klineOption 使用同一套 getOhlc，后端字段名不一时的兜底） */
function buildKlineOptionFromRawData(
  list: KlineItem[] | Record<string, unknown>[],
  rangeLabel = '近一年',
  stockName = '',
  zoomStart = 0,
  zoomEnd = 100
): Record<string, unknown> | null {
  if (!Array.isArray(list) || list.length === 0) return null;
  const validRows: { date: string; open: number; high: number; low: number; close: number }[] = [];
  for (const d of list) {
    if (d == null) continue;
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
  const ma7 = calculateMA(7, closes);
  const ma10 = calculateMA(10, closes);
  const ma13 = calculateMA(13, closes);
  const ma20 = calculateMA(20, closes);
  const ma40 = calculateMA(40, closes);
  const ma60 = calculateMA(60, closes);
  let trendLineData: (number | null)[] = [];
  let buyPoints: SignalPoint[] = [];
  let sellPoints: SignalPoint[] = [];
  try {
    const trendResult = getKlineTrendAndLine(validRows, closes, ma20, ma60);
    trendLineData = trendResult.trendLineData ?? [];
    const signals = getBuySellSignals(validRows, ma5, ma10, ma20, ma60);
    buyPoints = signals.buyPoints ?? [];
    sellPoints = signals.sellPoints ?? [];
  } catch {
    trendLineData = [];
    buyPoints = [];
    sellPoints = [];
  }
  const markPointData = [...buyPoints, ...sellPoints].filter(p => p?.coord && Array.isArray(p.coord) && p.coord.length >= 2);
  const titleName = stockName ? `${stockName} ` : '';
  return {
    title: { text: `${titleName}${stockCode.value} 历史K线图（${rangeLabel}）`, left: 'center' },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['K线', 'MA5', 'MA7', 'MA10', 'MA13', 'MA20', 'MA40', 'MA60', '趋势线'], top: 30 },
    grid: { left: '10%', right: '10%', bottom: '18%' },
    xAxis: { type: 'category', data: dates, boundaryGap: true, axisLabel: { rotate: 0 } },
    yAxis: { type: 'value', scale: true, splitArea: { show: true } },
    dataZoom: [
      { type: 'inside', start: zoomStart, end: zoomEnd },
      { show: true, type: 'slider', bottom: '2%', start: zoomStart, end: zoomEnd }
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: candlestickData,
        itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' },
        markPoint: markPointData.length > 0 ? {
          data: markPointData,
          symbolSize: 28,
          label: { fontSize: 10, fontWeight: 'normal' },
          symbolOffset: [0, 0]
        } : undefined
      },
      { name: 'MA5', type: 'line', data: ma5, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA7', type: 'line', data: ma7, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA10', type: 'line', data: ma10, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA13', type: 'line', data: ma13, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA20', type: 'line', data: ma20, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA40', type: 'line', data: ma40, smooth: true, lineStyle: { width: 1 } },
      { name: 'MA60', type: 'line', data: ma60, smooth: true, lineStyle: { width: 1 } },
      {
        name: '趋势线',
        type: 'line',
        data: trendLineData ?? [],
        smooth: false,
        symbol: 'none',
        lineStyle: { width: 2, type: 'dashed', color: '#909399' },
        z: 1
      }
    ]
  };
}

function initOrUpdateKlineChart() {
  const el = klineChartRef.value;
  if (!el || activeTab.value !== 'kline') return;
  let option = klineOption.value;
  if (!option || Object.keys(option).length === 0) {
    if (klineDataFiltered.value?.length) {
      option = buildKlineOptionFromRawData(
        klineDataFiltered.value,
        klineRangeTitle.value,
        klineStockName.value,
        klineZoomStart.value,
        klineZoomEnd.value
      ) as Record<string, unknown>;
    }
    if (!option || Object.keys(option).length === 0) return;
  }

  const series = (option as { series?: unknown[] }).series;
  if (!series?.length) return;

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

// Tab 切换：离开 K 线时销毁图表实例（v-if 会卸载容器，实例会失效）；进入 K 线时再初始化
watch(activeTab, (newVal) => {
  if (newVal !== 'kline') {
    if (klineChartInstance) {
      klineChartInstance.dispose();
      klineChartInstance = null;
    }
    return;
  }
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

// 时间区间或自定义范围变化时重置缩放并刷新图表
watch([klineRangeDays, klineCustomRange], () => {
  klineZoomStart.value = 0;
  klineZoomEnd.value = 100;
  if (activeTab.value === 'kline' && hasKlineData.value) {
    nextTick(() => {
      const el = klineChartRef.value;
      if (el) initOrUpdateKlineChart();
    });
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

.info-card {
  margin-top: 16px;
  margin-bottom: 0;
}

.detail-trend-section {
  margin-top: 24px;
}
.detail-trend-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
}
.detail-trend-chart {
  height: 400px;
  width: 100%;
}

.detail-signals-section,
.detail-analysis-section {
  margin-top: 24px;
}
.detail-section-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
}
.detail-section-title .fa {
  margin-right: 6px;
}

.price-up {
  color: #f56c6c;
  font-weight: bold;
}
.price-down {
  color: #67c23a;
  font-weight: bold;
}

.kline-toolbar {
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.kline-toolbar-left {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.kline-range-label {
  font-size: 14px;
  color: var(--el-text-color-regular);
  white-space: nowrap;
}

.kline-range-group {
  flex-shrink: 0;
}

.kline-custom-range-picker {
  margin-left: 8px;
  flex-shrink: 0;
}

.kline-ai-options {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  margin-left: 8px;
}
.kline-ai-weight-wrap {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.kline-ai-weight-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}
.kline-ai-weight-slider {
  width: 80px;
  display: inline-block;
}
.kline-ai-weight-pct {
  font-size: 12px;
  color: var(--el-text-color-regular);
  min-width: 28px;
}

.kline-trend-card {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
  font-size: 14px;
}

.kline-stock-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-right: 4px;
}

.kline-trend-label {
  color: var(--el-text-color-regular);
}

.kline-trend-value {
  font-weight: 600;
}

.kline-trend-up {
  color: #f56c6c;
}

.kline-trend-down {
  color: #67c23a;
}

.kline-trend-side {
  color: #909399;
}

.kline-trend-desc {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.kline-signal-filters {
  margin-left: 12px;
  display: inline-flex;
  gap: 8px;
  align-items: center;
}
.kline-signal-tip {
  color: var(--el-text-color-secondary);
  font-size: 11px;
  margin-left: 8px;
  font-style: italic;
  cursor: help;
}

.kline-signal-tooltip p {
  margin: 4px 0;
  font-size: 12px;
  line-height: 1.4;
}
.kline-signal-tooltip p:first-child { margin-top: 0; }

.kline-zoom-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.kline-zoom-label {
  font-size: 13px;
  color: var(--el-text-color-regular);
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
.backtest-tip {
  margin-top: 12px;
  font-size: 12px;
  color: #909399;
}

.advanced-report-progress {
  text-align: center;
  padding: 16px 0;
}
.advanced-report-progress .progress-icon {
  font-size: 36px;
  color: var(--el-color-primary);
  margin-bottom: 16px;
}
.advanced-report-progress .progress-text {
  margin: 0 0 8px 0;
  font-size: 15px;
}
.advanced-report-progress .progress-hint {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

.advanced-report-dialog :deep(.el-dialog__body) {
  padding: 16px 24px;
  max-height: 82vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.advanced-report-dialog .advanced-report-toolbar {
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.advanced-report-dialog .advanced-report-actions {
  margin-bottom: 12px;
}
.advanced-report-body {
  max-height: 72vh;
  overflow-y: auto;
  padding: 12px 4px 24px 0;
  line-height: 1.75;
}
.advanced-report-body::-webkit-scrollbar {
  width: 8px;
}
.advanced-report-body::-webkit-scrollbar-track {
  background: var(--el-fill-color-lighter);
  border-radius: 4px;
}
.advanced-report-body::-webkit-scrollbar-thumb {
  background: var(--el-border-color);
  border-radius: 4px;
}
.advanced-report-body::-webkit-scrollbar-thumb:hover {
  background: var(--el-border-color-darker);
}
.view-report-content-dialog :deep(.el-dialog__body) {
  padding: 16px 24px;
  max-height: 82vh;
  overflow: hidden;
}
.view-report-content .advanced-report-body {
  max-height: 72vh;
  overflow-y: auto;
  padding: 12px 4px 24px 0;
}
.view-report-list .el-table {
  cursor: pointer;
}
.view-report-content .advanced-report-actions {
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
}
.view-report-content .report-meta {
  font-size: 12px;
  color: #909399;
}
</style>
