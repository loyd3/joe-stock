<template>
  <slot v-if="hasPermission" />
  <el-empty v-else description="您没有权限访问此内容" />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useUserStore } from '@/stores/user';

const props = defineProps<{
  permission?: string;
  requireAdmin?: boolean;
}>();

const userStore = useUserStore();

const hasPermission = computed(() => {
  if (props.requireAdmin) {
    return userStore.isAdmin;
  }
  if (props.permission) {
    return userStore.hasPermission(props.permission);
  }
  return userStore.isAuthenticated;
});
</script>

