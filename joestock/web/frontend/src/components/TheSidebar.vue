<template>
  <el-aside width="260px" class="app-shell__aside">

    <el-menu
      class="aside-menu"
      :default-active="activeMenuPath"
      :default-openeds="openSections"
      background-color="transparent"
      :unique-opened="true"
      @select="onSelect"
    >
      
      <template v-for="section in menuSections" :key="section.type">
        <el-sub-menu :index="`section-${section.type}`">
          <template #title>
            <span class="menu-group-title">
              <i v-if="section.icon" :class="section.icon" class="menu-group-icon" />
              <span>{{ section.type }}</span>
            </span>
          </template>
          <el-menu-item
            v-for="item in section.items"
            :key="item.url"
            :index="resolveMenuPath(item)"
          >
            <span class="menu-item-label">{{ item.name }}</span>
          </el-menu-item>
        </el-sub-menu>
      </template>
    </el-menu>
  </el-aside>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import type { MenuSection, MenuItem } from '@/types/menu';
import { fetchMenuSections } from '@/api/modules/dashboard';
import { mergeMenuSections } from '@/utils/menu';

const props = defineProps<{ activeMenuPath: string }>();
const emit = defineEmits<{
  (e: 'select', path: string): void;
}>();

const menuSections = ref<MenuSection[]>([]);
const openSections = ref<string[]>([]);

const resolveMenuPath = (item: MenuItem) => item.spaPath || item.url;

const onSelect = (path: string) => emit('select', path);

onMounted(async () => {
  try {
    const backendSections = await fetchMenuSections();
    // 合并后端菜单和模块化菜单配置
    menuSections.value = mergeMenuSections(backendSections);
    openSections.value = menuSections.value.map(section => `section-${section.type}`);
  } catch (e) {
    // keep silent; fallback to empty menu
    menuSections.value = [];
  }
});
</script>

<style scoped>
.app-shell__aside {
  border-right: 1px solid rgba(15, 23, 42, 0.06);
  padding: 20px 12px;
  background: linear-gradient(180deg, rgba(255,255,255,0.95), rgba(255,255,255,0.85));
  backdrop-filter: blur(8px);
}

.logo { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 1.15rem; margin-bottom: 16px; color: var(--color-primary); }

.logo i { font-size: 1.1rem; }

.aside-menu { border-right: none; background: transparent; }

.menu-group-title {
  font-size: 1rem;
  letter-spacing: 0.08em;
  color: var(--color-muted);
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.menu-group-icon {
  font-size: 0.9rem;
  color: var(--color-primary);
}

.menu-item-label {
  font-size: 0.95rem;
  color: #1f2937;
  font-weight: 500;
}

/* Style tweaks for Element Plus menu items */
.el-menu--vertical:not(.is-collapse) {
  padding: 4px 0;
}
.el-menu .el-menu-item {
  padding: 10px 14px;
  border-radius: 6px;
}
.el-menu .el-menu-item:hover {
  background: color-mix(in srgb, var(--color-primary) 8%, transparent);
}
.el-menu .el-menu-item.is-active {
  background: linear-gradient(90deg, color-mix(in srgb, var(--color-primary) 20%, white 80%), var(--color-surface));
  color: var(--color-primary);
}

/* scrollbar for long menus */
.app-shell__aside ::-webkit-scrollbar { width: 8px; }
.app-shell__aside ::-webkit-scrollbar-thumb { background: rgba(10,18,30,0.08); border-radius: 6px; }

@media (max-width: 960px) { .app-shell__aside { display: none; } }
</style>
