<template>
  <!--
    SystemManagementIndex - 系统管理模块首页
    
    用途：作为系统管理模块的入口页面，提供各个子模块的导航
    功能：展示系统管理相关的功能模块卡片，点击跳转到对应页面
  -->
  <div class="system-management-index">
    <!-- 顶部横幅：模块标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-cogs banner-icon"></i>
          系统管理模块
        </h1>
        <p class="banner-subtitle">
          日志管理和系统监控
        </p>
      </div>
    </el-card>

    <el-row :gutter="20" class="module-cards">
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/system/logs')">
          <div class="card-icon">
            <i class="fa fa-file-text"></i>
          </div>
          <h3>系统日志</h3>
          <p>查看和管理系统日志</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/system/menu')">
          <div class="card-icon">
            <i class="fa fa-list"></i>
          </div>
          <h3>菜单管理</h3>
          <p>管理右侧边栏菜单的显示、排序和链接</p>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
/**
 * SystemManagementIndex 系统管理模块首页组件
 *
 * 功能说明：
 * 本组件是系统管理模块的入口页面，提供各个子模块的导航入口。
 * 采用卡片式布局，每个卡片对应一个功能模块。
 *
 * 核心功能：
 * 1. 模块导航：展示系统管理相关的功能模块
 * 2. 卡片布局：使用Element Plus的Card和Grid布局
 * 3. 路由跳转：点击卡片跳转到对应的功能页面
 *
 * 模块列表：
 * - 系统日志：查看和管理系统运行日志
 * - 菜单管理：管理系统侧边栏菜单配置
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
 * SystemManagementIndex 样式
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

.system-management-index {
  padding: 20px;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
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

