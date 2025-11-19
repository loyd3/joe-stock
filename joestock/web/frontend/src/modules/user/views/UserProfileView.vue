<template>
  <div class="user-profile-view">
    <el-card shadow="always">
      <template #header>
        <div class="card-header">
          <i class="fa fa-user"></i>
          <span>个人资料</span>
        </div>
      </template>
      <el-alert
        title="个人资料功能开发中"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          <p>个人资料功能正在开发中，敬请期待。</p>
        </template>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
// 用户资料视图
</script>

<style scoped>
.user-profile-view {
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

