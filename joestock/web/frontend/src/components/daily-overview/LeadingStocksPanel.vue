<template>
  <el-card shadow="hover" class="leading-stocks-panel">
    <template #header>
      <div class="card-header">
        <span>
          <i class="fa fa-star"></i>
          龙头股票
        </span>
        <el-tag type="info" size="small">
          已爆发: {{ leadingStocksData.leading_count }} | 潜在: {{ leadingStocksData.potential_count }}
        </el-tag>
      </div>
    </template>

    <el-tabs v-model="activeTab" class="stocks-tabs">
      <el-tab-pane :label="`已爆发龙头 (${leadingStocksData.leading_count})`" name="leading">
        <el-table
          v-if="leadingStocksData.leading_stocks.length > 0"
          :data="leadingStocksData.leading_stocks"
          stripe
          size="small"
          class="stocks-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" width="60" align="center" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" min-width="120" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" align="center">
            <template #default="{ row }">
              <el-button type="primary" size="small" text @click.stop="goToDetail(row.stock_code)">
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无已爆发龙头股票" :image-size="100" />
      </el-tab-pane>

      <el-tab-pane :label="`潜在龙头 (${leadingStocksData.potential_count})`" name="potential">
        <el-table
          v-if="leadingStocksData.potential_stocks.length > 0"
          :data="leadingStocksData.potential_stocks"
          stripe
          size="small"
          class="stocks-table potential-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" width="60" align="center" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" min-width="120" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" align="center">
            <template #default="{ row }">
              <el-button type="warning" size="small" text @click.stop="goToDetail(row.stock_code)">
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无潜在龙头股票" :image-size="100" />
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import type { LeadingStocksData } from '@/api/modules/dailyOverview';
import { formatStockCode } from '@/utils/formatters';

interface Props {
  leadingStocksData: LeadingStocksData;
}

defineProps<Props>();

const activeTab = ref('leading');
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
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 16px;
}

.card-header i {
  margin-right: 8px;
}

.stocks-tabs {
  margin-top: 10px;
}

.stocks-table {
  width: 100%;
}

.stocks-table :deep(.el-table__row) {
  cursor: pointer;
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
