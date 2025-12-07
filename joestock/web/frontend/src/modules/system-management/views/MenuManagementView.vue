<template>
  <div class="menu-management">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title"><i class="fa fa-list banner-icon"></i> 菜单管理</h1>
        <p class="banner-subtitle">管理右侧边栏的菜单显示、排序、名称和链接</p>
      </div>
    </el-card>

    <el-card class="content-card" shadow="hover">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <div>
          <el-button type="primary" @click="addRow">新增菜单</el-button>
        </div>
        <div>
          <el-button type="success" @click="saveAll" :loading="saving">保存</el-button>
        </div>
      </div>

      <el-table :data="rows" style="width:100%" border>
        <el-table-column prop="type" label="类型" width="130">
          <template #default="{ row }">
            <el-input v-model="row.type" placeholder="类型" />
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="200">
          <template #default="{ row }">
            <el-input v-model="row.name" placeholder="菜单名称" />
          </template>
        </el-table-column>
        <el-table-column prop="spa_path" label="SPA 路径">
          <template #default="{ row }">
            <el-input v-model="row.spa_path" placeholder="如 /stock-data/basic 或留空" />
          </template>
        </el-table-column>
        <el-table-column prop="url" label="外链 URL" width="240">
          <template #default="{ row }">
            <el-input v-model="row.url" placeholder="外部链接可选" />
          </template>
        </el-table-column>
        <el-table-column prop="icon" label="图标" width="160">
          <template #default="{ row }">
            <el-input v-model="row.icon" placeholder="fa fa-..." />
          </template>
        </el-table-column>
        <el-table-column prop="order" label="排序" width="100">
          <template #default="{ row }">
            <el-input-number v-model="row.order" :min="0" />
          </template>
        </el-table-column>
        <el-table-column prop="is_enabled" label="显示" width="100">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" active-text="显示" inactive-text="隐藏" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220">
          <template #default="{ row, $index }">
            <el-button type="text" @click="moveUp($index)">上移</el-button>
            <el-button type="text" @click="moveDown($index)">下移</el-button>
            <el-button type="text" @click="saveRow(row, $index)">保存</el-button>
            <el-button type="text" class="danger" @click="removeRow($index)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import http, { aiAnalysisHttp } from '@/api/http';
import { invalidateMenuCache } from '@/api/modules/dashboard';
import { ElMessage } from 'element-plus';

const rows = ref<any[]>([]);
const saving = ref(false);

const load = async () => {
  try {
    const res: any = await http.get('/api/menu');
    if (res && res.status === 'success' && Array.isArray(res.data)) {
      rows.value = res.data.map((r: any) => ({ ...r }));
    } else {
      rows.value = [];
    }
  } catch (e) {
    console.error(e);
    rows.value = [];
    ElMessage.error('读取菜单失败');
  }
};

const addRow = async () => {
  // create server-side immediately to obtain an id
  const newItem = {
    type: '其他',
    name: '新菜单',
    url: null,
    spa_path: null,
    icon: null,
    order: rows.value.length,
    is_enabled: 1,
    is_realtime: 0,
    order_columns: null,
    order_by: null,
    table_name: null
  } as any;
  try {
    const res: any = await http.post('/api/menu/create', newItem);
    if (res && res.status === 'success') {
      // if API returns created row in res.data, use it; otherwise merge
      const created = res.data || res;
      rows.value.push({ ...created });
      ElMessage.success('已创建新菜单');
    } else {
      // fallback: push local row without id
      rows.value.push({ ...newItem });
      ElMessage.warning('本地创建菜单（未同步）');
    }
  } catch (e) {
    console.error(e);
    rows.value.push({ ...newItem });
    ElMessage.warning('本地创建菜单（请求失败）');
  }
};

const removeRow = async (idx: number) => {
  const row = rows.value[idx];
  if (row && row.id) {
    try {
      const res: any = await http.delete(`/api/menu/${row.id}`);
      if (res && res.status === 'success') {
        rows.value.splice(idx, 1);
        ElMessage.success('已删除');
      } else {
        ElMessage.error(res?.message || '删除失败');
      }
    } catch (e) {
      console.error(e);
      ElMessage.error('删除失败');
    }
  } else {
    rows.value.splice(idx, 1);
  }
};

const saveRow = async (row: any, idx: number) => {
  if (!row || !row.name || String(row.name).trim() === '') {
    ElMessage.error('名称不能为空');
    return;
  }
  const payload = {
    type: row.type,
    name: row.name,
    url: row.url || null,
    spa_path: row.spa_path || null,
    icon: row.icon || null,
    order: row.order || 0,
    is_enabled: row.is_enabled ? 1 : 0,
    is_realtime: row.is_realtime ? 1 : 0,
    order_columns: row.order_columns || row.orderColumns || null,
    order_by: row.order_by || row.orderBy || null,
    table_name: row.table_name || row.tableName || null
  } as any;

  try {
    if (row.id) {
      const res: any = await http.put(`/api/menu/${row.id}`, payload);
      if (res && res.status === 'success') {
        // clear menu cache so other parts of app will refresh
        try { invalidateMenuCache(); } catch (e) { /* noop */ }
        ElMessage.success('保存成功');
      } else {
        ElMessage.error(res?.message || '保存失败');
      }
    } else {
      const res: any = await http.post('/api/menu/create', payload);
      if (res && res.status === 'success') {
        const created = res.data || res;
        // replace local row with server-created row
        rows.value[idx] = { ...created };
        try { invalidateMenuCache(); } catch (e) { /* noop */ }
        ElMessage.success('已保存并同步');
      } else {
        ElMessage.error(res?.message || '创建失败');
      }
    }
  } catch (e) {
    console.error(e);
    ElMessage.error('保存失败');
  }
};

const moveUp = (idx: number) => {
  if (idx <= 0) return;
  const a = rows.value[idx - 1];
  rows.value[idx - 1] = rows.value[idx];
  rows.value[idx] = a;
  // update order values and persist for items with id
  const upper = rows.value[idx - 1];
  const lower = rows.value[idx];
  if (upper && lower) {
    // recalc orders
    upper.order = idx - 1;
    lower.order = idx;
    if (upper.id) {
      http.put(`/api/menu/${upper.id}`, { order: upper.order }).catch(console.error);
    }
    if (lower.id) {
      http.put(`/api/menu/${lower.id}`, { order: lower.order }).catch(console.error);
    }
  }
};

const moveDown = (idx: number) => {
  if (idx >= rows.value.length - 1) return;
  const a = rows.value[idx + 1];
  rows.value[idx + 1] = rows.value[idx];
  rows.value[idx] = a;
  // update order values and persist for items with id
  const lower = rows.value[idx + 1];
  const upper = rows.value[idx];
  if (upper && lower) {
    upper.order = idx;
    lower.order = idx + 1;
    if (upper.id) {
      http.put(`/api/menu/${upper.id}`, { order: upper.order }).catch(console.error);
    }
    if (lower.id) {
      http.put(`/api/menu/${lower.id}`, { order: lower.order }).catch(console.error);
    }
  }
};

const saveAll = async () => {
  saving.value = true;
  try {
    // Save items one-by-one: create new ones, update existing.
    for (const r of rows.value) {
      const payload = {
        type: r.type,
        name: r.name,
        url: r.url || null,
        spa_path: r.spa_path || null,
        icon: r.icon || null,
        order: r.order || 0,
        is_enabled: r.is_enabled ? 1 : 0,
        is_realtime: r.is_realtime ? 1 : 0,
        order_columns: r.orderColumns || r.order_columns || null,
        order_by: r.orderBy || r.order_by || null,
        table_name: r.tableName || r.table_name || null
      } as any;

      if (r.id) {
        await http.put(`/api/menu/${r.id}`, payload);
      } else {
        await http.post('/api/menu/create', payload);
      }
    }
    ElMessage.success('保存成功');
    try { invalidateMenuCache(); } catch (e) { /* noop */ }
    await load();
  } catch (e) {
    console.error(e);
    ElMessage.error('保存失败');
  } finally {
    saving.value = false;
  }
};

onMounted(() => {
  load();
});
</script>

<style scoped>
.hero-banner { margin-bottom: 18px; }
.banner-title { font-weight: 700; }
.content-card { padding: 16px; }
.danger { color: #f56c6c; }
</style>
