/**
 * 应用入口文件
 * 负责初始化 Vue 应用、配置插件、设置全局错误处理和用户状态管理
 */

import { createApp } from 'vue';
import { createPinia } from 'pinia';
import ElementPlus from 'element-plus';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import 'element-plus/dist/index.css';
import '@/styles/base.scss';
import '@/styles/hero-content.css';
// @ts-ignore - ECharts 类型定义问题，忽略类型检查
import * as echarts from 'echarts';
// @ts-ignore - vue-echarts 类型定义问题，忽略类型检查
import ECharts from 'vue-echarts';

import App from './App.vue';
import router from './router';
import { useUserStore } from './stores/user';

// 创建 Vue 应用实例
const app = createApp(App);

/**
 * 配置 ECharts 图表组件
 * vue-echarts 6.x 版本需要手动提供 ECharts 实例
 */
app.component('v-chart', ECharts);
app.provide('echarts', echarts);

// 注册插件
const pinia = createPinia();
app.use(pinia);
app.use(router);
app.use(ElementPlus, { locale: zhCn });

/**
 * 全局错误处理
 * 忽略浏览器扩展相关的错误，避免在控制台显示无关的错误信息
 */
window.addEventListener('error', (event) => {
  if (
    event.message?.includes('runtime.lastError') ||
    event.message?.includes('message port closed') ||
    event.message?.includes('Extension context invalidated')
  ) {
    event.preventDefault();
    return false;
  }
});

/**
 * 全局未捕获的 Promise 拒绝处理
 * 忽略浏览器扩展相关的 Promise 拒绝错误
 */
window.addEventListener('unhandledrejection', (event) => {
  const reason = event.reason?.message || event.reason?.toString() || '';
  if (
    reason.includes('runtime.lastError') ||
    reason.includes('message port closed') ||
    reason.includes('Extension context invalidated')
  ) {
    event.preventDefault();
    return false;
  }
});

/**
 * 应用启动流程
 * 1. 初始化用户状态（验证 token）
 * 2. 挂载应用
 * 3. 根据登录状态进行路由跳转
 */
const userStore = useUserStore();

userStore.loadUser()
  .then(() => {
    // 用户状态初始化成功，挂载应用
    app.mount('#app');
    
    // 如果访问根路径，根据登录状态自动跳转
    const currentPath = router.currentRoute.value.path;
    if (currentPath === '/') {
      if (userStore.isAuthenticated) {
        router.replace('/dashboard');
      } else {
        router.replace('/login');
      }
    }
  })
  .catch((error) => {
    // 用户状态初始化失败，仍然挂载应用以显示登录页
    console.error('初始化用户状态失败:', error);
    app.mount('#app');
    if (router.currentRoute.value.path === '/') {
      router.replace('/login');
    }
  });

