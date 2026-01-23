<template>
  <div class="stock-tracking-detail-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <div class="banner-left">
          <h1 class="banner-title">
            <i class="fa fa-eye banner-icon"></i>
            {{ stockInfo?.name || stockCode }} ({{ stockCode }})
          </h1>
          <p class="banner-subtitle">
            股票追踪详情 - 查看K线图、买卖点信号和AI分析建议
          </p>
        </div>
        <div class="banner-actions">
          <el-button type="primary" @click="runAIAnalysis" :loading="aiAnalyzing">
            <i class="fa fa-magic"></i> AI分析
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
          <span>K线图与买卖点信号</span>
          <div class="header-actions">
            <el-select v-model="klineDays" size="small" style="width: 120px; margin-right: 10px" @change="loadKlineData">
              <el-option label="30天" :value="30" />
              <el-option label="60天" :value="60" />
              <el-option label="90天" :value="90" />
              <el-option label="180天" :value="180" />
              <el-option label="360天" :value="360" />
            </el-select>
            <el-button size="small" @click="loadKlineData">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>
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

    <!-- 买卖点信号列表 -->
    <el-card shadow="hover" class="signals-card">
      <template #header>
        <div class="chart-header">
          <span>买卖点信号</span>
          <el-tag type="success" size="small">买入: {{ buySignals.length }}</el-tag>
          <el-tag type="danger" size="small" style="margin-left: 8px">卖出: {{ sellSignals.length }}</el-tag>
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

    <!-- AI分析结果 -->
    <el-card v-if="aiAnalysisResult" shadow="hover" class="ai-analysis-card">
      <template #header>
        <div class="chart-header">
          <span><i class="fa fa-magic"></i> AI分析建议</span>
          <el-tag :type="getAIDecisionType(aiAnalysisResult.decision?.action)" size="large">
            {{ getAIDecisionText(aiAnalysisResult.decision?.action) }}
          </el-tag>
        </div>
      </template>
      <div class="ai-analysis-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="置信度">
            {{ aiAnalysisResult.decision?.confidence }}%
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getRiskType(aiAnalysisResult.decision?.risk_level)" size="small">
              {{ aiAnalysisResult.decision?.risk_level }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="建议买入价" v-if="aiAnalysisResult.decision?.buy_price">
            <span style="color: #67C23A; font-weight: bold">
              ¥{{ aiAnalysisResult.decision.buy_price }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="建议卖出价" v-if="aiAnalysisResult.decision?.sell_price">
            <span style="color: #F56C6C; font-weight: bold">
              ¥{{ aiAnalysisResult.decision.sell_price }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="目标价" v-if="aiAnalysisResult.decision?.target_price">
            <span style="color: #409EFF; font-weight: bold">
              ¥{{ aiAnalysisResult.decision.target_price }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="止损价" v-if="aiAnalysisResult.decision?.stop_loss_price">
            <span style="color: #E6A23C; font-weight: bold">
              ¥{{ aiAnalysisResult.decision.stop_loss_price }}
            </span>
          </el-descriptions-item>
        </el-descriptions>
        <el-divider />
        <div v-if="aiAnalysisResult.decision?.reasoning" class="reasoning-section">
          <h4>分析理由：</h4>
          <div class="reasoning-text">{{ aiAnalysisResult.decision.reasoning }}</div>
        </div>
        <div v-if="aiAnalysisResult.reports" class="reports-section">
          <el-collapse>
            <el-collapse-item title="市场分析" name="market" v-if="aiAnalysisResult.reports.market_report">
              <div class="report-text">{{ aiAnalysisResult.reports.market_report }}</div>
            </el-collapse-item>
            <el-collapse-item title="基本面分析" name="fundamentals" v-if="aiAnalysisResult.reports.fundamentals_report">
              <div class="report-text">{{ aiAnalysisResult.reports.fundamentals_report }}</div>
            </el-collapse-item>
            <el-collapse-item title="情绪分析" name="sentiment" v-if="aiAnalysisResult.reports.sentiment_report">
              <div class="report-text">{{ aiAnalysisResult.reports.sentiment_report }}</div>
            </el-collapse-item>
            <el-collapse-item title="新闻分析" name="news" v-if="aiAnalysisResult.reports.news_report">
              <div class="report-text">{{ aiAnalysisResult.reports.news_report }}</div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import VChart from 'vue-echarts';
import http, { aiAnalysisHttp } from '@/api/http';

interface Signal {
  date: string;
  type: 'buy' | 'sell';
  price: number;
  indicator: string;
  reason: string;
  strength: number;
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
const aiAnalysisResult = ref<any>(null);
const aiAnalyzing = ref(false);
const trendType = ref('price');
const trendLoading = ref(false);
const indicatorsData = ref<any[]>([]);

// 所有信号
const allSignals = computed(() => {
  return [...buySignals.value, ...sellSignals.value].sort((a, b) => 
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
    // 价格趋势图
    const closes = klineData.value.map(d => d.close);
    const ma5 = calculateMA(5, closes);
    const ma10 = calculateMA(10, closes);
    const ma20 = calculateMA(20, closes);
    const ma60 = calculateMA(60, closes);
    
    return {
      title: {
        text: '价格趋势图',
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: ['收盘价', 'MA5', 'MA10', 'MA20', 'MA60'],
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
          name: 'MA10',
          type: 'line',
          data: ma10,
          smooth: true,
          lineStyle: { width: 1, color: '#9C27B0' }
        },
        {
          name: 'MA20',
          type: 'line',
          data: ma20,
          smooth: true,
          lineStyle: { width: 1, color: '#4CAF50' }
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
    // 成交量趋势图
    const volumes = klineData.value.map(d => d.volume);
    const amounts = klineData.value.map(d => d.amount || 0);
    
    return {
      title: {
        text: '成交量趋势图',
        left: 'center'
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' }
      },
      legend: {
        data: ['成交量', '成交额'],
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
          position: 'left'
        },
        {
          type: 'value',
          name: '成交额',
          position: 'right'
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
        }
      ]
    };
  } else if (trendType.value === 'indicators') {
    // 技术指标趋势图
    if (!indicatorsData.value || indicatorsData.value.length === 0) {
      return {};
    }
    
    const indicatorsMap = new Map<string, any>();
    indicatorsData.value.forEach(ind => {
      if (ind.date) {
        indicatorsMap.set(ind.date, ind);
      }
    });
    
    const rsiData: number[] = [];
    const macdData: number[] = [];
    const kdjKData: number[] = [];
    const kdjDData: number[] = [];
    
    dates.forEach(date => {
      const ind = indicatorsMap.get(date);
      rsiData.push(ind?.rsi || ind?.rsi_6 || 0);
      macdData.push(ind?.macd || 0);
      kdjKData.push(ind?.kdjk || 0);
      kdjDData.push(ind?.kdjd || 0);
    });
    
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
        data: ['RSI', 'MACD', 'KDJ-K', 'KDJ-D'],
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
          name: 'RSI',
          type: 'line',
          data: rsiData,
          smooth: true,
          lineStyle: { width: 2, color: '#409EFF' },
          markLine: {
            data: [
              { yAxis: 70, name: '超买线' },
              { yAxis: 30, name: '超卖线' }
            ]
          }
        },
        {
          name: 'MACD',
          type: 'line',
          data: macdData,
          smooth: true,
          lineStyle: { width: 2, color: '#FF9800' }
        },
        {
          name: 'KDJ-K',
          type: 'line',
          data: kdjKData,
          smooth: true,
          lineStyle: { width: 1, color: '#9C27B0' }
        },
        {
          name: 'KDJ-D',
          type: 'line',
          data: kdjDData,
          smooth: true,
          lineStyle: { width: 1, color: '#4CAF50' }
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
  const volumes = klineData.value.map(d => d.volume);
  
  // 计算均线
  const ma5 = calculateMA(5, klineData.value.map(d => d.close));
  const ma10 = calculateMA(10, klineData.value.map(d => d.close));
  const ma20 = calculateMA(20, klineData.value.map(d => d.close));
  const ma60 = calculateMA(60, klineData.value.map(d => d.close));

  // 买卖点标注
  const buyMarkers: any[] = [];
  const sellMarkers: any[] = [];

  buySignals.value.forEach(signal => {
    const index = dates.indexOf(signal.date);
    if (index >= 0) {
      buyMarkers.push({
        coord: [index, signal.price],
        value: signal.price,
        itemStyle: { color: '#67C23A' },
        symbol: 'triangle',
        symbolSize: 15,
        label: {
          show: true,
          position: 'bottom',
          formatter: '买入',
          color: '#67C23A',
          fontSize: 10
        }
      });
    }
  });

  sellSignals.value.forEach(signal => {
    const index = dates.indexOf(signal.date);
    if (index >= 0) {
      sellMarkers.push({
        coord: [index, signal.price],
        value: signal.price,
        itemStyle: { color: '#F56C6C' },
        symbol: 'triangle',
        symbolRotate: 180,
        symbolSize: 15,
        label: {
          show: true,
          position: 'top',
          formatter: '卖出',
          color: '#F56C6C',
          fontSize: 10
        }
      });
    }
  });

  return {
    title: {
      text: `${stockCode.value} K线图`,
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['K线', 'MA5', 'MA10', 'MA20', 'MA60'],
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
    yAxis: [
      {
        type: 'value',
        scale: true,
        splitArea: { show: true }
      },
      {
        type: 'value',
        scale: true,
        splitArea: { show: false }
      }
    ],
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
        name: 'MA10',
        type: 'line',
        data: ma10,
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
        name: 'MA60',
        type: 'line',
        data: ma60,
        smooth: true,
        lineStyle: { width: 1 }
      },
      {
        name: '成交量',
        type: 'bar',
        yAxisIndex: 1,
        data: volumes,
        itemStyle: {
          color: (params: any) => {
            const index = params.dataIndex;
            const item = klineData.value[index];
            return item.close >= item.open ? '#ef5350' : '#26a69a';
          }
        }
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

// 加载股票基本信息
const loadStockInfo = async () => {
  if (!stockCode.value) return;
  try {
    const res: any = await http.get('/api/stock-detail/save', {
      params: { code: stockCode.value, type: 'basic' }
    });
    if (res && res.status === 'success' && res.data) {
      stockInfo.value = res.data.basicInfo || res.data;
    }
  } catch (error: any) {
    console.error('加载股票信息失败:', error);
  }
};

// 加载K线数据和技术指标
const loadKlineData = async () => {
  if (!stockCode.value) return;
  klineLoading.value = true;
  try {
    // 并行加载K线数据和技术指标
    const [klineRes, indicatorsRes] = await Promise.all([
      http.get('/api/stock-detail/save', {
        params: {
          code: stockCode.value,
          type: 'kline',
          days: klineDays.value
        }
      }),
      http.get('/api/stock-detail/save', {
        params: {
          code: stockCode.value,
          type: 'indicators'
        }
      })
    ]);

    if (klineRes && (klineRes as any).status === 'success' && (klineRes as any).data?.klineInfo) {
      klineData.value = (klineRes as any).data.klineInfo;
    }

    // 生成买卖点信号（使用技术指标数据）
    if (indicatorsRes && (indicatorsRes as any).status === 'success' && (indicatorsRes as any).data?.indicatorsInfo) {
      const indicatorsInfo = (indicatorsRes as any).data.indicatorsInfo;
      indicatorsData.value = Array.isArray(indicatorsInfo) ? indicatorsInfo : [];
      generateSignalsWithIndicators(indicatorsInfo);
    } else {
      // 如果没有技术指标数据，使用基础方法
      indicatorsData.value = [];
      generateSignals();
    }
  } catch (error: any) {
    ElMessage.error('加载K线数据失败: ' + (error.message || '未知错误'));
  } finally {
    klineLoading.value = false;
  }
};

// 使用技术指标数据生成买卖点信号（更准确）
const generateSignalsWithIndicators = (indicatorsData: any[]) => {
  if (!klineData.value || klineData.value.length < 60 || !indicatorsData || indicatorsData.length === 0) {
    generateSignals(); // 回退到基础方法
    return;
  }

  buySignals.value = [];
  sellSignals.value = [];

  // 将指标数据按日期建立索引
  const indicatorsMap = new Map<string, any>();
  indicatorsData.forEach(ind => {
    if (ind.date) {
      indicatorsMap.set(ind.date, ind);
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
    const indicators = indicatorsMap.get(date);

    if (!indicators) continue;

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
    const rsi = indicators.rsi || indicators.rsi_6;
    if (rsi && rsi < 30 && rsi > 20) {
      buyReasons.push('RSI超卖');
      buyStrength += 1;
    }

    // 4. MACD金叉
    if (indicators.macd && indicators.macds) {
      const prevIndicators = indicatorsMap.get(klineData.value[i-1]?.date);
      if (prevIndicators && indicators.macd > indicators.macds && prevIndicators.macd <= prevIndicators.macds) {
        buyReasons.push('MACD金叉');
        buyStrength += 2;
      }
    }

    // 5. KDJ低位金叉
    if (indicators.kdjk && indicators.kdjd) {
      const prevIndicators = indicatorsMap.get(klineData.value[i-1]?.date);
      if (prevIndicators && indicators.kdjk < 30 && indicators.kdjd < 30 && 
          indicators.kdjk > indicators.kdjd && prevIndicators.kdjk <= prevIndicators.kdjd) {
        buyReasons.push('KDJ低位金叉');
        buyStrength += 1;
      }
    }

    // 6. 布林带下轨支撑
    if (indicators.boll && indicators.boll_lb && price <= indicators.boll_lb * 1.02) {
      buyReasons.push('触及布林带下轨');
      buyStrength += 1;
    }

    // 7. CCI超卖
    if (indicators.cci && indicators.cci < -100) {
      buyReasons.push('CCI超卖');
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
    if (rsi && rsi > 70 && rsi < 80) {
      sellReasons.push('RSI超买');
      sellStrength += 1;
    }

    // 4. MACD死叉
    if (indicators.macd && indicators.macds) {
      const prevIndicators = indicatorsMap.get(klineData.value[i-1]?.date);
      if (prevIndicators && indicators.macd < indicators.macds && prevIndicators.macd >= prevIndicators.macds) {
        sellReasons.push('MACD死叉');
        sellStrength += 2;
      }
    }

    // 5. KDJ高位死叉
    if (indicators.kdjk && indicators.kdjd) {
      const prevIndicators = indicatorsMap.get(klineData.value[i-1]?.date);
      if (prevIndicators && indicators.kdjk > 70 && indicators.kdjd > 70 && 
          indicators.kdjk < indicators.kdjd && prevIndicators.kdjk >= prevIndicators.kdjd) {
        sellReasons.push('KDJ高位死叉');
        sellStrength += 1;
      }
    }

    // 6. 布林带上轨压力
    if (indicators.boll && indicators.boll_ub && price >= indicators.boll_ub * 0.98) {
      sellReasons.push('触及布林带上轨');
      sellStrength += 1;
    }

    // 7. CCI超买
    if (indicators.cci && indicators.cci > 100) {
      sellReasons.push('CCI超买');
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

// 运行AI分析
const runAIAnalysis = async () => {
  if (!stockCode.value) {
    ElMessage.warning('股票代码不能为空');
    return;
  }

  aiAnalyzing.value = true;
  try {
    const res: any = await aiAnalysisHttp.get('/api/ai/analysis', {
      params: {
        code: stockCode.value,
        market_type: 'A股',
        llm_provider: 'deepseek',
        research_depth: 2,
        analysts: 'market,fundamentals,news,social',
        format: 'json'
      }
    });

    if (res && res.status === 'success') {
      aiAnalysisResult.value = res;
      ElMessage.success('AI分析完成');
    } else {
      ElMessage.error(res?.message || 'AI分析失败');
    }
  } catch (error: any) {
    ElMessage.error('AI分析失败: ' + (error.message || '未知错误'));
  } finally {
    aiAnalyzing.value = false;
  }
};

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

const getAIDecisionType = (action?: string) => {
  if (!action) return 'info';
  if (action.includes('买入') || action.includes('buy')) return 'success';
  if (action.includes('卖出') || action.includes('sell')) return 'danger';
  return 'info';
};

const getAIDecisionText = (action?: string) => {
  if (!action) return '持有';
  if (action.includes('买入') || action.includes('buy')) return '买入';
  if (action.includes('卖出') || action.includes('sell')) return '卖出';
  return '持有';
};

const getRiskType = (risk?: string) => {
  if (!risk) return 'info';
  if (risk === 'low') return 'success';
  if (risk === 'medium') return 'warning';
  if (risk === 'high') return 'danger';
  return 'info';
};

const goBack = () => {
  // 返回到收藏页面或上一页
  if (window.history.length > 1) {
    router.back();
  } else {
    router.push('/favorites');
  }
};

onMounted(() => {
  // 支持路径参数和查询参数
  stockCode.value = (route.params.code as string) || (route.query.code as string) || '';
  if (stockCode.value) {
    loadStockInfo();
    loadKlineData();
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

  .chart-card {
    margin-bottom: 20px;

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

  .ai-analysis-card {
    margin-bottom: 20px;

    .ai-analysis-content {
      .reasoning-section {
        margin-top: 20px;

        h4 {
          margin: 0 0 10px 0;
          color: #409EFF;
        }

        .reasoning-text {
          white-space: pre-wrap;
          line-height: 1.6;
          color: #606266;
          padding: 10px;
          background: #f5f7fa;
          border-radius: 4px;
        }
      }

      .reports-section {
        margin-top: 20px;

        .report-text {
          white-space: pre-wrap;
          line-height: 1.6;
          color: #606266;
        }
      }
    }
  }

  .price-up {
    color: #f56c6c;
    font-weight: bold;
  }

  .price-down {
    color: #67c23a;
    font-weight: bold;
  }
}
</style>
