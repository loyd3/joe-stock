<template>
  <el-card shadow="hover" class="etf-data-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-cubes"></i>
          <span class="panel-title">ETF市场数据</span>
        </div>
      </div>
    </template>

    <!-- ETF市场概览 -->
    <div class="etf-summary-cards">
      <div class="summary-card">
        <div class="card-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
          <i class="fa fa-database"></i>
        </div>
        <div class="card-info">
          <div class="card-label">ETF总数</div>
          <div class="card-value">{{ etfData.summary.total_count }}</div>
          <div class="card-detail">
            涨: <span class="up-count">{{ etfData.summary.up_count }}</span> /
            跌: <span class="down-count">{{ etfData.summary.down_count }}</span>
          </div>
        </div>
      </div>

      <div class="summary-card">
        <div class="card-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
          <i class="fa fa-line-chart"></i>
        </div>
        <div class="card-info">
          <div class="card-label">平均涨跌幅</div>
          <div class="card-value" :class="etfData.summary.avg_change_rate >= 0 ? 'rate-up' : 'rate-down'">
            {{ etfData.summary.avg_change_rate }}%
          </div>
          <div class="card-detail">
            平盘: {{ etfData.summary.flat_count }}
          </div>
        </div>
      </div>

      <div class="summary-card">
        <div class="card-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
          <i class="fa fa-bar-chart"></i>
        </div>
        <div class="card-info">
          <div class="card-label">总成交量</div>
          <div class="card-value">{{ formatVolume(etfData.summary.total_volume) }}</div>
        </div>
      </div>

      <div class="summary-card">
        <div class="card-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
          <i class="fa fa-money"></i>
        </div>
        <div class="card-info">
          <div class="card-label">总成交额</div>
          <div class="card-value">{{ formatAmount(etfData.summary.total_amount) }}</div>
        </div>
      </div>
    </div>

    <!-- ETF排行榜 -->
    <div class="rankings-container">
      <!-- 涨幅榜 -->
      <div class="ranking-section">
        <div class="section-title">
          <i class="fa fa-arrow-up" style="color: #f56c6c;"></i>
          <span>ETF涨幅榜 TOP10</span>
        </div>
        <el-table
          :data="etfData.top_gainers"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="120" show-overflow-tooltip />
          <el-table-column prop="change_rate" label="涨幅" width="80" align="right">
            <template #default="{ row }">
              <span class="rate-up">{{ row.change_rate }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" width="80" align="right">
            <template #default="{ row }">
              {{ row.price.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right">
            <template #default="{ row }">
              {{ formatAmount(row.amount) }}
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 跌幅榜 -->
      <div class="ranking-section">
        <div class="section-title">
          <i class="fa fa-arrow-down" style="color: #67c23a;"></i>
          <span>ETF跌幅榜 TOP10</span>
        </div>
        <el-table
          :data="etfData.top_losers"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="120" show-overflow-tooltip />
          <el-table-column prop="change_rate" label="跌幅" width="80" align="right">
            <template #default="{ row }">
              <span class="rate-down">{{ row.change_rate }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" width="80" align="right">
            <template #default="{ row }">
              {{ row.price.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right">
            <template #default="{ row }">
              {{ formatAmount(row.amount) }}
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 成交额榜 -->
      <div class="ranking-section">
        <div class="section-title">
          <i class="fa fa-bar-chart" style="color: #409eff;"></i>
          <span>ETF成交额榜 TOP10</span>
        </div>
        <el-table
          :data="etfData.top_volume"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="120" show-overflow-tooltip />
          <el-table-column prop="change_rate" label="涨跌" width="80" align="right">
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'rate-up' : 'rate-down'">
                {{ row.change_rate }}%
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" width="80" align="right">
            <template #default="{ row }">
              {{ row.price.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right">
            <template #default="{ row }">
              {{ formatAmount(row.amount) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import type { ETFData } from '@/api/modules/dailyOverview';

// Props
defineProps<{
  etfData: ETFData;
}>();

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
</script>

<style scoped>
.etf-data-panel {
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

/* ETF概览卡片 */
.etf-summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 15px;
  background: #f9f9f9;
  border-radius: 8px;
  transition: transform 0.3s;
}

.summary-card:hover {
  transform: translateY(-3px);
}

.card-icon {
  width: 50px;
  height: 50px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: white;
}

.card-info {
  flex: 1;
}

.card-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 5px;
}

.card-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.card-detail {
  font-size: 11px;
  color: #909399;
}

.up-count {
  color: #f56c6c;
}

.down-count {
  color: #67c23a;
}

/* 排行榜 */
.rankings-container {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-top: 20px;
}

.ranking-section {
  min-width: 0;
}

.section-title {
  font-size: 14px;
  font-weight: bold;
  color: #606266;
  margin-bottom: 10px;
  padding-left: 10px;
  border-left: 3px solid #409eff;
  display: flex;
  align-items: center;
  gap: 8px;
}

.ranking-table {
  width: 100%;
}

.rate-up {
  color: #f56c6c;
  font-weight: bold;
}

.rate-down {
  color: #67c23a;
  font-weight: bold;
}

@media (max-width: 1400px) {
  .rankings-container {
    grid-template-columns: 1fr;
  }
}
</style>
