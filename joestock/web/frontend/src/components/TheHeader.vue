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
    <div class="header-right">
      <el-button
        type="primary"
        text
        @click="handleSettingsClick"
        class="settings-btn"
      >
        <i class="fa fa-cog" />
        <span class="settings-text">设置</span>
      </el-button>
    </div>
  </el-header>
</template>

<script setup lang="ts">
import { defineProps } from 'vue';
import { useRouter } from 'vue-router';

const props = defineProps<{ title?: string }>();
const router = useRouter();

const handleSettingsClick = () => {
  router.push('/ai-config');
};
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

.header-right { display: flex; align-items: center; gap: 12px; }

.logo { display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--color-primary); }

.logo i { font-size: 1.1rem; }

.logo span { font-size: 1rem; }

.page-title { font-size: 1.2rem; margin: 0; font-weight: 600; }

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
}

/* compact header on small screens */
@media (max-width: 720px) {
  .page-title { display: none; }
  .settings-text { display: none; }
  .settings-btn {
    padding: 8px;
    min-width: auto;
  }
}
</style>
