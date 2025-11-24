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
      <el-col :xs="24" :sm="12" :md="12" v-for="stat in heroStats" :key="stat.key">
        <el-card 
          class="stat-card metric-card" 
          shadow="hover"
          :class="{ 'clickable-card': stat.key === 'indicators' }"
          @click="stat.key === 'indicators' ? navigateToIndicators() : null"
        >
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

    <!-- 模块概览 -->
    <el-card shadow="hover" class="module-card-grid">
      <template #header>
        <div class="card-header">
          <i class="fa fa-th-large"></i>
          <span>模块概览</span>
        </div>
      </template>
      <el-row :gutter="20">
          <el-col
          v-for="module in moduleCards"
          :key="module.id"
            :xs="24"
            :sm="12"
          :lg="12"
        >
          <el-card shadow="always" class="module-card" :body-style="{ padding: '20px' }">
            <div class="module-card__header">
              <div class="module-card__icon">
                <i :class="module.icon"></i>
              </div>
              <div class="module-card__info">
                <h3>{{ module.name }}</h3>
                <p>{{ module.description }}</p>
              </div>
              <el-button type="primary" link @click="navigateTo(module.path)">
                进入模块
                <i class="fa fa-arrow-right"></i>
              </el-button>
            </div>
            <div class="module-card__body">
              <div class="module-card__stat" v-for="stat in module.stats" :key="stat.label">
                <div class="label" style="background-color: #f0f2f5;box-shadow: 0 5px 10px rgba(15, 23, 42, 0.08);">{{ stat.label }}</div>
                <div class="value">{{ stat.value }}</div>
              </div>
            </div>
            <div
              v-if="module.actions.length"
              class="module-card__actions"
            >
              <span class="actions-title">快捷入口</span>
              <div class="actions-list">
                <el-button
                  v-for="action in module.actions"
                  :key="action.path"
                  size="small"
                  class="module-action-btn"
                  @click="navigateTo(action.path)"
                >
                  <i :class="action.icon"></i>
                  {{ action.name }}
            </el-button>
              </div>
            </div>
          </el-card>
          </el-col>
        </el-row>
    </el-card>

  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { fetchDashboardStats } from '@/api/modules/dashboard';
import { modules } from '@/config/modules';

const router = useRouter();

/**
 * 首页统计卡片数据
 * 显示选股策略和技术指标的数量统计
 */
const heroStats = ref([
  { key: 'strategies', label: '选股策略', value: '12+', icon: 'fa fa-bar-chart' },
  { key: 'indicators', label: '技术指标', value: '32', icon: 'fa fa-calculator' }
]);

/**
 * 模块卡片数据
 * 从模块配置中生成模块概览卡片，包含模块信息、统计数据和快捷入口
 */
const moduleCards = computed(() =>
  modules.map(module => ({
    id: module.id,
    name: module.name,
    icon: module.icon,
    path: module.path,
    description: module.description ?? '',
    stats: [
      { label: '入口', value: module.routes.length },
      { label: '功能', value: module.menuItems?.length ?? 0 }
    ],
    actions: (module.menuItems ?? []).map(item => ({
      path: item.path,
      name: item.name,
      icon: item.icon || 'fa fa-circle-o'
    }))
  }))
);

/**
 * 导航到指定路径
 * @param path - 目标路由路径
 */
const navigateTo = (path: string) => {
  if (!path) return;
  router.push(path);
};

/**
 * 跳转到技术指标说明页面
 * 自动滚动到技术指标说明部分
 */
const navigateToIndicators = () => {
  router.push('/introduction').then(() => {
    // 等待页面渲染完成后滚动到技术指标部分
    setTimeout(() => {
      const indicatorSection = document.querySelector('.indicator-card');
      if (indicatorSection) {
        indicatorSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        // 添加偏移量，避免被固定头部遮挡
        window.scrollBy(0, -20);
      }
    }, 500);
  });
};

/**
 * 刷新统计数据
 * 从后端获取最新的统计数据并更新显示
 */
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
    console.error('获取统计数据失败:', error);
  }
};

onMounted(() => {
  refreshStats();
});
</script>

<style scoped src="@/styles/dashboard.css"></style>

