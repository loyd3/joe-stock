<template>
  <div class="stock-detail-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-info-circle banner-icon"></i>
          股票详情
        </h1>
        <p class="banner-subtitle">
          股票代码：{{ stockCode || '-' }}
        </p>
      </div>
    </el-card>

    <!-- 操作按钮栏 -->
    <el-card shadow="hover" class="action-card">
      <div class="action-buttons">
        <el-button
          type="info"
          :disabled="!stockCode"
          @click="openBaiduGushitong"
        >
          <i class="fa fa-external-link"></i> 百度股市通（新窗口）
        </el-button>
        <el-button
          type="primary"
          :disabled="!stockCode"
          @click="goToAIAnalysis"
        >
          <i class="fa fa-magic"></i> AI分析
        </el-button>
        <el-button
          :type="isFavorite ? 'success' : 'warning'"
          :disabled="!stockCode"
          :loading="favoriteLoading"
          @click="toggleFavorite"
        >
          <i class="fa" :class="isFavorite ? 'fa-star' : 'fa-star-o'"></i>
          {{ isFavorite ? '已收藏' : '收藏' }}
        </el-button>
        <el-button
          type="primary"
          :disabled="!stockCode"
          :loading="refreshLoading"
          @click="refreshStockData"
        >
          <i class="fa fa-refresh"></i> 刷新数据
        </el-button>
      </div>
    </el-card>

    <!-- Tab导航栏 - 独立显示（仅保留百度股市通） -->
    <div class="tabs-container">
      <el-tabs v-model="activeTab" class="standalone-tabs">
        <el-tab-pane name="baidu">
          <template #label>
            <span class="tab-label">
              <i class="fa fa-line-chart tab-icon"></i>
              <span>百度股市通</span>
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 内容区域：仅百度股市通 -->
    <el-card shadow="hover" class="content-card">
      <div class="tab-content">
        <iframe
          v-if="stockCode"
          class="baidu-gushitong-iframe"
          :src="baiduGushitongUrl"
          frameborder="0"
          width="100%"
          height="800"
        />
        <el-empty v-else description="请先选择股票" />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import http from '@/api/http';

const route = useRoute();
const router = useRouter();
const activeTab = ref('baidu');
const isFavorite = ref(false);
const favoriteLoading = ref(false);
const refreshLoading = ref(false);

const stockCode = computed(() => {
  return (route.params.code as string) || (route.query.code as string) || '';
});

const baiduGushitongUrl = computed(() => {
  if (!stockCode.value) return '';
  // 与顶部按钮保持同一跳转规则
  return `https://gushitong.baidu.com/stock/ab-${stockCode.value}`;
});

// 检查收藏状态
const checkFavoriteStatus = async () => {
  if (!stockCode.value) return;

  try {
    const response = await http.get('/api/favorites');
    if (response) {
      // response may be an array or an object with .data
      if (Array.isArray(response)) {
        isFavorite.value = response.some((fav: any) => fav.code === stockCode.value);
      } else if (response.data && Array.isArray(response.data)) {
        isFavorite.value = response.data.some((fav: any) => fav.code === stockCode.value);
      } else {
        isFavorite.value = false;
      }
    }
  } catch (error: any) {
    console.error('检查收藏状态失败:', error);
  }
};

// 进入页面和股票代码变化时，检查收藏状态
onMounted(() => {
  if (stockCode.value) {
    checkFavoriteStatus();
  }
});

watch(stockCode, (newCode, oldCode) => {
  if (newCode && newCode !== oldCode) {
    checkFavoriteStatus();
  }
});

// 切换收藏状态
const toggleFavorite = async () => {
  if (!stockCode.value) return;

  favoriteLoading.value = true;
  try {
    const otype = isFavorite.value ? '1' : '0';
    const response = await http.get('/control/attention', {
      params: {
        code: stockCode.value,
        otype
      }
    });

    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
    if (response && (response as any).status === 'success') {
      isFavorite.value = !isFavorite.value;
      ElMessage.success(isFavorite.value ? '已收藏' : '已取消收藏');
    } else {
      ElMessage.error('操作失败');
    }
  } catch (error: any) {
    console.error('收藏操作失败:', error);
    ElMessage.error('收藏操作失败: ' + (error.message || '未知错误'));
  } finally {
    favoriteLoading.value = false;
  }
};

// 刷新股票数据（仅触发后端任务，不在本页做额外请求）
const refreshStockData = async () => {
  if (!stockCode.value) return;

  refreshLoading.value = true;
  try {
    const response = await http.post('/api/task/execute', {
      task_type: 'all',
    });

    if (response && (response as any).status === 'success') {
      ElMessage.success('数据刷新任务已提交，请稍后在其他页面查看最新数据');
    } else {
      ElMessage.error((response as any)?.message || '数据刷新失败');
    }
  } catch (error: any) {
    ElMessage.error('刷新数据失败: ' + (error.message || '未知错误'));
  } finally {
    refreshLoading.value = false;
  }
};

// 跳转到 AI 分析（仅路由跳转）
const goToAIAnalysis = () => {
  if (!stockCode.value) {
    ElMessage.warning('请先选择股票');
    return;
  }

  router.push({
    path: '/ai-analysis',
    query: {
      code: stockCode.value,
      ...(route.query.name ? { name: route.query.name as string } : {})
    }
  });
};

// 打开百度股市通（新窗口）
const openBaiduGushitong = () => {
  if (!stockCode.value) return;
  const url = `https://gushitong.baidu.com/stock/ab-${stockCode.value}`;
  window.open(url, '_blank');
};


</script>

<style scoped>
.stock-detail-view {
  padding: 20px;
  margin: 0 auto;
}

.banner-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.action-card {
  margin-top: 24px;
  margin-bottom: 0;
}

.action-buttons {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

/* Tab容器 - 独立显示 */
.tabs-container {
  margin-top: 24px;
  margin-bottom: 0;
}

.content-card {
  margin-top: -1px;
  border-top: 1px solid #e4e7ed;
  border-left: 1px solid #e4e7ed;
  border-right: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
  border-radius: 0 0 8px 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

/* 独立的Tab样式 */
.standalone-tabs {
  background: #ffffff;
  border-radius: 8px 8px 0 0;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  padding: 20px 20px 0 20px;
  border: 1px solid #e4e7ed;
  border-bottom: 1px solid #e4e7ed;
}


.tab-content {
  padding: 20px;
}

.baidu-gushitong-iframe {
  border: none;
  width: 100%;
  min-height: 800px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.tab-icon {
  font-size: 16px;
  transition: transform 0.3s ease;
}

.price-positive {
  color: #f56c6c;
  font-weight: 600;
}

.price-negative {
  color: #67c23a;
  font-weight: 600;
}

.change-rate-positive {
  color: #f56c6c;
  font-weight: 600;
}

.change-rate-negative {
  color: #67c23a;
  font-weight: 600;
}

.indicators-content {
  padding: 10px 0;
}

.ai-analysis-content {
  padding: 10px 0;
}

.reasoning-text {
  line-height: 1.8;
  color: #606266;
}

.report-text {
  line-height: 1.8;
  color: #606266;
  max-height: 600px;
  overflow-y: auto;
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.markdown-content {
  line-height: 1.8;
  color: #606266;
}
.markdown-content :deep(h1) {
  font-size: 1.8rem;
  font-weight: 700;
  margin: 1.5rem 0 1rem 0;
  color: #2c3e50;
  border-bottom: 2px solid #e4e7ed;
  padding-bottom: 0.5rem;
}
.markdown-content :deep(h2) {
  font-size: 1.5rem;
  font-weight: 600;
  margin: 1.5rem 0 1rem 0;
  color: #2c3e50;
  border-bottom: 1px solid #e4e7ed;
  padding-bottom: 0.3rem;
}
.markdown-content :deep(h3) {
  font-size: 1.2rem;
  font-weight: 600;
  margin: 1.2rem 0 0.8rem 0;
  color: #2c3e50;
}
.markdown-content :deep(p) {
  margin: 1rem 0;
  color: #606266;
}
.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  margin: 1rem 0;
  padding-left: 2rem;
}
.markdown-content :deep(li) {
  margin: 0.5rem 0;
  color: #606266;
}
.markdown-content :deep(strong) {
  color: #2c3e50;
  font-weight: 600;
}
.markdown-content :deep(em) {
  font-style: italic;
  color: #606266;
}
.markdown-content :deep(code) {
  background: rgba(102, 126, 234, 0.1);
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
  color: #667eea;
}
.markdown-content :deep(pre) {
  background: #f5f7fa;
  padding: 1rem;
  border-radius: 8px;
  overflow-x: auto;
  margin: 1rem 0;
  border-left: 4px solid #667eea;
}
.markdown-content :deep(pre code) {
  background: transparent;
  padding: 0;
  color: #2c3e50;
}
.markdown-content :deep(blockquote) {
  border-left: 4px solid #667eea;
  padding-left: 1rem;
  margin: 1rem 0;
  color: #909399;
  font-style: italic;
}
.markdown-content :deep(a) {
  color: #667eea;
  text-decoration: none;
  border-bottom: 1px solid transparent;
  transition: all 0.3s;
}
.markdown-content :deep(a:hover) {
  border-bottom-color: #667eea;
}
.markdown-content :deep(hr) {
  border: none;
  border-top: 2px solid #e4e7ed;
  margin: 2rem 0;
}
.markdown-content :deep(del) {
  text-decoration: line-through;
  color: #909399;
}
.markdown-code-block {
  background: #f5f5f5;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  padding: 1rem;
  margin: 1.5rem 0;
  overflow-x: auto;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
  line-height: 1.6;
}
.markdown-inline-code {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9em;
  font-weight: 500;
}
.markdown-list {
  margin: 1rem 0;
  padding-left: 2rem;
}
.markdown-quote {
  border-left: 4px solid #667eea;
  padding: 0.5rem 1rem;
  margin: 1rem 0;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 4px;
  color: #606266;
  font-style: italic;
}
.markdown-hr {
  border: none;
  border-top: 2px solid #e4e7ed;
  margin: 2rem 0;
}
.markdown-table {
  width: 100%;
  border-collapse: collapse;
  margin: 1.5rem 0;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  border-radius: 8px;
  overflow: hidden;
}
.markdown-table th {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  padding: 0.75rem 1rem;
  text-align: left;
  font-weight: 600;
  border-bottom: 2px solid rgba(255, 255, 255, 0.2);
}
.markdown-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #e4e7ed;
  color: #606266;
}
.markdown-table tr:last-child td {
  border-bottom: none;
}
</style>
