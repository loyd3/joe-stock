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
import DataTableView from '@/views/DataTableView.vue';
import { fetchTabsByParentName } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

const activeTab = ref('cn_stock_spot');
const tabs = ref<MenuItem[]>([]);
const loading = ref(false);

// 从数据库加载tab信息
const loadTabs = async () => {
  loading.value = true;
  try {
    const tabItems = await fetchTabsByParentName('股票基本数据');
    if (tabItems.length > 0) {
      tabs.value = tabItems;
      // 设置默认激活的tab
      if (tabItems[0].tableName) {
        activeTab.value = tabItems[0].tableName;
      }
    } else {
      // 如果数据库中没有数据，使用默认的硬编码tab（向后兼容）
      tabs.value = [
        { name: '每日股票数据', tableName: 'cn_stock_spot', icon: 'fa fa-line-chart', order: 0 } as MenuItem,
        { name: '股票资金流向', tableName: 'cn_stock_fund_flow', icon: 'fa fa-money', order: 1 } as MenuItem,
        { name: '股票分红配送', tableName: 'cn_stock_bonus', icon: 'fa fa-gift', order: 2 } as MenuItem,
        { name: '股票龙虎榜', tableName: 'cn_stock_top', icon: 'fa fa-trophy', order: 3 } as MenuItem,
        { name: '股票大宗交易', tableName: 'cn_stock_blocktrade', icon: 'fa fa-exchange', order: 4 } as MenuItem,
        { name: '行业资金流向', tableName: 'cn_stock_fund_flow_industry', icon: 'fa fa-industry', order: 5 } as MenuItem,
        { name: '概念资金流向', tableName: 'cn_stock_fund_flow_concept', icon: 'fa fa-lightbulb-o', order: 6 } as MenuItem,
        { name: '每日ETF数据', tableName: 'cn_etf_spot', icon: 'fa fa-bar-chart', order: 7 } as MenuItem,
      ];
    }
  } catch (error) {
    console.error('加载tab失败:', error);
    // 使用默认tab
    tabs.value = [
      { name: '每日股票数据', tableName: 'cn_stock_spot', icon: 'fa fa-line-chart', order: 0 } as MenuItem,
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
