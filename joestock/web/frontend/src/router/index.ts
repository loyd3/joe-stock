import { createRouter, createWebHistory } from 'vue-router';
import { generateAllRoutes } from './modules';

// 使用模块化路由生成器生成所有路由
const routes = generateAllRoutes();

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
});

router.afterEach(to => {
  document.title = `joestock | ${to.meta.title ?? '控制台'}`;
});

export default router;

