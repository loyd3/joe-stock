<template>
  <div class="data-table-view">
    <el-card shadow="never" class="page-section">
      <template #header>
        <div class="card-header filter-card-header">
          <span>数据筛选</span>
          <el-button :loading="loading" @click="fetchData" class="filter-query-btn">
            <i class="fa fa-search" />
          </el-button>
        </div>
      </template>
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="关键词">
          <el-input
            v-model="filters.keyword"
            placeholder="输入关键词搜索"
            clearable
            style="width: 200px"
          />
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker
            v-model="filters.date"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="filters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item label="代码">
          <el-input
            v-model="filters.code"
            placeholder="股票代码"
            clearable
            style="width: 150px"
          />
        </el-form-item>
        <el-form-item label="名称">
          <el-input
            v-model="filters.name"
            placeholder="股票名称"
            clearable
            style="width: 150px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>{{ tableDisplayName }}</span>
          <el-button-group>
            <!-- <el-button @click="refresh">刷新</el-button> -->
            <!-- <el-button @click="exportCsv">导出 CSV</el-button> -->
          </el-button-group>
        </div>
      </template>

      <el-table
        :data="rows"
        border
        stripe
        style="width: 100%"
        v-loading="loading"
        height="540"
        :default-sort="sort.prop && sort.order ? { prop: sort.prop, order: sort.order as 'ascending' | 'descending' } : undefined"
        @sort-change="handleSortChange"
        class="data-table"
      >
        <el-table-column
          v-for="column in tableColumns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :min-width="column.minWidth"
          :fixed="column.fixed"
          sortable="custom"
          show-overflow-tooltip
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
              {{ formatNumber(row[column.prop]) }}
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
import { ElMessage } from 'element-plus';
import { fetchTableData, getModuleMeta } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';
import fieldSchemas from '@/config/fieldSchemas';

const route = useRoute();
const router = useRouter();

// 格式化数字，最多保留两位小数
const formatNumber = (value: unknown): string => {
  if (value === null || value === undefined || value === '') {
    return '-';
  }
  
  // 如果是字符串，尝试转换为数字
  if (typeof value === 'string') {
    // 如果是日期字符串，直接返回
    if (/^\d{4}-\d{2}-\d{2}/.test(value)) {
      return value;
    }
    // 尝试转换为数字
    const num = parseFloat(value);
    if (isNaN(num)) {
      return value; // 无法转换为数字，返回原值
    }
    value = num;
  }
  
  // 如果是数字
  if (typeof value === 'number') {
    // 如果是整数，直接返回
    if (Number.isInteger(value)) {
      return value.toString();
    }
    // 如果是小数，保留最多两位小数，去除末尾的0
    return parseFloat(value.toFixed(2)).toString();
  }
  
  // 其他类型直接返回字符串
  return String(value);
};

const props = defineProps<{
  tableName?: string;
}>();

const resolveTableName = () => {
  return (
    props.tableName ||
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
  prop: '',  // 初始为空，在 ensureModuleMeta 中根据表结构设置
  order: ''  // 初始为空，在 ensureModuleMeta 中根据表结构设置
});

const filters = reactive({
  keyword: '',
  date: '',
  dateRange: null as [string, string] | null,
  code: '',
  name: ''
});

// 计算列的实际内容最大长度
const calculateColumnWidth = (prop: string, label: string, data: Record<string, unknown>[]) => {
  // 计算表头宽度：考虑中文字符和英文字符，确保完整显示
  const headerChineseChars = (label.match(/[\u4e00-\u9fa5]/g) || []).length;
  const headerOtherChars = label.length - headerChineseChars;
  // 增加表头宽度计算，确保长文字也能完整显示（允许换行）
  const headerWidth = headerChineseChars * 14 + headerOtherChars * 8 + 60; // 中文字符14px，其他8px，加上内边距和排序图标，增加一些余量
  
  // 计算数据内容的最大宽度
  let maxContentWidth = 0;
  if (data && data.length > 0) {
    // 取前100条数据计算，避免性能问题
    const sampleData = data.slice(0, 100);
    for (const row of sampleData) {
      const value = row[prop];
      if (value !== null && value !== undefined) {
        const valueStr = String(value);
        // 中文字符和英文字符分别计算
        const chineseChars = (valueStr.match(/[\u4e00-\u9fa5]/g) || []).length;
        const otherChars = valueStr.length - chineseChars;
        // 数字和日期通常较短，特殊处理
        if (prop === 'date' || /^\d+$/.test(valueStr)) {
          const estimatedWidth = chineseChars * 14 + otherChars * 7 + 40;
          maxContentWidth = Math.max(maxContentWidth, estimatedWidth);
        } else {
          const estimatedWidth = chineseChars * 14 + otherChars * 8 + 40; // 中文字符14px，其他8px，加上内边距
          maxContentWidth = Math.max(maxContentWidth, estimatedWidth);
        }
      }
    }
  }
  
  // 特殊列的基础宽度
  if (prop === 'code') {
    return Math.max(100, Math.max(headerWidth, maxContentWidth || 100));
  } else if (prop === 'date') {
    return Math.max(110, Math.max(headerWidth, maxContentWidth || 110));
  } else if (prop === 'name') {
    return Math.max(120, Math.max(headerWidth, maxContentWidth || 150));
  }
  
  // 其他列：取表头宽度和内容宽度的较大值，但设置最小宽度
  const finalWidth = Math.max(headerWidth, maxContentWidth || headerWidth);
  return Math.max(100, finalWidth);
};

const tableColumns = computed(() => {
  // 优先使用预定义的字段 Schema（在 frontend config 中维护），便于不依赖 menu 提供的 columns
  const schema = fieldSchemas[currentTable.value];
  if (schema && schema.length > 0) {
    return schema.map((col) => {
      const calculatedWidth = col.minWidth ?? calculateColumnWidth(col.prop, col.label, rows.value);
      return {
        prop: col.prop,
        label: col.label,
        minWidth: calculatedWidth,
        width: undefined,
        fixed: col.fixed ? 'left' : false
      };
    });
  }

  // 回退：仍然支持通过 moduleInfo.columns/moduleInfo.columnNames 渲染（兼容旧逻辑）
  if (!moduleInfo.value?.columns) {
    return [];
  }

  const fixedColumns = ['date', 'code', 'name'];
  const fixedCols: Array<{ prop: string; index: number }> = [];
  const otherCols: Array<{ prop: string; index: number }> = [];

  moduleInfo.value.columns.forEach((prop, index) => {
    if (fixedColumns.includes(prop.toLowerCase())) {
      fixedCols.push({ prop, index });
    } else {
      otherCols.push({ prop, index });
    }
  });

  const fixedOrder = ['date', 'code', 'name'];
  fixedCols.sort((a, b) => {
    const aIndex = fixedOrder.indexOf(a.prop.toLowerCase());
    const bIndex = fixedOrder.indexOf(b.prop.toLowerCase());
    if (aIndex === -1 && bIndex === -1) return 0;
    if (aIndex === -1) return 1;
    if (bIndex === -1) return -1;
    return aIndex - bIndex;
  });

  const allCols = [...fixedCols, ...otherCols];

  return allCols.map(({ prop, index }) => {
    const label = moduleInfo.value?.columnNames?.[index] ?? prop;
    const calculatedWidth = calculateColumnWidth(prop, label, rows.value);
    const isFixed = fixedColumns.includes(prop.toLowerCase());
    return {
      prop,
      label,
      minWidth: calculatedWidth,
      width: undefined,
      fixed: isFixed ? 'left' : false
    };
  });
});

const tableDisplayName = computed(() => moduleInfo.value?.name ?? currentTable.value);

const ensureModuleMeta = async () => {
  try {
    const meta = await getModuleMeta(currentTable.value);
    if (!meta) {
      // provide a safe fallback so templates and code don't break when menu metadata is missing
      moduleInfo.value = {
        type: '其他',
        name: currentTable.value,
        url: '',
        tableName: currentTable.value,
        columns: [],
        columnNames: [],
        isRealtime: false
      } as unknown as MenuItem;
    } else {
      moduleInfo.value = meta;
    }
    
    // 如果表有 date 字段，且当前没有设置排序，则默认按 date 倒序排序
    if (moduleInfo.value?.columns && moduleInfo.value.columns.includes('date')) {
      if (!sort.prop || sort.prop === '') {
        sort.prop = 'date';
        sort.order = 'descending';
      }
    } else if (sort.prop === 'date') {
      // 如果表没有 date 字段，但排序设置为 date，则清除排序
      sort.prop = '';
      sort.order = '';
    }
  } catch (error: any) {
    console.error('ensureModuleMeta 错误:', error);
    // 提供安全的回退
    moduleInfo.value = {
      type: '其他',
      name: currentTable.value,
      url: '',
      tableName: currentTable.value,
      columns: [],
      columnNames: [],
      isRealtime: false
    } as unknown as MenuItem;
  }
};

const fetchData = async () => {
  loading.value = true;
  try {
    if (!moduleInfo.value || moduleInfo.value.tableName !== currentTable.value) {
      await ensureModuleMeta();
    }
    
    // 构建查询参数
    const params: any = {
      tableName: currentTable.value,
      page: pagination.page,
      pageSize: pagination.pageSize,
      sortBy: sort.prop || undefined,
      sortDir:
        sort.order === 'ascending' ? 'asc' : sort.order === 'descending' ? 'desc' : undefined
    };
    
    // 处理日期范围
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.dateStart = filters.dateRange[0];
      params.dateEnd = filters.dateRange[1];
    } else if (filters.date) {
      params.date = filters.date;
    }
    
    // 处理关键词和其他搜索条件
    let keywordParts: string[] = [];
    if (filters.keyword) {
      keywordParts.push(filters.keyword);
    }
    if (filters.code) {
      keywordParts.push(`code:${filters.code}`);
    }
    if (filters.name) {
      keywordParts.push(`name:${filters.name}`);
    }
    if (keywordParts.length > 0) {
      params.keyword = keywordParts.join(' ');
    }
    
    const result = await fetchTableData(params);
    rows.value = result.rows;
    pagination.total = result.total;
  } catch (error: any) {
    console.error('加载表数据失败:', error);
    ElMessage.error(error.message || '加载表数据失败');
    rows.value = [];
    pagination.total = 0;
  } finally {
    loading.value = false;
  }
};

const resetFilters = () => {
  filters.keyword = '';
  filters.date = '';
  filters.dateRange = null;
  filters.code = '';
  filters.name = '';
  pagination.page = 1;
  fetchData();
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
  // 跳转到股票详情页面
  if (row.code) {
    router.push({
      path: `/stock-data/detail/${row.code}`,
      query: {
        name: row.name || ''
      }
    });
  }
};

watch(
  () => [props.tableName, route.params.tableName, route.query.table_name],
  () => {
    const nextTable = resolveTableName();
    if (nextTable !== currentTable.value) {
      currentTable.value = nextTable;
      pagination.page = 1;
      filters.keyword = '';
      filters.date = '';
      filters.dateRange = null;
      filters.code = '';
      filters.name = '';
      // 重置排序，让 ensureModuleMeta 根据新表结构设置默认排序
      sort.prop = '';
      sort.order = '';
      fetchData();
    }
  }
);

onMounted(() => {
  fetchData();
});
</script>

<style scoped>
.data-table-view {
  padding: 0;
  background: transparent;
}

.page-section {
  margin-bottom: 20px;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  transition: box-shadow 0.3s ease;
}

.page-section:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.page-section :deep(.el-card__body) {
  padding: 20px;
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
}

/* 筛选卡片header样式 - 与表格卡片保持一致 */
.page-section :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  padding: 16px 20px;
  border-bottom: none;
}

.page-section :deep(.el-card__header .filter-card-header) {
  color: #ffffff;
}

.page-section :deep(.el-card__header .filter-card-header span) {
  color: #ffffff;
  font-size: 17px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

/* 查询按钮样式 - 与导出CSV按钮保持一致 */
.page-section :deep(.el-card__header .filter-query-btn) {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.3);
  color: #ffffff;
  backdrop-filter: blur(10px);
  transition: all 0.2s ease;
  font-weight: 500;
}

.page-section :deep(.el-card__header .filter-query-btn:hover) {
  background: rgba(255, 255, 255, 0.3);
  border-color: rgba(255, 255, 255, 0.4);
  transform: translateY(-1px);
}

.page-section :deep(.el-card__header .filter-query-btn:active) {
  transform: translateY(0);
}

.page-section :deep(.el-card__header .filter-query-btn.is-loading) {
  background: rgba(255, 255, 255, 0.25);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  font-weight: 600;
  font-size: 16px;
  color: #1a202c;
  padding: 4px 0;
}

.card-header span {
  color: #2d3748;
  letter-spacing: 0.3px;
}

.filter-form {
  margin-top: 8px;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
  margin-right: 20px;
}

.filter-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #4a5568;
  font-size: 13px;
  padding-bottom: 6px;
}

.filter-form :deep(.el-input__wrapper) {
  border-radius: 6px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  transition: all 0.2s ease;
}

.filter-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}

.filter-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(93, 109, 252, 0.2);
}

.filter-form :deep(.el-date-editor) {
  border-radius: 6px;
}

.filter-form :deep(.el-button) {
  border-radius: 6px;
  transition: all 0.2s ease;
}

.filter-form :deep(.el-button:hover) {
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
}

/* 表格卡片样式 */
.data-table-view :deep(.el-card) {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  border: 1px solid #e2e8f0;
  transition: box-shadow 0.3s ease;
}

.data-table-view :deep(.el-card:hover) {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
}

.data-table-view :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  padding: 16px 20px;
  border-bottom: none;
}

.data-table-view :deep(.el-card__header .card-header) {
  color: #ffffff;
}

.data-table-view :deep(.el-card__header .card-header span) {
  color: #ffffff;
  font-size: 17px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.data-table-view :deep(.el-card__header .el-button-group .el-button) {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.3);
  color: #ffffff;
  backdrop-filter: blur(10px);
  transition: all 0.2s ease;
}

.data-table-view :deep(.el-card__header .el-button-group .el-button:hover) {
  background: rgba(255, 255, 255, 0.3);
  border-color: rgba(255, 255, 255, 0.4);
  transform: translateY(-1px);
}

.data-table {
  font-size: 13px;
  border-radius: 0;
}

/* 表头样式优化 */
.data-table :deep(.el-table__header) {
  background: linear-gradient(to bottom, #f8fafc, #f1f5f9);
}

.data-table :deep(.el-table__header-wrapper) {
  border-radius: 0;
}

.data-table :deep(.el-table__header th) {
  background: linear-gradient(to bottom, #f8fafc, #f1f5f9);
  color: #2d3748;
  font-weight: 600;
  padding: 14px 12px;
  white-space: normal;
  word-break: break-word;
  line-height: 1.5;
  height: auto;
  min-height: 42px;
  border-bottom: 2px solid #e2e8f0;
  position: relative;
}

.data-table :deep(.el-table__header th::after) {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, #cbd5e0, transparent);
}

.data-table :deep(.el-table__header th .cell) {
  white-space: normal;
  word-break: break-word;
  overflow: visible;
  line-height: 1.5;
  color: #2d3748;
  font-weight: 600;
  display: flex;
  align-items: flex-start;
  gap: 6px;
  width: 100%;
}

/* 表头文字部分 */
.data-table :deep(.el-table__header th .cell > span) {
  flex: 1;
  min-width: 0;
  line-height: 1.5;
}

/* 排序图标样式 - 放在右侧 */
.data-table :deep(.el-table__header th .caret-wrapper) {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  margin-left: auto;
  margin-top: 2px;
}

.data-table :deep(.el-table__header th .sort-caret.ascending) {
  border-bottom-color: #5d6dfc;
}

.data-table :deep(.el-table__header th .sort-caret.descending) {
  border-top-color: #5d6dfc;
}

/* 表格主体样式 */
.data-table :deep(.el-table__body-wrapper) {
  background: #ffffff;
}

.data-table :deep(.el-table__body td) {
  padding: 14px 12px;
  border-bottom: 1px solid #f1f5f9;
  color: #4a5568;
  transition: background-color 0.2s ease;
}

.data-table :deep(.el-table__row) {
  transition: all 0.2s ease;
}

.data-table :deep(.el-table__row:hover) {
  background-color: #f7fafc !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transform: translateY(-1px);
}

.data-table :deep(.el-table__row--striped) {
  background-color: #fafbfc;
}

.data-table :deep(.el-table__row--striped:hover) {
  background-color: #f0f4f8 !important;
}

/* 链接样式优化 */
.data-table :deep(.el-link) {
  font-weight: 500;
  transition: all 0.2s ease;
  padding: 2px 4px;
  border-radius: 4px;
}

.data-table :deep(.el-link:hover) {
  background-color: rgba(93, 109, 252, 0.1);
  transform: translateX(2px);
}

/* 边框优化 */
.data-table :deep(.el-table--border) {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
}

.data-table :deep(.el-table--border::after) {
  background-color: #e2e8f0;
}

.data-table :deep(.el-table--border th) {
  border-right: 1px solid #e2e8f0;
}

.data-table :deep(.el-table--border td) {
  border-right: 1px solid #f1f5f9;
}

.data-table :deep(.el-table--border th:last-child),
.data-table :deep(.el-table--border td:last-child) {
  border-right: none;
}

/* 分页器样式优化 */
.table-footer {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
  padding: 16px 0;
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
  border-top: 1px solid #f1f5f9;
}

.table-footer :deep(.el-pagination) {
  padding: 0;
}

.table-footer :deep(.el-pagination .el-pager li) {
  border-radius: 6px;
  margin: 0 2px;
  transition: all 0.2s ease;
  font-weight: 500;
}

.table-footer :deep(.el-pagination .el-pager li:hover) {
  background-color: #e2e8f0;
  transform: translateY(-1px);
}

.table-footer :deep(.el-pagination .el-pager li.is-active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.table-footer :deep(.el-pagination .btn-prev),
.table-footer :deep(.el-pagination .btn-next) {
  border-radius: 6px;
  transition: all 0.2s ease;
}

.table-footer :deep(.el-pagination .btn-prev:hover),
.table-footer :deep(.el-pagination .btn-next:hover) {
  background-color: #e2e8f0;
  transform: translateY(-1px);
}

.table-footer :deep(.el-pagination .el-select .el-input__wrapper) {
  border-radius: 6px;
}

/* 加载状态优化 */
.data-table :deep(.el-loading-mask) {
  background-color: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(4px);
}

.data-table :deep(.el-loading-spinner) {
  color: #5d6dfc;
}

/* 空数据样式 */
.data-table :deep(.el-table__empty-block) {
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
  padding: 40px 0;
}

.data-table :deep(.el-table__empty-text) {
  color: #94a3b8;
  font-size: 14px;
}

/* 响应式优化 */
@media (max-width: 768px) {
  .filter-form :deep(.el-form-item) {
    margin-right: 0;
    width: 100%;
  }
  
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .table-footer {
    justify-content: center;
  }
}
</style>

