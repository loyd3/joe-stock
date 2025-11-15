<template>
  <div class="dashboard main-content-inner">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-line-chart banner-icon"></i>
          joestock 股票分析平台
        </h1>
        <p class="banner-subtitle">
          专业的股票数据分析与选股系统 | 数据抓取 · 技术指标 · 策略选股 · 回测验证
        </p>
      </div>
    </el-card>

    <!-- 统计卡片 -->
    <el-row :gutter="24" class="stats-cards-section">
      <el-col :xs="24" :sm="12" :md="6" v-for="stat in heroStats" :key="stat.key">
        <el-card class="stat-card metric-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon-wrapper">
              <i :class="stat.icon" class="stat-icon" />
            </div>
            <div class="stat-info">
              <div class="stat-label">{{ stat.label }}</div>
              <div class="stat-value">{{ stat.value }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快速链接 -->
    <el-card shadow="hover" class="quick-links-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-bolt"></i>
          <span>快速访问</span>
        </div>
      </template>
      <el-space wrap>
        <el-button
          v-for="link in quickLinks"
          :key="link.path"
          type="primary"
          @click="goTo(link.path)"
        >
          <i :class="link.icon"></i>
          {{ link.label }}
        </el-button>
      </el-space>
    </el-card>

    <!-- 功能导航 -->
    <el-card shadow="hover" class="navigation-card" v-if="menuSections.length > 0">
      <template #header>
        <div class="card-header">
          <i class="fa fa-compass"></i>
          <span>功能导航</span>
        </div>
      </template>
      <div
        v-for="section in menuSections"
        :key="section.type"
        class="nav-category"
      >
        <div class="nav-category-title">
          <i :class="section.icon || 'fa fa-folder'"></i>
          <span>{{ section.type }}</span>
        </div>
        <el-row :gutter="16" class="nav-items">
          <el-col
            v-for="item in section.items"
            :key="item.url"
            :xs="24"
            :sm="12"
            :md="8"
            :lg="6"
          >
            <el-button
              class="nav-item"
              @click="handleNavClick(item)"
            >
              <i :class="item.icon || 'fa fa-circle-o'"></i>
              {{ item.name }}
            </el-button>
          </el-col>
        </el-row>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { fetchDashboardStats, fetchMenuSections } from '@/api/modules/dashboard';
import type { MenuSection, MenuItem } from '@/types/menu';

const router = useRouter();

const heroStats = ref([
  { key: 'tables', label: '数据表', value: '-', icon: 'fa fa-database' },
  { key: 'strategies', label: '选股策略', value: '12+', icon: 'fa fa-bar-chart' },
  { key: 'indicators', label: '技术指标', value: '32', icon: 'fa fa-calculator' },
  { key: 'management', label: '数据管理', value: '1', icon: 'fa fa-cog' }
]);

const menuSections = ref<MenuSection[]>([]);

const quickLinks = [
  { label: '功能介绍', path: '/introduction', icon: 'fa fa-info-circle' },
  { label: '数据管理', path: '/management', icon: 'fa fa-cog' },
  { label: '股票数据', path: '/data/cn_stock_spot', icon: 'fa fa-table' },
  { label: '技术指标', path: '/indicators?code=600519', icon: 'fa fa-line-chart' },
  { label: '策略选股', path: '/data/cn_stock_strategy_enter', icon: 'fa fa-check-square-o' }
];

const goTo = (path: string) => {
  if (path.startsWith('http')) {
    window.open(path, '_blank');
    return;
  }
  router.push(path);
};

// 将后端 URL 转换为 SPA 路径
const convertUrlToSpaPath = (url: string): { path: string; query?: Record<string, string> } | null => {
  if (!url || url.startsWith('http')) return null;
  
  // 处理 /joestock/data?table_name=xxx 格式
  if (url.startsWith('/joestock/data')) {
    const urlObj = new URL(url, window.location.origin);
    const tableName = urlObj.searchParams.get('table_name');
    if (tableName) {
      return { path: `/data/${tableName}` };
    }
    return { path: '/data' };
  }
  
  // 处理 /joestock/data/management 格式
  if (url.startsWith('/joestock/data/management')) {
    return { path: '/management' };
  }
  
  // 处理 /joestock/introduction 格式
  if (url.startsWith('/joestock/introduction')) {
    return { path: '/introduction' };
  }
  
  // 处理 /joestock/data/indicators 格式
  if (url.startsWith('/joestock/data/indicators')) {
    const urlObj = new URL(url, window.location.origin);
    const query: Record<string, string> = {};
    urlObj.searchParams.forEach((value, key) => {
      query[key] = value;
    });
    return { path: '/indicators', query };
  }
  
  // 如果已经是 SPA 路径格式（以 / 开头但不是 /joestock），直接返回
  if (url.startsWith('/') && !url.startsWith('/joestock/')) {
    return { path: url };
  }
  
  return null;
};

const handleNavClick = (item: MenuItem) => {
  if (item.spaPath) {
    router.push(item.spaPath);
  } else if (item.url.startsWith('http')) {
    window.open(item.url, '_blank');
  } else {
    // 尝试将后端 URL 转换为 SPA 路径
    const spaPath = convertUrlToSpaPath(item.url);
    if (spaPath) {
      if (spaPath.query) {
        router.push({ path: spaPath.path, query: spaPath.query });
      } else {
        router.push(spaPath.path);
      }
    } else {
      // 如果无法转换，使用 window.location.href（作为后备方案）
      window.location.href = item.url;
    }
  }
};

const refreshStats = async () => {
  try {
    const stats = await fetchDashboardStats();
    heroStats.value = heroStats.value.map(item => {
      if (stats[item.key] !== undefined) {
        return { ...item, value: stats[item.key] };
      }
      return item;
    });
  } catch (error) {
    // 静默处理错误，不影响页面显示
  }
};

const loadMenuSections = async () => {
  try {
    const sections = await fetchMenuSections();
    menuSections.value = sections;
  } catch (error) {
    // 静默处理错误，不影响页面显示
    // eslint-disable-next-line no-console
    console.warn('Failed to load menu sections:', error instanceof Error ? error.message : String(error));
    menuSections.value = [];
  }
};

onMounted(() => {
  refreshStats();
  loadMenuSections();
});
</script>

<style scoped src="@/styles/dashboard.css"></style>

