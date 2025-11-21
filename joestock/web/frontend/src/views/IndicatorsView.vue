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

    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>指标图表</span>
          <el-button text type="primary" :disabled="!params.code" @click="loadComponents">
            <i class="fa fa-refresh" /> 刷新
          </el-button>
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

        <!-- 指标图表 -->
        <el-card
          v-for="(indicator, index) in (chartData?.indicators || [])"
          :key="`indicator-${index}-${indicator.title}`"
          shadow="hover"
          class="chart-card"
        >
          <template #header>
            <div class="chart-header">
              <span>{{ indicator.title }}</span>
            </div>
          </template>
          <v-chart
            v-if="chartData && chartData.indicators && chartData.dates && chartData.dates.length > 0"
            :key="`chart-${index}-${indicator.title}-${chartData.dates.length}`"
            class="chart"
            :option="getIndicatorOption(indicator)"
            :autoload="true"
          />
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus';
import { computed, nextTick, onMounted, reactive, ref, toRaw, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import * as echarts from 'echarts';
import http from '@/api/http';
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
    const res = (await http.get('/data/indicators', {
      params: {
        code: params.code,
        date: params.date,
        name: params.name,
        format: 'json'
      }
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
      const favorites = response.data as any[];
      isAttention.value = favorites.some((fav: any) => fav.code === params.code);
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

