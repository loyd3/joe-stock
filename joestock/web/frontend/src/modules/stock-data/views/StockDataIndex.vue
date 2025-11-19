<template>
  <div class="stock-data-index">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-database banner-icon"></i>
          股票数据模块
        </h1>
        <p class="banner-subtitle">
          股票数据查询、管理和技术指标分析
        </p>
      </div>
    </el-card>

    <el-row :gutter="20" class="module-cards">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/management')">
          <div class="card-icon">
            <i class="fa fa-cog"></i>
          </div>
          <h3>数据管理</h3>
          <p>管理和查看股票数据表</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/indicators')">
          <div class="card-icon">
            <i class="fa fa-line-chart"></i>
          </div>
          <h3>技术指标</h3>
          <p>查看和分析技术指标</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card" @click="navigateTo('/stock-data/table')">
          <div class="card-icon">
            <i class="fa fa-table"></i>
          </div>
          <h3>数据表</h3>
          <p>浏览股票数据表</p>
        </el-card>
      </el-col>
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="module-card integration-card" @click="navigateTo('/stock-data/integration')">
          <div class="card-icon">
            <i class="fa fa-puzzle-piece"></i>
          </div>
          <h3>数据整合</h3>
          <p>整合所有数据供AI选股</p>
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
.stock-data-index {
  padding: 20px;
}

.hero-banner {
  margin-bottom: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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

.integration-card {
  border: 2px solid #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
}

.integration-card:hover {
  border-color: #764ba2;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
}
</style>

