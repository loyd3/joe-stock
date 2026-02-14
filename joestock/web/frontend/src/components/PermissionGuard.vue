<template>
  <!--
    权限守卫组件
    根据用户权限控制内容的显示/隐藏
  -->
  <!-- 有权限时显示插槽内容 -->
  <slot v-if="hasPermission" />
  <!-- 无权限时显示空状态提示 -->
  <el-empty v-else description="您没有权限访问此内容" />
</template>

<script setup lang="ts">
/**
 * PermissionGuard 权限守卫组件
 *
 * 功能说明：
 * 本组件用于控制页面或功能的访问权限，根据用户的认证状态和权限级别
 * 决定显示内容或提示无权限信息。
 *
 * 使用场景：
 * - 需要管理员权限才能访问的管理后台页面
 * - 需要特定权限才能使用的功能按钮或模块
 * - 需要登录才能查看的内容
 *
 * 权限检查逻辑：
 * 1. 如果设置了 requireAdmin，检查用户是否为管理员
 * 2. 如果设置了 permission，检查用户是否拥有指定权限
 * 3. 如果以上都未设置，仅检查用户是否已认证（登录）
 *
 * 使用示例：
 * ```vue
 * <!-- 仅管理员可见 -->
 * <PermissionGuard :require-admin="true">
 *   <AdminPanel />
 * </PermissionGuard>
 *
 * <!-- 需要特定权限 -->
 * <PermissionGuard permission="stock:trade">
 *   <TradeButton />
 * </PermissionGuard>
 *
 * <!-- 仅登录用户可见 -->
 * <PermissionGuard>
 *   <UserProfile />
 * </PermissionGuard>
 * ```
 */

import { computed } from 'vue';
import { useUserStore } from '@/stores/user';

/**
 * 组件属性定义
 */
const props = defineProps<{
  /**
   * 所需权限标识符
   * 例如：'stock:trade', 'user:manage', 'system:config' 等
   */
  permission?: string;
  /**
   * 是否要求管理员权限
   * 设置为 true 时，仅管理员可访问
   */
  requireAdmin?: boolean;
}>();

/**
 * 用户状态管理 store
 * 提供用户认证状态、权限信息和角色信息
 */
const userStore = useUserStore();

/**
 * 计算属性：检查用户是否有权限
 *
 * 权限检查优先级：
 * 1. requireAdmin - 检查是否为管理员
 * 2. permission - 检查是否拥有指定权限
 * 3. 默认 - 检查是否已认证
 *
 * @returns {boolean} 是否有权限访问
 */
const hasPermission = computed(() => {
  // 优先检查管理员权限
  if (props.requireAdmin) {
    return userStore.isAdmin;
  }
  // 检查特定权限
  if (props.permission) {
    return userStore.hasPermission(props.permission);
  }
  // 默认检查是否已登录
  return userStore.isAuthenticated;
});
</script>
