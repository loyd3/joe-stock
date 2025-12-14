<template>
  <div class="module-nav">
    <div class="module-nav__left">
      <el-menu
        mode="horizontal"
        :default-active="activeModulePath"
        class="module-nav__menu"
        :ellipsis="false"
        @select="handleSelect"
      >
        <el-menu-item index="/dashboard" class="module-nav__item">
          <i class="fa fa-home"></i>
          <span>控制台</span>
        </el-menu-item>
        <el-menu-item
          v-for="module in moduleNavItems"
          :key="module.id"
          :index="module.path"
          class="module-nav__item"
        >
          <i :class="module.icon"></i>
          <span>{{ module.name }}</span>
        </el-menu-item>
      </el-menu>
    </div>
    <div class="module-nav__actions">
      <el-button
        class="sidebar-toggle"
        :title="sidebarCollapsed ? '展开导航栏' : '收起导航栏'"
        circle
        @click="$emit('toggle-sidebar')"
      >
        <i :class="sidebarCollapsed ? 'fa fa-bars' : 'fa fa-angle-left'"></i>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { modules } from '@/config/modules';

defineProps<{
  sidebarCollapsed: boolean;
}>();
defineEmits<{
  (e: 'toggle-sidebar'): void;
}>();

const router = useRouter();
const route = useRoute();

const moduleNavItems = computed(() =>
  modules.map(module => ({
    id: module.id,
    name: module.name,
    icon: module.icon,
    path: module.path
  }))
);

const activeModulePath = computed(() => {
  if (route.path === '/' || route.path === '/dashboard') {
    return '/dashboard';
  }
  const currentModule = modules.find(module => route.path.startsWith(module.path));
  return currentModule?.path ?? '/dashboard';
});

const handleSelect = (path: string) => {
  if (!path) return;
  router.push(path);
};
</script>

<style scoped>
.module-nav {
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  padding: 0 0 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  position: relative;
}

.module-nav__left {
  flex: 1;
  min-width: 0;
}

.module-nav__menu {
  border-bottom: none;
  min-height: 52px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.module-nav__item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 1rem;
  padding: 0 18px;
  color: #374151 !important;
  font-weight: 600;
}

.module-nav__item i {
  font-size: 1rem;
}

.module-nav__item.is-active,
.module-nav__item:hover {
  color: #111827 !important;
}

.module-nav__item span {
  font-size: 1rem;
}

.module-nav__actions {
  display: flex;
  align-items: center;
  margin-left: auto;
  padding-right: 0;
  margin-right: 0;
  flex-shrink: 0;
}

.sidebar-toggle {
  width: 36px;
  height: 36px;
  border: 1px solid rgba(15, 23, 42, 0.1);
  background: rgba(255, 255, 255, 0.9);
  color: #606266;
  transition: all 0.3s ease;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  display: flex;
  align-items: center;
  justify-content: center;
}

.sidebar-toggle:hover {
  border-color: rgba(102, 126, 234, 0.4);
  color: #667eea;
  background: rgba(102, 126, 234, 0.08);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
  transform: translateY(-1px);
}

.sidebar-toggle i {
  font-size: 1rem;
  transition: transform 0.3s ease;
}

.sidebar-toggle:hover i {
  transform: scale(1.1);
}

@media (max-width: 960px) {
  .module-nav {
    display: none;
  }
}
</style>
