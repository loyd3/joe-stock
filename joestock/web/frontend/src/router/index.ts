import { createRouter, createWebHistory, RouteLocationNormalized } from 'vue-router';
import { generateAllRoutes } from './modules';
import { ElMessage } from 'element-plus';
import { useUserStore } from '@/stores/user';

// 使用模块化路由生成器生成所有路由
const routes = generateAllRoutes();

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
});

// 路由守卫 - 检查登录状态
router.beforeEach(async (to: RouteLocationNormalized, from: RouteLocationNormalized, next) => {
  const userStore = useUserStore();
  
  // 等待用户状态初始化完成
  if (!userStore.initialized) {
    // 如果正在加载，等待加载完成
    if (userStore.loading) {
      // 等待最多 5 秒
      let waitCount = 0;
      while (userStore.loading && waitCount < 50) {
        await new Promise(resolve => setTimeout(resolve, 100));
        waitCount++;
      }
    } else {
      // 如果未加载且未初始化，先加载用户信息
      await userStore.loadUser();
    }
  }
  
  const isLoginPage = to.path === '/login';
  const isRootPage = to.path === '/';
  
  // 如果访问根路径，根据登录状态跳转
  if (isRootPage) {
    if (userStore.isAuthenticated) {
      next('/dashboard');
      return;
    } else {
      next('/login');
      return;
    }
  }
  
  // 如果已登录且访问登录页，跳转到 dashboard 或重定向页面
  if (isLoginPage && userStore.isAuthenticated) {
    const redirect = to.query.redirect as string;
    next(redirect || '/dashboard');
    return;
  }
  
  // 检查路由是否需要登录
  const requiresAuth = to.meta.requiresAuth !== false; // 默认需要登录
  
  // 如果未登录且需要登录，跳转到登录页
  if (requiresAuth && !userStore.isAuthenticated && !isLoginPage) {
    ElMessage.warning('请先登录');
    next({
      path: '/login',
      query: { redirect: to.fullPath }
    });
    return;
  }
  
  // 检查管理员权限
  if (to.meta.requireAdmin) {
    if (!userStore.isAdmin) {
      ElMessage.error('此功能需要管理员权限');
      next(from.fullPath || '/dashboard');
      return;
    }
  }
  
  // 检查具体权限
  if (to.meta.permission) {
    const permission = to.meta.permission as string;
    if (!userStore.hasPermission(permission)) {
      ElMessage.error('您没有权限访问此页面');
      next(from.fullPath || '/dashboard');
      return;
    }
  }
  
  next();
});

router.afterEach(to => {
  document.title = `joestock | ${to.meta.title ?? '控制台'}`;
});

export default router;

