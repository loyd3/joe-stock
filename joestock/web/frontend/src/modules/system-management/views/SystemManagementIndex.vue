<template>
  <div class="system-management-index">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-cogs banner-icon"></i>
          系统管理模块
        </h1>
        <p class="banner-subtitle">
          日志管理和系统监控
        </p>
      </div>
    </el-card>

    <el-row :gutter="20" class="module-cards">
      <!-- 隐藏系统设置卡片 -->
      <!-- <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/system/settings')">
          <div class="card-icon">
            <i class="fa fa-cog"></i>
          </div>
          <h3>系统设置</h3>
          <p>配置系统参数和选项</p>
        </el-card>
      </el-col> -->
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/system/logs')">
          <div class="card-icon">
            <i class="fa fa-file-text"></i>
          </div>
          <h3>系统日志</h3>
          <p>查看和管理系统日志</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/system/menu')">
          <div class="card-icon">
            <i class="fa fa-list"></i>
          </div>
          <h3>菜单管理</h3>
          <p>管理右侧边栏菜单的显示、排序和链接</p>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router';

const router = useRouter();

const navigateTo = (path: string) => {
  router.push(path);
};
</script>

<style scoped>
.system-management-index {
  padding: 20px;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border: none;
}

.hero-content {
  text-align: center;
  color: white;
  padding: 40px 20px;
}

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color:#fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.2rem;
  margin: 0;
  opacity: 0.9;
}

.module-cards {
  margin-top: 24px;
}

.module-card {
  cursor: pointer;
  transition: all 0.3s ease;
  text-align: center;
  padding: 24px;
}

.module-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.card-icon {
  font-size: 3rem;
  color: var(--color-primary);
  margin-bottom: 16px;
}

.module-card h3 {
  margin: 0 0 8px 0;
  font-size: 1.3rem;
  color: #1a1a1a;
}

.module-card p {
  margin: 0;
  color: #666;
  font-size: 0.95rem;
}
</style>

