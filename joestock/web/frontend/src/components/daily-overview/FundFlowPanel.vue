<template>
  <el-card shadow="hover" class="fund-flow-panel">
    <template #header>
      <div class="card-header">
        <span>
          <i class="fa fa-exchange"></i>
          资金流向
        </span>
      </div>
    </template>

    <div class="fund-summary">
      <div class="summary-item">
        <div class="summary-label">主力资金</div>
        <div class="summary-value" :class="fundFlowData.summary.total_main_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_main_inflow) }}
        </div>
      </div>
      <div class="summary-item">
        <div class="summary-label">散户资金</div>
        <div class="summary-value" :class="fundFlowData.summary.total_retail_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_retail_inflow) }}
        </div>
      </div>
      <div class="summary-item">
        <div class="summary-label">超大单</div>
        <div class="summary-value" :class="fundFlowData.summary.total_super_large_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_super_large_inflow) }}
        </div>
      </div>
      <div class="summary-item">
        <div class="summary-label">大单</div>
        <div class="summary-value" :class="fundFlowData.summary.total_large_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_large_inflow) }}
        </div>
      </div>
      <div class="summary-item">
        <div class="summary-label">中单</div>
        <div class="summary-value" :class="fundFlowData.summary.total_medium_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_medium_inflow) }}
        </div>
      </div>
      <div class="summary-item">
        <div class="summary-label">小单</div>
        <div class="summary-value" :class="fundFlowData.summary.total_small_inflow >= 0 ? 'positive' : 'negative'">
          {{ formatAmount(fundFlowData.summary.total_small_inflow) }}
        </div>
      </div>
    </div>

    <el-tabs v-model="activeTab" class="fund-tabs">
      <el-tab-pane label="TOP10净流入" name="inflow">
        <el-table 
          :data="fundFlowData.top_inflow" 
          stripe 
          size="small" 
          class="flow-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" width="60" align="center" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" min-width="100" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow" label="主力净流入" min-width="110" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.main_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.main_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow_rate" label="净流入率" width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.main_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.main_inflow_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨跌幅" width="90" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.change_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="TOP10净流出" name="outflow">
        <el-table 
          :data="fundFlowData.top_outflow" 
          stripe 
          size="small" 
          class="flow-table"
          @row-click="handleRowClick"
        >
          <el-table-column type="index" label="排名" width="60" align="center" />
          <el-table-column prop="stock_code" label="代码" width="100">
            <template #default="{ row }">
              <span class="stock-code" @click.stop="goToDetail(row.stock_code)">{{ formatStockCode(row.stock_code) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="名称" min-width="100" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="stock-name" @click.stop="goToDetail(row.stock_code)">{{ row.stock_name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow" label="主力净流入" min-width="110" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.main_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.main_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow_rate" label="净流入率" width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.main_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.main_inflow_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨跌幅" width="90" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.change_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import type { FundFlowData } from '@/api/modules/dailyOverview';
import { formatAmount, formatPercent, formatStockCode } from '@/utils/formatters';

interface Props {
  fundFlowData: FundFlowData;
}

defineProps<Props>();

const activeTab = ref('inflow');
const router = useRouter();

const goToDetail = (stockCode: string) => {
  router.push(`/stock-data/detail/${formatStockCode(stockCode)}`);
};

const handleRowClick = (row: { stock_code: string }) => {
  goToDetail(row.stock_code);
};
</script>

<style scoped>
.fund-flow-panel {
  margin-bottom: 20px;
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

.fund-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.summary-item {
  text-align: center;
}

.summary-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.summary-value {
  font-size: 18px;
  font-weight: bold;
}

.summary-value.positive {
  color: #f56c6c;
}

.summary-value.negative {
  color: #67c23a;
}

.fund-tabs {
  margin-top: 20px;
}

.flow-table {
  width: 100%;
}

.flow-table :deep(.el-table__row) {
  cursor: pointer;
}

.flow-table :deep(.el-table__row:hover) {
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

.positive {
  color: #f56c6c;
}

.negative {
  color: #67c23a;
}
</style>
