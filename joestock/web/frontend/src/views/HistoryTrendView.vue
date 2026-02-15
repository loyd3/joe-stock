<template>
  <div class="history-trend-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <div class="banner-left">
          <h1 class="banner-title">
            <i class="fa fa-line-chart banner-icon"></i>
            历史数据变迁
          </h1>
          <p class="banner-subtitle">
            追踪市场历史趋势，洞察数据变化规律
          </p>
        </div>
      </div>
    </el-card>

    <!-- 历史趋势面板 -->
    <HistoryTrendPanel />
  </div>
</template>

<script setup lang="ts">
import HistoryTrendPanel from '@/components/daily-overview/HistoryTrendPanel.vue';
</script>

<style scoped>
.history-trend-view {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

/* 顶部横幅 */
.hero-banner {
  margin-bottom: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.banner-left {
  flex: 1;
}

.banner-title {
  font-size: 32px;
  font-weight: bold;
  margin: 0 0 10px 0;
  display: flex;
  align-items: center;
}

.banner-icon {
  margin-right: 15px;
  font-size: 36px;
}

.banner-subtitle {
  font-size: 16px;
  margin: 0;
  opacity: 0.9;
}
</style>
