<template>
  <el-container class="app-shell" direction="vertical">
    <TheHeader :title="currentRouteTitle" @reload="reloadRoute" />
    <el-main class="app-shell__main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import TheHeader from '@/components/TheHeader.vue';

const router = useRouter();
const route = useRoute();

const currentRouteTitle = computed(() => route.meta.title ?? '控制台');

const currentTableFromRoute = computed(
  () => (route.params.tableName as string) || (route.query.table_name as string | undefined)
);

const activeMenuPath = computed(() => {
  if (route.path === '/' || route.path === '/dashboard') return '/dashboard';
  if (route.path.startsWith('/data') && currentTableFromRoute.value) return `/data/${currentTableFromRoute.value}`;
  return route.path;
});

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

const handleMenuSelect = (path: string) => {
  if (!path) return;
  if (path === '/') {
    router.push('/dashboard');
    return;
  }
  // 支持所有模块化路径
  if (path.startsWith('/data') || path === '/dashboard' || path.startsWith('/indicators') || 
      path.startsWith('/management') || path.startsWith('/introduction') || path.startsWith('/favorites') || 
      path.startsWith('/ai-analysis') || path.startsWith('/ai-config') || path.startsWith('/stock-data') ||
      path.startsWith('/system') || path.startsWith('/user')) {
    router.push(path);
    return;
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

const reloadRoute = () => {
  router.replace({ path: '/reload' }).finally(() => router.replace(route.fullPath));
};
</script>

<style scoped>
.app-shell {
  /* min-height: 100vh; */
}

.app-shell__main {
  padding: 32px;
  background: transparent;
}

@media (max-width: 960px) {
  .app-shell__main {
    padding: 16px;
  }
}
</style>

