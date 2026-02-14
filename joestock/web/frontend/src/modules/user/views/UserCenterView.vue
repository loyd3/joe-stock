<template>
  <div class="user-center-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-user banner-icon"></i>
          用户中心
        </h1>
        <p class="banner-subtitle">
          个人信息、收藏和管理
        </p>
      </div>
    </el-card>

    <el-row :gutter="20" class="module-cards">
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/user/profile')">
          <div class="card-icon">
            <i class="fa fa-user"></i>
          </div>
          <h3>个人资料</h3>
          <p>查看和编辑个人信息</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/user/favorites')">
          <div class="card-icon">
            <i class="fa fa-star"></i>
          </div>
          <h3>我的收藏</h3>
          <p>管理收藏的股票和数据</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-tracking')">
          <div class="card-icon">
            <i class="fa fa-eye"></i>
          </div>
          <h3>股票追踪</h3>
          <p>追踪关注股票的K线与AI分析</p>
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
.user-center-view {
  padding: 20px;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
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

