<template>
  <!--
    BasicDataView - 股票基本数据视图
    
    用途：展示和管理股票基本数据表，通过Tab切换不同的数据表
    数据来源：从数据库动态加载菜单配置，每个Tab对应一个数据表
  -->
  <div class="basic-data-view">
    <!-- 顶部横幅：显示页面标题和说明 -->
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

    <!-- Tab导航栏 - 独立显示，动态加载数据表 -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" v-loading="loading" class="standalone-tabs">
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

    <!-- 内容区域：根据选中的Tab显示对应的数据表 -->
    <el-card shadow="hover" class="content-card">
      <DataTableView 
        v-if="activeTab !== null && activeTab !== undefined && activeTab !== ''" 
        :menu-id="getMenuIdFromActiveTab()" 
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * BasicDataView 股票基本数据视图组件
 *
 * 功能说明：
 * 本组件用于展示和管理股票基本数据表。通过Tab导航栏切换不同的数据表视图，
 * 每个Tab对应数据库中的一个菜单配置项（MenuItem）。
 *
 * 核心功能：
 * 1. 动态加载Tab：从数据库获取父菜单ID为66的所有子菜单作为Tab
 * 2. 数据表展示：通过DataTableView组件展示选中Tab对应的数据表
 * 3. 默认选中：加载完成后默认选中第一个Tab
 *
 * 数据流向：
 * 1. 组件挂载时调用loadTabs()获取Tab列表
 * 2. 用户切换Tab时更新activeTab
 * 3. DataTableView根据menuId加载对应的数据表
 *
 * 使用场景：
 * - 股票列表查看
 * - 股票基本信息管理
 * - 行情数据浏览
 *
 * 依赖组件：
 * - DataTableView: 通用数据表展示组件
 * - Element Plus: Tabs、Card、Loading等UI组件
 */

import { ref, onMounted } from 'vue';
import DataTableView from '@/views/DataTableView.vue';
import { fetchTabsByParentId } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

/**
 * 父菜单ID常量
 * 股票基本数据模块的父菜单ID为66，所有相关的数据表都作为该菜单的子项
 */
const PARENT_MENU_ID = 66;

/**
 * 响应式数据：当前激活的Tab
 * 存储当前选中的菜单ID（字符串形式，与el-tabs的name属性匹配）
 */
const activeTab = ref<string | number | null>(null);

/**
 * 响应式数据：Tab列表
 * 存储从数据库加载的所有菜单项，每个菜单项对应一个数据表Tab
 */
const tabs = ref<MenuItem[]>([]);

/**
 * 响应式数据：加载状态
 * 控制Tab加载时的loading动画显示
 */
const loading = ref(false);

/**
 * 从activeTab获取menuId
 *
 * 转换逻辑：
 * - 如果activeTab为null/undefined/空字符串，返回null
 * - 如果是字符串类型，使用parseInt转换为数字
 * - 如果是数字类型，直接使用Number转换
 * - 如果转换结果为NaN，返回null
 *
 * @returns {number | null} 菜单ID或null
 */
const getMenuIdFromActiveTab = (): number | null => {
  if (activeTab.value === null || activeTab.value === undefined || activeTab.value === '') {
    return null;
  }
  const menuId = typeof activeTab.value === 'string' 
    ? parseInt(activeTab.value, 10) 
    : Number(activeTab.value);
  return isNaN(menuId) ? null : menuId;
};

/**
 * 加载Tab列表
 *
 * 实现逻辑：
 * 1. 设置loading状态为true
 * 2. 调用fetchTabsByParentId获取父菜单ID为66的所有子菜单
 * 3. 如果获取成功，更新tabs列表并默认选中第一个Tab
 * 4. 如果获取失败或为空，输出警告信息
 * 5. 无论成功失败，最后设置loading状态为false
 *
 * @async
 */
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

/**
 * 组件挂载生命周期钩子
 * 组件挂载完成后立即加载Tab列表
 */
onMounted(() => {
  loadTabs();
});
</script>

<style scoped>
/**
 * BasicDataView 样式
 * 
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 中间为Tab导航栏
 * - 底部为数据表内容区域
 * - 支持响应式设计
 */

/* 主容器 */
.basic-data-view {
  padding: 20px;
  margin: 0 auto;
}

/* hero-content 样式已移至全局样式文件 @/styles/hero-content.css */

/* 标题样式 */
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

/* 标题文字居中 */
.banner-text {
  flex: 1;
  text-align: center;
}

/* 图标样式 */
.banner-icon {
  font-size: 2.5rem;
  opacity: 0.8;
  transition: all 0.3s ease;
}

/* 左侧图标 */
.banner-icon-left {
  order: 1;
}

/* 右侧图标 */
.banner-icon-right {
  order: 3;
}

/* 标题悬停时图标效果 */
.banner-title:hover .banner-icon {
  opacity: 1;
  transform: scale(1.1);
}

/* 副标题样式 */
.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

/* Tab容器 - 独立显示 */
.tabs-container {
  margin-top: 24px;
  margin-bottom: 0;
}

/* 内容卡片样式 */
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

/* Tab标签样式 */
.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

/* Tab图标样式 */
.tab-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}

/* 数据表视图样式覆盖 */
:deep(.data-table-view) {
  padding: 0;
}
</style>
