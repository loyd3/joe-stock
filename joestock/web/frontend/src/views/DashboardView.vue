<template>
  <div class="dashboard">
    <el-row :gutter="24">
      <el-col :xs="24" :lg="16">
        <el-card class="hero-card" shadow="always">
          <div class="hero-content">
            <div>
              <p class="hero-tagline">joestock Web · Vue3</p>
              <h2>智能股票工作台</h2>
              <p class="hero-desc">
                使用 Element Plus + Vite 打造的新前端框架。支持模块化页面、主题化组件以及与
                joe-stock API 的解耦通信。
              </p>
              <el-space wrap>
                <el-button type="primary" round @click="goTo('/data/cn_stock_spot')">
                  <i class="fa fa-table" /> 数据表
                </el-button>
                <el-button type="success" round @click="goTo('/introduction')">
                  <i class="fa fa-info-circle" /> 功能介绍
                </el-button>
                <el-button type="warning" round @click="goTo('/management')">
                  <i class="fa fa-cog" /> 数据管理
                </el-button>
                <el-button round @click="refreshStats">
                  <i class="fa fa-refresh" /> 刷新统计
                </el-button>
              </el-space>
            </div>
            <div class="hero-stats">
              <div class="hero-stat" v-for="stat in heroStats" :key="stat.key">
                <div class="value">{{ stat.value }}</div>
                <div class="label">{{ stat.label }}</div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>系统动态</span>
              <el-tag type="success" effect="dark">实时</el-tag>
            </div>
          </template>
          <el-timeline>
            <el-timeline-item
              v-for="log in activityLog"
              :key="log.time"
              :timestamp="log.time"
              :type="log.type"
            >
              <div class="timeline-title">{{ log.title }}</div>
              <div class="timeline-desc">{{ log.desc }}</div>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="24" style="margin-top: 24px">
      <el-col :xs="24" :md="12" :lg="6" v-for="card in statCards" :key="card.key">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon">
            <i :class="card.icon" />
          </div>
          <div class="stat-value">
            {{ card.value }}
            <small>{{ card.unit }}</small>
          </div>
          <div class="stat-label">{{ card.label }}</div>
          <div class="stat-desc">{{ card.desc }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="24" style="margin-top: 24px">
      <el-col :xs="24" :lg="12">
        <el-card class="quick-links-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>快捷入口</span>
              <el-tag type="info" effect="plain">常用功能一键直达</el-tag>
            </div>
          </template>
          <el-space wrap>
            <el-button
              v-for="link in quickLinks"
              :key="link.path"
              round
              plain
              :type="link.type"
              class="quick-link-btn"
              @click="goTo(link.path)"
            >
              <i :class="link.icon" />
              <span>{{ link.label }}</span>
            </el-button>
          </el-space>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card class="feature-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span>系统亮点</span>
            </div>
          </template>
          <el-row :gutter="12">
            <el-col :xs="24" :sm="12" v-for="feature in featureHighlights" :key="feature.title">
              <div class="feature-item">
                <div class="feature-icon">
                  <i :class="feature.icon" />
                </div>
                <div>
                  <div class="feature-title">{{ feature.title }}</div>
                  <div class="feature-desc">{{ feature.desc }}</div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="nav-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>功能导航</span>
          <el-tag type="success" effect="plain">{{ menuSections.length }} 个模块</el-tag>
        </div>
      </template>
      <el-skeleton v-if="menuLoading" rows="4" animated />
      <div v-else>
        <el-empty v-if="!menuSections.length" description="暂未加载到菜单数据" />
        <div v-else class="nav-section" v-for="section in menuSections" :key="section.type">
          <div class="nav-section-title">
            <i :class="section.icon || 'fa fa-folder-open'" />
            <span>{{ section.type }}</span>
          </div>
          <div class="nav-items">
            <el-card
              v-for="item in section.items"
              :key="item.url"
              class="nav-item-card"
              shadow="hover"
              @click="openNavItem(item)"
            >
              <i :class="item.icon || 'fa fa-link'" />
              <div class="nav-item-name">{{ item.name }}</div>
              <span class="nav-item-url">{{ item.url }}</span>
            </el-card>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { fetchDashboardStats, fetchMenuSections } from '@/api/modules/dashboard';
import type { MenuItem, MenuSection } from '@/types/menu';

const router = useRouter();

const heroStats = ref([
  { key: 'tables', label: '数据表', value: '-' },
  { key: 'strategies', label: '选股策略', value: '12+' },
  { key: 'indicators', label: '技术指标', value: '32' }
]);

const quickLinks = [
  { label: '功能介绍', path: '/introduction', icon: 'fa fa-info-circle', type: 'primary' },
  { label: '数据管理', path: '/management', icon: 'fa fa-cog', type: 'warning' },
  { label: '股票数据', path: '/data/cn_stock_spot', icon: 'fa fa-table', type: 'success' },
  { label: '技术指标', path: '/indicators?code=600519', icon: 'fa fa-line-chart', type: 'info' },
  { label: '策略选股', path: '/data/cn_stock_strategy_enter', icon: 'fa fa-bolt', type: 'danger' }
];

const featureHighlights = [
  {
    title: '多维数据',
    desc: '行情、资金流、ETF、概念等全量日线数据整合。',
    icon: 'fa fa-database'
  },
  {
    title: '指标引擎',
    desc: '基于 TA-Lib + pandas，支持 30+ 技术指标与扩展。',
    icon: 'fa fa-sliders'
  },
  {
    title: '策略与回测',
    desc: '多策略仓库、自动化调度与快速回测能力。',
    icon: 'fa fa-check-square-o'
  },
  {
    title: '可视化 K 线',
    desc: 'Bokeh 图形展示指标、K 线形态与关注管理。',
    icon: 'fa fa-bar-chart'
  }
];

const statCards = ref([
  {
    key: 'jobs',
    label: '每日任务',
    value: 18,
    unit: '项',
    desc: '定时任务保障数据链路完整',
    icon: 'fa fa-calendar-check-o'
  },
  {
    key: 'alerts',
    label: '风险预警',
    value: 2,
    unit: '条',
    desc: '风控系统实时推送告警',
    icon: 'fa fa-bell'
  },
  {
    key: 'sync',
    label: '同步延迟',
    value: '<3',
    unit: 'min',
    desc: '核心数据模块同步延迟',
    icon: 'fa fa-cloud-upload'
  },
  {
    key: 'uptime',
    label: '连续运行',
    value: 1200,
    unit: '天',
    desc: '系统稳定运行天数',
    icon: 'fa fa-shield'
  }
]);

const activityLog = ref([
  { time: '09:30', title: '盘前检查完成', desc: '策略依赖项全部正常', type: 'primary' },
  { time: '11:40', title: '回测输出', desc: 'MA250 策略生成最新报告', type: 'success' },
  { time: '14:15', title: '风控提示', desc: '发现 2 支个股剧烈波动', type: 'warning' }
]);

const menuSections = ref<MenuSection[]>([]);
const menuLoading = ref(false);

const goTo = (path: string) => {
  router.push(path);
};

const openNavItem = (item: MenuItem) => {
  if (item.spaPath) {
    router.push(item.spaPath);
    return;
  }
  if (item.url?.startsWith('http')) {
    window.open(item.url, '_blank');
  } else if (item.url) {
    window.location.href = item.url;
  }
};

const refreshStats = async () => {
  const stats = await fetchDashboardStats();
  heroStats.value = heroStats.value.map(item => {
    if (stats[item.key] !== undefined) {
      return { ...item, value: stats[item.key] };
    }
    return item;
  });
};

const loadMenuSections = async () => {
  menuLoading.value = true;
  try {
    menuSections.value = await fetchMenuSections();
  } finally {
    menuLoading.value = false;
  }
};

onMounted(() => {
  refreshStats();
  loadMenuSections();
});
</script>

<style scoped>
.hero-card {
  background: linear-gradient(120deg, #5d6dfc 0%, #8c4cdd 100%);
  color: #fff;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  gap: 24px;
}

.hero-tagline {
  letter-spacing: 0.2em;
  text-transform: uppercase;
  font-size: 0.85rem;
}

.hero-desc {
  line-height: 1.8;
  opacity: 0.9;
}

.hero-stats {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 180px;
}

.hero-stat {
  background: rgba(255, 255, 255, 0.15);
  padding: 12px 16px;
  border-radius: 18px;
  backdrop-filter: blur(4px);
}

.hero-stat .value {
  font-size: 1.6rem;
  font-weight: 700;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.timeline-title {
  font-weight: 600;
}

.stat-card {
  border-radius: 18px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: #eef2ff;
  color: #5d6dfc;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
  font-size: 1.2rem;
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
}

.stat-value small {
  font-size: 0.9rem;
  margin-left: 4px;
}

.quick-links-card,
.feature-card,
.nav-card {
  border-radius: 20px;
}

.quick-link-btn {
  min-width: 150px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.feature-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  border-radius: 12px;
  background: #f8fafc;
}

.feature-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: #eef2ff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #5d6dfc;
}

.feature-title {
  font-weight: 600;
  color: #0f172a;
}

.feature-desc {
  color: #64748b;
  font-size: 0.95rem;
}

.nav-section + .nav-section {
  margin-top: 24px;
}

.nav-section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #0f172a;
  margin-bottom: 12px;
}

.nav-items {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
}

.nav-item-card {
  cursor: pointer;
  border-radius: 14px;
  border: 1px solid #e2e8f0;
}

.nav-item-card i {
  color: #5d6dfc;
}

.nav-item-name {
  font-weight: 600;
  margin-top: 6px;
}

.nav-item-url {
  font-size: 0.85rem;
  color: #94a3b8;
}
</style>

