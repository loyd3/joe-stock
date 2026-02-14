<template>
  <!--
    StockDataIndex - 股票数据模块首页
    
    用途：作为股票数据模块的入口页面，展示所有子模块的导航卡片
    功能：提供各个数据子模块的快速入口，包括基本数据、指标数据、K线形态、策略数据等
  -->
  <div class="stock-data-index">
    <!-- 顶部横幅：显示模块标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-database banner-icon"></i>
          股票数据模块
        </h1>
        <p class="banner-subtitle">
          股票数据查询、管理和技术指标分析
        </p>
      </div>
    </el-card>

    <!-- 第一行模块卡片：基础数据类 -->
    <el-row :gutter="20" class="module-cards">
      <!-- 股票基本数据 -->
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/basic')">
          <div class="card-icon">
            <i class="fa fa-book"></i>
          </div>
          <h3>股票基本数据</h3>
          <p>查看和管理股票基本数据表</p>
        </el-card>
      </el-col>
      <!-- 股票指标数据 -->
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/indicator')">
          <div class="card-icon">
            <i class="fa fa-list"></i>
          </div>
          <h3>股票指标数据</h3>
          <p>查看和分析股票技术指标数据</p>
        </el-card>
      </el-col>
      <!-- 股票K线形态 -->
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/kline')">
          <div class="card-icon">
            <i class="fa fa-tag"></i>
          </div>
          <h3>股票K线形态</h3>
          <p>查看和分析股票K线形态数据</p>
        </el-card>
      </el-col>
      <!-- 股票策略数据 -->
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/strategy')">
          <div class="card-icon">
            <i class="fa fa-check-square-o"></i>
          </div>
          <h3>股票策略数据</h3>
          <p>查看和分析股票策略选股数据</p>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 第二行模块卡片：高级功能类 -->
    <el-row :gutter="20" class="module-cards" style="margin-top: 20px">
      <!-- 智能选股 -->
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card smart-selection-card" @click="navigateTo('/stock-data/smart-selection')">
          <div class="card-icon">
            <i class="fa fa-magic"></i>
          </div>
          <h3>智能选股</h3>
          <p>基于多维度数据分析和AI评分推荐股票</p>
        </el-card>
      </el-col>
      <!-- 推荐记录 -->
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/recommendation-history')">
          <div class="card-icon">
            <i class="fa fa-history"></i>
          </div>
          <h3>推荐记录</h3>
          <p>查看历史股票推荐记录和分析结果</p>
        </el-card>
      </el-col>
      <!-- 数据整合 -->
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card integration-card" @click="navigateTo('/stock-data/integration')">
          <div class="card-icon">
            <i class="fa fa-puzzle-piece"></i>
          </div>
          <h3>数据整合</h3>
          <p>整合所有数据供AI选股</p>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
/**
 * StockDataIndex 股票数据模块首页组件
 *
 * 功能说明：
 * 本组件是股票数据模块的入口页面，提供各个子模块的导航入口。
 * 采用卡片式布局，每个卡片对应一个功能模块，点击后跳转到对应页面。
 *
 * 核心功能：
 * 1. 模块导航：展示所有股票数据相关子模块的入口卡片
 * 2. 快速访问：点击卡片即可跳转到对应功能页面
 * 3. 视觉区分：不同重要性的模块使用不同的样式（如智能选股使用红色边框）
 *
 * 模块分类：
 * - 基础数据类：基本数据、指标数据、K线形态、策略数据
 * - 高级功能类：智能选股、推荐记录、数据整合
 *
 * 使用场景：
 * - 用户进入股票数据模块时的默认页面
 * - 快速了解股票数据模块提供的所有功能
 * - 作为各子模块之间的导航枢纽
 *
 * 依赖组件：
 * - Element Plus: Card、Row、Col等UI组件
 * - Vue Router: 用于页面导航
 */

import { useRouter } from 'vue-router';

/**
 * Vue Router 实例
 * 用于编程式导航
 */
const router = useRouter();

/**
 * 导航到指定路径
 *
 * @param {string} path - 目标路径
 */
const navigateTo = (path: string) => {
  router.push(path);
};
</script>

<style scoped>
/**
 * StockDataIndex 样式
 * 
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 下方为两行模块卡片网格布局
 * - 支持响应式设计，适配不同屏幕尺寸
 */

/* 主容器 */
.stock-data-index {
  padding: 20px;
}

/* 标题横幅样式 */
.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
}

/* 横幅内容样式 */
.hero-content {
  text-align: center;
  color: white;
  padding: 40px 20px;
}

/* 标题样式 */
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

/* 图标样式 */
.banner-icon {
  font-size: 2.5rem;
}

/* 副标题样式 */
.banner-subtitle {
  font-size: 1.2rem;
  margin: 0;
  opacity: 0.9;
}

/* 模块卡片行 */
.module-cards {
  margin-top: 24px;
}

/* 单个模块卡片 */
.module-card {
  cursor: pointer;
  transition: all 0.3s ease;
  text-align: center;
  padding: 24px;
}

/* 卡片悬停效果 */
.module-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

/* 卡片图标样式 */
.card-icon {
  font-size: 3rem;
  color: var(--color-primary);
  margin-bottom: 16px;
}

/* 卡片标题样式 */
.module-card h3 {
  margin: 0 0 8px 0;
  font-size: 1.3rem;
  color: #1a1a1a;
}

/* 卡片描述文字样式 */
.module-card p {
  margin: 0;
  color: #666;
  font-size: 0.95rem;
}

/* 智能选股卡片特殊样式（红色边框突出显示） */
.smart-selection-card {
  border: 2px solid #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.05) 0%, rgba(255, 152, 0, 0.05) 100%);
}

/* 智能选股卡片悬停效果 */
.smart-selection-card:hover {
  border-color: #ff9800;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.1) 0%, rgba(255, 152, 0, 0.1) 100%);
}

/* 数据整合卡片特殊样式（紫色边框） */
.integration-card {
  border: 2px solid #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
}

/* 数据整合卡片悬停效果 */
.integration-card:hover {
  border-color: #764ba2;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
}
</style>
