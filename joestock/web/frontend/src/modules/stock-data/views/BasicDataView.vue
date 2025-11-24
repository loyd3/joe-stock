<template>
  <div class="basic-data-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title with-icons">
          <i class="fa fa-book banner-icon banner-icon-left"></i>
          <span class="banner-text">股票基本数据</span>
          <i class="fa fa-book banner-icon banner-icon-right"></i>
        </h1>
        <p class="banner-subtitle">
          查看和管理股票基本数据表
        </p>
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="enhanced-tabs standalone-tabs">
        <el-tab-pane name="cn_stock_spot">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-line-chart tab-icon"></i>
              <span>每日股票数据</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_fund_flow">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-money tab-icon"></i>
              <span>股票资金流向</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_bonus">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-gift tab-icon"></i>
              <span>股票分红配送</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_top">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-trophy tab-icon"></i>
              <span>股票龙虎榜</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_blocktrade">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-exchange tab-icon"></i>
              <span>股票大宗交易</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_fund_flow_industry">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-industry tab-icon"></i>
              <span>行业资金流向</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_stock_fund_flow_concept">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-lightbulb-o tab-icon"></i>
              <span>概念资金流向</span>
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane name="cn_etf_spot">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-bar-chart tab-icon"></i>
              <span>每日ETF数据</span>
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

const activeTab = ref('cn_stock_spot');
</script>

<style scoped>
.basic-data-view {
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
  justify-content: space-between;
  gap: 20px;
  color: #fff;
  width: 100%;
  max-width: 100%;
}

.banner-text {
  flex: 1;
  text-align: center;
}

.banner-icon {
  font-size: 2.5rem;
  opacity: 0.8;
  transition: all 0.3s ease;
}

.banner-icon-left {
  order: 1;
}

.banner-icon-right {
  order: 3;
}

.banner-title:hover .banner-icon {
  opacity: 1;
  transform: scale(1.1);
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
  padding: 0 20px;
  border: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
}

/* 增强的Tab样式 */
:deep(.enhanced-tabs) {
  border-radius: 8px 8px 0 0;
  overflow: visible;
}

:deep(.enhanced-tabs .el-tabs__header) {
  margin: 0;
  background: transparent;
  border-bottom: 2px solid #e4e7ed;
  padding: 0;
}

:deep(.enhanced-tabs .el-tabs__nav-wrap) {
  padding: 0;
}

:deep(.enhanced-tabs .el-tabs__nav) {
  border: none;
}

:deep(.enhanced-tabs .el-tabs__item) {
  height: 60px;
  line-height: 60px;
  padding: 0 28px!important;
  font-size: 15px;
  font-weight: 500;
  color: #606266;
  border: none;
  margin-right: 4px;
  border-radius: 8px 8px 0 0;
  transition: all 0.3s ease;
  position: relative;
  background: rgba(0, 0, 0, 0.02);
}

/* 确保第一个和最后一个tab的padding不为0 */
:deep(.enhanced-tabs .el-tabs__item:first-child) {
  padding-left: 28px !important;
  padding-right: 28px !important;
}

:deep(.enhanced-tabs .el-tabs__item:last-child) {
  padding-left: 28px !important;
  padding-right: 28px !important;
}

:deep(.enhanced-tabs .el-tabs__item:hover) {
  color: #409eff;
  background: rgba(64, 158, 255, 0.08);
}

:deep(.enhanced-tabs .el-tabs__item.is-active) {
  color: #409eff;
  background: linear-gradient(135deg, rgba(64, 158, 255, 0.2) 0%, rgba(64, 158, 255, 0.12) 100%);
  font-weight: 600;
  box-shadow: 0 -2px 8px rgba(64, 158, 255, 0.15);
}

:deep(.enhanced-tabs .el-tabs__item.is-active::before) {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(90deg, #409eff 0%, #67c23a 100%);
  border-radius: 2px 2px 0 0;
}

:deep(.enhanced-tabs .el-tabs__active-bar) {
  display: none;
}

:deep(.enhanced-tabs .el-tabs__content) {
  display: none;
}

/* 优化左右滚动按钮样式 */
:deep(.enhanced-tabs .el-tabs__nav-prev),
:deep(.enhanced-tabs .el-tabs__nav-next) {
  height: 60px;
  line-height: 60px;
  width: 40px;
  text-align: center;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  color: #606266;
  font-size: 16px;
  transition: all 0.3s ease;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  cursor: pointer;
  position: relative;
  z-index: 10;
}

:deep(.enhanced-tabs .el-tabs__nav-prev:hover),
:deep(.enhanced-tabs .el-tabs__nav-next:hover) {
  background: linear-gradient(135deg, rgba(64, 158, 255, 0.1) 0%, rgba(64, 158, 255, 0.05) 100%);
  color: #409eff;
  border-color: #409eff;
  box-shadow: 0 4px 8px rgba(64, 158, 255, 0.2);
  transform: scale(1.05);
}

:deep(.enhanced-tabs .el-tabs__nav-prev.is-disabled),
:deep(.enhanced-tabs .el-tabs__nav-next.is-disabled) {
  opacity: 0.3;
  cursor: not-allowed;
  background: #f5f7fa;
  color: #c0c4cc;
}

:deep(.enhanced-tabs .el-tabs__nav-prev.is-disabled:hover),
:deep(.enhanced-tabs .el-tabs__nav-next.is-disabled:hover) {
  transform: none;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  border-color: #e4e7ed;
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

:deep(.enhanced-tabs .el-tabs__item.is-active .tab-icon) {
  transform: scale(1.1);
  color: #409eff;
}

:deep(.data-table-view) {
  padding: 0;
}
</style>
