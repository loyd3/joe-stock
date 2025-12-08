<template>
  <div class="indicator-data-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-list banner-icon"></i>
          股票指标数据
        </h1>
        <p class="banner-subtitle">
          查看和分析股票技术指标数据
        </p>
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs" v-loading="loading">
        <el-tab-pane 
          v-for="tab in tabs" 
          :key="tab.tableName || tab.id" 
          :name="tab.tableName || ''"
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
      <DataTableView :table-name="activeTab" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import IndicatorsView from '@/views/IndicatorsView.vue';
import DataTableView from '@/views/DataTableView.vue';
import { fetchTabsByParentName } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

const activeTab = ref('cn_stock_indicators');
const tabs = ref<MenuItem[]>([]);
const loading = ref(false);

// 从数据库加载tab信息
const loadTabs = async () => {
  loading.value = true;
  try {
    const tabItems = await fetchTabsByParentName('股票指标数据');
    if (tabItems.length > 0) {
      tabs.value = tabItems;
      if (tabItems[0].tableName) {
        activeTab.value = tabItems[0].tableName;
      }
    } else {
      // 向后兼容：使用默认tab
      tabs.value = [
        { name: '股票指标数据', tableName: 'cn_stock_indicators', icon: 'fa fa-database', order: 0 } as MenuItem,
        { name: '股票指标买入', tableName: 'cn_stock_indicators_buy', icon: 'fa fa-arrow-up', order: 1 } as MenuItem,
        { name: '股票指标卖出', tableName: 'cn_stock_indicators_sell', icon: 'fa fa-arrow-down', order: 2 } as MenuItem,
      ];
    }
  } catch (error) {
    console.error('加载tab失败:', error);
    tabs.value = [
      { name: '股票指标数据', tableName: 'cn_stock_indicators', icon: 'fa fa-database', order: 0 } as MenuItem,
    ];
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  loadTabs();
});
</script>

<style scoped>
.indicator-data-view {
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
  justify-content: center;
  gap: 16px;
  color:#fff;
}

.banner-icon {
  font-size: 2.5rem;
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

:deep(.indicators-view) {
  padding: 0;
}

:deep(.data-table-view) {
  padding: 0;
}
</style>
