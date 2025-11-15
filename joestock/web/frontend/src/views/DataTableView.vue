<template>
  <div class="data-table-view">
    <el-card shadow="never" class="page-section">
      <template #header>
        <div class="card-header">
          <span>数据筛选</span>
          <el-space wrap>
            <el-input v-model="filters.keyword" placeholder="输入关键词" clearable />
            <el-date-picker
              v-model="filters.date"
              type="date"
              placeholder="选择日期"
              value-format="YYYY-MM-DD"
            />
            <el-button type="primary" :loading="loading" @click="fetchData">
              <i class="fa fa-search" /> 查询
            </el-button>
          </el-space>
        </div>
      </template>
      <el-descriptions :column="3" size="small" border>
        <el-descriptions-item label="当前表">
          {{ tableDisplayName }}
        </el-descriptions-item>
        <el-descriptions-item label="记录数">{{ pagination.total }}</el-descriptions-item>
        <el-descriptions-item label="字段数量">
          {{ moduleInfo?.columns?.length ?? '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>数据表</span>
          <el-button-group>
            <el-button @click="refresh">刷新</el-button>
            <el-button @click="exportCsv">导出 CSV</el-button>
          </el-button-group>
        </div>
      </template>

      <el-table
        :data="rows"
        border
        style="width: 100%"
        v-loading="loading"
        height="540"
        :default-sort="{ prop: sort.prop, order: sort.order }"
        @sort-change="handleSortChange"
      >
        <el-table-column
          v-for="column in tableColumns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :width="column.width"
          sortable="custom"
        >
          <template #default="{ row }">
            <el-link
              v-if="column.prop === 'code'"
              type="primary"
              :underline="false"
              @click="openIndicator(row)"
            >
              {{ row[column.prop] }}
            </el-link>
            <span v-else>
              {{ row[column.prop] ?? '-' }}
            </span>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          :page-size="pagination.pageSize"
          :current-page="pagination.page"
          :page-sizes="[20, 50, 100, 200]"
          background
          layout="total, sizes, prev, pager, next"
          :total="pagination.total"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { fetchTableData, getModuleMeta } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

const route = useRoute();
const router = useRouter();

const resolveTableName = () => {
  return (
    (route.params.tableName as string) ||
    (route.query.table_name as string) ||
    'cn_stock_spot'
  );
};

const currentTable = ref(resolveTableName());
const moduleInfo = ref<MenuItem>();
const rows = ref<Record<string, unknown>[]>([]);
const loading = ref(false);

const pagination = reactive({
  page: 1,
  pageSize: 50,
  total: 0
});

const sort = reactive({
  prop: '',
  order: ''
});

const filters = reactive({
  keyword: '',
  date: ''
});

const tableColumns = computed(() => {
  if (!moduleInfo.value?.columns) {
    return [];
  }
  return moduleInfo.value.columns.map((prop, index) => ({
    prop,
    label: moduleInfo.value?.columnNames?.[index] ?? prop,
    width: index === 0 ? 140 : undefined
  }));
});

const tableDisplayName = computed(() => moduleInfo.value?.name ?? currentTable.value);

const ensureModuleMeta = async () => {
  moduleInfo.value = await getModuleMeta(currentTable.value);
};

const fetchData = async () => {
  loading.value = true;
  try {
    if (!moduleInfo.value || moduleInfo.value.tableName !== currentTable.value) {
      await ensureModuleMeta();
    }
    const result = await fetchTableData({
      tableName: currentTable.value,
      page: pagination.page,
      pageSize: pagination.pageSize,
      sortBy: sort.prop || undefined,
      sortDir:
        sort.order === 'ascending' ? 'asc' : sort.order === 'descending' ? 'desc' : undefined,
      keyword: filters.keyword,
      date: filters.date
    });
    rows.value = result.rows;
    pagination.total = result.total;
  } finally {
    loading.value = false;
  }
};

const handlePageChange = (page: number) => {
  pagination.page = page;
  fetchData();
};

const handleSizeChange = (size: number) => {
  pagination.pageSize = size;
  pagination.page = 1;
  fetchData();
};

const handleSortChange = ({ prop, order }: { prop: string; order: string }) => {
  sort.prop = prop;
  sort.order = order;
  fetchData();
};

const refresh = () => fetchData();

const exportCsv = () => {
  window.open(`/joestock/api/data/export?table_name=${currentTable.value}`, '_blank');
};

const openIndicator = (row: Record<string, any>) => {
  const code = row.code;
  if (!code) return;
  const query: Record<string, string> = { code };
  if (row.date) {
    query.date = row.date;
  } else if (filters.date) {
    query.date = filters.date;
  }
  if (row.name) {
    query.name = row.name;
  }
  router.push({ path: '/indicators', query });
};

watch(
  () => [route.params.tableName, route.query.table_name],
  () => {
    const nextTable = resolveTableName();
    if (nextTable !== currentTable.value) {
      currentTable.value = nextTable;
      pagination.page = 1;
      filters.keyword = '';
      fetchData();
    }
  }
);

onMounted(() => {
  fetchData();
});
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.table-footer {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

