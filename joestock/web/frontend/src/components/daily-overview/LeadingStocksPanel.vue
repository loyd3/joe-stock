<template>
  <el-card shadow="hover" class="leading-stocks-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-star"></i>
          <span class="panel-title">龙头股票</span>
        </div>
        <div class="header-right">
          <el-tag type="danger" size="small">
            已爆发: {{ leadingStocksData.leading_count }}
          </el-tag>
          <el-tag type="warning" size="small">
            潜在: {{ leadingStocksData.potential_count }}
          </el-tag>
        </div>
      </div>
    </template>

    <div class="stocks-container">
      <!-- 已爆发龙头 -->
      <div class="stock-section">
        <div class="section-title">
          <i class="fa fa-rocket" style="color: #f56c6c;"></i>
          <span>已爆发龙头 ({{ leadingStocksData.leading_count }})</span>
        </div>
        <el-table
          v-if="leadingStocksData.leading_stocks.length > 0"
          :data="leadingStocksData.leading_stocks"
          stripe
          size="small"
          class="stocks-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" align="center" width="60" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="80">
            <template #default="{ row }">
              <el-button type="primary" size="small" text @click.stop="goToDetail(row.stock_code)">
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无已爆发龙头股票" :image-size="100" />
      </div>

      <!-- 潜在龙头 -->
      <div class="stock-section">
        <div class="section-title">
          <i class="fa fa-star-o" style="color: #e6a23c;"></i>
          <span>潜在龙头 ({{ leadingStocksData.potential_count }})</span>
        </div>
        <el-table
          v-if="leadingStocksData.potential_stocks.length > 0"
          :data="leadingStocksData.potential_stocks"
          stripe
          size="small"
          class="stocks-table potential-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" align="center" width="60" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" align="center" width="80">
            <template #default="{ row }">
              <el-button type="warning" size="small" text @click.stop="goToDetail(row.stock_code)">
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无潜在龙头股票" :image-size="100" />
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router';
import type { LeadingStocksData } from '@/api/modules/dailyOverview';
import { formatStockCode } from '@/utils/formatters';

interface Props {
  leadingStocksData: LeadingStocksData;
}

defineProps<Props>();

const router = useRouter();

const goToDetail = (stockCode: string) => {
  router.push(`/stock-data/detail/${formatStockCode(stockCode)}`);
};

const handleRowClick = (row: { stock_code: string }) => {
  goToDetail(row.stock_code);
};
</script>

<style scoped>
.leading-stocks-panel {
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

.header-right {
  display: flex;
  gap: 10px;
}

/* 股票容器 - 响应式布局 */
.stocks-container {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px;
}

/* 大屏幕：2列 */
@media (min-width: 1200px) {
  .stocks-container {
    grid-template-columns: repeat(2, 1fr);
  }
}

/* 小屏幕：1列 */
@media (max-width: 1199px) {
  .stocks-container {
    grid-template-columns: 1fr;
  }
}

.stock-section {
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

.stocks-table {
  width: 100%;
}

.stocks-table :deep(.el-table__row) {
  cursor: pointer;
  transition: background-color 0.2s;
}

.stocks-table :deep(.el-table__row:hover) {
  background-color: #ecf5ff;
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

.potential-table :deep(.el-table__row) {
  border-left: 3px solid #e6a23c;
}
</style>
