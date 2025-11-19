/**
 * 模块路由生成器
 * 从模块配置自动生成路由
 */

import type { RouteRecordRaw } from 'vue-router';
import { modules, getAllModuleRoutes } from '@/config/modules';

/**
 * 生成模块路由
 */
export function generateModuleRoutes(): RouteRecordRaw[] {
  const routes: RouteRecordRaw[] = [];

  // 为每个模块生成路由
  modules.forEach(module => {
    module.routes.forEach(route => {
      routes.push({
        path: route.path,
        name: route.name,
        component: route.component,
        meta: {
          ...route.meta,
          moduleId: module.id,
          moduleName: module.name
        }
      });
    });
  });

  return routes;
}

/**
 * 生成完整路由配置（包括基础路由和模块路由）
 */
export function generateAllRoutes(): RouteRecordRaw[] {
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
      path: '/reload',
      name: 'reload',
      redirect: '/dashboard',
      meta: { title: '重新加载' }
    }
  ];

  // 添加所有模块路由
  routes.push(...generateModuleRoutes());

  // 404 路由放在最后
  routes.push({
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: '未找到页面' }
  });

  return routes;
}

