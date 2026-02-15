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
              <el-table :data="fundFlowData.top_inflow" stripe size="small" class="ranking-table">
                <el-table-column type="index" label="排名" width="50" align="center" />
                <el-table-column prop="stock_code" label="代码" width="80" />
                <el-table-column prop="stock_name" label="名称" width="100" show-overflow-tooltip />
                <el-table-column prop="main_inflow" label="主力净流入" align="right">
                  <template #default="{ row }">
                    <span class="positive">{{ formatAmount(row.main_inflow) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="main_inflow_rate" label="净流入率" width="90" align="right">
                  <template #default="{ row }">
                    <span class="positive">{{ row.main_inflow_rate }}%</span>
                  </template>
                </el-table-column>
                <el-table-column prop="change_rate" label="涨跌幅" width="80" align="right">
                  <template #default="{ row }">
                    <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                      {{ row.change_rate }}%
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
              <el-table :data="fundFlowData.top_outflow" stripe size="small" class="ranking-table">
                <el-table-column type="index" label="排名" width="50" align="center" />
                <el-table-column prop="stock_code" label="代码" width="80" />
                <el-table-column prop="stock_name" label="名称" width="100" show-overflow-tooltip />
                <el-table-column prop="main_inflow" label="主力净流出" align="right">
                  <template #default="{ row }">
                    <span class="negative">{{ formatAmount(row.main_inflow) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="main_inflow_rate" label="净流出率" width="90" align="right">
                  <template #default="{ row }">
                    <span class="negative">{{ row.main_inflow_rate }}%</span>
                  </template>
                </el-table-column>
                <el-table-column prop="change_rate" label="涨跌幅" width="80" align="right">
                  <template #default="{ row }">
                    <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
                      {{ row.change_rate }}%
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
              <div class="stat-value">{{ dragonTigerListData.stats.total_count }}</div>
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
            <el-table :data="dragonTigerListData.top_list" stripe size="small" class="dragon-table">
              <el-table-column type="index" label="排名" width="50" align="center" />
              <el-table-column prop="code" label="代码" width="80" />
              <el-table-column prop="name" label="名称" width="100" show-overflow-tooltip />
              <el-table-column prop="ranking_times" label="上榜次数" width="90" align="center" />
              <el-table-column prop="sum_buy" label="买入额" align="right">
                <template #default="{ row }">
                  {{ formatAmount(row.sum_buy) }}
                </template>
              </el-table-column>
              <el-table-column prop="sum_sell" label="卖出额" align="right">
                <template #default="{ row }">
                  {{ formatAmount(row.sum_sell) }}
                </template>
              </el-table-column>
              <el-table-column prop="net_amount" label="净额" align="right">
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
            <el-table-column type="index" label="排名" width="50" align="center" />
            <el-table-column prop="name" label="行业名称" width="150" show-overflow-tooltip />
            <el-table-column prop="net_inflow" label="净流入" align="right">
              <template #default="{ row }">
                <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(row.net_inflow) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right">
              <template #default="{ row }">
                <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                  {{ row.net_inflow_rate }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column label="资金流向" align="center">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.abs(row.net_inflow_rate)"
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
            <el-table-column type="index" label="排名" width="50" align="center" />
            <el-table-column prop="name" label="概念名称" width="150" show-overflow-tooltip />
            <el-table-column prop="net_inflow" label="净流入" align="right">
              <template #default="{ row }">
                <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                  {{ formatAmount(row.net_inflow) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right">
              <template #default="{ row }">
                <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                  {{ row.net_inflow_rate }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column label="资金流向" align="center">
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.abs(row.net_inflow_rate)"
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
import type { FundFlowData, DragonTigerListData, HotTopicsData } from '@/api/modules/dailyOverview';

// Props
defineProps<{
  fundFlowData: FundFlowData;
  dragonTigerListData: DragonTigerListData;
  hotTopicsData: HotTopicsData;
}>();

// 当前激活的Tab
const activeTab = ref('stock');

// 格式化金额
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
.comprehensive-fund-flow-panel {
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

.fund-flow-tabs {
  margin-top: -10px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.tab-content {
  padding: 10px 0;
}

/* 资金流向概览卡片 */
.fund-summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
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
  display: grid;
  grid-template-columns: repeat(2, 1fr);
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

/* 龙虎榜统计卡片 */
.dragon-stats-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.stat-card {
  padding: 15px;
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
  margin-top: 20px;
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

@media (max-width: 1200px) {
  .rankings-container {
    grid-template-columns: 1fr;
  }
}
</style>
