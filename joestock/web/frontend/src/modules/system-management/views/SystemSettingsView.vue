<template>
  <div class="system-settings-view">
    <el-card shadow="always">
      <template #header>
        <div class="card-header">
          <i class="fa fa-cog"></i>
          <span>系统设置</span>
        </div>
      </template>
      <el-alert
        title="系统设置功能开发中"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          <p>系统设置功能正在开发中，敬请期待。</p>
        </template>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
// 系统设置视图
</script>

<style scoped>
.system-settings-view {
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

