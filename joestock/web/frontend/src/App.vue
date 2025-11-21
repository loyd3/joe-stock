<template>
  <router-view v-if="isLoginPage" />
  <AppLayout v-else />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import AppLayout from '@/layouts/AppLayout.vue';

const route = useRoute();

// 判断是否是登录页面（不需要布局）
const isLoginPage = computed(() => {
  return route.path === '/login';
});
</script>

