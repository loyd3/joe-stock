<template>
  <!--
    DataManagementView - 数据管理视图

    用途：数据库概览与数据任务调度管理
    功能：
    - 数据库信息展示（表数量、库大小）
    - 数据表列表展示（表名、记录数、大小、更新时间）
    - 最新数据日期展示
    - 数据任务执行（采集/回填任务）
    - 任务状态监控
    - 数据统计查看
  -->
  <div class="management-view">
    <!-- 顶部横幅：页面标题和数据库统计 -->
    <el-card shadow="always" class="hero-card">
      <div class="hero-content">
        <div>
          <p class="hero-tagline">joestock · 数据管理</p>
          <h2>数据库概览与任务调度</h2>
          <p class="hero-desc">
            通过可视化卡片了解库容量、记录量以及最新数据时间，并可一键执行采集/回填任务。
          </p>
        </div>
        <el-space wrap>
          <el-statistic title="表数量" :value="formatNumber(dbInfo?.table_count)" />
          <el-statistic title="库大小(MB)" :value="formatNumber(dbInfo?.db_size_mb)" />
        </el-space>
      </div>
    </el-card>

    <el-row :gutter="24">
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header>
            <div class="section-header">
              <span>数据库信息</span>
              <el-button type="primary" text @click="loadDatabaseInfo">
                <i class="fa fa-refresh" />
              </el-button>
            </div>
          </template>
          <el-skeleton v-if="loading.db" rows="4" animated />
          <el-descriptions v-else :column="1" border>
            <el-descriptions-item label="数据库">
              {{ dbInfo ? 'stock' : '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="表数量">
              {{ dbInfo?.table_count ?? '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="总大小(MB)">
              {{ formatNumber(dbInfo?.db_size_mb) }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header>
            <div class="section-header">
              <span>最新数据日期</span>
              <el-button type="primary" text @click="loadLatestDates">
                <i class="fa fa-refresh" />
              </el-button>
            </div>
          </template>
          <el-skeleton v-if="loading.latest" rows="4" animated />
          <el-table
            v-else
            :data="latestDateRows"
            height="230"
            border
            empty-text="暂无数据"
          >
            <el-table-column prop="table" label="表名" />
            <el-table-column prop="date" label="最新日期" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="hover">
      <template #header>
            <div class="section-header">
              <span>数据表列表</span>
              <el-space>
                <el-button type="primary" text @click="loadDatabaseInfo">
                  <i class="fa fa-refresh" /> 刷新
                </el-button>
              </el-space>
        </div>
      </template>
      <el-table
        v-loading="loading.db"
        :data="tables"
        border
        height="420"
        empty-text="暂无数据"
      >
        <el-table-column prop="table_name" label="表名" />
        <el-table-column prop="table_rows" label="记录数" width="100">
          <template #default="{ row }">
            {{ row.table_rows ?? '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="size_mb" label="大小(MB)" width="110">
          <template #default="{ row }">
            {{ formatNumber(row.size_mb) }}
          </template>
        </el-table-column>
        <el-table-column prop="update_time" label="更新时间" width="150">
          <template #default="{ row }">
            {{ row.update_time ?? '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewTable(row.table_name)">查看</el-button>
            <el-button size="small" type="success" @click="exportTable(row.table_name)">
              导出
            </el-button>
            <el-button size="small" type="warning" @click="loadStatistics(row.table_name)">
              统计
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-row :gutter="24">
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header>
            <div class="section-header">
              <span>数据任务执行</span>
            </div>
          </template>
          <el-form label-width="90px">
            <el-form-item label="任务类型">
              <el-select v-model="taskForm.type" placeholder="选择任务">
                <el-option v-for="option in taskOptions" :key="option.value" v-bind="option" />
              </el-select>
            </el-form-item>
            <el-form-item label="获取日期">
              <el-date-picker
                v-model="taskForm.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                :shortcuts="dateRangeShortcuts"
              />
              <span class="form-hint">默认今天；可选一段时间</span>
            </el-form-item>
            <el-form-item>
              <el-button
                type="primary"
                :loading="loading.task"
                @click="executeDataTask"
              >
                <i class="fa fa-play" /> 执行任务
              </el-button>
            </el-form-item>
          </el-form>
          <el-alert
            v-if="taskStatus"
            :title="taskStatusTitle"
            :type="taskStatusType"
            show-icon
            :closable="false"
          >
            <p>任务 ID：{{ taskStatus.task_id || runningTaskId || '-' }}</p>
            <p v-if="taskStatus.start_time">开始时间：{{ taskStatus.start_time }}</p>
            <p v-if="taskStatus.end_time">结束时间：{{ taskStatus.end_time }}</p>
            <p>状态：{{ taskStatus.message || taskStatus.status }}</p>
            <p v-if="taskStatus.progress !== undefined">进度：{{ taskStatus.progress }}%</p>
          </el-alert>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card shadow="hover">
          <template #header>
            <div class="section-header">
              <span>数据统计</span>
            </div>
          </template>
          <el-empty v-if="!statistics" description="点击表格中的“统计”查看详情" />
          <el-descriptions v-else :title="statistics.table" :column="1" border>
            <el-descriptions-item label="总记录数">
              {{ formatNumber(statistics.total_records) }}
            </el-descriptions-item>
            <el-descriptions-item label="最新日期">
              {{ statistics.latest_date ?? '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="最早日期">
              {{ statistics.earliest_date ?? '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="表大小(MB)">
              {{ formatNumber(statistics.size_mb) }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
/**
 * DataManagementView 数据管理视图组件
 *
 * 功能说明：
 * 本组件用于数据库概览和数据任务调度管理。
 *
 * 核心功能：
 * 1. 数据库概览：
 *    - 展示数据库信息（表数量、库大小）
 *    - 数据表列表（表名、记录数、大小、更新时间）
 *    - 最新数据日期展示
 *
 * 2. 数据任务：
 *    - 执行数据采集/回填任务
 *    - 任务类型选择（全部、基础数据、技术指标、K线形态、策略选股、回测数据）
 *    - 日期范围选择
 *    - 任务状态实时监控
 *
 * 3. 数据表操作：
 *    - 查看表数据
 *    - 导出表数据
 *    - 查看表统计信息
 *
 * 数据流向：
 * 1. 组件挂载时加载数据库信息
 * 2. 用户执行任务后轮询任务状态
 * 3. 任务完成后刷新数据
 *
 * 依赖API：
 * - fetchDatabaseInfo: 获取数据库信息
 * - fetchLatestDates: 获取最新数据日期
 * - executeTask: 执行任务
 * - fetchTaskStatus: 获取任务状态
 * - exportTableData: 导出表数据
 * - fetchStatistics: 获取表统计
 */

import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  executeTask,
  exportTableData,
  fetchDatabaseInfo,
  fetchLatestDates,
  fetchStatistics,
  fetchTaskStatus
} from '@/api/modules/management';
import type { ExecuteTaskPayload } from '@/api/modules/management';

interface TableInfo {
  table_name: string;
  table_rows?: number;
  size_mb?: number;
  update_time?: string;
}

interface TaskStatus {
  status: string;
  task_id?: string;
  start_time?: string;
  end_time?: string;
  progress?: number;
  message?: string;
  error?: string;
}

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

const dbInfo = ref<{ table_count: number; db_size_mb: number }>();
const tables = ref<TableInfo[]>([]);
const latestDates = ref<Record<string, string | null>>({});
const statistics = ref<any>(null);

const loading = reactive({
  db: false,
  latest: false,
  task: false
});

const getToday = () => new Date().toISOString().slice(0, 10);

const taskForm = reactive<{
  type: string;
  dateRange: [string, string] | null;
}>({
  type: 'all',
  dateRange: [getToday(), getToday()]
});

const dateRangeShortcuts = [
  { text: '今天', value: () => { const t = getToday(); return [t, t]; } },
  { text: '最近一周', value: () => {
    const end = new Date();
    const start = new Date(); start.setDate(start.getDate() - 6);
    return [start.toISOString().slice(0, 10), end.toISOString().slice(0, 10)];
  } },
  { text: '最近一月', value: () => {
    const end = new Date();
    const start = new Date(); start.setMonth(start.getMonth() - 1);
    return [start.toISOString().slice(0, 10), end.toISOString().slice(0, 10)];
  } }
];

const taskOptions = [
  { label: '全部任务', value: 'all' },
  { label: '基础数据', value: 'basic' },
  { label: '其他基础数据', value: 'basic_other' },
  { label: '技术指标', value: 'indicators' },
  { label: 'K线形态', value: 'kline' },
  { label: '策略选股', value: 'strategy' },
  { label: '回测数据', value: 'backtest' }
];

const taskStatus = ref<TaskStatus | null>(null);
const runningTaskId = ref<string | null>(null);
let taskTimer: number | null = null;

const latestDateRows = computed(() =>
  Object.keys(latestDates.value).map(table => ({
    table,
    date: latestDates.value[table] ?? '-'
  }))
);

const taskStatusType = computed(() => {
  switch (taskStatus.value?.status) {
    case 'completed':
      return 'success';
    case 'failed':
      return 'error';
    case 'running':
      return 'warning';
    default:
      return 'info';
  }
});

const taskStatusTitle = computed(() => {
  const status = taskStatus.value?.status;
  if (status === 'completed') return '任务完成';
  if (status === 'failed') return '任务失败';
  if (status === 'running') return '任务执行中';
  return '任务状态';
});

const loadDatabaseInfo = async () => {
  loading.db = true;
  try {
    const res = await fetchDatabaseInfo();
    if (res.status === 'success') {
      dbInfo.value = {
        table_count: res.table_count ?? 0,
        db_size_mb: res.db_size_mb ?? 0
      };
      tables.value = res.tables ?? [];
    } else {
      ElMessage.error(res.message || '加载数据库信息失败');
    }
  } catch (error) {
    ElMessage.error('无法获取数据库信息');
  } finally {
    loading.db = false;
  }
};

const loadLatestDates = async () => {
  loading.latest = true;
  try {
    const res = await fetchLatestDates();
    if (res.status === 'success') {
      latestDates.value = res.data || {};
    }
  } finally {
    loading.latest = false;
  }
};

const viewTable = (tableName: string) => {
  if (!tableName || tableName === 'data_management') return;
  router.push(`/data/${tableName}`);
};

const exportTable = async (tableName: string) => {
  if (!tableName) return;
  try {
    const res = await exportTableData(tableName);
    if (res.status === 'success') {
      ElMessage.success(res.message || '导出成功');
    } else {
      ElMessage.error(res.message || '导出失败');
    }
  } catch (error) {
    ElMessage.error('导出请求失败');
  }
};

const loadStatistics = async (tableName: string) => {
  try {
    const res = await fetchStatistics(tableName);
    if (res.status === 'success') {
      statistics.value = {
        table: tableName,
        ...res.statistics
      };
    } else {
      ElMessage.error(res.message || '获取统计信息失败');
    }
  } catch (error) {
    ElMessage.error('无法获取统计信息');
  }
};

const executeDataTask = async () => {
  if (loading.task) return;
  try {
    await ElMessageBox.confirm(
      `确定执行「${taskOptions.find(opt => opt.value === taskForm.type)?.label}」任务吗？`,
      '提示',
      { type: 'warning' }
    );
  } catch {
    return;
  }

  loading.task = true;
  try {
    const payload: ExecuteTaskPayload = { task_type: taskForm.type };
    if (taskForm.dateRange && taskForm.dateRange.length === 2) {
      const [start, end] = taskForm.dateRange;
      if (start && end) {
        payload.date_start = start;
        payload.date_end = end;
      }
    }
    // 不传日期时，后端脚本使用 get_trade_date_last() 获取最近交易日，避免周末/节假日传当天日期导致任务不执行
    const res = await executeTask(payload);
    if (res.status === 'success') {
      ElMessage.success('任务已启动');
      runningTaskId.value = res.task_id;
      taskStatus.value = {
        status: 'running',
        message: '任务执行中',
        task_id: res.task_id,
        progress: 0
      };
      startPolling();
    } else {
      ElMessage.error(res.message || '任务启动失败');
    }
  } catch (error) {
    ElMessage.error('任务启动失败');
  } finally {
    loading.task = false;
  }
};

const startPolling = () => {
  stopPolling();
  taskTimer = window.setInterval(async () => {
    if (!runningTaskId.value) return;
    try {
      const res = await fetchTaskStatus(runningTaskId.value);
      if (res.status === 'not_found') {
        taskStatus.value = res;
        stopPolling();
        return;
      }
      taskStatus.value = { ...res, task_id: runningTaskId.value };
      if (res.status === 'completed' || res.status === 'failed') {
        stopPolling();
        loadDatabaseInfo();
        loadLatestDates();
      }
    } catch {
      stopPolling();
      ElMessage.error('获取任务状态失败');
    }
  }, 2000);
};

const stopPolling = () => {
  if (taskTimer) {
    clearInterval(taskTimer);
    taskTimer = null;
  }
};

onMounted(() => {
  loadDatabaseInfo();
  loadLatestDates();
});

onUnmounted(() => {
  stopPolling();
});
</script>

<style scoped>
.management-view {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.hero-card {
  border-radius: 20px;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  align-items: center;
}

.hero-tagline {
  letter-spacing: 0.2em;
  font-size: 0.85rem;
  text-transform: uppercase;
  color: #6366f1;
  text-align: left;
}

.hero-tagline h2{
  text-align: left;
}

.hero-desc {
  color: #475467;
  line-height: 1.8;
  text-align: left;
}

.form-hint {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.kpi-card {
  text-align: center;
}
</style>

