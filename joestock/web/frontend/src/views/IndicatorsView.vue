<template>
  <div class="indicators-view">
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="section-header">
          <span>技术指标 / K 线展示</span>
          <div class="header-actions">
            <el-button
              type="info"
              :disabled="!params.code"
              @click="openBaiduGushitong"
            >
              <i class="fa fa-external-link" /> 百度股市通
            </el-button>
            <el-button
              type="primary"
              :disabled="!params.code"
              @click="goToAIAnalysis"
            >
              <i class="fa fa-magic" /> 分析
            </el-button>
            <el-button
              :type="isAttention ? 'success' : 'warning'"
              :disabled="!params.code"
              :loading="attentionLoading"
              @click="toggleAttention"
            >
              <i class="fa" :class="isAttention ? 'fa-star' : 'fa-star-o'" />
              {{ isAttention ? '已收藏' : '收藏' }}
            </el-button>
          </div>
        </div>
      </template>
      <el-descriptions :column="3" border size="small">
        <el-descriptions-item label="代码">{{ params.code || '-' }}</el-descriptions-item>
        <el-descriptions-item label="名称">{{ params.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ params.date || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 股票基本信息和AI分析 -->
    <el-card shadow="hover" class="info-card" v-if="params.code">
      <template #header>
        <div class="section-header">
          <span>股票基本信息</span>
        </div>
      </template>
      <div v-if="stockBasicInfo" class="stock-info-section">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="股票代码">{{ stockBasicInfo.code || params.code }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ stockBasicInfo.name || params.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="市场类型">{{ stockBasicInfo.market_type || '-' }}</el-descriptions-item>
          <el-descriptions-item label="当前价格" v-if="stockBasicInfo.close">
            {{ stockBasicInfo.close.toFixed(2) }}
          </el-descriptions-item>
          <el-descriptions-item label="涨跌幅" v-if="stockBasicInfo.p_change !== undefined">
            <span :style="{ color: stockBasicInfo.p_change >= 0 ? '#f56c6c' : '#67c23a' }">
              {{ stockBasicInfo.p_change >= 0 ? '+' : '' }}{{ stockBasicInfo.p_change.toFixed(2) }}%
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="成交量" v-if="stockBasicInfo.volume">
            {{ formatNumber(stockBasicInfo.volume) }}
          </el-descriptions-item>
          <el-descriptions-item label="市盈率" v-if="stockBasicInfo.pe">
            {{ stockBasicInfo.pe.toFixed(2) }}
          </el-descriptions-item>
          <el-descriptions-item label="市净率" v-if="stockBasicInfo.pb">
            {{ stockBasicInfo.pb.toFixed(2) }}
          </el-descriptions-item>
          <el-descriptions-item label="行业" v-if="stockBasicInfo.industry">
            {{ stockBasicInfo.industry }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <el-skeleton v-else-if="loadingBasicInfo" :rows="3" animated />
      <el-empty v-else description="暂无基本信息" />

      <!-- AI分析建议 -->
      <div v-if="aiAnalysisData" class="ai-analysis-section">
        <el-divider>
          <span style="color: #409eff;">
            <i class="fa fa-magic"></i> AI分析建议
          </span>
        </el-divider>
        <div class="ai-analysis-content">
          <el-tag v-if="aiAnalysisData.decision_action" :type="getActionTagType(aiAnalysisData.decision_action)" size="large" style="margin-bottom: 12px;">
            {{ getActionText(aiAnalysisData.decision_action) }}
          </el-tag>
          <div v-if="aiAnalysisData.decision_confidence" class="confidence-info">
            <span>置信度: </span>
            <el-progress
              :percentage="Math.round(aiAnalysisData.decision_confidence * 100)"
              :color="getConfidenceColor(aiAnalysisData.decision_confidence)"
              :stroke-width="8"
              style="width: 200px; display: inline-block; margin-left: 8px;"
            />
          </div>
          <div v-if="aiAnalysisData.decision_reasoning" class="reasoning-content">
            <h4>分析理由：</h4>
            <div class="reasoning-text" v-html="formatReasoning(aiAnalysisData.decision_reasoning)"></div>
          </div>
          <div v-if="aiAnalysisData.decision_target_price" class="target-price">
            <strong>目标价格：</strong>{{ aiAnalysisData.decision_target_price }}
          </div>
          <el-button
            type="primary"
            text
            @click="goToAIAnalysis"
            style="margin-top: 12px;"
          >
            查看完整AI分析 <i class="fa fa-arrow-right"></i>
          </el-button>
        </div>
      </div>
      <div v-else-if="loadingAIAnalysis" class="ai-analysis-section">
        <el-skeleton :rows="2" animated />
      </div>
    </el-card>

    <!-- 技术指标图表 - 放在最下面 -->
    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>技术指标</span>
          <div class="header-actions">
            <el-button text type="info" :disabled="!params.code || !filteredIndicators.length" @click="toggleAllIndicators">
              <i class="fa" :class="allIndicatorsCollapsed ? 'fa-expand' : 'fa-compress'" /> 
              {{ allIndicatorsCollapsed ? '全部展开' : '全部折叠' }}
            </el-button>
            <el-button text type="primary" :disabled="!params.code" @click="loadComponents">
              <i class="fa fa-refresh" /> 刷新
            </el-button>
          </div>
        </div>
      </template>
      <el-empty v-if="!params.code && !loading" description="请从数据表中选择股票查看技术指标" />
      <el-skeleton v-else-if="loading" :rows="6" animated />
      <el-alert
        v-else-if="error"
        type="error"
        show-icon
        :closable="false"
        class="error-alert"
      >
        <template #default>
          <div style="line-height: 1.6;">
            <p style="margin: 0 0 8px 0; font-weight: 500;">{{ error }}</p>
            <p style="margin: 0; font-size: 12px; color: #909399;">
              提示：请检查股票代码是否正确，或尝试不指定日期让系统自动选择最新日期
            </p>
          </div>
        </template>
      </el-alert>
      <el-empty
        v-else-if="!chartData"
        description="未生成图形，请检查参数或稍后重试"
      />
      <div v-else class="charts-container">
        <!-- K 线图 -->
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="chart-header">
              <span>K 线图</span>
            </div>
          </template>
          <v-chart
            v-if="chartData && chartData.dates && chartData.dates.length > 0"
            :key="`kline-${chartData.code}-${chartData.dates.length}`"
            class="chart"
            :option="klineOption"
            :autoload="true"
          />
        </el-card>

        <!-- 成交量图 -->
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="chart-header">
              <span>成交量</span>
            </div>
          </template>
          <v-chart
            v-if="chartData && chartData.dates && chartData.dates.length > 0"
            :key="`volume-${chartData.code}-${chartData.dates.length}`"
            class="chart"
            :option="volumeOption"
            :autoload="true"
          />
        </el-card>

        <!-- 指标图表 - 只显示重要指标 -->
        <el-card
          v-for="indicator in filteredIndicators"
          :key="`indicator-${indicator.title}`"
          shadow="hover"
          class="chart-card"
        >
          <template #header>
            <div class="chart-header">
              <div class="chart-header-left">
                <el-button
                  text
                  type="primary"
                  @click="toggleIndicatorCollapse(indicator.title)"
                  class="collapse-btn"
                >
                  <i class="fa" :class="collapsedIndicators[indicator.title] ? 'fa-chevron-right' : 'fa-chevron-down'"></i>
                </el-button>
                <span>{{ indicator.title }}</span>
                <el-button
                  text
                  type="info"
                  size="small"
                  @click="showIndicatorUsage(indicator.title)"
                  class="usage-btn"
                  title="查看指标用法"
                >
                  <i class="fa fa-question-circle"></i>
                </el-button>
              </div>
            </div>
          </template>
          <el-collapse-transition>
            <div v-show="!collapsedIndicators[indicator.title]">
              <v-chart
                v-if="chartData && chartData.dates && chartData.dates.length > 0"
                :key="`chart-${indicator.title}-${chartData.dates.length}`"
                class="chart"
                :option="getIndicatorOption(indicator)"
                :autoload="true"
              />
            </div>
          </el-collapse-transition>
          
        </el-card>
      </div>
    </el-card>

    <!-- 指标用法说明对话框 -->
    <el-dialog
      v-model="usageDialogVisible"
      title="指标用法说明"
      width="600px"
      :close-on-click-modal="true"
      :close-on-press-escape="true"
      :show-close="true"
      a:modal-append-to-body="true"
      :append-to-body="true"
    >
      <template #default>
        <div class="usage-content">
          <h3>{{ currentUsageIndicator }}</h3>
          <div v-html="getIndicatorUsage(currentUsageIndicator)"></div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ElMessage, ElDialog, ElCollapseTransition, ElText, ElProgress, ElTag, ElDivider, ElSkeleton, ElEmpty, ElDescriptions, ElDescriptionsItem } from 'element-plus';
import { computed, nextTick, onMounted, reactive, ref, toRaw, watch, defineProps } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import * as echarts from 'echarts';
import http from '@/api/http';
import { aiAnalysisHttp } from '@/api/http';
import type { EChartsOption } from 'echarts';

import VChart from 'vue-echarts';

interface IndicatorData {
  title: string;
  desc: string;
  fields: string[];
  data: Record<string, number[]>;
}

interface ChartData {
  code: string;
  name: string;
  date: string;
  dates: string[];
  kline: {
    open: number[];
    high: number[];
    low: number[];
    close: number[];
    volume: number[];
    amount: number[];
    p_change: number[];
  };
  ma: {
    ma10: number[];
    ma20: number[];
    ma50: number[];
    ma200: number[];
  };
  volume_ma: {
    vol_5: number[];
    vol_10: number[];
  };
  indicators: IndicatorData[];
}

interface IndicatorsResponse {
  status: 'success' | 'error';
  message?: string;
  data?: ChartData;
  code?: string;
  date?: string;
  name?: string;
}

const props = defineProps<{ source?: string }>();

const route = useRoute();
const router = useRouter();

const params = reactive({
  code: (route.query.code as string) || '',
  date: (route.query.date as string) || '',
  name: (route.query.name as string) || ''
});
const chartData = ref<ChartData | null>(null);
const loading = ref(false);
const attentionLoading = ref(false);
const isAttention = ref(false);
const error = ref('');

// 重要指标列表 - 只显示最重要的6个指标
const importantIndicators = ['MACD', 'KDJ', 'RSI', 'BOLL', 'OBV', 'CCI'];

// 过滤后的指标列表
const filteredIndicators = computed(() => {
  if (!chartData.value?.indicators || !Array.isArray(chartData.value.indicators)) {
    return [];
  }
  return chartData.value.indicators.filter(indicator => 
    importantIndicators.includes(indicator.title)
  );
});

// 指标折叠状态 - 使用对象而不是Set，确保响应式
// true表示折叠，false或undefined表示展开
// 使用指标标题作为key，而不是索引
const collapsedIndicators = ref<Record<string, boolean>>({});

// 计算是否所有指标都已折叠
const allIndicatorsCollapsed = computed(() => {
  const indicators = filteredIndicators.value;
  if (indicators.length === 0) return false;
  
  // 检查是否所有指标都已折叠
  return indicators.every(indicator => collapsedIndicators.value[indicator.title] === true);
});

// 指标用法对话框
const usageDialogVisible = ref(false);
const currentUsageIndicator = ref('');

// 股票基本信息
const stockBasicInfo = ref<any>(null);
const loadingBasicInfo = ref(false);

// AI分析数据
const aiAnalysisData = ref<any>(null);
const loadingAIAnalysis = ref(false);

// K 线图配置
const klineOption = computed(() => {
  if (!chartData.value) {
    return {};
  }

  const data = chartData.value;
  // 确保 dates 是字符串数组
  const dates: string[] = [];
  if (data.dates && Array.isArray(data.dates)) {
    for (let i = 0; i < data.dates.length; i++) {
      const d = data.dates[i];
      dates.push(String(d || ''));
    }
  }
  
  // 安全检查
  if (dates.length === 0) {
    return {};
  }
  
  const kline = data.kline || {};
  const ma = data.ma || {};

  // 准备 K 线数据 [开盘, 收盘, 最低, 最高]
  // 确保所有值都是数字，处理 NaN 和 null
  const candlestickData: number[][] = [];
  const openArray = (kline.open && Array.isArray(kline.open)) ? kline.open : [];
  const closeArray = (kline.close && Array.isArray(kline.close)) ? kline.close : [];
  const lowArray = (kline.low && Array.isArray(kline.low)) ? kline.low : [];
  const highArray = (kline.high && Array.isArray(kline.high)) ? kline.high : [];
  
  for (let i = 0; i < dates.length; i++) {
    const open = Number(openArray[i]) || 0;
    const close = Number(closeArray[i]) || 0;
    const low = Number(lowArray[i]) || 0;
    const high = Number(highArray[i]) || 0;
    candlestickData.push([open, close, low, high]);
  }

  const option = {
    title: {
      text: `${data.code} ${data.name || ''}`,
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      },
      formatter: (params: any) => {
        if (!params || !Array.isArray(params) || params.length === 0) {
          return '';
        }
        try {
          const index = params[0]?.dataIndex ?? 0;
          const date = String(dates[index] || '');
          let result = `<div style="margin-bottom: 8px;"><strong>${date}</strong></div>`;
          params.forEach((item: any) => {
            if (item?.seriesName === 'K线') {
              const k = candlestickData[index];
              if (Array.isArray(k) && k.length >= 4) {
                result += `
                  <div>开盘: ${Number(k[0] || 0).toFixed(2)}</div>
                  <div>收盘: ${Number(k[1] || 0).toFixed(2)}</div>
                  <div>最低: ${Number(k[2] || 0).toFixed(2)}</div>
                  <div>最高: ${Number(k[3] || 0).toFixed(2)}</div>
                `;
              }
            } else if (item?.value != null) {
              result += `<div>${String(item.seriesName || '')}: ${Number(item.value).toFixed(2)}</div>`;
            }
          });
          return result;
        } catch (e) {
          return '';
        }
      }
    },
    legend: {
      data: ['K线', 'MA10', 'MA20', 'MA50', 'MA200'],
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
      boundaryGap: false,
      axisLine: { 
        onZero: false 
      },
      splitLine: { 
        show: false 
      }
    },
    yAxis: {
      scale: true,
      splitArea: {
        show: true
      }
    } as any,
    dataZoom: [
      {
        type: 'inside',
        start: 50,
        end: 100
      },
      {
        show: true,
        type: 'slider',
        top: '90%',
        start: 50,
        end: 100
      }
    ] as any,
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
      {
        name: 'MA10',
        type: 'line',
        data: (ma.ma10 && Array.isArray(ma.ma10)) ? ma.ma10.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA20',
        type: 'line',
        data: (ma.ma20 && Array.isArray(ma.ma20)) ? ma.ma20.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA50',
        type: 'line',
        data: (ma.ma50 && Array.isArray(ma.ma50)) ? ma.ma50.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'MA200',
        type: 'line',
        data: (ma.ma200 && Array.isArray(ma.ma200)) ? ma.ma200.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      }
    ]
  };
  return toRaw(option);
});

// 成交量图配置
const volumeOption = computed(() => {
  if (!chartData.value) {
    return {};
  }

  const data = chartData.value;
  // 确保 dates 是字符串数组
  const dates: string[] = [];
  if (data.dates && Array.isArray(data.dates)) {
    for (let i = 0; i < data.dates.length; i++) {
      const d = data.dates[i];
      dates.push(String(d || ''));
    }
  }
  // 安全检查
  if (dates.length === 0) {
    return {};
  }
  
  const kline = data.kline || {};
  const volumeMa = data.volume_ma || {};

  // 准备成交量数据，根据涨跌显示不同颜色
  const volumeData: Array<{ value: number; itemStyle: { color: string } }> = [];
  const closeArray = (kline.close && Array.isArray(kline.close)) ? kline.close : [];
  const openArray = (kline.open && Array.isArray(kline.open)) ? kline.open : [];
  const volumeArray = (kline.volume && Array.isArray(kline.volume)) ? kline.volume : [];
  
  for (let i = 0; i < dates.length; i++) {
    const close = Number(closeArray[i]) || 0;
    const open = Number(openArray[i]) || 0;
    const volume = Number(volumeArray[i]) || 0;
    const isUp = close >= open;
    volumeData.push({
      value: volume,
      itemStyle: {
        color: isUp ? '#ef5350' : '#26a69a'
      }
    });
  }

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['成交量', 'VOL5', 'VOL10'],
      top: 10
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
      boundaryGap: false,
      axisLine: { 
        onZero: false 
      },
      splitLine: { 
        show: false 
      }
    },
    yAxis: {
      scale: true
    },
    dataZoom: [
      {
        type: 'inside',
        start: 50,
        end: 100
      },
      {
        show: true,
        type: 'slider',
        top: '90%',
        start: 50,
        end: 100
      }
    ] as any,
    series: [
      {
        name: '成交量',
        type: 'bar',
        data: volumeData
      },
      {
        name: 'VOL5',
        type: 'line',
        data: (volumeMa.vol_5 && Array.isArray(volumeMa.vol_5)) ? volumeMa.vol_5.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: 'VOL10',
        type: 'line',
        data: (volumeMa.vol_10 && Array.isArray(volumeMa.vol_10)) ? volumeMa.vol_10.map((v: any) => Number(v) || 0) : [],
        smooth: true,
        lineStyle: { width: 1 }
      }
    ]
  };
  return toRaw(option);
});

// 获取指标图表配置
const getIndicatorOption = (indicator: IndicatorData) => {
  if (!chartData.value) {
    return {};
  }

  // 确保 dates 是字符串数组
  const dates: string[] = [];
  if (chartData.value.dates && Array.isArray(chartData.value.dates)) {
    for (let i = 0; i < chartData.value.dates.length; i++) {
      const d = chartData.value.dates[i];
      dates.push(String(d || ''));
    }
  }
  const series: any[] = [];

  indicator.fields.forEach((field, index) => {
    if (indicator.data[field] && Array.isArray(indicator.data[field])) {
      const isBar = field === 'macdh' || field === 'ppoh';
      // 确保数据都是数字类型
      const dataArray: number[] = [];
      for (let i = 0; i < indicator.data[field].length; i++) {
        dataArray.push(Number(indicator.data[field][i]) || 0);
      }
      series.push({
        name: String(field),
        type: isBar ? 'bar' : 'line',
        data: dataArray,
        smooth: !isBar,
        lineStyle: { width: 1 }
      });
    }
  });

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: indicator.fields,
      top: 10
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
      boundaryGap: false,
      axisLine: { 
        onZero: false 
      },
      splitLine: { 
        show: false 
      }
    },
    yAxis: {
      scale: true
    },
    dataZoom: [
      {
        type: 'inside',
        start: 50,
        end: 100
      },
      {
        show: true,
        type: 'slider',
        top: '90%',
        start: 50,
        end: 100
      }
    ] as any,
    series
  };
  return toRaw(option);
};

// 在加载组件时也检查收藏状态
const loadComponents = async () => {
  // 先检查收藏状态
  await checkAttentionStatus();
  if (!params.code) {
    error.value = '请先输入代码';
    chartData.value = null;
    return;
  }
  loading.value = true;
  error.value = '';
  try {
    const requestParams: any = {
      code: params.code,
      date: params.date,
      name: params.name,
      format: 'json'
    };
    if (props.source) {
      requestParams.source = props.source;
    }

    const res = (await http.get('/data/indicators', {
      params: requestParams
    })) as IndicatorsResponse;
    
    // 记录响应数据用于调试
    console.log('API响应数据:', {
      status: res?.status,
      hasData: !!res?.data,
      code: res?.code,
      date: res?.date,
      name: res?.name
    });
    
    // 验证响应格式
    if (!res || typeof res !== 'object') {
      if (typeof res === 'string') {
        const strRes = res as string;
        const preview = strRes.length > 200 ? strRes.substring(0, 200) : strRes;
        console.error('服务器返回了字符串而不是对象:', preview);
        throw new Error('服务器返回了 HTML 页面而不是 JSON 数据，请检查 API 路径是否正确');
      }
      console.error('无效的响应格式:', typeof res, res);
      throw new Error('服务器返回了无效的响应格式');
    }
    
    if (res.status !== 'success') {
      const errorMsg = res.message || '加载失败';
      console.error('API返回错误:', errorMsg);
      throw new Error(errorMsg);
    }
    
    // 验证数据
    if (!res.data) {
      console.error('API返回数据为空');
      throw new Error('服务器返回的数据为空');
    }
    
    if (!res.data.dates || !res.data.kline) {
      console.error('API返回数据格式不正确:', res.data);
      throw new Error('服务器返回的数据格式不正确');
    }
    
    // 确保数据格式正确
    const data = res.data;
    if (data && data.dates && Array.isArray(data.dates)) {
      // 使用 nextTick 确保 DOM 更新后再设置数据，避免组件渲染问题
      await nextTick();
      chartData.value = data;
      error.value = '';
      // 再次等待 DOM 更新，确保图表组件可以正确初始化
      await nextTick();
      console.log('数据加载成功:', {
        数据点数量: data.dates.length,
        指标数量: (data.indicators || []).length
      });
      
      // 默认展开所有指标（不折叠）
      // 用户可以通过"全部折叠"按钮来折叠所有指标
      
      // 加载股票基本信息和AI分析
      await Promise.all([
        loadStockBasicInfo(),
        loadAIAnalysis()
      ]);
    } else {
      throw new Error('数据格式不正确');
    }
  } catch (err: any) {
    console.error('Error loading data:', err);
    if (err?.response) {
      const status = err.response.status;
      if (status === 404) {
        error.value = '请求的资源不存在，请检查代码是否正确';
      } else if (status >= 500) {
        error.value = '服务器错误，请稍后重试';
      } else {
        error.value = err?.message || '加载失败';
      }
    } else {
      error.value = err?.message || '加载失败，请检查网络连接或稍后重试';
    }
    chartData.value = null;
  } finally {
    loading.value = false;
  }
};

// 检查股票是否已收藏
const checkAttentionStatus = async () => {
  if (!params.code) {
    isAttention.value = false;
    return;
  }
  
  try {
    const response = await http.get('/api/favorites');
    if (response.status === 'success' && response.data) {
      const favorites = response.data as any;
      if (Array.isArray(favorites)) {
        isAttention.value = favorites.some((fav: any) => fav.code === params.code);
      } else {
        isAttention.value = false;
      }
    } else {
      isAttention.value = false;
    }
  } catch (error) {
    console.error('检查收藏状态失败:', error);
    isAttention.value = false;
  }
};

const syncParamsFromRoute = () => {
  params.code = (route.query.code as string) || '';
  params.date = (route.query.date as string) || '';
  params.name = (route.query.name as string) || '';
  // 检查收藏状态
  checkAttentionStatus();
};

const openBaiduGushitong = () => {
  if (!params.code) {
    ElMessage.warning('请先选择股票');
    return;
  }
  
  // 打开百度股市通链接，在新标签页中打开
  const url = `https://gushitong.baidu.com/stock/ab-${params.code}`;
  window.open(url, '_blank');
};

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
      ...(params.date ? { date: params.date } : {}),
      ...(params.name ? { name: params.name } : {})
    }
  });
};

// 切换指标折叠状态
const toggleIndicatorCollapse = (indicatorTitle: string) => {
  collapsedIndicators.value[indicatorTitle] = !collapsedIndicators.value[indicatorTitle];
};

// 显示指标用法
const showIndicatorUsage = (indicatorTitle: string) => {
  console.log('showIndicatorUsage called with:', indicatorTitle);
  console.log('Before: usageDialogVisible =', usageDialogVisible.value);
  currentUsageIndicator.value = indicatorTitle;
  usageDialogVisible.value = true;
  console.log('After: usageDialogVisible =', usageDialogVisible.value);
  console.log('currentUsageIndicator =', currentUsageIndicator.value);
};

// 切换所有指标的折叠/展开状态
const toggleAllIndicators = () => {
  const indicators = filteredIndicators.value;
  if (indicators.length === 0) return;
  
  // 检查当前是否全部折叠
  const allCollapsed = indicators.every(indicator => collapsedIndicators.value[indicator.title] === true);
  
  // 如果全部折叠，则全部展开；否则全部折叠
  const targetState = !allCollapsed; // true表示折叠，false表示展开
  
  indicators.forEach(indicator => {
    collapsedIndicators.value[indicator.title] = targetState;
  });
};

// 获取指标用法说明
const getIndicatorUsage = (indicatorTitle: string): string => {
  const usageMap: Record<string, string> = {
    'MACD': `
      <h4>MACD指标用法：</h4>
      <p><strong>MACD（Moving Average Convergence Divergence）</strong>是趋势跟踪指标。</p>
      <ul>
        <li><strong>MACD线</strong>：DIF线，快慢均线的差值</li>
        <li><strong>信号线</strong>：DEA线，MACD的移动平均</li>
        <li><strong>柱状图</strong>：MACD柱，MACD与信号线的差值</li>
      </ul>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>金叉</strong>：MACD线上穿信号线，买入信号</li>
        <li><strong>死叉</strong>：MACD线下穿信号线，卖出信号</li>
        <li><strong>顶背离</strong>：股价创新高，MACD未创新高，看跌</li>
        <li><strong>底背离</strong>：股价创新低，MACD未创新低，看涨</li>
      </ul>
    `,
    'KDJ': `
      <h4>KDJ指标用法：</h4>
      <p><strong>KDJ</strong>是随机指标，用于判断超买超卖。</p>
      <ul>
        <li><strong>K值</strong>：快速随机值</li>
        <li><strong>D值</strong>：K值的移动平均</li>
        <li><strong>J值</strong>：3K-2D，反映K和D的偏离程度</li>
      </ul>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>超买区</strong>：K、D值>80，考虑卖出</li>
        <li><strong>超卖区</strong>：K、D值<20，考虑买入</li>
        <li><strong>金叉</strong>：K线上穿D线，买入信号</li>
        <li><strong>死叉</strong>：K线下穿D线，卖出信号</li>
      </ul>
    `,
    'RSI': `
      <h4>RSI指标用法：</h4>
      <p><strong>RSI（Relative Strength Index）</strong>是相对强弱指标，范围0-100。</p>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>超买</strong>：RSI>70，可能回调，考虑卖出</li>
        <li><strong>超卖</strong>：RSI<30，可能反弹，考虑买入</li>
        <li><strong>强势</strong>：RSI>50，多头市场</li>
        <li><strong>弱势</strong>：RSI<50，空头市场</li>
      </ul>
      <p><strong>注意</strong>：在强势市场中，RSI可能长期>70；在弱势市场中，RSI可能长期<30。</p>
    `,
    'BOLL': `
      <h4>BOLL指标用法：</h4>
      <p><strong>BOLL（Bollinger Bands）</strong>是布林带指标，由三条线组成。</p>
      <ul>
        <li><strong>上轨</strong>：中轨+2倍标准差</li>
        <li><strong>中轨</strong>：移动平均线（通常20日）</li>
        <li><strong>下轨</strong>：中轨-2倍标准差</li>
      </ul>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>触及上轨</strong>：可能超买，考虑卖出</li>
        <li><strong>触及下轨</strong>：可能超卖，考虑买入</li>
        <li><strong>突破上轨</strong>：强势突破，可能继续上涨</li>
        <li><strong>跌破下轨</strong>：弱势跌破，可能继续下跌</li>
        <li><strong>收口</strong>：波动减小，可能变盘</li>
        <li><strong>开口</strong>：波动增大，趋势加强</li>
      </ul>
    `,
    'CCI': `
      <h4>CCI指标用法：</h4>
      <p><strong>CCI（Commodity Channel Index）</strong>是顺势指标，用于判断超买超卖。</p>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>超买</strong>：CCI>100，可能回调</li>
        <li><strong>超卖</strong>：CCI<-100，可能反弹</li>
        <li><strong>强势</strong>：CCI>0，多头市场</li>
        <li><strong>弱势</strong>：CCI<0，空头市场</li>
      </ul>
    `,
    'ATR': `
      <h4>ATR指标用法：</h4>
      <p><strong>ATR（Average True Range）</strong>是平均真实波幅，衡量市场波动性。</p>
      <ul>
        <li><strong>高ATR</strong>：市场波动大，风险高</li>
        <li><strong>低ATR</strong>：市场波动小，风险低</li>
      </ul>
      <p><strong>应用</strong>：用于设置止损位，通常止损距离为2-3倍ATR。</p>
    `,
    'ADX': `
      <h4>ADX指标用法：</h4>
      <p><strong>ADX（Average Directional Index）</strong>是平均趋向指标，衡量趋势强度。</p>
      <ul>
        <li><strong>ADX>25</strong>：趋势明显，适合趋势交易</li>
        <li><strong>ADX<20</strong>：趋势不明显，适合震荡交易</li>
        <li><strong>ADX上升</strong>：趋势加强</li>
        <li><strong>ADX下降</strong>：趋势减弱</li>
      </ul>
    `,
    'OBV': `
      <h4>OBV指标用法：</h4>
      <p><strong>OBV（On Balance Volume）</strong>是能量潮指标，通过成交量变化预测价格。</p>
      <h5>买卖信号：</h5>
      <ul>
        <li><strong>OBV上升</strong>：资金流入，看涨</li>
        <li><strong>OBV下降</strong>：资金流出，看跌</li>
        <li><strong>顶背离</strong>：股价创新高，OBV未创新高，看跌</li>
        <li><strong>底背离</strong>：股价创新低，OBV未创新低，看涨</li>
      </ul>
    `
  };
  
  return usageMap[indicatorTitle] || `<p>暂无 ${indicatorTitle} 指标的详细用法说明。</p>`;
};

// 格式化数字
const formatNumber = (num: number): string => {
  if (num >= 100000000) {
    return (num / 100000000).toFixed(2) + '亿';
  } else if (num >= 10000) {
    return (num / 10000).toFixed(2) + '万';
  }
  return num.toString();
};

// 获取操作标签类型
const getActionTagType = (action: string): 'success' | 'danger' | 'warning' | 'info' => {
  const typeMap: Record<string, 'success' | 'danger' | 'warning' | 'info'> = {
    'buy': 'success',
    'sell': 'danger',
    'hold': 'warning',
    'wait': 'info'
  };
  return typeMap[action.toLowerCase()] || 'info';
};

// 获取操作文本
const getActionText = (action: string): string => {
  const textMap: Record<string, string> = {
    'buy': '买入',
    'sell': '卖出',
    'hold': '持有',
    'wait': '观望'
  };
  return textMap[action.toLowerCase()] || action;
};

// 获取置信度颜色
const getConfidenceColor = (confidence: number): string => {
  if (confidence >= 0.8) return '#67c23a';
  if (confidence >= 0.6) return '#e6a23c';
  return '#f56c6c';
};

// 格式化分析理由
const formatReasoning = (reasoning: string): string => {
  if (!reasoning) return '';
  // 将换行符转换为HTML换行
  return reasoning.replace(/\n/g, '<br>');
};

// 加载股票基本信息
const loadStockBasicInfo = async () => {
  if (!params.code) return;
  
  loadingBasicInfo.value = true;
  try {
    // 从指标数据中提取基本信息
    if (chartData.value && chartData.value.kline) {
      const kline = chartData.value.kline;
      const closeArray = kline.close || [];
      const volumeArray = kline.volume || [];
      const pChangeArray = chartData.value.kline.p_change || [];
      
      if (closeArray.length > 0) {
        const lastIndex = closeArray.length - 1;
        
        stockBasicInfo.value = {
          code: chartData.value.code,
          name: chartData.value.name,
          close: closeArray[lastIndex],
          p_change: pChangeArray[lastIndex],
          volume: volumeArray[lastIndex] || 0,
        };
      }
      
      // 尝试获取更多详细信息
      try {
        const res = await http.get('/data/stock', {
          params: {
            code: params.code,
            date: params.date || chartData.value.date
          }
        });
        if (res && res.data) {
          stockBasicInfo.value = {
            ...stockBasicInfo.value,
            ...res.data,
            market_type: res.data.market_type || (params.code.startsWith('6') ? 'A股' : ((params.code.startsWith('0') || params.code.startsWith('3')) ? 'A股' : '其他'))
          };
        }
      } catch (e) {
        // 如果获取详细信息失败，使用已有数据
        console.log('获取详细信息失败，使用基础数据');
      }
    }
  } catch (error) {
    console.error('加载股票基本信息失败:', error);
  } finally {
    loadingBasicInfo.value = false;
  }
};

// 加载AI分析数据
const loadAIAnalysis = async () => {
  if (!params.code) return;
  
  loadingAIAnalysis.value = true;
  try {
    const queryParams: any = {
      code: params.code
    };
    if (params.date) {
      queryParams.date = params.date;
    }
    
    const res: any = await aiAnalysisHttp.get('/api/ai/analysis/existing', { params: queryParams });
    
    if (res && res.status === 'success' && res.data) {
      aiAnalysisData.value = res.data;
    }
  } catch (err: any) {
    // 静默失败，不显示错误
    console.log('未找到AI分析数据');
  } finally {
    loadingAIAnalysis.value = false;
  }
};

const toggleAttention = async () => {
  if (!params.code) return;
  attentionLoading.value = true;
  try {
    const response = await http.get('/control/attention', {
      params: {
        code: params.code,
        otype: isAttention.value ? '1' : '0'
      }
    });
    
    // 检查响应状态
    if (response && response.status === 'success') {
    isAttention.value = !isAttention.value;
    ElMessage.success(isAttention.value ? '已收藏' : '已取消收藏');
    } else {
      const errorMsg = response?.message || '操作失败';
      ElMessage.error(errorMsg);
    }
  } catch (error: any) {
    console.error('收藏操作失败:', error);
    const errorMsg = error.response?.data?.message || error.message || '操作失败';
    ElMessage.error(errorMsg);
  } finally {
    attentionLoading.value = false;
  }
};

watch(
  () => route.query,
  () => {
    syncParamsFromRoute();
    if (params.code) {
      loadComponents();
    } else {
      chartData.value = null;
      error.value = '';
    }
  },
  { immediate: true }
);

onMounted(() => {
  if (params.code) {
    loadComponents();
  }
});
</script>

<style scoped>
.indicators-view {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.controls-card {
  border-radius: 20px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 600;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.query-form {
  margin-bottom: 16px;
}

.charts-container {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.chart-card {
  border-radius: 16px;
}

.chart-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 600;
}

.chart-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapse-btn {
  padding: 4px 8px;
  font-size: 12px;
}

.usage-btn {
  padding: 4px 8px;
  font-size: 14px;
  color: #909399;
}

.usage-btn:hover {
  color: #409eff;
}

.info-card {
  border-radius: 16px;
  margin-top: 24px;
}

.stock-info-section {
  margin-bottom: 24px;
}

.ai-analysis-section {
  margin-top: 24px;
}

.ai-analysis-content {
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.confidence-info {
  margin: 12px 0;
  display: flex;
  align-items: center;
}

.reasoning-content {
  margin-top: 16px;
}

.reasoning-content h4 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 14px;
}

.reasoning-text {
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}

.target-price {
  margin-top: 12px;
  font-size: 16px;
  color: #303133;
}

.usage-content {
  line-height: 1.8;
}

.usage-content h3 {
  margin-top: 0;
  color: #303133;
}

.usage-content h4 {
  margin: 16px 0 8px 0;
  color: #409eff;
}

.usage-content h5 {
  margin: 12px 0 8px 0;
  color: #606266;
}

.usage-content ul {
  margin: 8px 0;
  padding-left: 24px;
}

.usage-content li {
  margin: 4px 0;
}

.collapsed-placeholder {
  padding: 40px;
  text-align: center;
  color: #909399;
  background: #f5f7fa;
  border-radius: 8px;
  margin: 16px 0;
}

.collapsed-placeholder {
  padding: 40px;
  text-align: center;
  color: #909399;
  background: #f5f7fa;
  border-radius: 8px;
  margin: 16px 0;
}

.chart {
  width: 100%;
  height: 500px;
  min-height: 400px;
}

.error {
  padding: 16px;
  color: #f56c6c;
  background: #fef0f0;
  border: 1px solid #fbc4c4;
  border-radius: 8px;
  text-align: center;
}

.error-alert {
  margin-bottom: 16px;
}

.error-alert :deep(.el-alert__content) {
  width: 100%;
}
</style>

