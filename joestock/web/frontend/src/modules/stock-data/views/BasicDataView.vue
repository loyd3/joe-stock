<template>
  <div class="basic-data-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title with-icons">
          <span class="banner-text">股票基本数据</span>
          <i class="fa fa-book banner-icon banner-icon-right"></i>
        </h1>
        <p class="banner-subtitle">
          查看和管理股票基本数据表
        </p>
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs" v-loading="loading">
        <el-tab-pane 
          v-for="tab in tabs" 
          :key="tab.id || ''" 
          :name="String(tab.id || '')"
        >
          <template #label>
            <span class="tab-label">
              <i v-if="tab.icon" :class="tab.icon + ' tab-icon'"></i>
              <span>{{ tab.name }}</span>
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 内容区域 -->
    <el-card shadow="hover" class="content-card">
      <DataTableView 
        v-if="activeTab !== null && activeTab !== undefined && activeTab !== ''" 
        :menu-id="getMenuIdFromActiveTab()" 
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import DataTableView from '@/views/DataTableView.vue';
import { fetchTabsByParentId } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

// 父菜单ID：股票基本数据 (id=66)
const PARENT_MENU_ID = 66;

const activeTab = ref<string | number | null>(null);
const tabs = ref<MenuItem[]>([]);
const loading = ref(false);

// 从 activeTab 获取 menuId（确保是数字类型）
const getMenuIdFromActiveTab = (): number | null => {
  if (activeTab.value === null || activeTab.value === undefined || activeTab.value === '') {
    return null;
  }
  const menuId = typeof activeTab.value === 'string' 
    ? parseInt(activeTab.value, 10) 
    : Number(activeTab.value);
  return isNaN(menuId) ? null : menuId;
};

// 从数据库加载tab信息
const loadTabs = async () => {
  loading.value = true;
  try {
    const tabItems = await fetchTabsByParentId(PARENT_MENU_ID);
    if (tabItems.length > 0) {
      tabs.value = tabItems;
      // 设置默认激活的tab（使用菜单ID的字符串形式，与 el-tabs 的 name 匹配）
      if (tabItems[0]?.id) {
        activeTab.value = String(tabItems[0].id);
      }
    } else {
      console.warn('未找到tabs数据');
      tabs.value = [];
    }
  } catch (error) {
    console.error('加载tab失败:', error);
    tabs.value = [];
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  loadTabs();
});
</script>

<style scoped>
.basic-data-view {
  padding: 20px;
  margin: 0 auto;
}

/* hero-content 样式已移至全局样式文件 @/styles/hero-content.css */

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  color: #fff;
  width: 100%;
  max-width: 100%;
}

.banner-text {
  flex: 1;
  text-align: center;
}

.banner-icon {
  font-size: 2.5rem;
  opacity: 0.8;
  transition: all 0.3s ease;
}

.banner-icon-left {
  order: 1;
}

.banner-icon-right {
  order: 3;
}

.banner-title:hover .banner-icon {
  opacity: 1;
  transform: scale(1.1);
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

/* Tab容器 - 独立显示 */
.tabs-container {
  margin-top: 24px;
  margin-bottom: 0;
}

.content-card {
  margin-top: -1px;
  border-top: 1px solid #e4e7ed;
  border-left: 1px solid #e4e7ed;
  border-right: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
  border-radius: 0 0 8px 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

/* 独立的Tab样式 */
.standalone-tabs {
  background: #ffffff;
  border-radius: 8px 8px 0 0;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  padding: 20px 20px 0 20px;
  border: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.tab-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}


:deep(.data-table-view) {
  padding: 0;
}
</style>
