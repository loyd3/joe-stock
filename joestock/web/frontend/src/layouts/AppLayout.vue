<template>
  <el-container class="app-shell">
    <el-aside width="260px" class="app-shell__aside">
      <div class="logo">
        <i class="fa fa-line-chart" />
        <span>joestock</span>
      </div>
      <el-menu
        class="aside-menu"
        :default-active="activeMenuPath"
        background-color="transparent"
        @select="handleMenuSelect"
      >
        <template v-for="section in menuSections" :key="section.type">
          <el-menu-item-group>
            <template #title>
              <span class="menu-group-title">{{ section.type }}</span>
            </template>
            <el-menu-item
              v-for="item in section.items"
              :key="item.url"
              :index="resolveMenuPath(item)"
            >
              <i :class="item.icon" />
              <span>{{ item.name }}</span>
            </el-menu-item>
          </el-menu-item-group>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="app-shell__header">
        <div class="header-left">
          <el-button text @click="reloadRoute">
            <i class="fa fa-refresh" />
          </el-button>
          <h1>{{ currentRouteTitle }}</h1>
        </div>
        <el-space>
          <el-button type="primary" round @click="openDocs">
            <i class="fa fa-book" /> 文档
          </el-button>
        </el-space>
      </el-header>
      <el-main class="app-shell__main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import type { MenuItem, MenuSection } from '@/types/menu';
import { fetchMenuSections } from '@/api/modules/dashboard';

const router = useRouter();
const route = useRoute();

const menuSections = ref<MenuSection[]>([]);
const currentRouteTitle = computed(() => route.meta.title ?? '控制台');

const currentTableFromRoute = computed(
  () => (route.params.tableName as string) || (route.query.table_name as string | undefined)
);

const activeMenuPath = computed(() => {
  if (route.path.startsWith('/data') && currentTableFromRoute.value) {
    return `/data/${currentTableFromRoute.value}`;
  }
  return route.path;
});

const resolveMenuPath = (item: MenuItem) => item.spaPath || item.url;

const handleMenuSelect = (path: string) => {
  if (!path) return;
  if (path.startsWith('/data') || path === '/' || path.startsWith('/indicators')) {
    router.push(path);
    return;
  }
  if (path.startsWith('http')) {
    window.open(path, '_blank');
    return;
  }
  window.location.href = path;
};

const reloadRoute = () => {
  router.replace({ path: '/reload' }).finally(() => {
    router.replace(route.fullPath);
  });
};

const openDocs = () => {
  window.open('/docs/README.md', '_blank');
};

onMounted(async () => {
  menuSections.value = await fetchMenuSections();
});
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.app-shell__aside {
  border-right: 1px solid rgba(15, 23, 42, 0.08);
  padding: 24px 12px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(10px);
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 1.2rem;
  margin-bottom: 24px;
  color: #5d6dfc;
}

.aside-menu {
  border-right: none;
  background: transparent;
}

.menu-group-title {
  font-size: 0.85rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #94a3b8;
}

.app-shell__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 32px;
  background: transparent;
  border-bottom: 1px solid rgba(15, 23, 42, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-left h1 {
  font-size: 1.4rem;
  margin: 0;
}

.app-shell__main {
  padding: 32px;
  background: transparent;
}

@media (max-width: 960px) {
  .app-shell__aside {
    display: none;
  }
}
</style>

