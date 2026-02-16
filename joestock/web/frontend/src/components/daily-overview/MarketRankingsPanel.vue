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
          class="ranking-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" align="center" />
          <el-table-column prop="code" label="代码">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.code)">{{ formatStockCode(row.code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.code)">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨幅" align="right" sortable>
            <template #default="{ row }">
              <span class="rate-up">{{ formatPercent(row.change_rate) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" align="right">
            <template #default="{ row }">
              {{ formatPrice(row.price) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right" sortable>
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
          class="ranking-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" align="center" />
          <el-table-column prop="code" label="代码">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.code)">{{ formatStockCode(row.code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.code)">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="跌幅" align="right" sortable>
            <template #default="{ row }">
              <span class="rate-down">{{ formatPercent(row.change_rate) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" align="right">
            <template #default="{ row }">
              {{ formatPrice(row.price) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right" sortable>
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
          class="ranking-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" align="center" />
          <el-table-column prop="code" label="代码">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.code)">{{ formatStockCode(row.code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.code)">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨跌" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'rate-up' : 'rate-down'">
                {{ formatPercent(row.change_rate) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="现价" align="right">
            <template #default="{ row }">
              {{ formatPrice(row.price) }}
            </template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额" align="right" sortable>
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
import { useRouter } from 'vue-router';
import type { MarketRankingsData } from '@/api/modules/dailyOverview';
import { formatAmount, formatPercent, formatPrice, formatStockCode } from '@/utils/formatters';

// Props
defineProps<{
  marketRankingsData: MarketRankingsData;
}>();

const router = useRouter();

const goToDetail = (code: string) => {
  router.push(`/stock-data/detail/${formatStockCode(code)}`);
};

const handleRowClick = (row: { code: string }) => {
  goToDetail(row.code);
};
</script>

<style scoped>
.market-rankings-panel {
  margin-bottom: 24px;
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

/* 排名表格容器 - 响应式布局 */
.rankings-container {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

/* 超大屏幕：3列 */
@media (min-width: 1600px) {
  .rankings-container {
    grid-template-columns: repeat(3, 1fr);
  }
}

/* 大屏幕：2列 */
@media (min-width: 1200px) and (max-width: 1599px) {
  .rankings-container {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* 小屏幕：1列 */
@media (max-width: 1199px) {
  .rankings-container {
    grid-template-columns: 1fr;
  }
}

.ranking-section {
  min-width: 0;
}

.section-title {
  font-size: 14px;
  font-weight: bold;
  color: #606266;
  margin-bottom: 12px;
  padding-left: 12px;
  border-left: 3px solid #409eff;
  display: flex;
  align-items: center;
  gap: 8px;
}

.ranking-table {
  width: 100%;
}

.ranking-table :deep(.el-table__row) {
  cursor: pointer;
  transition: background-color 0.2s;
}

.ranking-table :deep(.el-table__row:hover) {
  background-color: #f5f7fa;
}

.stock-code,
.stock-name {
  color: #409eff;
  cursor: pointer;
  transition: color 0.2s;
}

.stock-code:hover,
.stock-name:hover {
  color: #66b1ff;
  text-decoration: underline;
}

.rate-up {
  color: #f56c6c;
  font-weight: bold;
}

.rate-down {
  color: #67c23a;
  font-weight: bold;
}
</style>
