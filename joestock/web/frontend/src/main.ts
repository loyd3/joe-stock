import { createApp } from 'vue';
import { createPinia } from 'pinia';
import ElementPlus from 'element-plus';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import 'element-plus/dist/index.css';
import '@/styles/base.scss';
import '@/styles/hero-content.css';
// @ts-ignore
import * as echarts from 'echarts';
// @ts-ignore
import ECharts from 'vue-echarts';

import App from './App.vue';
import router from './router';
import { useUserStore } from './stores/user';

const app = createApp(App);

// 配置 vue-echarts
// vue-echarts 6.x 需要提供 ECharts 实例
app.component('v-chart', ECharts);
app.provide('echarts', echarts);

const pinia = createPinia();
app.use(pinia);
app.use(router);
app.use(ElementPlus, { locale: zhCn });

// 应用启动时初始化用户状态
const userStore = useUserStore();

// 在挂载应用前先校验 token
userStore.loadUser().then(() => {
  // 初始化完成后挂载应用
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
}).catch((error) => {
  console.error('初始化用户状态失败:', error);
  // 即使初始化失败，也挂载应用，让用户看到登录页
  app.mount('#app');
  if (router.currentRoute.value.path === '/') {
    router.replace('/login');
  }
});

