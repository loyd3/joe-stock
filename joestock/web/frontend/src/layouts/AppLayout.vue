<template>
  <!--
    AppLayout - 应用程序主布局组件
    
    这是整个应用的壳层框架，提供统一的页面结构和导航体验。
    包含：顶部导航栏、面包屑导航、侧边栏菜单、主内容区域和AI聊天助手。
  -->
  <el-container class="app-shell" direction="vertical">
    <!-- 顶部导航栏：显示当前页面标题和全局操作 -->
    <TheHeader :title="currentRouteTitle" @reload="reloadRoute" />
    
    <!-- 
      模块导航栏（已注释）
      原计划用于模块级别的快速切换，目前通过侧边栏实现
    -->
    <!-- <ModuleNav
      :sidebar-collapsed="isSidebarCollapsed"
      @toggle-sidebar="toggleSidebar"
    /> -->
    
    <!-- 面包屑导航：显示当前页面路径 -->
    <BreadcrumbNav />
    
    <!-- 主内容区域容器：水平方向布局 -->
    <el-container class="app-shell__content" direction="horizontal">
      <!-- 
        侧边栏过渡动画
        使用 Vue 的 transition 组件实现平滑的显示/隐藏效果
      -->
      <transition name="sidebar-fade" mode="out-in">
        <!-- 侧边栏导航菜单 -->
        <TheSidebar
          v-if="!isSidebarCollapsed"
          key="sidebar"
          class="app-shell__sidebar"
          :active-menu-path="activeMenuPath"
          @select="handleMenuSelect"
        />
      </transition>
      
      <!-- 主内容区域：根据路由动态渲染页面内容 -->
      <el-main
        class="app-shell__main"
        :class="{ 'app-shell__main--full': isSidebarCollapsed }"
      >
        <!-- 路由视图：渲染匹配的路由组件 -->
        <router-view />
      </el-main>
    </el-container>
    
    <!-- 
      AI 聊天机器人组件
      全局显示，在所有页面都可以使用
      固定在页面右下角，支持展开/收起
    -->
    <AIChatbot />
  </el-container>
</template>

<script setup lang="ts">
/**
 * AppLayout 应用程序主布局组件
 *
 * 功能说明：
 * 本组件是整个前端应用的壳层框架，提供统一的页面结构和导航体验。
 * 采用经典的"头部 + 侧边栏 + 主内容"布局模式。
 *
 * 组件结构：
 * - TheHeader: 顶部导航栏，显示页面标题和全局操作
 * - BreadcrumbNav: 面包屑导航，显示当前页面路径
 * - TheSidebar: 侧边栏菜单，提供功能导航
 * - router-view: 主内容区域，根据路由动态渲染页面
 * - AIChatbot: AI 聊天助手，全局可用
 *
 * 核心功能：
 * 1. 路由标题管理：根据当前路由自动显示页面标题
 * 2. 菜单导航：处理侧边栏菜单点击，支持内部路由和外部链接
 * 3. 侧边栏控制：支持展开/收起侧边栏
 * 4. 页面重载：提供页面刷新功能
 * 5. URL 转换：将后端 URL 转换为前端 SPA 路径
 *
 * 布局特点：
 * - 响应式设计：适配不同屏幕尺寸
 * - 平滑过渡：侧边栏显示/隐藏带有动画效果
 * - 全局组件：AI 聊天机器人在所有页面可用
 *
 * 使用方式：
 * 在路由配置中作为顶层布局组件使用：
 * ```typescript
 * {
 *   path: '/',
 *   component: AppLayout,
 *   children: [
 *     { path: 'dashboard', component: Dashboard },
 *     { path: 'data/:tableName', component: DataView }
 *   ]
 * }
 * ```
 */

import { computed, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import TheHeader from '@/components/TheHeader.vue';
import TheSidebar from '@/components/TheSidebar.vue';
import ModuleNav from '@/components/ModuleNav.vue';
import BreadcrumbNav from '@/components/BreadcrumbNav.vue';
import AIChatbot from '@/components/AIChatbot.vue';

/**
 * Vue Router 实例
 * 用于编程式导航
 */
const router = useRouter();

/**
 * 当前路由信息
 * 包含路径、参数、查询字符串、元数据等
 */
const route = useRoute();

/**
 * 计算属性：当前路由标题
 * 从路由元数据中获取页面标题，默认为"控制台"
 *
 * @returns {string} 当前页面标题
 */
const currentRouteTitle = computed(() => (route.meta?.title as string) ?? '控制台');

/**
 * 计算属性：从路由中获取当前表名
 * 优先从路由参数获取，其次从查询参数获取
 *
 * @returns {string | undefined} 表名或 undefined
 */
const currentTableFromRoute = computed(
  () => (route.params.tableName as string) || (route.query.table_name as string | undefined)
);

/**
 * 响应式数据：侧边栏是否收起
 * 控制侧边栏的显示/隐藏状态
 */
const isSidebarCollapsed = ref(false);

/**
 * 计算属性：当前激活的菜单路径
 *
 * 路径映射规则：
 * - 根路径或 /dashboard 映射到 /dashboard
 * - /data/* 路径且包含表名时，映射到 /data/{tableName}
 * - 其他路径保持原样
 *
 * @returns {string} 激活的菜单路径
 */
const activeMenuPath = computed(() => {
  if (route.path === '/' || route.path === '/dashboard') return '/dashboard';
  if (route.path.startsWith('/data') && currentTableFromRoute.value) return `/data/${currentTableFromRoute.value}`;
  return route.path;
});

/**
 * 将后端 URL 转换为 SPA 路径
 *
 * 转换规则：
 * - 空 URL 或 http 开头的 URL 返回 null
 * - 以 / 开头且不是 /joestock/ 开头的路径直接返回
 * - 其他情况返回 null
 *
 * @param {string} url - 需要转换的 URL
 * @returns {{ path: string; query?: Record<string, string> } | null} 转换后的路径对象或 null
 */
const convertUrlToSpaPath = (url: string): { path: string; query?: Record<string, string> } | null => {
  if (!url || url.startsWith('http')) return null;
  
  
  // 如果已经是 SPA 路径格式（以 / 开头但不是 /joestock），直接返回
  if (url.startsWith('/') && !url.startsWith('/joestock/')) {
    return { path: url };
  }
  
  return null;
};

/**
 * 处理菜单选择事件
 *
 * 导航处理逻辑：
 * 1. 空路径：输出警告
 * 2. 根路径 /：跳转到 /dashboard
 * 3. 以 / 开头的内部路径：使用 Vue Router 导航
 * 4. http 开头的路径：在新窗口打开外部链接
 * 5. 其他路径：尝试转换为 SPA 路径，失败则使用传统跳转
 *
 * @param {string} path - 选中的菜单路径
 */
const handleMenuSelect = (path: string) => {
  if (!path) {
    console.warn('handleMenuSelect: path is empty');
    return;
  }
  if (path === '/') {
    router.push('/dashboard');
    return;
  }
  // 支持所有模块化路径（包括所有以 / 开头的 SPA 路径）
  if (path.startsWith('/')) {
    // 排除外部链接
    if (!path.startsWith('http')) {
      router.push(path).catch(err => {
        console.error('handleMenuSelect: router.push failed:', err, 'path:', path);
      });
      return;
    }
  }
  if (path.startsWith('http')) {
    window.open(path, '_blank');
    return;
  }
  // 尝试将后端 URL 转换为 SPA 路径
  const spaPath = convertUrlToSpaPath(path);
  if (spaPath) {
    if (spaPath.query) {
      router.push({ path: spaPath.path, query: spaPath.query });
    } else {
      router.push(spaPath.path);
    }
  } else {
    // 如果无法转换，使用 window.location.href（作为后备方案）
    window.location.href = path;
  }
};

/**
 * 重新加载当前路由
 *
 * 实现方式：
 * 1. 先导航到特殊的 /reload 路径
 * 2. 然后立即返回原路径，触发组件重新挂载
 *
 * 用于刷新页面数据而不刷新整个浏览器
 */
const reloadRoute = () => {
  router.replace({ path: '/reload' }).finally(() => router.replace(route.fullPath));
};

/**
 * 切换侧边栏显示状态
 *
 * 切换 isSidebarCollapsed 的值，控制侧边栏的展开/收起
 */
const toggleSidebar = () => {
  isSidebarCollapsed.value = !isSidebarCollapsed.value;
};
</script>

<style scoped>
/**
 * AppLayout 样式
 *
 * 布局结构：
 * - 整体采用垂直方向的 flex 布局
 * - 内容区域采用水平方向的 flex 布局
 * - 侧边栏固定宽度 260px
 * - 主内容区域自适应剩余空间
 */

/* 主内容区域容器 */
.app-shell__content {
  height: calc(100vh - 120px);  /* 减去头部和面包屑的高度 */
  background: #f5f7fb;          /* 浅灰色背景 */
}

/* 侧边栏 */
.app-shell__sidebar {
  width: 260px;                 /* 固定宽度 */
}

/* 主内容区域 */
.app-shell__main {
  padding: 15px;                /* 内边距 */
  background: transparent;      /* 透明背景 */
  transition: padding 0.2s ease; /* 内边距过渡动画 */
}

/* 侧边栏收起时的主内容区域样式 */
.app-shell__main--full {
  padding-left: 12px;           /* 减小左侧内边距 */
}

/* 响应式设计：小屏幕适配 */
@media (max-width: 960px) {
  .app-shell__main {
    padding: 8px;               /* 减小内边距 */
  }
}

/**
 * 侧边栏过渡动画
 *
 * 动画效果：
 * - 进入/离开时使用淡入淡出效果
 * - 同时带有水平位移效果
 * - 动画时长 0.2 秒，使用 ease 缓动函数
 */
.sidebar-fade-enter-active,
.sidebar-fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

/* 动画起始/结束状态 */
.sidebar-fade-enter-from,
.sidebar-fade-leave-to {
  opacity: 0;                   /* 完全透明 */
  transform: translateX(-10px); /* 向左偏移 10px */
}
</style>
