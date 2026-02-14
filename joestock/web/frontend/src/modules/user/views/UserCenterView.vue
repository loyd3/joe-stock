<template>
  <!--
    UserCenterView - 用户中心视图

    用途：作为用户模块的入口页面，提供用户相关功能的导航
    功能：展示用户相关的功能模块卡片，点击跳转到对应页面
  -->
  <div class="user-center-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-user banner-icon"></i>
          用户中心
        </h1>
        <p class="banner-subtitle">
          个人信息、收藏和管理
        </p>
      </div>
    </el-card>

    <el-row :gutter="20" class="module-cards">
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/user/profile')">
          <div class="card-icon">
            <i class="fa fa-user"></i>
          </div>
          <h3>个人资料</h3>
          <p>查看和编辑个人信息</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/user/favorites')">
          <div class="card-icon">
            <i class="fa fa-star"></i>
          </div>
          <h3>我的收藏</h3>
          <p>管理收藏的股票和数据</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-tracking')">
          <div class="card-icon">
            <i class="fa fa-eye"></i>
          </div>
          <h3>股票追踪</h3>
          <p>追踪关注股票的K线与AI分析</p>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
/**
 * UserCenterView 用户中心视图组件
 *
 * 功能说明：
 * 本组件是用户模块的入口页面，提供用户相关功能的导航入口。
 * 采用卡片式布局，每个卡片对应一个功能模块。
 *
 * 核心功能：
 * 1. 模块导航：展示用户相关的功能模块
 * 2. 卡片布局：使用Element Plus的Card和Grid布局
 * 3. 路由跳转：点击卡片跳转到对应的功能页面
 *
 * 模块列表：
 * - 个人资料：查看和编辑个人信息
 * - 我的收藏：管理收藏的股票和数据
 * - 股票追踪：追踪关注股票的K线与AI分析
 *
 * 数据流向：
 * 1. 用户点击模块卡片
 * 2. 调用navigateTo方法进行路由跳转
 * 3. 跳转到对应的功能页面
 *
 * 依赖：
 * - Vue Router: 路由导航
 * - Element Plus: Card、Grid等UI组件
 */

import { useRouter } from 'vue-router';

const router = useRouter();

/**
 * 导航到指定路径
 * @param path - 目标路由路径
 */
const navigateTo = (path: string) => {
  router.push(path);
};
</script>

<style scoped>
/**
 * UserCenterView 样式
 *
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为渐变色标题横幅（hero-banner）
 * - 下方为模块卡片网格布局（module-cards）
 * - 支持响应式设计，适配不同屏幕尺寸
 *
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 横幅样式：标题区域的渐变背景和文字样式
 * 3. 卡片样式：模块卡片的悬停效果和图标样式
 * 4. 响应式样式：移动端适配
 */

.user-center-view {
  padding: 20px;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  border: none;
}

.hero-content {
  text-align: center;
  color: white;
  padding: 40px 20px;
}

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
  font-size: 1.2rem;
  margin: 0;
  opacity: 0.9;
}

.module-cards {
  margin-top: 24px;
}

.module-card {
  cursor: pointer;
  transition: all 0.3s ease;
  text-align: center;
  padding: 24px;
}

.module-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.card-icon {
  font-size: 3rem;
  color: var(--color-primary);
  margin-bottom: 16px;
}

.module-card h3 {
  margin: 0 0 8px 0;
  font-size: 1.3rem;
  color: #1a1a1a;
}

.module-card p {
  margin: 0;
  color: #666;
  font-size: 0.95rem;
}
</style>

