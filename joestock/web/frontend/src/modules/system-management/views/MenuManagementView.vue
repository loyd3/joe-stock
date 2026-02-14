<template>
  <!--
    MenuManagementView - 菜单管理视图
    
    用途：管理系统侧边栏菜单的层级结构、显示状态、排序和链接
    功能：支持三级菜单结构（主页面/次页面/Tab），可拖拽排序、启用/禁用、编辑菜单属性
  -->
  <div class="menu-management">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title"><i class="fa fa-list banner-icon"></i> 菜单管理</h1>
        <p class="banner-subtitle">管理右侧边栏的菜单显示、排序、名称和链接</p>
      </div>
    </el-card>

    <el-card class="content-card" shadow="hover">
      <div class="card-header">
        <div>
          <el-button type="primary" class="add-btn" @click="addMenu">
            <i class="fa fa-plus"></i> 新增菜单
          </el-button>
        </div>
        <div>
          <el-button type="success" :loading="saving" class="save-all-btn" @click="saveAll">
            <i class="fa fa-save"></i> 保存所有
          </el-button>
        </div>
      </div>

      <!-- 树形菜单结构 -->
      <el-tree
        ref="treeRef"
        :data="treeData"
        :props="treeProps"
        :default-expand-all="true"
        :expand-on-click-node="false"
        :highlight-current="true"
        node-key="id"
        class="menu-tree"
        :indent="24"
        :default-expanded-keys="expandedKeys"
      >
        <template #default="{ node, data }">
          <div class="tree-node-content" :class="`level-${node.level}`">
            <!-- 菜单名称和图标 -->
            <div class="node-info">
              <i v-if="data.icon" :class="['menu-icon', data.icon]"></i>
              <span class="menu-name">{{ typeof data.name === 'string' ? data.name : '-' }}</span>
              <!-- <el-tag 
                :type="node.level === 1 ? 'primary' : node.level === 2 ? 'success' : 'info'" 
                size="small" 
                style="margin-left: 8px"
              >
                {{ node.level === 1 ? '主页面' : node.level === 2 ? '次页面' : 'Tab' }}
              </el-tag> -->
              <!-- <span class="menu-type" v-if="data.tableName" style="margin-left: 8px; color: #909399; font-size: 12px;">
                ({{ data.tableName }})
              </span> -->
              <span class="menu-order" style="margin-left: 8px; color: #c0c4cc; font-size: 11px;">
                排序: {{ data.order || 0 }}
              </span>
            </div>
            
            <!-- 操作按钮 -->
            <div class="node-actions">
              <!-- 显示开关 -->
              <el-switch 
                v-model="data.isEnabled" 
                active-text="" 
                inactive-text="" 
                class="switch-btn"
                @change="handleEnableChange(data)"
              />
              
              <!-- 编辑按钮（所有节点都可以编辑） -->
              <el-button 
                type="primary" 
                size="small" 
                class="action-btn"
                @click.prevent.stop="editMenu(data, node)"
              >
                <i class="fa fa-edit"></i> 编辑
              </el-button>
              
              <!-- 新增子菜单按钮（一级和二级菜单可以添加子菜单） -->
              <el-button 
                v-if="node.level <= 2" 
                type="success" 
                size="small"
                class="action-btn"
                @click.prevent.stop="addSubMenu(data, node)"
              >
                <i class="fa fa-plus"></i> {{ node.level === 1 ? '次页面' : 'Tab' }}
              </el-button>
              
              <!-- 删除按钮（所有节点都可以删除） -->
              <el-button 
                type="danger" 
                size="small" 
                class="action-btn"
                @click.prevent.stop="removeMenu(data, node)"
              >
                <i class="fa fa-trash"></i> 删除
              </el-button>
            </div>
          </div>
        </template>
      </el-tree>

      <!-- 菜单编辑对话框 -->
      <el-dialog
        v-model="dialogVisible"
        :title="getDialogTitle()"
        width="600px"
        :modal-append-to-body="true"
        :append-to-body="true"
      >
        <el-form ref="formRef" :model="editingMenu" :rules="menuRules" label-width="120px">
          <!-- 菜单层级显示 -->
          <el-form-item label="菜单层级">
            <el-tag :type="getLevelTagType()">{{ getLevelLabel() }}</el-tag>
          </el-form-item>
          
          <!-- 父菜单选择（仅对二级和三级菜单显示） -->
          <el-form-item 
            v-if="editingMenu.parentId !== null || editingMenu.parentId === undefined" 
            label="父菜单"
            prop="parentId"
          >
            <el-select 
              v-model="editingMenu.parentId" 
              placeholder="选择父菜单（留空表示顶级菜单）"
              clearable
              filterable
              popper-class="menu-parent-select-popper"
              style="width: 100%"
            >
              <el-option
                v-for="menu in availableParents"
                :key="menu.id"
                :label="getMenuLabel(menu)"
                :value="Number(menu.id)"
              />
            </el-select>
            <div class="form-item-tip">留空表示创建顶级菜单（主页面）</div>
          </el-form-item>
          
          <!-- 类型（仅对一级菜单显示，二级和三级继承父菜单） -->
          <el-form-item 
            v-if="!editingMenu.parentId" 
            label="类型"
            prop="type"
          >
            <el-select v-model="editingMenu.type" placeholder="选择菜单类型" style="width: 100%">
              <el-option label="主页面" value="主页面" />
              <el-option label="其他" value="其他" />
            </el-select>
            <div class="form-item-tip">一级菜单（主页面）的类型</div>
          </el-form-item>
          
          <el-form-item label="名称" prop="name">
            <el-input v-model="editingMenu.name" placeholder="菜单名称" />
          </el-form-item>
          
          <!-- SPA路径（仅对二级菜单显示，三级菜单不需要） -->
          <el-form-item 
            v-if="getMenuLevel() !== 3" 
            label="SPA路径"
          >
            <el-input v-model="editingMenu.spaPath" placeholder="如 /stock-data/basic" />
            <div class="form-item-tip">前端路由路径，三级菜单（Tab）不需要此字段</div>
          </el-form-item>
          
          <!-- 外部链接（可选） -->
          <el-form-item label="外部链接">
            <el-input v-model="editingMenu.url" placeholder="外部链接（可选）" />
          </el-form-item>
          
          <!-- 图标 -->
          <el-form-item label="图标">
            <el-input v-model="editingMenu.icon" placeholder="fa fa-..." />
            <div class="form-item-tip">FontAwesome 图标类名</div>
          </el-form-item>
          
          <!-- 表名（仅对三级菜单显示） -->
          <el-form-item 
            v-if="getMenuLevel() === 3" 
            label="表名"
            prop="tableName"
          >
            <el-input v-model="editingMenu.tableName" placeholder="数据库表名，如 cn_stock_spot" />
            <div class="form-item-tip">三级菜单（Tab）必须关联数据库表</div>
          </el-form-item>
          
          
          <!-- 排序方式（仅对三级菜单显示） -->
          <el-form-item 
            v-if="getMenuLevel() === 3" 
            label="排序方式"
          >
            <el-input v-model="editingMenu.orderBy" placeholder="如: `cdatetime` DESC" />
            <div class="form-item-tip">ORDER BY 子句，引用排序字段中的别名</div>
          </el-form-item>
          
          <!-- 排序 -->
          <el-form-item label="排序">
            <el-input-number v-model="editingMenu.order" :min="0" :max="999" />
            <div class="form-item-tip">同级菜单的显示顺序，数字越小越靠前</div>
          </el-form-item>
          
          <!-- 显示 -->
          <el-form-item label="显示">
            <el-switch v-model="editingMenu.isEnabled" active-text="显示" inactive-text="隐藏" />
          </el-form-item>
          
          <!-- 实时数据（仅对三级菜单显示） -->
          <el-form-item 
            v-if="getMenuLevel() === 3" 
            label="实时数据"
          >
            <el-switch v-model="editingMenu.isRealtime" active-text="是" inactive-text="否" />
            <div class="form-item-tip">是否实时更新数据</div>
          </el-form-item>
        </el-form>
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="savingDialog" @click="saveMenu">
              保存
            </el-button>
          </span>
        </template>
      </el-dialog>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * MenuManagementView 菜单管理视图组件
 *
 * 功能说明：
 * 本组件用于管理系统侧边栏菜单的层级结构、显示状态、排序和链接配置。
 * 支持三级菜单结构：一级菜单（主页面）、二级菜单（次页面）、三级菜单（Tab）。
 *
 * 核心功能：
 * 1. 树形菜单展示：使用Element Plus的Tree组件展示层级结构
 * 2. 菜单层级管理：
 *    - 一级菜单（主页面）：顶级菜单，可包含二级菜单
 *    - 二级菜单（次页面）：次顶级菜单，可包含三级菜单
 *    - 三级菜单（Tab）：叶子节点，关联数据库表
 * 3. 菜单编辑：支持新增、编辑、删除菜单
 * 4. 启用/禁用：通过Switch开关控制菜单显示状态
 * 5. 排序管理：通过order字段控制同级菜单的显示顺序
 * 6. 批量保存：支持一次性保存所有修改
 *
 * 数据流向：
 * 1. 组件挂载时调用load()从后端API获取菜单树形数据
 * 2. 用户对菜单进行增删改操作，修改treeData和rows数据
 * 3. 点击"保存所有"将修改后的数据批量提交到后端
 * 4. 保存成功后刷新菜单缓存
 *
 * 菜单字段说明：
 * - id: 菜单唯一标识
 * - name: 菜单显示名称
 * - type: 菜单类型（主页面/其他）
 * - parentId: 父菜单ID，null表示顶级菜单
 * - spaPath: 前端路由路径
 * - url: 外部链接（可选）
 * - icon: FontAwesome图标类名
 * - tableName: 关联的数据库表名（仅三级菜单）
 * - order: 排序序号，数字越小越靠前
 * - isEnabled: 是否启用（1启用，0禁用）
 * - isRealtime: 是否实时数据（1是，0否）
 * - orderBy: ORDER BY子句（仅三级菜单）
 *
 * 依赖API：
 * - GET /api/menu: 获取菜单树形数据
 * - POST /api/menu/create: 创建新菜单
 * - PUT /api/menu/:id: 更新菜单
 * - DELETE /api/menu/:id: 删除菜单
 * - invalidateMenuCache: 刷新菜单缓存
 */

import { ref, onMounted, computed } from 'vue';
import http from '@/api/http';
import { invalidateMenuCache } from '@/api/modules/dashboard';
import { ElMessage, ElMessageBox, FormInstance } from 'element-plus';

const rows = ref<any[]>([]);
const treeData = ref<any[]>([]);
const expandedKeys = ref<string[]>([]);
const saving = ref(false);
const savingDialog = ref(false);
const loading = ref(false);
const dialogVisible = ref(false);
const treeRef = ref<any>(null);
const formRef = ref<FormInstance | null>(null);

// 菜单类型定义
interface MenuItem {
  id: number | null;
  type: string;
  name: string;
  url: string | null;
  spaPath: string | null;
  icon: string | null;
  order: number;
  isEnabled: number;
  isRealtime: number;
  orderBy?: string | null;
  tableName: string | null;
  parentId: number | null;
  is_new?: boolean;
  is_edited?: boolean;
  children?: MenuItem[];
  is_parent?: boolean;
}

// 编辑菜单表单数据
const editingMenu = ref<MenuItem>({
  id: null,
  type: '主页面',
  name: '',
  url: null,
  spaPath: null,
  icon: null,
  order: 0,
  isEnabled: 1,
  isRealtime: 0,
  orderBy: null,
  tableName: null,
  parentId: null
});

// 表单验证规则
const menuRules = {
  name: [
    { required: true, message: '请输入菜单名称', trigger: 'blur' },
    { min: 1, max: 50, message: '菜单名称长度在 1 到 50 个字符', trigger: 'blur' }
  ]
};

// 树形组件配置
const treeProps = {
  children: 'children',
  label: 'name'
};

// 扁平化树形数据为数组（用于编辑等操作）
const flattenTree = (nodes: any[], result: any[] = []): any[] => {
  nodes.forEach(node => {
    result.push(node);
    if (node.children && node.children.length > 0) {
      flattenTree(node.children, result);
    }
  });
  return result;
};

// 加载菜单数据
const load = async () => {
  loading.value = true;
  try {
    const res: any = await http.get('/api/menu');
    // 注意：HTTP响应拦截器已经将响应转换为response.data
    // 所以API响应的{ status: 'success', data: [...] }结构现在直接存储在res变量中
    if (res && res.status === 'success' && Array.isArray(res.data)) {
      
      // API已经返回了树形结构，直接使用
      // 但需要处理一些字段名统一和添加辅助字段
      const processNode = (node: any): any => {
        const processed = {
          ...node,
          name: typeof node?.name === 'string' ? node.name : '',
          type: typeof node?.type === 'string' ? node.type : '其他',
          is_edited: false,
          is_new: false,
          // 统一字段名
          parentId: node.parentId !== undefined ? node.parentId : (node.parent_id !== undefined ? node.parent_id : null),
          spaPath: node.spaPath || node.spa_path || null,
          tableName: node.tableName || node.table_name || null,
          isEnabled: node.isEnabled !== undefined ? node.isEnabled : (node.is_enabled !== undefined ? node.is_enabled : 1),
          isRealtime: node.isRealtime !== undefined ? node.isRealtime : (node.is_realtime !== undefined ? node.is_realtime : 0)
        };
        
        // 递归处理子节点
        if (node.children && Array.isArray(node.children) && node.children.length > 0) {
          processed.children = node.children.map(processNode);
        } else {
          processed.children = [];
        }
        
        return processed;
      };
      
      // 处理所有根节点
      treeData.value = res.data.map(processNode);
      
      // 扁平化数据用于编辑等操作
      rows.value = flattenTree(treeData.value);
      
      // 收集所有需要展开的节点ID
      expandedKeys.value = [];
      const collectExpandedKeys = (nodes: any[]) => {
        nodes.forEach(node => {
          if (node.children && node.children.length > 0) {
            expandedKeys.value.push(String(node.id));
            collectExpandedKeys(node.children);
          }
        });
      };
      collectExpandedKeys(treeData.value);
      
    } else {
      rows.value = [];
      treeData.value = [];
      ElMessage.warning('未获取到菜单数据');
    }
  } catch (e) {
    console.error('加载菜单失败:', e);
    rows.value = [];
    treeData.value = [];
    ElMessage.error('读取菜单失败，请稍后重试');
  } finally {
    loading.value = false;
  }
};

// 注意：buildTreeData 函数已不再需要，因为API已经返回了树形结构
// 保留此函数以防需要从扁平数据重新构建树形结构
const buildTreeData = () => {
  // API已经返回树形结构，不需要重新构建
  // 如果需要从扁平数据构建，可以使用以下逻辑
  console.warn('buildTreeData 被调用，但API已经返回了树形结构，应该直接使用');
};

// 获取菜单层级（1=主页面，2=次页面，3=Tab）
const getMenuLevel = (menu?: any): number => {
  const targetMenu = menu || editingMenu.value;
  if (!targetMenu || !targetMenu.parentId) {
    return 1; // 一级菜单：主页面
  }
  // 查找父菜单
  const parent = rows.value.find((m: any) => m.id === targetMenu.parentId);
  if (!parent || !parent.parentId) {
    return 2; // 二级菜单：次页面
  }
  return 3; // 三级菜单：Tab
};

// 获取菜单层级标签
const getLevelLabel = (): string => {
  const level = getMenuLevel();
  if (level === 1) return '一级菜单（主页面）';
  if (level === 2) return '二级菜单（次页面）';
  return '三级菜单（Tab）';
};

// 获取菜单层级标签类型
const getLevelTagType = (): string => {
  const level = getMenuLevel();
  if (level === 1) return 'primary';
  if (level === 2) return 'success';
  return 'info';
};

// 获取对话框标题
const getDialogTitle = (): string => {
  const level = getMenuLevel();
  const action = editingMenu.value.id ? '编辑' : '新增';
  if (level === 1) return `${action}主页面`;
  if (level === 2) return `${action}次页面`;
  return `${action}Tab`;
};

// 获取可用父菜单列表（用于下拉选择）
const availableParents = computed(() => {
  const level = getMenuLevel();
  if (level === 1) return [];
  let list: any[] = [];
  if (level === 2) {
    list = rows.value.filter((m: any) => !m.parentId && m.id != null);
  } else {
    // 三级菜单的父菜单：所有二级菜单（其父为顶级菜单）
    list = rows.value.filter((m: any) => {
      if (!m.parentId || !m.id) return false;
      const parent = rows.value.find((p: any) => Number(p?.id) === Number(m.parentId));
      return parent && !parent.parentId;
    });
  }
  // 确保当前选中的父菜单在列表中（避免因过滤导致选中项不显示）
  const pid = editingMenu.value.parentId;
  if (pid != null && list.every((m: any) => Number(m?.id) !== Number(pid))) {
    const currentParent = rows.value.find((p: any) => Number(p?.id) === Number(pid));
    if (currentParent) list = [currentParent, ...list];
  }
  return list;
});

// 安全转为字符串，避免 [object Object]
const safeStr = (val: unknown): string => {
  if (val == null) return '';
  if (typeof val === 'string') return val;
  if (typeof val === 'number' || typeof val === 'boolean') return String(val);
  return '';
};

// 获取菜单显示标签（用于下拉选择）
const getMenuLabel = (menu: any): string => {
  const name = safeStr(menu?.name);
  const type = safeStr(menu?.type) || '其他';
  return name ? `${name} (${type})` : `ID: ${menu?.id ?? ''}`;
};

// 打开菜单编辑对话框
const openEditDialog = (menu?: any, node?: any, parentMenu?: any) => {
  if (menu) {
    // 编辑现有菜单
    const rawParentId = menu.parentId ?? menu.parent_id ?? null;
    editingMenu.value = { 
      ...menu,
      // 确保 parentId 为 number 以匹配 el-select 的 value 类型，避免选中不显示
      parentId: rawParentId != null ? Number(rawParentId) : null,
      spaPath: menu.spaPath || menu.spa_path || null,
      tableName: menu.tableName || menu.table_name || null,
      isEnabled: menu.isEnabled !== undefined ? menu.isEnabled : (menu.is_enabled !== undefined ? menu.is_enabled : 1),
      isRealtime: menu.isRealtime !== undefined ? menu.isRealtime : (menu.is_realtime !== undefined ? menu.is_realtime : 0)
    };
  } else {
    // 新增菜单
    const level = parentMenu ? (getMenuLevel(parentMenu) + 1) : 1;
    const rawPid = parentMenu ? (parentMenu.id ?? parentMenu.parentId) : null;
    editingMenu.value = {
      id: null,
      type: parentMenu ? parentMenu.type : '主页面',
      name: '',
      url: null,
      spaPath: null,
      icon: null,
      order: 0,
      isEnabled: 1,
      isRealtime: 0,
      orderBy: null,
      tableName: null,
      parentId: rawPid != null ? Number(rawPid) : null
    };
  }
  dialogVisible.value = true;
};

// 新增菜单
const addMenu = () => {
  openEditDialog();
};

// 新增子菜单
const addSubMenu = (parentMenu: any, node?: any) => {
  openEditDialog(undefined, node, parentMenu);
};

// 编辑菜单（支持所有层级）
const editMenu = (menu: any, node?: any) => {
  openEditDialog(menu, node);
};

// 处理启用/禁用状态变化
const handleEnableChange = async (menu: any) => {
  try {
    const payload: any = {
      is_enabled: menu.isEnabled ? 1 : 0
    };
    const res: any = await http.put(`/api/menu/${menu.id}`, payload);
    if (res && (res.status === 'success' || res.status === 200)) {
      ElMessage.success(menu.isEnabled ? '菜单已启用' : '菜单已禁用');
      invalidateMenuCache();
    } else {
      // 恢复原状态
      menu.isEnabled = !menu.isEnabled;
      ElMessage.error(res?.message || '操作失败');
    }
  } catch (e) {
    // 恢复原状态
    menu.isEnabled = !menu.isEnabled;
    console.error('更新菜单状态失败:', e);
    ElMessage.error('操作失败，请检查网络连接');
  }
};

// 保存菜单
const saveMenu = async () => {
  // 表单验证
  if (!formRef.value) return;
  await formRef.value.validate(async (valid) => {
    if (!valid) return;
    
    // 根据菜单层级进行额外验证
    const level = getMenuLevel();
    if (level === 3) {
      // 三级菜单（Tab）必须有关联的表名
      if (!editingMenu.value.tableName || !editingMenu.value.tableName.trim()) {
        ElMessage.error('三级菜单（Tab）必须填写表名');
        return;
      }
    }
    
    savingDialog.value = true;
    try {
      const payload: any = {
        type: editingMenu.value.type || (level === 1 ? '主页面' : '其他'),
        name: (editingMenu.value.name || '').trim(),
        url: editingMenu.value.url ? editingMenu.value.url.trim() : null,
        spa_path: editingMenu.value.spaPath ? editingMenu.value.spaPath.trim() : null,
        icon: editingMenu.value.icon ? editingMenu.value.icon.trim() : null,
        order: editingMenu.value.order || 0,
        is_enabled: editingMenu.value.isEnabled ? 1 : 0,
        is_realtime: editingMenu.value.isRealtime ? 1 : 0,
        order_by: editingMenu.value.orderBy || null,
        table_name: editingMenu.value.tableName || null,
        parent_id: editingMenu.value.parentId || null
      };

      let res: any;
      if (editingMenu.value.id) {
        // 更新现有菜单
        res = await http.put(`/api/menu/${editingMenu.value.id}`, payload);
      } else {
        // 创建新菜单
        res = await http.post('/api/menu/create', payload);
      }
      
      // 注意：HTTP响应拦截器已经将响应转换为response.data
      if (res && (res.status === 'success' || res.status === 200)) {
        dialogVisible.value = false;
        ElMessage.success(editingMenu.value.id ? '菜单更新成功' : '菜单创建成功');
        invalidateMenuCache();
        await load(); // 重新加载数据
      } else {
        ElMessage.error(res?.message || '保存失败');
      }
    } catch (e) {
      console.error('保存菜单失败:', e);
      ElMessage.error('保存失败，请检查网络连接');
    } finally {
      savingDialog.value = false;
    }
  });
};

// 删除菜单（支持所有层级）
const removeMenu = async (menu: any, node: any) => {
  // 检查是否有子菜单
  const hasChildren = node.childNodes && node.childNodes.length > 0;
  let confirmMessage = `确定要删除菜单「${menu.name}」吗？`;
  if (hasChildren) {
    confirmMessage += `\n警告：该菜单下有 ${node.childNodes.length} 个子菜单，删除后子菜单也将被删除！`;
  }
  
  try {
    await ElMessageBox.confirm(
      confirmMessage,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false
      }
    );
    
    if (menu && menu.id) {
      try {
        const res: any = await http.delete(`/api/menu/${menu.id}`);
        // 注意：HTTP响应拦截器已经将响应转换为response.data
        if (res && (res.status === 'success' || res.status === 200)) {
          ElMessage.success('菜单已删除');
          invalidateMenuCache();
          await load(); // 重新加载数据
        } else {
          ElMessage.error(res?.message || '删除失败');
        }
      } catch (e) {
        console.error('删除菜单失败:', e);
        ElMessage.error('删除失败，请检查网络连接');
      }
    }
  } catch {
    // 用户取消删除
  }
};

// 保存所有菜单
const saveAll = async () => {
  // 验证所有必填字段
  const invalidRows = rows.value.filter(row => !row.name || row.name.trim() === '');
  if (invalidRows.length > 0) {
    ElMessage.error('请填写所有菜单的名称');
    return;
  }
  
  saving.value = true;
  try {
    const savedItems = [];
    
    for (const r of rows.value) {
      const payload = {
        type: r.type || '其他',
        name: r.name.trim(),
        url: r.url ? r.url.trim() : null,
        spaPath: r.spaPath ? r.spaPath.trim() : null,
        icon: r.icon ? r.icon.trim() : null,
        order: r.order || 0,
        isEnabled: r.isEnabled ? 1 : 0,
        isRealtime: r.isRealtime ? 1 : 0,
        orderBy: r.orderBy || null,
        tableName: r.tableName || null
      } as any;

      let res;
      if (r.id) {
        res = await http.put(`/api/menu/${r.id}`, payload);
      } else {
        res = await http.post('/api/menu/create', payload);
      }
      
      if (res && res.data && res.data.status === 'success') {
        savedItems.push(res.data.data || res.data);
      } else {
        throw new Error(res?.data?.message || '保存失败');
      }
    }
    
    ElMessage.success('所有菜单已保存成功');
    invalidateMenuCache();
    await load();
  } catch (e: any) {
    console.error('批量保存失败:', e);
    ElMessage.error(e.message || '保存失败，请稍后重试');
  } finally {
    saving.value = false;
  }
};

// 页面加载时初始化数据
onMounted(() => {
  load();
});
</script>

<style scoped>
/**
 * MenuManagementView 样式
 * 
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 中间为操作按钮栏和树形菜单区域
 * - 底部为菜单编辑对话框
 * - 支持响应式设计，适配移动端
 * 
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 树形菜单样式：不同层级节点的视觉区分
 * 3. 按钮样式：操作按钮的颜色和状态
 * 4. 对话框样式：编辑表单的布局和提示
 * 5. 响应式样式：移动端适配
 */

.menu-management {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.hero-banner {
  margin-bottom: 24px;
  border-radius: 8px;
  overflow: hidden;
}

.hero-content {
  padding: 32px 24px;
  text-align: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.banner-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 12px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.banner-icon {
  font-size: 32px;
}

.banner-subtitle {
  font-size: 16px;
  margin: 0;
  opacity: 0.9;
  font-weight: 400;
}

.content-card {
  border-radius: 8px;
  padding: 24px;
  background-color: white;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}

.add-btn,
.save-all-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-weight: 500;
}

.add-btn {
  background-color: #409eff;
  border-color: #409eff;
}

.add-btn:hover {
  background-color: #66b1ff;
  border-color: #66b1ff;
}

.save-all-btn {
  background-color: #67c23a;
  border-color: #67c23a;
}

.save-all-btn:hover {
  background-color: #85ce61;
  border-color: #85ce61;
}

/* 树形菜单样式 */
.menu-tree {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background-color: #ffffff;
  padding: 16px;
  min-height: 400px;
}

/* Element Plus 树组件样式覆盖 */
:deep(.el-tree-node) {
  margin-bottom: 4px;
}

:deep(.el-tree-node__content) {
  height: auto;
  min-height: 44px;
  padding: 0;
  margin-bottom: 2px;
}

:deep(.el-tree-node__expand-icon) {
  padding: 8px;
  color: #606266;
  font-size: 14px;
}

:deep(.el-tree-node__expand-icon.is-leaf) {
  color: transparent;
  cursor: default;
}

:deep(.el-tree-node__expand-icon:hover) {
  color: #409eff;
}

.tree-node-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  min-height: 44px;
  padding: 8px 12px;
  margin: 2px 0;
  border-radius: 4px;
  transition: all 0.2s;
  cursor: default;
  flex: 1;
}

.tree-node-content:hover {
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.node-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 0;
  overflow: hidden;
}

.menu-icon {
  font-size: 16px;
  width: 20px;
  text-align: center;
  color: #409eff;
}

.menu-name {
  font-weight: 500;
  color: #303133;
}

.menu-type {
  font-size: 12px;
  color: #909399;
  font-weight: normal;
}

.node-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  opacity: 0.8;
  transition: opacity 0.2s;
  flex-shrink: 0;
  margin-left: 12px;
}

.tree-node-content:hover .node-actions {
  opacity: 1;
}

.switch-btn {
  margin: 0;
}

.action-btn {
  border-radius: 4px;
  padding: 4px 8px;
  font-size: 12px;
  margin: 0;
}

/* 一级节点样式（主页面） */
:deep(.el-tree-node[data-level="1"]) .tree-node-content,
.tree-node-content.level-1 {
  background-color: #ecf5ff;
  font-weight: 600;
  border-left: 3px solid #409eff;
  padding-left: 12px;
  margin-left: 0;
}

:deep(.el-tree-node[data-level="1"]) .tree-node-content:hover,
.tree-node-content.level-1:hover {
  background-color: #d9ecff;
}

/* 二级节点样式（次页面） */
:deep(.el-tree-node[data-level="2"]) .tree-node-content,
.tree-node-content.level-2 {
  background-color: #f0f9ff;
  border-left: 3px solid #67c23a;
  padding-left: 12px;
  margin-left: 0;
}

:deep(.el-tree-node[data-level="2"]) .tree-node-content:hover,
.tree-node-content.level-2:hover {
  background-color: #e1f3ff;
}

/* 三级节点样式（Tab） */
:deep(.el-tree-node[data-level="3"]) .tree-node-content,
.tree-node-content.level-3 {
  background-color: #fafafa;
  border-left: 3px solid #909399;
  padding-left: 12px;
  margin-left: 0;
}

:deep(.el-tree-node[data-level="3"]) .tree-node-content:hover,
.tree-node-content.level-3:hover {
  background-color: #f5f5f5;
}

/* 按钮样式 */
:deep(.el-button) {
  border-radius: 4px;
  margin-right: 8px;
  padding: 6px 12px;
}

:deep(.el-button:last-child) {
  margin-right: 0;
}

:deep(.el-button--primary) {
  background-color: #409eff;
  border-color: #409eff;
}

:deep(.el-button--primary:hover) {
  background-color: #66b1ff;
  border-color: #66b1ff;
}

:deep(.el-button--success) {
  background-color: #67c23a;
  border-color: #67c23a;
}

:deep(.el-button--success:hover) {
  background-color: #85ce61;
  border-color: #85ce61;
}

:deep(.el-button--danger) {
  background-color: #f56c6c;
  border-color: #f56c6c;
}

:deep(.el-button--danger:hover) {
  background-color: #f78989;
  border-color: #f78989;
}

:deep(.el-button--info) {
  background-color: #909399;
  border-color: #909399;
}

:deep(.el-button--info:hover) {
  background-color: #a6a9ad;
  border-color: #a6a9ad;
}

:deep(.el-button[disabled]) {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 开关样式 */
:deep(.el-switch) {
  margin: 0;
}

/* 对话框样式 */
:deep(.el-dialog__header) {
  background-color: #f5f7fa;
  border-radius: 8px 8px 0 0;
}

:deep(.el-dialog__title) {
  font-weight: 600;
  color: #303133;
}

:deep(.el-form-item__label) {
  font-weight: 500;
  color: #606266;
}

.form-item-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .menu-management {
    padding: 12px;
  }
  
  .hero-content {
    padding: 24px 16px;
  }
  
  .banner-title {
    font-size: 24px;
  }
  
  .content-card {
    padding: 16px;
  }
  
  .card-header {
    flex-direction: column;
    align-items: stretch;
  }
  
  .add-btn,
  .save-all-btn {
    justify-content: center;
  }
  
  /* 树形菜单响应式 */
  .tree-node-content {
    flex-direction: column;
    height: auto;
    align-items: flex-start;
    gap: 8px;
    padding: 8px;
  }
  
  .node-actions {
    width: 100%;
    justify-content: flex-start;
    opacity: 1;
  }
  
  /* 对话框响应式 */
  :deep(.el-dialog) {
    width: 90% !important;
    margin: 20px auto !important;
  }
}
</style>

<!-- 父菜单下拉框样式：popper 渲染在 body 外，需单独 style 块。Element Plus 默认 max-height 274px，此处增大以完整显示所有父菜单 -->
<style>
.menu-parent-select-popper .el-select-dropdown__wrap {
  max-height: 450px !important;
}
</style>
