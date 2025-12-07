<template>
  <div class="strategy-data-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-check-square-o banner-icon"></i>
          股票策略数据
        </h1>
        <p class="banner-subtitle">
          查看和分析股票策略选股数据
        </p>
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs">
        <el-tab-pane name="cn_stock_spot_buy">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-check-circle tab-icon"></i>
              <span>基本面选股</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_enter">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-arrow-up tab-icon"></i>
              <span>放量上涨</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_keep_increasing">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-line-chart tab-icon"></i>
              <span>均线多头</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_parking_apron">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-pause-circle tab-icon"></i>
              <span>停机坪</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_backtrace_ma250">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-undo tab-icon"></i>
              <span>回踩年线</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_breakthrough_platform">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-rocket tab-icon"></i>
              <span>突破平台</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_low_backtrace_increase">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-shield tab-icon"></i>
              <span>无大幅回撤</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_turtle_trade">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-turtle tab-icon"></i>
              <span>海龟交易法则</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_high_tight_flag">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-flag tab-icon"></i>
              <span>高而窄的旗形</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_climax_limitdown">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-arrow-down tab-icon"></i>
              <span>放量跌停</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_low_atr">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-tachometer tab-icon"></i>
              <span>低ATR成长</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_strategy_n_shape_low_buy">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-sitemap tab-icon"></i>
              <span>N型低吸模式</span>
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 内容区域 -->
    <el-card shadow="hover" class="content-card">
      <DataTableView :table-name="activeTab" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import DataTableView from '@/views/DataTableView.vue';

const activeTab = ref('cn_stock_spot_buy');
</script>

<style scoped>
.strategy-data-view {
  padding: 20px;
  margin: 0 auto;
}

/* hero-content 样式已移至全局样式文件 @/styles/hero-content.css */

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color:#fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

/* Tab容器 - 独立显示 */
.tabs-container {
  margin-top: 24px;
  margin-bottom: 0;
}

.content-card {
  margin-top: -1px;
  border-top: 1px solid #e4e7ed;
  border-left: 1px solid #e4e7ed;
  border-right: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
  border-radius: 0 0 8px 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

/* 独立的Tab样式 */
.standalone-tabs {
  background: #ffffff;
  border-radius: 8px 8px 0 0;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  padding: 20px 20px 0 20px;
  border: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.tab-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}

:deep(.data-table-view) {
  padding: 0;
}
</style>
