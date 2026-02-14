<template>
  <!--
    SystemLogsView - 系统日志视图
    
    用途：查看和管理系统运行日志，监控系统状态和排查问题
    功能：日志筛选、分页查看、日志级别过滤、关键词搜索、日志清空
  -->
  <div class="system-logs-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-file-text banner-icon"></i>
          系统日志
        </h1>
        <p class="banner-subtitle">
          查看和管理系统运行日志，监控系统状态
        </p>
      </div>
    </el-card>

    <!-- 筛选和操作栏 -->
    <el-card shadow="hover" class="filters-card">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="日志文件">
          <el-select v-model="filters.file" placeholder="选择日志文件" style="width: 200px" @change="handleFilterChange">
            <el-option
              v-for="log in availableLogs"
              :key="log.name"
              :label="log.name"
              :value="log.name"
            >
              <span>{{ log.name }}</span>
              <span style="float: right; color: #8492a6; font-size: 13px">
                {{ formatFileSize(log.size) }}
              </span>
            </el-option>
          </el-select>
        </el-form-item>
        
        <el-form-item label="日志级别">
          <el-select v-model="filters.level" placeholder="全部级别" clearable style="width: 150px" @change="handleFilterChange">
            <el-option label="ERROR" value="ERROR" />
            <el-option label="WARNING" value="WARNING" />
            <el-option label="INFO" value="INFO" />
            <el-option label="DEBUG" value="DEBUG" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="关键词">
          <el-input
            v-model="filters.keyword"
            placeholder="搜索日志内容"
            clearable
            style="width: 200px"
            @keyup.enter="handleFilterChange"
          >
            <template #prefix>
              <i class="fa fa-search"></i>
            </template>
          </el-input>
        </el-form-item>
        
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="filters.dateRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD HH:mm:ss"
            @change="handleFilterChange"
          />
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleFilterChange">
            <i class="fa fa-search"></i> 搜索
          </el-button>
          <el-button @click="handleRefresh">
            <i class="fa fa-refresh"></i> 刷新
          </el-button>
          <el-button @click="handleClearFilters">
            <i class="fa fa-eraser"></i> 清空筛选
          </el-button>
          <el-button type="danger" :loading="clearing" @click="handleClearLogs">
            <i class="fa fa-trash"></i> 清空日志
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 日志列表 -->
    <el-card shadow="hover" class="logs-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-list"></i>
          <span>日志列表</span>
          <el-tag v-if="pagination.total > 0" type="info" size="small">
            共 {{ pagination.total }} 条，当前文件 {{ pagination.total_lines }} 行
          </el-tag>
        </div>
      </template>
      
      <el-table
        v-loading="loading"
        :data="logs"
        stripe
        border
        style="width: 100%"
        :default-sort="{ prop: 'timestamp', order: 'descending' }"
        max-height="600"
      >
        <el-table-column prop="timestamp" label="时间" width="180" sortable>
          <template #default="{ row }">
            <span v-if="row.timestamp">{{ formatDateTime(row.timestamp) }}</span>
            <span v-else style="color: #909399">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="level" label="级别" width="100" sortable>
          <template #default="{ row }">
            <el-tag :type="getLevelTagType(row.level)" size="small">
              {{ row.level }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="logger" label="Logger" width="150" show-overflow-tooltip />
        
        <el-table-column prop="message" label="日志内容" min-width="300" show-overflow-tooltip>
          <template #default="{ row }">
            <span :class="getMessageClass(row.level)">{{ row.message }}</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="file" label="文件" width="150" show-overflow-tooltip />
      </el-table>
      
      <!-- 分页 -->
      <div v-if="pagination.total > 0" class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :page-sizes="[50, 100, 200, 500]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handlePageChange"
          @current-change="handlePageChange"
        />
      </div>
      
      <el-empty v-if="!loading && logs.length === 0" description="暂无日志数据" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * SystemLogsView 系统日志视图组件
 *
 * 功能说明：
 * 本组件用于查看和管理系统运行日志，支持多种筛选条件和分页展示。
 *
 * 核心功能：
 * 1. 日志文件选择：支持切换不同的日志文件查看
 * 2. 日志级别过滤：支持ERROR、WARNING、INFO、DEBUG等级别筛选
 * 3. 关键词搜索：支持按关键词搜索日志内容
 * 4. 日期范围筛选：支持按时间范围筛选日志
 * 5. 分页展示：支持分页查看大量日志数据
 * 6. 日志清空：支持清空指定日志文件或所有日志
 * 7. 文件大小显示：显示各日志文件的大小信息
 *
 * 数据流向：
 * 1. 组件挂载时调用fetchLogs()获取日志列表和可用日志文件
 * 2. 用户修改筛选条件后重新调用fetchLogs()
 * 3. 分页参数变化时更新日志列表
 * 4. 清空日志后刷新日志列表和文件信息
 *
 * 日志字段说明：
 * - timestamp: 日志时间戳
 * - level: 日志级别（ERROR/WARNING/INFO/DEBUG）
 * - logger: 日志记录器名称
 * - message: 日志内容
 * - file: 日志来源文件
 * - raw: 原始日志行
 *
 * 依赖API：
 * - GET /api/system/logs: 获取日志列表
 * - DELETE /api/system/logs: 清空日志
 */

import { ref, reactive, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import http from '@/api/http';

interface LogEntry {
  timestamp: string | null;
  logger: string;
  level: string;
  message: string;
  file: string;
  raw: string;
}

interface AvailableLog {
  name: string;
  size: number;
  modified: string;
}

interface Pagination {
  page: number;
  page_size: number;
  total: number;
  total_lines: number;
}

const loading = ref(false);
const clearing = ref(false);
const logs = ref<LogEntry[]>([]);
const availableLogs = ref<AvailableLog[]>([]);
const pagination = reactive<Pagination>({
  page: 1,
  page_size: 100,
  total: 0,
  total_lines: 0
});

const filters = reactive({
  file: 'main.log',
  level: '',
  keyword: '',
  dateRange: null as [string, string] | null
});

const fetchLogs = async () => {
  loading.value = true;
  try {
    const params: any = {
      page: pagination.page,
      page_size: pagination.page_size,
      file: filters.file
    };
    
    if (filters.level) {
      params.level = filters.level;
    }
    if (filters.keyword) {
      params.keyword = filters.keyword;
    }
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.start_date = filters.dateRange[0];
      params.end_date = filters.dateRange[1];
    }
    
    const response = await http.get('/api/system/logs', { params });
    
    if (response && response.status === 'success') {
      logs.value = response.data.logs || [];
      pagination.total = response.data.pagination?.total || 0;
      pagination.total_lines = response.data.pagination?.total_lines || 0;
      availableLogs.value = response.data.available_logs || [];
      
      if (!filters.file && availableLogs.value.length > 0) {
        filters.file = availableLogs.value[0].name;
      }
    } else {
      ElMessage.error(response?.message || '获取日志失败');
      logs.value = [];
    }
  } catch (error: any) {
    console.error('获取日志失败:', error);
    ElMessage.error(error.response?.data?.message || error.message || '获取日志失败');
    logs.value = [];
  } finally {
    loading.value = false;
  }
};

const handleFilterChange = () => {
  pagination.page = 1;
  fetchLogs();
};

const handleRefresh = () => {
  fetchLogs();
};

const handleClearFilters = () => {
  filters.level = '';
  filters.keyword = '';
  filters.dateRange = null;
  pagination.page = 1;
  fetchLogs();
};

const handlePageChange = () => {
  fetchLogs();
};

const handleClearLogs = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有日志吗？此操作将：\n1. 删除所有日志文件\n2. 清除数据库中保存的日志数据\n\n此操作不可恢复！',
      '确认清空日志',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false
      }
    );
    
    clearing.value = true;
    try {
      const params: any = {};
      // 如果当前选择了特定文件，只清空该文件；否则清空所有文件
      if (filters.file) {
        params.file = filters.file;
      }
      
      // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
      const response = await http.delete('/api/system/logs', { params }) as any;
      
      if (response && response.status === 'success') {
        const deletedFiles = response.data?.deleted_files || [];
        const deletedDbRecords = response.data?.deleted_db_records || 0;
        
        ElMessage.success(
          `清空日志成功！已删除 ${deletedFiles.length} 个日志文件，清除 ${deletedDbRecords} 条数据库记录`
        );
        
        // 清空后刷新日志列表
        logs.value = [];
        pagination.total = 0;
        pagination.total_lines = 0;
        availableLogs.value = [];
        
        // 重新获取可用日志文件列表
        await fetchLogs();
      } else {
        ElMessage.error((response as any)?.message || '清空日志失败');
      }
    } catch (error: any) {
      console.error('清空日志失败:', error);
      // 用户取消确认对话框会抛出错误，但不应该显示错误消息
      if (error.message && !error.message.includes('cancel')) {
        ElMessage.error((error.response?.data as any)?.message || error.message || '清空日志失败');
      }
    } finally {
      clearing.value = false;
    }
  } catch (error) {
    // 用户取消操作，不显示错误
    console.log('用户取消清空日志操作');
  }
};

const formatDateTime = (timestamp: string | null): string => {
  if (!timestamp) return '-';
  
  try {
    // 尝试解析 ISO 格式的时间戳
    let date: Date;
    
    // 如果是 ISO 格式字符串，直接使用
    if (typeof timestamp === 'string' && timestamp.includes('T')) {
      date = new Date(timestamp);
    } else if (typeof timestamp === 'string' && /^\d{4}-\d{2}-\d{2}/.test(timestamp)) {
      // 尝试解析标准日期时间格式
      date = new Date(timestamp.replace(' ', 'T'));
    } else {
      date = new Date(timestamp);
    }
    
    // 检查日期是否有效
    if (isNaN(date.getTime())) {
      // 如果日期无效，尝试手动解析
      const match = timestamp.match(/(\d{4}-\d{2}-\d{2})[\sT](\d{2}:\d{2}:\d{2})/);
      if (match) {
        return `${match[1]} ${match[2]}`;
      }
      return timestamp; // 返回原始字符串
    }
    
    // 格式化日期
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false
    });
  } catch (error) {
    // 如果解析失败，尝试提取日期时间部分
    const match = timestamp.match(/(\d{4}-\d{2}-\d{2})[\sT](\d{2}:\d{2}:\d{2})/);
    if (match) {
      return `${match[1]} ${match[2]}`;
    }
    return timestamp;
  }
};

const formatFileSize = (bytes: number): string => {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
  if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
};

const getLevelTagType = (level: string): string => {
  const levelUpper = level.toUpperCase();
  if (levelUpper === 'ERROR' || levelUpper === 'CRITICAL') return 'danger';
  if (levelUpper === 'WARNING' || levelUpper === 'WARN') return 'warning';
  if (levelUpper === 'INFO') return 'info';
  if (levelUpper === 'DEBUG') return '';
  return 'info';
};

const getMessageClass = (level: string): string => {
  const levelUpper = level.toUpperCase();
  if (levelUpper === 'ERROR' || levelUpper === 'CRITICAL') return 'log-message error';
  if (levelUpper === 'WARNING' || levelUpper === 'WARN') return 'log-message warning';
  return 'log-message';
};

onMounted(() => {
  fetchLogs();
});
</script>

<style scoped>
/**
 * SystemLogsView 样式
 * 
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 中间为筛选条件卡片（filters-card）
 * - 底部为日志列表卡片（logs-card）
 * - 支持响应式设计
 * 
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 筛选表单样式：筛选条件的布局和对齐
 * 3. 表格样式：日志列表的展示样式
 * 4. 分页样式：分页组件的位置和间距
 * 5. 日志消息样式：不同级别日志的颜色区分
 * 6. 响应式样式：移动端适配
 */

.system-logs-view {
  padding: 20px;
}

.filters-card {
  margin-top: 24px;
  margin-bottom: 20px;
}

.filter-form {
  padding: 10px 0;
}

.logs-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.1rem;
  font-weight: 600;
}

.card-header i {
  color: #667eea;
}

.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.log-message {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
  line-height: 1.6;
}

.log-message.error {
  color: #f56c6c;
  font-weight: 500;
}

.log-message.warning {
  color: #e6a23c;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .system-logs-view {
    padding: 12px;
  }
  
  .filter-form {
    flex-direction: column;
  }
  
  .filter-form :deep(.el-form-item) {
    margin-right: 0;
    margin-bottom: 10px;
  }
}
</style>
