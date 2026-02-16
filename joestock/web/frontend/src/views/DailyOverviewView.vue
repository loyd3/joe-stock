<template>
  <div class="daily-overview-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <div class="banner-left">
          <h1 class="banner-title">
            <i class="fa fa-dashboard banner-icon"></i>
            今日概况
          </h1>
          <p class="banner-subtitle">
            一站式查看市场全景数据，把握每日市场脉搏
          </p>
        </div>
        <div class="banner-right">
          <el-date-picker
            v-model="selectedDate"
            type="date"
            placeholder="选择日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            :disabled-date="disabledDate"
            @change="handleDateChange"
            class="date-picker"
          />
          <el-button type="primary" @click="handleRefresh" :loading="refreshing">
            <i class="fa fa-refresh"></i> 刷新数据
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="10" animated />
    </div>

    <!-- 数据展示 -->
    <div v-else-if="overviewData" class="overview-content">
      <!-- 非交易日提示 -->
      <el-alert
        v-if="overviewData.is_trading_day === false"
        title="非交易日提示"
        type="warning"
        :closable="false"
        show-icon
        class="non-trading-day-alert"
      >
        <template #default>
          当前查询日期（{{ overviewData.date }}）不是交易日，数据可能为空或不完整。
        </template>
      </el-alert>

      <!-- 交易日但数据未更新提示 -->
      <el-alert
        v-else-if="overviewData.is_trading_day === true && overviewData.has_data === false"
        title="数据未更新"
        type="info"
        :closable="false"
        show-icon
        class="no-data-alert"
      >
        <template #default>
          当前查询日期（{{ overviewData.date }}）是交易日，但数据尚未更新。请尝试点击"刷新数据"按钮获取最新数据，或稍后再试。
        </template>
      </el-alert>

      <!-- 市场概览卡片区 -->
      <div class="market-summary-cards">
        <el-card shadow="hover" class="summary-card">
          <div class="card-content">
            <div class="card-icon up">
              <i class="fa fa-arrow-up"></i>
            </div>
            <div class="card-info">
              <div class="card-label">涨跌家数</div>
              <div class="card-value">
                <span class="up-count">{{ overviewData.market_summary.up_count }}</span>
                /
                <span class="down-count">{{ overviewData.market_summary.down_count }}</span>
              </div>
              <div class="card-detail">
                平盘: {{ overviewData.market_summary.flat_count }}
              </div>
            </div>
          </div>
        </el-card>

        <el-card shadow="hover" class="summary-card">
          <div class="card-content">
            <div class="card-icon limit">
              <i class="fa fa-bolt"></i>
            </div>
            <div class="card-info">
              <div class="card-label">涨停/跌停</div>
              <div class="card-value">
                <span class="limit-up">{{ overviewData.market_summary.limit_up_count }}</span>
                /
                <span class="limit-down">{{ overviewData.market_summary.limit_down_count }}</span>
              </div>
              <div class="card-detail">
                平均涨跌: {{ overviewData.market_summary.avg_change_rate }}%
              </div>
            </div>
          </div>
        </el-card>

        <el-card shadow="hover" class="summary-card">
          <div class="card-content">
            <div class="card-icon volume">
              <i class="fa fa-bar-chart"></i>
            </div>
            <div class="card-info">
              <div class="card-label">总成交量</div>
              <div class="card-value">
                {{ formatVolume(overviewData.market_summary.total_volume) }}
              </div>
              <div class="card-detail">
                股票总数: {{ overviewData.market_summary.total_count }}
              </div>
            </div>
          </div>
        </el-card>

        <el-card shadow="hover" class="summary-card">
          <div class="card-content">
            <div class="card-icon amount">
              <i class="fa fa-money"></i>
            </div>
            <div class="card-info">
              <div class="card-label">总成交额</div>
              <div class="card-value">
                {{ formatAmount(overviewData.market_summary.total_amount) }}
              </div>
              <div class="card-detail">
                数据更新: {{ formatTime(overviewData.generated_at) }}
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 综合资金流向面板 -->
      <ComprehensiveFundFlowPanel
        :fund-flow-data="overviewData.fund_flow"
        :dragon-tiger-list-data="overviewData.dragon_tiger_list"
        :hot-topics-data="overviewData.hot_topics"
      />

      <!-- 市场排行榜面板 -->
      <MarketRankingsPanel :market-rankings-data="overviewData.market_rankings" />

      <!-- ETF数据面板 -->
      <ETFDataPanel :etf-data="overviewData.etf_data" />

      <!-- 龙头股票面板 -->
      <LeadingStocksPanel :leading-stocks-data="overviewData.leading_stocks" />

      <!-- 历史趋势分析面板 -->
      <HistoryTrendPanel />

      <!-- 缓存信息 -->
      <div v-if="overviewData.cache_info" class="cache-info">
        <el-text size="small" type="info">
          <i class="fa fa-info-circle"></i>
          数据版本: v{{ overviewData.cache_info.data_version }} |
          更新时间: {{ overviewData.cache_info.updated_at }} |
          缓存状态: {{ overviewData.cache_info.is_valid ? '有效' : '已失效' }}
        </el-text>
      </div>
    </div>

    <!-- 错误提示 -->
    <el-card v-else-if="error" shadow="hover" class="error-card">
      <el-result icon="error" title="加载失败" :sub-title="error">
        <template #extra>
          <el-button type="primary" @click="loadOverviewData">
            <i class="fa fa-refresh"></i> 重新加载
          </el-button>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { ElMessage } from 'element-plus';
import { getDailyOverview, refreshCache, type DailyOverviewData } from '@/api/modules/dailyOverview';
import ComprehensiveFundFlowPanel from '@/components/daily-overview/ComprehensiveFundFlowPanel.vue';
import LeadingStocksPanel from '@/components/daily-overview/LeadingStocksPanel.vue';
import MarketRankingsPanel from '@/components/daily-overview/MarketRankingsPanel.vue';
import ETFDataPanel from '@/components/daily-overview/ETFDataPanel.vue';
import HistoryTrendPanel from '@/components/daily-overview/HistoryTrendPanel.vue';

// 响应式数据
const selectedDate = ref<string>('');
const loading = ref(false);
const refreshing = ref(false);
const error = ref<string>('');
const overviewData = ref<DailyOverviewData | null>(null);

// 初始化日期为今天
const initDate = () => {
  const today = new Date();
  selectedDate.value = today.toISOString().split('T')[0];
};

// 禁用未来日期
const disabledDate = (date: Date) => {
  return date > new Date();
};

// 加载概况数据
const loadOverviewData = async () => {
  loading.value = true;
  error.value = '';

  try {
    const response = await getDailyOverview({
      date: selectedDate.value,
      use_cache: true
    });

    if (response.status === 'success') {
      overviewData.value = response.data;
    } else {
      error.value = response.message || '加载数据失败';
      ElMessage.error(error.value);
    }
  } catch (err: any) {
    error.value = err.message || '网络请求失败';
    ElMessage.error(error.value);
  } finally {
    loading.value = false;
  }
};

// 处理日期变化
const handleDateChange = () => {
  loadOverviewData();
};

// 处理刷新
const handleRefresh = async () => {
  refreshing.value = true;

  try {
    const response = await refreshCache({
      date: selectedDate.value
    });

    if (response.status === 'success') {
      ElMessage.success('缓存刷新成功');
      // 重新加载数据
      await loadOverviewData();
    } else {
      ElMessage.error(response.message || '刷新失败');
    }
  } catch (err: any) {
    ElMessage.error(err.message || '刷新失败');
  } finally {
    refreshing.value = false;
  }
};

// 格式化成交量
const formatVolume = (volume: number): string => {
  if (volume >= 100000000) {
    return (volume / 100000000).toFixed(2) + '亿';
  } else if (volume >= 10000) {
    return (volume / 10000).toFixed(2) + '万';
  }
  return volume.toString();
};

// 格式化成交额
const formatAmount = (amount: number): string => {
  if (amount >= 100000000) {
    return (amount / 100000000).toFixed(2) + '亿';
  } else if (amount >= 10000) {
    return (amount / 10000).toFixed(2) + '万';
  }
  return amount.toFixed(2);
};

// 格式化时间
const formatTime = (timeStr: string): string => {
  if (!timeStr) return '';
  return timeStr.split(' ')[1] || timeStr;
};

// 组件挂载时加载数据
onMounted(() => {
  initDate();
  loadOverviewData();
});
</script>

<style scoped>
.daily-overview-view {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

/* 顶部横幅 */
.hero-banner {
  margin-bottom: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.banner-left {
  flex: 1;
}

.banner-title {
  font-size: 32px;
  font-weight: bold;
  margin: 0 0 10px 0;
  display: flex;
  align-items: center;
}

.banner-icon {
  margin-right: 15px;
  font-size: 36px;
}

.banner-subtitle {
  font-size: 16px;
  margin: 0;
  opacity: 0.9;
}

.banner-right {
  display: flex;
  gap: 10px;
  align-items: center;
}

.date-picker {
  width: 200px;
}

/* 加载状态 */
.loading-container {
  padding: 20px;
}

/* 市场概览卡片 */
.market-summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.summary-card {
  transition: transform 0.3s;
}

.summary-card:hover {
  transform: translateY(-5px);
}

.card-content {
  display: flex;
  align-items: center;
  gap: 15px;
}

.card-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  color: white;
}

.card-icon.up {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.card-icon.limit {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.card-icon.volume {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.card-icon.amount {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.card-info {
  flex: 1;
}

.card-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 5px;
}

.card-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.card-detail {
  font-size: 12px;
  color: #909399;
}

.up-count {
  color: #f56c6c;
}

.down-count {
  color: #67c23a;
}

.limit-up {
  color: #f56c6c;
}

.limit-down {
  color: #67c23a;
}

/* 底部双栏布局 */
.bottom-panels {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

@media (max-width: 1200px) {
  .bottom-panels {
    grid-template-columns: 1fr;
  }
}

/* 缓存信息 */
.cache-info {
  text-align: center;
  padding: 10px;
  color: #909399;
}

/* 非交易日提示 */
.non-trading-day-alert {
  margin-bottom: 20px;
}

/* 数据未更新提示 */
.no-data-alert {
  margin-bottom: 20px;
}

/* 错误卡片 */
.error-card {
  margin-top: 20px;
}
</style>
