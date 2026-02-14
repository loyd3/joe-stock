<template>
  <!--
    SystemSettingsView - 系统设置视图
    
    用途：管理系统配置和菜单设置
    功能：配置菜单项、管理系统参数、保存系统配置
  -->
  <div class="system-settings-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-cog banner-icon"></i>
          系统设置
        </h1>
        <p class="banner-subtitle">
          管理系统配置和菜单设置
        </p>
      </div>
    </el-card>

    <!-- 设置标签页 -->
    <el-card shadow="hover" class="settings-card">
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="菜单管理" name="menu">
          <div class="menu-management">
            <!-- 操作栏 -->
            <div class="menu-actions">
              <el-button type="primary" :icon="Plus" @click="handleAddMenu">
                添加菜单
              </el-button>
              <el-button :icon="Refresh" :loading="loading" @click="handleRefresh">
                刷新
              </el-button>
              <el-button type="success" :loading="saving" @click="handleSaveMenu">
                保存配置
              </el-button>
            </div>

            <!-- 菜单列表 -->
            <el-table
              v-loading="loading"
              :data="menuItems"
              stripe
              border
              style="width: 100%"
              row-key="id"
              :default-sort="{ prop: 'order', order: 'ascending' }"
            >
              <el-table-column type="index" label="序号" width="60" />
              
              <el-table-column prop="type" label="类型" width="120" sortable>
                <template #default="{ row }">
                  <el-input
                    v-model="row.type"
                    size="small"
                    placeholder="菜单类型"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="name" label="菜单名称" width="200" sortable>
                <template #default="{ row }">
                  <el-input
                    v-model="row.name"
                    size="small"
                    placeholder="菜单名称"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="icon" label="图标" width="150">
                <template #default="{ row }">
                  <el-input
                    v-model="row.icon"
                    size="small"
                    placeholder="fa fa-icon"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="url" label="URL" min-width="200">
                <template #default="{ row }">
                  <el-input
                    v-model="row.url"
                    size="small"
                    placeholder="菜单URL"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="spa_path" label="SPA路径" width="150">
                <template #default="{ row }">
                  <el-input
                    v-model="row.spa_path"
                    size="small"
                    placeholder="SPA路径"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="order" label="排序" width="100" sortable>
                <template #default="{ row }">
                  <el-input-number
                    v-model="row.order"
                    size="small"
                    :min="0"
                    :max="9999"
                    style="width: 100%"
                  />
                </template>
              </el-table-column>
              
              <el-table-column prop="is_enabled" label="启用" width="80" align="center">
                <template #default="{ row }">
                  <el-switch
                    v-model="row.is_enabled"
                    :active-value="1"
                    :inactive-value="0"
                  />
                </template>
              </el-table-column>
              
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{ row, $index }">
                  <el-button
                    type="danger"
                    size="small"
                    text
                    @click="handleDeleteMenu($index)"
                  >
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <el-empty v-if="!loading && menuItems.length === 0" description="暂无菜单项，请添加菜单" />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * SystemSettingsView 系统设置视图组件
 *
 * 功能说明：
 * 本组件用于管理系统配置和菜单设置，提供可视化的配置界面。
 *
 * 核心功能：
 * 1. 菜单管理：以表格形式展示和编辑菜单配置
 * 2. 菜单项编辑：支持修改菜单类型、名称、图标、URL、SPA路径、排序等
 * 3. 菜单启用/禁用：通过Switch开关控制菜单显示状态
 * 4. 菜单添加：支持添加新的菜单项
 * 5. 菜单删除：支持删除不需要的菜单项
 * 6. 配置保存：将修改后的配置保存到后端
 * 7. 数据验证：保存前验证菜单数据的完整性
 *
 * 数据流向：
 * 1. 组件挂载时调用fetchMenuSettings()获取菜单配置
 * 2. 用户在表格中编辑菜单项数据
 * 3. 点击"保存配置"将修改后的数据提交到后端
 * 4. 保存成功后刷新菜单配置
 *
 * 菜单字段说明：
 * - id: 菜单唯一标识
 * - type: 菜单类型
 * - name: 菜单显示名称
 * - url: 菜单URL
 * - icon: FontAwesome图标类名
 * - table_name: 关联的数据库表名
 * - spa_path: 前端路由路径
 * - order: 排序序号
 * - is_enabled: 是否启用（1启用，0禁用）
 * - is_realtime: 是否实时数据
 * - order_columns: 排序字段
 * - order_by: ORDER BY子句
 *
 * 依赖API：
 * - GET /api/system/settings?action=menu: 获取菜单配置
 * - POST /api/system/settings: 保存菜单配置
 */

import { ref, reactive, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Plus, Refresh } from '@element-plus/icons-vue';
import http from '@/api/http';

interface MenuItem {
  id?: number;
  type: string;
  name: string;
  url: string;
  icon: string;
  table_name?: string | null;
  spa_path?: string | null;
  order: number;
  is_enabled: number;
  is_realtime?: number;
  order_columns?: string | null;
  order_by?: string | null;
}

const loading = ref(false);
const saving = ref(false);
const activeTab = ref('menu');
const menuItems = ref<MenuItem[]>([]);

const fetchMenuSettings = async () => {
  loading.value = true;
  try {
    const response = await http.get('/api/system/settings', {
      params: { action: 'menu' }
    });
    
    if (response && response.status === 'success') {
      menuItems.value = (response.data.menu_items || []).map((item: any) => ({
        ...item,
        is_enabled: item.is_enabled !== undefined ? item.is_enabled : 1
      }));
    } else {
      ElMessage.error(response?.message || '获取菜单配置失败');
      menuItems.value = [];
    }
  } catch (error: any) {
    console.error('获取菜单配置失败:', error);
    // 如果表不存在，使用空数组
    menuItems.value = [];
  } finally {
    loading.value = false;
  }
};

const handleSaveMenu = async () => {
  // 验证数据
  for (const item of menuItems.value) {
    if (!item.type || !item.name) {
      ElMessage.warning('请填写完整的菜单信息（类型和名称必填）');
      return;
    }
  }
  
  saving.value = true;
  try {
    const response = await http.post('/api/system/settings', {
      action: 'menu',
      menu_items: menuItems.value.map(item => ({
        type: item.type,
        name: item.name,
        url: item.url || '',
        icon: item.icon || '',
        table_name: item.table_name || null,
        spa_path: item.spa_path || null,
        order: item.order || 0,
        is_enabled: item.is_enabled !== undefined ? item.is_enabled : 1,
        is_realtime: item.is_realtime || 0,
        order_columns: item.order_columns || null,
        order_by: item.order_by || null
      }))
    });
    
    if (response && response.status === 'success') {
      ElMessage.success('菜单配置保存成功');
      await fetchMenuSettings();
    } else {
      ElMessage.error(response?.message || '保存失败');
    }
  } catch (error: any) {
    console.error('保存菜单配置失败:', error);
    ElMessage.error(error.response?.data?.message || error.message || '保存失败');
  } finally {
    saving.value = false;
  }
};

const handleAddMenu = () => {
  const maxOrder = menuItems.value.length > 0 
    ? Math.max(...menuItems.value.map(item => item.order || 0))
    : 0;
  
  menuItems.value.push({
    type: '其他',
    name: '新菜单',
    url: '',
    icon: 'fa fa-circle',
    spa_path: '',
    order: maxOrder + 1,
    is_enabled: 1,
    is_realtime: 0
  });
};

const handleDeleteMenu = async (index: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个菜单项吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    menuItems.value.splice(index, 1);
    ElMessage.success('已删除');
  } catch {
    // 用户取消
  }
};

const handleRefresh = () => {
  fetchMenuSettings();
};

const handleTabChange = (tabName: string) => {
  if (tabName === 'menu') {
    fetchMenuSettings();
  }
};

onMounted(() => {
  fetchMenuSettings();
});
</script>

<style scoped>
/**
 * SystemSettingsView 样式
 *
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 中间为设置标签页（settings-card）
 * - 标签页内包含菜单管理表格
 * - 支持响应式设计
 *
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 操作栏样式：按钮组的布局和对齐
 * 3. 表格样式：菜单列表的展示和编辑样式
 * 4. 输入框样式：表格内输入框的边框和焦点样式
 * 5. 响应式样式：移动端适配
 */

.system-settings-view {
  padding: 20px;
}

.settings-card {
  margin-top: 24px;
}

.menu-management {
  padding: 20px 0;
}

.menu-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

/* 表格内输入框样式 */
:deep(.el-table .el-input__inner) {
  border: none;
  padding: 0;
  height: auto;
  line-height: 1.5;
}

:deep(.el-table .el-input__wrapper) {
  box-shadow: none;
  padding: 0;
}

:deep(.el-table .el-input:hover .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--el-input-hover-border-color) inset;
}

:deep(.el-table .el-input.is-focus .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--el-input-focus-border-color) inset;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .system-settings-view {
    padding: 12px;
  }
  
  .menu-actions {
    flex-direction: column;
  }
  
  .menu-actions .el-button {
    width: 100%;
  }
}
</style>
