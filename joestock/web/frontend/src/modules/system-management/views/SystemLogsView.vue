<template>
  <div class="system-logs-view">
    <el-card shadow="always">
      <template #header>
        <div class="card-header">
          <i class="fa fa-file-text"></i>
          <span>系统日志</span>
        </div>
      </template>
      <el-alert
        title="系统日志功能开发中"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          <p>系统日志功能正在开发中，敬请期待。</p>
        </template>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
// 系统日志视图
</script>

<style scoped>
.system-logs-view {
  padding: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
  font-weight: 600;
}
</style>

