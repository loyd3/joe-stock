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

    <!-- 资金流向汇总 -->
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

    <!-- TOP10净流入/流出 -->
    <el-tabs v-model="activeTab" class="fund-tabs">
      <el-tab-pane label="TOP10净流入" name="inflow">
        <el-table :data="fundFlowData.top_inflow" stripe style="width: 100%" max-height="400">
          <el-table-column type="index" label="排名" width="60" />
          <el-table-column prop="stock_code" label="代码" width="100" />
          <el-table-column prop="stock_name" label="名称" width="120" />
          <el-table-column prop="main_inflow" label="主力净流入" width="150" align="right">
            <template #default="{ row }">
              <span :class="row.main_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.main_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow_rate" label="净流入率" width="120" align="right">
            <template #default="{ row }">
              <span :class="row.main_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ row.main_inflow_rate.toFixed(2) }}%
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨跌幅" align="right">
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                {{ row.change_rate.toFixed(2) }}%
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="TOP10净流出" name="outflow">
        <el-table :data="fundFlowData.top_outflow" stripe style="width: 100%" max-height="400">
          <el-table-column type="index" label="排名" width="60" />
          <el-table-column prop="stock_code" label="代码" width="100" />
          <el-table-column prop="stock_name" label="名称" width="120" />
          <el-table-column prop="main_inflow" label="主力净流入" width="150" align="right">
            <template #default="{ row }">
              <span :class="row.main_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.main_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="main_inflow_rate" label="净流入率" width="120" align="right">
            <template #default="{ row }">
              <span :class="row.main_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ row.main_inflow_rate.toFixed(2) }}%
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="change_rate" label="涨跌幅" align="right">
            <template #default="{ row }">
              <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                {{ row.change_rate.toFixed(2) }}%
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
import type { FundFlowData } from '@/api/modules/dailyOverview';

// Props
interface Props {
  fundFlowData: FundFlowData;
}

defineProps<Props>();

// 响应式数据
const activeTab = ref('inflow');

// 格式化金额
const formatAmount = (amount: number): string => {
  const absAmount = Math.abs(amount);
  let formatted = '';

  if (absAmount >= 100000000) {
    formatted = (absAmount / 100000000).toFixed(2) + '亿';
  } else if (absAmount >= 10000) {
    formatted = (absAmount / 10000).toFixed(2) + '万';
  } else {
    formatted = absAmount.toFixed(2);
  }

  return amount >= 0 ? '+' + formatted : '-' + formatted;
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

/* 资金流向汇总 */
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

/* 表格样式 */
.fund-tabs {
  margin-top: 20px;
}

.positive {
  color: #f56c6c;
}

.negative {
  color: #67c23a;
}
</style>
