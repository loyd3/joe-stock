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
          <!-- 渲染第一层菜单 -->
          <template v-for="item in section.items" :key="generateMenuKey(item, 'menu-')">
            <el-menu-item
              v-if="!item.children || item.children.length === 0"
              :index="resolveMenuPath(item)"
            >
              <span class="menu-item-label">{{ item.name }}</span>
            </el-menu-item>
            <el-sub-menu
              v-else
              :index="resolveMenuPath(item)"
            >
              <template #title>
                <span class="menu-item-label">{{ item.name }}</span>
              </template>
              <!-- 渲染第二层菜单 -->
              <el-menu-item
                v-for="child in item.children"
                :key="generateMenuKey(child, 'submenu-')"
                :index="resolveMenuPath(child)"
              >
                <span class="menu-item-label">{{ child.name }}</span>
              </el-menu-item>
            </el-sub-menu>
          </template>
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

// 定义组件属性
const props = defineProps<{
  activeMenuPath: string;
}>();

// 定义事件
const emit = defineEmits<{
  (e: 'select', path: string): void;
}>();

// 菜单数据
const menuSections = ref<MenuSection[]>([]);
// 默认展开的菜单项
const openSections = ref<string[]>([]);

/**
 * 解析菜单路径
 * 确保返回的路径是字符串类型
 */
const resolveMenuPath = (item: MenuItem): string => {
  const path = item.spaPath ?? item.url ?? '';
  return String(path);
};

/**
 * 生成唯一的菜单key
 * 确保key不为null或undefined
 */
const generateMenuKey = (item: MenuItem, prefix: string = ''): string => {
  if (item.id != null) {
    return `${prefix}${item.id}`;
  }
  return `${prefix}${item.name}-${item.url}`;
};

/**
 * 菜单选择事件处理
 */
const onSelect = (path: string): void => {
  emit('select', path);
};

/**
 * 组件挂载后获取菜单数据
 */
onMounted(async (): Promise<void> => {
  try {
    const backendSections = await fetchMenuSections();
    // 合并后端菜单和模块化菜单配置
    menuSections.value = mergeMenuSections(backendSections);
    // 默认展开所有菜单项
    openSections.value = menuSections.value.map(section => `section-${section.type}`);
  } catch (e) {
    // 静默处理错误，回退到空菜单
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
