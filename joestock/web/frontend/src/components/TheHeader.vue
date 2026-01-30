<template>
  <el-header class="app-shell__header">
    <div class="header-left">
      <div class="logo">
        <i class="fa fa-line-chart" />
        <span>joestock</span>
      </div>
      <el-button
        type="primary"
        size="default"
        :loading="isFetching"
        :disabled="isFetching"
        class="data-fetch-btn"
        @click="openFetchDateDialog"
      >
        <i class="fa fa-download"></i>
        <span class="data-fetch-text">{{ isFetching ? '获取中...' : '获取数据' }}</span>
      </el-button>

    <!-- 获取数据日期选择弹窗 -->
    <el-dialog
      v-model="showFetchDateDialog"
      title="选择获取数据的日期"
      width="420px"
      class="fetch-date-dialog"
      :close-on-click-modal="true"
      destroy-on-close
      :append-to-body="true"
      @closed="onFetchDateDialogClosed"
    >
      <div class="fetch-date-form">
        <el-radio-group v-model="fetchDateMode" class="fetch-date-mode">
          <el-radio label="today">今天（默认）</el-radio>
          <el-radio label="single">指定单日</el-radio>
          <el-radio label="range">日期范围</el-radio>
        </el-radio-group>
        <el-date-picker
          v-if="fetchDateMode === 'single'"
          v-model="fetchSingleDate"
          type="date"
          value-format="YYYY-MM-DD"
          placeholder="选择日期"
          class="fetch-date-picker"
        />
        <el-date-picker
          v-if="fetchDateMode === 'range'"
          v-model="fetchDateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          class="fetch-date-picker range"
        />
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showFetchDateDialog = false">取消</el-button>
          <el-button type="primary" @click="confirmDataFetch">确定获取</el-button>
        </span>
      </template>
    </el-dialog>
      <el-button text @click="$emit('reload')">
        <i style="font-size: 1.8rem;" class="fa fa-home" />
      </el-button>
      <!-- <h1 class="page-title">{{ title }}</h1> -->
    </div>
    <div class="header-right">
      <!-- 用户信息 -->
      <div 
        v-if="userStore.isAuthenticated && userStore.user" 
        class="user-info"
        @click="handleUserInfoClick"
      >
        <el-avatar :size="32" :src="userStore.user.avatar || ''" class="user-avatar">
          <i class="fa fa-user"></i>
        </el-avatar>
        <span class="username">{{ userStore.user.nickname || userStore.user.username }}</span>
      </div>
      <!-- 退出按钮 -->
      <el-button
        v-if="userStore.isAuthenticated"
        type="danger"
        text
        :loading="logoutLoading"
        class="logout-btn"
        @click="handleLogout"
      >
        <i class="fa fa-sign-out"></i>
        <span class="logout-text">退出</span>
      </el-button>
    </div>

    <!-- 数据获取状态弹窗 -->
    <el-dialog
      v-model="showStatusDialog"
      title="数据获取状态"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="!isFetching"
      :modal="true"
      :modal-append-to-body="true"
      :append-to-body="true"
      :lock-scroll="true"
      width="500px"
      class="data-fetch-dialog"
    >
      <div class="dialog-content">
        <div class="status-icon-wrapper">
          <i 
            v-if="fetchStatus?.type === 'success'" 
            class="fa fa-check-circle status-icon success"
          ></i>
          <i 
            v-else-if="fetchStatus?.type === 'error'" 
            class="fa fa-times-circle status-icon error"
          ></i>
          <i 
            v-else 
            class="fa fa-spinner status-icon loading"
          ></i>
        </div>
        <div class="status-message">
          <p class="status-title">
            {{ getStatusTitle() }}
          </p>
          <p v-if="fetchStatus" class="status-detail">
            {{ fetchStatus.message }}
          </p>
          <div class="status-progress">
            <el-progress 
              :percentage="taskProgress" 
              :status="taskProgress === 100 ? 'success' : undefined"
              :stroke-width="8"
            />
          </div>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button 
            v-if="!isFetching" 
            type="primary" 
            size="large"
            class="dialog-confirm-btn"
            @click="closeStatusDialog"
          >
            <i class="fa fa-check"></i>
            <span style="margin-left: 10px;">确定</span>
          </el-button>
        </div>
      </template>
    </el-dialog>
  </el-header>
</template>

<script setup lang="ts">
import { defineProps, ref, provide, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { executeDataFetch, fetchTaskStatus, getTodayDateString } from '@/api/modules/dashboard';
import type { ExecuteDataFetchOptions } from '@/api/modules/dashboard';
import { useUserStore } from '@/stores/user';

const props = defineProps<{ title?: string }>();
const router = useRouter();
const userStore = useUserStore();
const logoutLoading = ref(false);

// 数据获取相关状态
const isFetching = ref(false);
const fetchStatus = ref<{ type: 'success' | 'warning' | 'info' | 'error'; message: string } | null>(null);
const taskStatusInterval = ref<number | null>(null);
const showStatusDialog = ref(false);
const taskProgress = ref(0);

// 获取数据日期选择弹窗
const showFetchDateDialog = ref(false);
const fetchDateMode = ref<'today' | 'single' | 'range'>('today');
const fetchSingleDate = ref<string>(getTodayDateString());
const fetchDateRange = ref<[string, string] | null>(null);

const openFetchDateDialog = () => {
  if (isFetching.value) return;
  showFetchDateDialog.value = true;
};

const onFetchDateDialogClosed = () => {
  fetchDateMode.value = 'today';
  fetchSingleDate.value = getTodayDateString();
  fetchDateRange.value = null;
};

// 提供给子组件使用
provide('dataFetchState', {
  isFetching,
  fetchStatus,
  showStatusDialog,
  taskProgress
});


const handleUserInfoClick = () => {
  router.push('/user/account-settings');
};

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    logoutLoading.value = true;
    try {
      await userStore.logout();
      ElMessage.success('已退出登录');
      // 跳转到登录页面
      router.push('/login');
    } catch (error: any) {
      ElMessage.error(error.response?.data?.message || '退出登录失败');
    } finally {
      logoutLoading.value = false;
    }
  } catch {
    // 用户取消
  }
};

const buildFetchOptions = (): ExecuteDataFetchOptions | undefined => {
  if (fetchDateMode.value === 'today') return undefined;
  if (fetchDateMode.value === 'single' && fetchSingleDate.value) {
    return { date: fetchSingleDate.value };
  }
  if (fetchDateMode.value === 'range' && fetchDateRange.value && fetchDateRange.value.length === 2) {
    const [start, end] = fetchDateRange.value;
    if (start && end) return { date_start: start, date_end: end };
  }
  return undefined;
};

const confirmDataFetch = () => {
  showFetchDateDialog.value = false;
  handleDataFetch(buildFetchOptions());
};

const handleDataFetch = async (options?: ExecuteDataFetchOptions) => {
  if (isFetching.value) {
    return;
  }

  try {
    isFetching.value = true;
    showStatusDialog.value = true;
    taskProgress.value = 0;
    fetchStatus.value = {
      type: 'info',
      message: '正在启动数据获取任务...'
    };

    const result = await executeDataFetch(options);
    
    // 检查 result 是否存在
    if (!result) {
      fetchStatus.value = {
        type: 'error',
        message: '启动任务失败：服务器返回空响应'
      };
      taskProgress.value = 0;
      isFetching.value = false;
      return;
    }
    
    if (typeof (result as any).has_new_data !== 'undefined' && (result as any).has_new_data === false) {
      fetchStatus.value = {
        type: 'info',
        message: result.message || '没有新的数据需要更新'
      };
      taskProgress.value = 0;
      isFetching.value = false;
      showStatusDialog.value = false;
      ElMessage.info(result.message || '没有新的数据需要更新');
      return;
    }
    
    // 检查 result.status 是否存在
    if (!result.status) {
      console.warn('executeDataFetch 返回的对象缺少 status 字段:', result);
      fetchStatus.value = {
        type: 'error',
        message: `启动任务失败：响应格式错误 - ${JSON.stringify(result)}`
      };
      taskProgress.value = 0;
      isFetching.value = false;
      return;
    }
    
    if (result.status === 'success') {
      fetchStatus.value = {
        type: 'info',
        message: `任务已启动，任务ID: ${result.task_id}`
      };
      taskProgress.value = 10;
      
      // 开始轮询任务状态
      if (result.task_id) {
        startTaskStatusPolling(result.task_id);
      } else {
        fetchStatus.value = {
          type: 'error',
          message: '启动任务失败：未返回任务ID'
        };
        taskProgress.value = 0;
        isFetching.value = false;
      }
    } else {
      fetchStatus.value = {
        type: 'error',
        message: result.message || '启动任务失败'
      };
      taskProgress.value = 0;
      isFetching.value = false;
    }
  } catch (error) {
    fetchStatus.value = {
      type: 'error',
      message: error instanceof Error ? error.message : '执行数据获取失败'
    };
    taskProgress.value = 0;
    isFetching.value = false;
  }
};

const startTaskStatusPolling = (taskId: string) => {
  // 清除之前的轮询
  if (taskStatusInterval.value) {
    clearInterval(taskStatusInterval.value);
  }

  // 每3秒轮询一次任务状态
  taskStatusInterval.value = window.setInterval(async () => {
    try {
      const status = await fetchTaskStatus(taskId);
      
      // 检查 status 是否存在
      if (!status) {
        console.warn('获取任务状态返回 undefined');
        fetchStatus.value = {
          type: 'error',
          message: '无法获取任务状态，服务器返回空响应'
        };
        isFetching.value = false;
        if (taskStatusInterval.value) {
          clearInterval(taskStatusInterval.value);
          taskStatusInterval.value = null;
        }
        return;
      }
      
      // 检查 status.status 是否存在
      if (!status.status) {
        console.warn('任务状态对象缺少 status 字段:', status);
        fetchStatus.value = {
          type: 'error',
          message: `任务状态格式错误: ${JSON.stringify(status)}`
        };
        isFetching.value = false;
        if (taskStatusInterval.value) {
          clearInterval(taskStatusInterval.value);
          taskStatusInterval.value = null;
        }
        return;
      }
      
      if (status.status === 'completed') {
        taskProgress.value = 100;
        if (typeof status.has_new_data !== 'undefined' && status.has_new_data === false) {
          fetchStatus.value = {
            type: 'info',
            message: `任务执行完成，但没有新的数据更新`
          };
        } else {
          fetchStatus.value = {
            type: 'success',
            message: `任务执行成功！完成时间: ${status.end_time || '未知'}`
          };
          if (typeof status.has_new_data !== 'undefined' && status.has_new_data === true) {
            window.dispatchEvent(new CustomEvent('data-refresh', { detail: { taskId, time: Date.now() } }));
          }
        }
        isFetching.value = false;
        if (taskStatusInterval.value) {
          clearInterval(taskStatusInterval.value);
          taskStatusInterval.value = null;
        }
        // 不自动关闭弹窗，让用户手动关闭
      } else if (status.status === 'failed') {
        taskProgress.value = 0;
        fetchStatus.value = {
          type: 'error',
          message: `任务执行失败: ${status.message || '未知错误'}`
        };
        isFetching.value = false;
        if (taskStatusInterval.value) {
          clearInterval(taskStatusInterval.value);
          taskStatusInterval.value = null;
        }
      } else if (status.status === 'running') {
        // 更新进度（根据任务执行时间估算，这里简化处理）
        if (taskProgress.value < 90) {
          taskProgress.value = Math.min(taskProgress.value + 5, 90);
        }
        fetchStatus.value = {
          type: 'info',
          message: `任务执行中... ${status.message || ''}`
        };
      }
    } catch (error: any) {
      fetchStatus.value = {
        type: 'error',
        message: error instanceof Error ? error.message : '获取任务状态失败'
      };
      isFetching.value = false;
      if (taskStatusInterval.value) {
        clearInterval(taskStatusInterval.value);
        taskStatusInterval.value = null;
      }
    }
  }, 3000);
};

const closeStatusDialog = () => {
  showStatusDialog.value = false;
  fetchStatus.value = null;
  taskProgress.value = 0;
};

const getStatusTitle = (): string => {
  if (fetchStatus.value?.type === 'success') {
    return '数据获取完成';
  } else if (fetchStatus.value?.type === 'error') {
    return '数据获取失败';
  } else {
    return '数据获取中';
  }
};

// 组件卸载时清除轮询
onUnmounted(() => {
  if (taskStatusInterval.value) {
    clearInterval(taskStatusInterval.value);
  }
});

// 暴露给模板使用
defineExpose({
  isFetching,
  fetchStatus,
  showStatusDialog,
  taskProgress,
  getStatusTitle,
  closeStatusDialog
});
</script>

<style scoped>
.app-shell__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  background: linear-gradient(180deg, rgba(255,255,255,0.7), rgba(255,255,255,0.55));
  border-bottom: 1px solid rgba(15, 23, 42, 0.04);
  backdrop-filter: blur(6px);
}

.header-left { display: flex; align-items: center; gap: 12px; }

.header-right { 
  display: flex; 
  align-items: center; 
  justify-content: center;
  gap: 12px; 
}

.user-info {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 4px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  position: unset;
}

.user-info:hover {
  background: rgba(99, 102, 241, 0.1);
  transform: translateY(-1px);
}

.user-avatar {
  border: 2px solid rgba(99, 102, 241, 0.2);
  transition: all 0.3s ease;
}

.user-info:hover .user-avatar {
  border-color: rgba(99, 102, 241, 0.4);
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.2);
}

.username {
  font-size: 0.9rem;
  font-weight: 500;
  color: #606266;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.logout-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  transition: all 0.3s ease;
  color: #f56c6c;
}

.logout-btn:hover {
  background: rgba(245, 108, 108, 0.1);
  color: #f56c6c;
}

.logout-btn i {
  font-size: 1rem;
}

.logout-text {
  font-size: 0.9rem;
  font-weight: 500;
  margin-right: 10px;
}

.logo { display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--color-primary); }

.logo i { font-size: 1.1rem; }

.logo span { font-size: 1rem; }

.page-title { font-size: 1.2rem; margin: 0; font-weight: 600; }

.favorites-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  transition: all 0.3s ease;
  color: #f39c12;
}

.favorites-btn:hover {
  background: rgba(243, 156, 18, 0.1);
  color: #f39c12;
}

.favorites-btn i {
  font-size: 1rem;
}

.favorites-text {
  font-size: 0.9rem;
  font-weight: 500;
}

.settings-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.settings-btn:hover {
  background: rgba(99, 102, 241, 0.1);
  color: var(--color-primary);
}

.settings-btn i {
  font-size: 1rem;
}

.settings-text {
  font-size: 0.9rem;
  font-weight: 500;
  margin-left: 10px;
}

.data-fetch-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  transition: all 0.3s ease;
  font-weight: 500;
  background: linear-gradient(135deg, #667eea, #764ba2) !important;
  border: none !important;
  color: white !important;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3) !important;
}

.data-fetch-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4) !important;
  background: linear-gradient(135deg, #667eea, #764ba2) !important;
}

.data-fetch-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.data-fetch-btn i {
  font-size: 1rem;
}

.data-fetch-text {
  font-size: 0.9rem;
  font-weight: 500;
  margin-left: 10px;
}

.fetch-date-form { padding: 8px 0; }
.fetch-date-mode { }
.fetch-date-picker { width: 100%; }
.fetch-date-picker.range { width: 100%; }
.fetch-date-dialog .el-dialog__body { padding-top: 12px; }
.fetch-date-dialog .dialog-footer { display: flex; justify-content: flex-end; gap: 8px; }

</style>

<style>
/* 数据获取状态弹窗全局样式 - 因为 el-dialog 挂载到 body，需要使用全局样式 */
/* 确保遮罩层覆盖整个页面 - Element Plus Dialog 的遮罩层默认会覆盖，这里确保样式正确 */
/* 当弹窗显示时，遮罩层会自动创建，确保它覆盖整个页面 */
.el-overlay {
  position: fixed !important;
  top: 0 !important;
  left: 0 !important;
  width: 100vw !important;
  height: 100vh !important;
  z-index: 2000 !important;
}

/* 确保弹窗在遮罩层之上 */
.data-fetch-dialog.el-dialog {
  border-radius: 24px;
  overflow: hidden;
  z-index: 2001 !important;
  position: relative !important;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3) !important;
  border: none !important;
  padding: 0 0 10px 0!important;
}

.data-fetch-dialog .el-dialog__header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 2rem 2.5rem;
  margin: 0;
  border-bottom: none;
  position: relative;
}

.data-fetch-dialog .el-dialog__header::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: rgba(255, 255, 255, 0.2);
}

.data-fetch-dialog .el-dialog__title {
  color: white;
  font-weight: 700;
  font-size: 1.3rem;
  letter-spacing: 0.5px;
}

.data-fetch-dialog .el-dialog__headerbtn {
  top: 1.5rem;
  right: 1.5rem;
  width: 32px;
  height: 32px;
  line-height: 36px;
  border-radius: 50%;
  text-align: center;
  background: rgba(255, 255, 255, 0.2);
  transition: all 0.3s ease;
}

.data-fetch-dialog .el-dialog__headerbtn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: rotate(90deg);
}

.data-fetch-dialog .el-dialog__headerbtn .el-dialog__close {
  color: white;
  font-size: 1.1rem;
  font-weight: 600;
}

.data-fetch-dialog .el-dialog__body {
  padding: 2.5rem;
  background: #ffffff;
}

/* 获取数据日期选择弹窗 */
.fetch-date-dialog.el-dialog {
  border-radius: 12px;
  overflow: hidden;
}
.fetch-date-dialog .el-dialog__body {
  padding: 20px 24px;
}
.fetch-date-dialog .fetch-date-form {
  padding: 0;
}

.fetch-date-dialog .fetch-date-picker {
  width: 100%;
}
.fetch-date-dialog .el-dialog__footer {
  padding: 12px 24px 20px;
}

.data-fetch-dialog .dialog-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 0.5rem 0;
}

.data-fetch-dialog .status-icon-wrapper {
  margin-bottom: 2rem;
  position: relative;
}

.data-fetch-dialog .status-icon {
  font-size: 5rem;
  animation: data-fetch-rotate 2s linear infinite;
  display: inline-block;
  position: relative;
  z-index: 1;
}

/* 成功图标样式 */
.data-fetch-dialog .status-icon.success {
  color: #67c23a;
  animation: none;
  filter: drop-shadow(0 4px 12px rgba(103, 194, 58, 0.3));
}

/* 错误图标样式 */
.data-fetch-dialog .status-icon.error {
  color: #f56c6c;
  animation: none;
  filter: drop-shadow(0 4px 12px rgba(245, 108, 108, 0.3));
}

/* 加载图标样式 */
.data-fetch-dialog .status-icon.loading {
  color: #667eea;
  animation: data-fetch-rotate 1s linear infinite;
  filter: drop-shadow(0 4px 12px rgba(102, 126, 234, 0.3));
}

@keyframes data-fetch-rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.data-fetch-dialog .status-message {
  width: 100%;
  max-width: 100%;
}

.data-fetch-dialog .status-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1a1a1a;
  margin: 0 0 1.2rem 0;
  letter-spacing: 0.3px;
}

.data-fetch-dialog .status-detail {
  font-size: 1rem;
  color: #606266;
  margin: 0 0 2rem 0;
  line-height: 1.8;
  min-height: 3rem;
  padding: 1rem 1.5rem;
  background: #f5f7fa;
  border-radius: 12px;
}

.data-fetch-dialog .status-progress {
  width: 100%;
  margin-top: 0;
  padding: 1.5rem 0 0.5rem 0;
}

.data-fetch-dialog .status-progress .el-progress {
  width: 100%;
}

.data-fetch-dialog .status-progress .el-progress-bar__outer {
  background-color: #e8ecf0;
  border-radius: 12px;
  height: 14px;
  overflow: hidden;
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.06);
}

.data-fetch-dialog .status-progress .el-progress-bar__inner {
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  transition: width 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
  position: relative;
  overflow: hidden;
}

.data-fetch-dialog .status-progress .el-progress-bar__inner::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(255, 255, 255, 0.3),
    transparent
  );
  animation: shimmer 2s infinite;
}

@keyframes shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}

.data-fetch-dialog .status-progress .el-progress__text {
  font-size: 0.95rem;
  font-weight: 700;
  color: #667eea;
}

/* 弹窗底部按钮 */
.data-fetch-dialog .dialog-footer {
  display: flex;
  justify-content: center;
  padding: 1.5rem 0 0 0;
  border-top: 1px solid #e8ecf0;
  margin: 0 0 1rem 0
}

.data-fetch-dialog .dialog-confirm-btn {
  min-width: 120px;
  height: 44px;
  font-size: 1rem;
  font-weight: 600;
  border-radius: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  border: none !important;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4) !important;
  transition: all 0.3s ease !important;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.data-fetch-dialog .dialog-confirm-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5) !important;
}

.data-fetch-dialog .dialog-confirm-btn i {
  font-size: 0.9rem;
}

/* 响应式优化 */
@media (max-width: 600px) {
  .data-fetch-dialog.el-dialog {
    width: 90% !important;
    margin: 0 auto;
  }
  
  .data-fetch-dialog .el-dialog__body {
    padding: 1.5rem;
  }
  
  .data-fetch-dialog .status-icon {
    font-size: 4rem;
  }
  
  .data-fetch-dialog .status-title {
    font-size: 1.3rem;
  }
}

/* compact header on small screens */
@media (max-width: 720px) {
  .page-title { display: none; }
  .settings-text { display: none; }
  .favorites-text { display: none; }
  .data-fetch-text { display: none; }
  .logout-text { display: none; }
  .username { display: none; }
  .settings-btn,
  .favorites-btn,
  .data-fetch-btn,
  .logout-btn {
    padding: 8px;
    min-width: auto;
  }
  
  .user-info {
    padding: 4px 8px;
  }
}
</style>
