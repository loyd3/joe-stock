<template>
  <el-card shadow="hover" class="market-rankings-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-trophy"></i>
          <span class="panel-title">市场排行榜</span>
        </div>
      </div>
    </template>

    <div class="rankings-container">
      <!-- 涨幅榜 -->
      <div class="ranking-section">
        <div class="section-title">
          <i class="fa fa-arrow-up" style="color: #f56c6c;"></i>
          <span>涨幅榜 TOP10</span>
        </div>
        <el-table
          :data="marketRankingsData.top_gainers"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="100" show-overflow-tooltip />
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
          <span>跌幅榜 TOP10</span>
        </div>
        <el-table
          :data="marketRankingsData.top_losers"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="100" show-overflow-tooltip />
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
          <span>成交额榜 TOP10</span>
        </div>
        <el-table
          :data="marketRankingsData.top_volume"
          stripe
          size="small"
          :show-header="true"
          class="ranking-table"
        >
          <el-table-column type="index" label="排名" width="50" align="center" />
          <el-table-column prop="code" label="代码" width="80" />
          <el-table-column prop="name" label="名称" width="100" show-overflow-tooltip />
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
import type { MarketRankingsData } from '@/api/modules/dailyOverview';

// Props
defineProps<{
  marketRankingsData: MarketRankingsData;
}>();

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
.market-rankings-panel {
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

.rankings-container {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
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
