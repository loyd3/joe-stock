<template>
  <!--
    UserProfileView - 用户资料视图

    用途：展示和编辑用户个人信息
    功能：查看个人资料、编辑用户信息（功能开发中）
  -->
  <div class="user-profile-view">
    <!-- 个人资料卡片 -->
    <el-card shadow="always">
      <template #header>
        <div class="card-header">
          <i class="fa fa-user"></i>
          <span>个人资料</span>
        </div>
      </template>
      <!-- 功能开发中提示 -->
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
/**
 * UserProfileView 用户资料视图组件
 *
 * 功能说明：
 * 本组件用于展示和编辑用户个人信息。
 * 目前功能正在开发中，仅显示占位提示。
 *
 * 规划功能：
 * 1. 展示用户基本信息（用户名、邮箱、手机号等）
 * 2. 编辑个人资料
 * 3. 修改密码
 * 4. 上传头像
 * 5. 绑定第三方账号
 *
 * 数据流向：
 * 1. 组件挂载时获取用户资料
 * 2. 用户编辑资料后提交到后端
 * 3. 更新本地用户状态
 *
 * 依赖API（规划中）：
 * - getUserProfile: 获取用户资料
 * - updateUserProfile: 更新用户资料
 * - uploadAvatar: 上传头像
 * - changePassword: 修改密码
 */

// 用户资料视图 - 功能开发中
</script>

<style scoped>
/**
 * UserProfileView 样式
 *
 * 布局特点：
 * - 整体采用卡片式布局
 * - 简洁的页面结构
 * - 居中的内容展示
 *
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 卡片头部样式：标题和图标的对齐
 */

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

