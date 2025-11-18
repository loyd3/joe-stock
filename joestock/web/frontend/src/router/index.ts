import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: '控制台' }
  },
  {
    path: '/introduction',
    name: 'introduction',
    component: () => import('@/views/IntroductionView.vue'),
    meta: { title: '功能介绍' }
  },
  {
    path: '/management',
    name: 'management',
    component: () => import('@/views/DataManagementView.vue'),
    meta: { title: '数据管理' }
  },
  {
    path: '/data/:tableName?',
    name: 'data-table',
    component: () => import('@/views/DataTableView.vue'),
    meta: { title: '数据表' }
  },
  {
    path: '/indicators',
    name: 'indicators',
    component: () => import('@/views/IndicatorsView.vue'),
    meta: { title: '技术指标' }
  },
  {
    path: '/ai-analysis',
    name: 'ai-analysis',
    component: () => import('@/views/AIAnalysisView.vue'),
    meta: { title: 'AI 智能分析' }
  },
  {
    path: '/ai-config',
    name: 'ai-config',
    component: () => import('@/views/AIConfigView.vue'),
    meta: { title: 'AI 配置管理' }
  },
  {
    path: '/favorites',
    name: 'favorites',
    component: () => import('@/views/FavoritesView.vue'),
    meta: { title: '我的收藏' }
  },
  {
    path: '/reload',
    name: 'reload',
    redirect: '/dashboard',
    meta: { title: '重新加载' }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: '未找到页面' }
  }
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
});

router.afterEach(to => {
  document.title = `joestock | ${to.meta.title ?? '控制台'}`;
});

export default router;

