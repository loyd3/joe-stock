<template>
  <el-card shadow="hover" class="comprehensive-fund-flow-panel">
    <template #header>
      <div class="panel-header">
        <div class="header-left">
          <i class="fa fa-exchange"></i>
          <span class="panel-title">资金流向综合分析</span>
        </div>
      </div>
    </template>

    <el-tabs v-model="activeTab" class="fund-flow-tabs">
      <!-- 股票资金流向 -->
      <el-tab-pane label="股票资金流向" name="stock">
        <template #label>
          <span class="tab-label">
            <i class="fa fa-line-chart"></i>
            股票资金流向
          </span>
        </template>

        <div class="tab-content">
          <!-- 资金流向概览 -->
          <div class="fund-summary-cards">
            <div class="summary-card">
              <div class="card-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                <i class="fa fa-arrow-circle-up"></i>
              </div>
              <div class="card-info">
                <div class="card-label">主力资金净流入</div>
                <div class="card-value" :class="fundFlowData.summary.total_main_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(fundFlowData.summary.total_main_inflow) }}
                </div>
                <div class="card-detail">
                  超大单: {{ formatAmount(fundFlowData.summary.total_super_large_inflow) }}
                </div>
              </div>
            </div>

            <div class="summary-card">
              <div class="card-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                <i class="fa fa-arrow-circle-down"></i>
              </div>
              <div class="card-info">
                <div class="card-label">散户资金净流入</div>
                <div class="card-value" :class="fundFlowData.summary.total_retail_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(fundFlowData.summary.total_retail_inflow) }}
                </div>
                <div class="card-detail">
                  中单: {{ formatAmount(fundFlowData.summary.total_medium_inflow) }}
                </div>
              </div>
            </div>

            <div class="summary-card">
              <div class="card-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                <i class="fa fa-building"></i>
              </div>
              <div class="card-info">
                <div class="card-label">大单资金净流入</div>
                <div class="card-value" :class="fundFlowData.summary.total_large_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(fundFlowData.summary.total_large_inflow) }}
                </div>
              </div>
            </div>

            <div class="summary-card">
              <div class="card-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);">
                <i class="fa fa-users"></i>
              </div>
              <div class="card-info">
                <div class="card-label">小单资金净流入</div>
                <div class="card-value" :class="fundFlowData.summary.total_small_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(fundFlowData.summary.total_small_inflow) }}
                </div>
              </div>
            </div>
          </div>

          <!-- 净流入/流出排名 -->
          <div class="rankings-container">
            <div class="ranking-section">
              <div class="section-title">
                <i class="fa fa-arrow-up" style="color: #f56c6c;"></i>
                <span>主力净流入 TOP10</span>
              </div>
              <el-table 
                :data="fundFlowData.top_inflow" 
                stripe 
                size="small" 
                class="ranking-table"
                @row-click="handleFundFlowRowClick"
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
                <el-table-column prop="main_inflow" label="主力净流入" min-width="110" align="right" sortable>
                  <template #default="{ row }">
                    <span class="positive">{{ formatAmount(row.main_inflow) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="main_inflow_rate" label="净流入率" width="100" align="right" sortable>
                  <template #default="{ row }">
                    <span class="positive">{{ formatPercent(row.main_inflow_rate, 2, false) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="change_rate" label="涨跌幅" width="100" align="right" sortable>
                  <template #default="{ row }">
                    <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                      {{ formatPercent(row.change_rate) }}
                    </span>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="ranking-section">
              <div class="section-title">
                <i class="fa fa-arrow-down" style="color: #67c23a;"></i>
                <span>主力净流出 TOP10</span>
              </div>
              <el-table 
                :data="fundFlowData.top_outflow" 
                stripe 
                size="small" 
                class="ranking-table"
                @row-click="handleFundFlowRowClick"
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
                <el-table-column prop="main_inflow" label="主力净流出" min-width="110" align="right" sortable>
                  <template #default="{ row }">
                    <span class="negative">{{ formatAmount(row.main_inflow) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="main_inflow_rate" label="净流出率" width="100" align="right" sortable>
                  <template #default="{ row }">
                    <span class="negative">{{ formatPercent(row.main_inflow_rate, 2, false) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="change_rate" label="涨跌幅" width="100" align="right" sortable>
                  <template #default="{ row }">
                    <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                      {{ formatPercent(row.change_rate) }}
                    </span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- 龙虎榜 -->
      <el-tab-pane label="龙虎榜" name="dragon">
        <template #label>
          <span class="tab-label">
            <i class="fa fa-trophy"></i>
            龙虎榜
          </span>
        </template>

        <div class="tab-content">
          <!-- 龙虎榜统计 -->
          <div class="dragon-stats-cards">
            <div class="stat-card">
              <div class="stat-label">上榜总数</div>
              <div class="stat-value">{{ formatNumber(dragonTigerListData.stats.total_count) }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">净买入股票</div>
              <div class="stat-value positive">{{ dragonTigerListData.stats.net_buy_count }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">净卖出股票</div>
              <div class="stat-value negative">{{ dragonTigerListData.stats.net_sell_count }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">总买入额</div>
              <div class="stat-value">{{ formatAmount(dragonTigerListData.stats.total_buy) }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">总卖出额</div>
              <div class="stat-value">{{ formatAmount(dragonTigerListData.stats.total_sell) }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">净额</div>
              <div class="stat-value" :class="dragonTigerListData.stats.total_net >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(dragonTigerListData.stats.total_net) }}
              </div>
            </div>
          </div>

          <!-- 龙虎榜列表 -->
          <div class="dragon-list-section">
            <div class="section-title">
              <i class="fa fa-list"></i>
              <span>龙虎榜上榜股票（按净额排序）</span>
            </div>
            <el-table 
              :data="dragonTigerListData.top_list" 
              stripe 
              size="small" 
              class="dragon-table"
              @row-click="handleDragonRowClick"
            >
              <el-table-column type="index" label="排名" width="60" align="center" />
              <el-table-column prop="code" label="代码" width="100">
                <template #default="{ row }">
                  <span class="stock-code" @click.stop="goToDetail(row.code)">{{ formatStockCode(row.code) }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="name" label="名称" min-width="120" show-overflow-tooltip>
                <template #default="{ row }">
                  <span class="stock-name" @click.stop="goToDetail(row.code)">{{ row.name }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="ranking_times" label="上榜次数" width="90" align="center" sortable />
              <el-table-column prop="sum_buy" label="买入额" min-width="100" align="right" sortable>
                <template #default="{ row }">
                  {{ formatAmount(row.sum_buy) }}
                </template>
              </el-table-column>
              <el-table-column prop="sum_sell" label="卖出额" min-width="100" align="right" sortable>
                <template #default="{ row }">
                  {{ formatAmount(row.sum_sell) }}
                </template>
              </el-table-column>
              <el-table-column prop="net_amount" label="净额" min-width="100" align="right" sortable>
                <template #default="{ row }">
                  <span :class="row.net_amount >= 0 ? 'positive' : 'negative'">
                    {{ formatAmount(row.net_amount) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="buy_seat" label="买入席位" width="90" align="center" />
              <el-table-column prop="sell_seat" label="卖出席位" width="90" align="center" />
            </el-table>
          </div>
        </div>
      </el-tab-pane>

      <!-- 行业资金流向 -->
      <el-tab-pane label="行业资金流向" name="industry">
        <template #label>
          <span class="tab-label">
            <i class="fa fa-industry"></i>
            行业资金流向
          </span>
        </template>

        <div class="tab-content">
          <div class="section-title">
            <i class="fa fa-bar-chart"></i>
            <span>热门行业资金流向 TOP10</span>
          </div>
          <el-table :data="hotTopicsData.hot_industries" stripe size="small" class="topic-table">
            <el-table-column type="index" label="排名" width="60" align="center" />
            <el-table-column prop="name" label="行业名称" min-width="150" show-overflow-tooltip />
            <el-table-column prop="net_inflow" label="净流入" min-width="110" align="right" sortable>
              <template #default="{ row }">
                <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(row.net_inflow) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right" sortable>
              <template #default="{ row }">
                <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                  {{ formatPercent(row.net_inflow_rate, 2, false) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="资金流向" min-width="150" align="center">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.min(Math.abs(row.net_inflow_rate), 100)"
                  :color="row.net_inflow_rate >= 0 ? '#f56c6c' : '#67c23a'"
                  :format="() => ''"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 概念资金流向 -->
      <el-tab-pane label="概念资金流向" name="concept">
        <template #label>
          <span class="tab-label">
            <i class="fa fa-lightbulb-o"></i>
            概念资金流向
          </span>
        </template>

        <div class="tab-content">
          <div class="section-title">
            <i class="fa fa-bar-chart"></i>
            <span>热门概念资金流向 TOP10</span>
          </div>
          <el-table :data="hotTopicsData.hot_concepts" stripe size="small" class="topic-table">
            <el-table-column type="index" label="排名" width="60" align="center" />
            <el-table-column prop="name" label="概念名称" min-width="150" show-overflow-tooltip />
            <el-table-column prop="net_inflow" label="净流入" min-width="110" align="right" sortable>
              <template #default="{ row }">
                <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(row.net_inflow) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right" sortable>
              <template #default="{ row }">
                <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                  {{ formatPercent(row.net_inflow_rate, 2, false) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="资金流向" min-width="150" align="center">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.min(Math.abs(row.net_inflow_rate), 100)"
                  :color="row.net_inflow_rate >= 0 ? '#f56c6c' : '#67c23a'"
                  :format="() => ''"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import type { FundFlowData, DragonTigerListData, HotTopicsData } from '@/api/modules/dailyOverview';
import { formatAmount, formatPercent, formatNumber, formatStockCode } from '@/utils/formatters';

// Props
defineProps<{
  fundFlowData: FundFlowData;
  dragonTigerListData: DragonTigerListData;
  hotTopicsData: HotTopicsData;
}>();

const router = useRouter();

// 当前激活的Tab
const activeTab = ref('stock');

const goToDetail = (code: string) => {
  router.push(`/stock-data/detail/${formatStockCode(code)}`);
};

const handleFundFlowRowClick = (row: { stock_code: string }) => {
  goToDetail(row.stock_code);
};

const handleDragonRowClick = (row: { code: string }) => {
  goToDetail(row.code);
};
</script>

<style scoped>
.comprehensive-fund-flow-panel {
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

.fund-flow-tabs {
  margin-top: -10px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.tab-content {
  padding: 12px 0;
}

/* 资金流向概览卡片 */
.fund-summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 16px;
  background: #f9f9f9;
  border-radius: 8px;
  transition: transform 0.3s, box-shadow 0.3s;
}

.summary-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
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
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 5px;
}

.card-detail {
  font-size: 11px;
  color: #909399;
}

/* 排名表格 */
.rankings-container {
  display: flex;
  flex-direction: column;
  gap: 24px;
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

.ranking-table :deep(.el-table__row),
.dragon-table :deep(.el-table__row) {
  cursor: pointer;
  transition: background-color 0.2s;
}

.ranking-table :deep(.el-table__row:hover),
.dragon-table :deep(.el-table__row:hover) {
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

/* 龙虎榜统计卡片 */
.dragon-stats-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  padding: 16px;
  background: #f9f9f9;
  border-radius: 8px;
  text-align: center;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

/* 龙虎榜列表 */
.dragon-list-section {
  margin-top: 24px;
}

.dragon-table {
  width: 100%;
}

/* 行业/概念表格 */
.topic-table {
  width: 100%;
}

/* 颜色样式 */
.positive {
  color: #f56c6c;
  font-weight: bold;
}

.negative {
  color: #67c23a;
  font-weight: bold;
}
</style>
