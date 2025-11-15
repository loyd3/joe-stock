<template>
  <el-header class="app-shell__header">
    <div class="header-left">
      <div class="logo">
        <i class="fa fa-line-chart" />
        <span>joestock</span>
      </div>
      <el-button text @click="$emit('reload')">
        <i class="fa fa-refresh" />
      </el-button>
      <h1 class="page-title">{{ title }}</h1>
    </div>

    <el-space>
      <el-button type="primary" round @click="$emit('open-docs')">
        <i class="fa fa-book" /> 文档
      </el-button>
    </el-space>
  </el-header>
</template>

<script setup lang="ts">
import { defineProps } from 'vue';

const props = defineProps<{ title?: string }>();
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

.logo { display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--color-primary); }

.logo i { font-size: 1.1rem; }

.logo span { font-size: 1rem; }

.page-title { font-size: 1.2rem; margin: 0; font-weight: 600; }

/* compact header on small screens */
@media (max-width: 720px) {
  .page-title { display: none; }
}
</style>
