<template>
  <div class="favorites-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-star banner-icon"></i>
          我的收藏
        </h1>
        <p class="banner-subtitle">
          管理您收藏的股票，快速访问和分析
        </p>
      </div>
    </el-card>
    
    <el-card shadow="hover" class="header-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-star"></i>
          <span>收藏列表</span>
          <el-button text size="small" @click="refreshFavorites">
            <i class="fa fa-refresh" />
          </el-button>
        </div>
      </template>
      <el-empty v-if="!loading && favorites.length === 0" description="暂无收藏的股票">
        <template #image>
          <i class="fa fa-star-o empty-icon"></i>
        </template>
      </el-empty>
    </el-card>

    <el-skeleton v-if="loading" :rows="5" animated />

    <div v-else-if="favorites.length > 0" class="favorites-list">
      <el-card
        v-for="stock in favorites"
        :key="stock.code"
        shadow="hover"
        class="stock-card"
      >
        <template #header>
          <div class="stock-header">
            <div class="stock-title">
              <el-link
                type="primary"
                :underline="false"
                @click="viewStock(stock)"
                class="stock-code-link"
              >
                {{ stock.code }}
              </el-link>
              <span class="stock-name">{{ stock.name || '-' }}</span>
            </div>
            <div class="stock-actions">
              <el-button
                type="danger"
                size="small"
                text
                @click="removeFavorite(stock.code)"
              >
                <i style="margin-right: 10px;" class="fa fa-trash"></i> 取消收藏
              </el-button>
            </div>
          </div>
        </template>

        <div class="stock-content">
          <!-- 股票基本信息 -->
          <el-descriptions :column="3" border size="small" class="stock-info">
            <el-descriptions-item label="最新价">
              <span :class="getPriceClass(stock.change_rate)">
                {{ formatNumber(stock.new_price) }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="涨跌幅">
              <span :class="getPriceClass(stock.change_rate)">
                {{ formatPercent(stock.change_rate) }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="成交量">
              {{ formatVolume(stock.volume) }}
            </el-descriptions-item>
            <el-descriptions-item label="成交额">
              {{ formatAmount(stock.deal_amount) }}
            </el-descriptions-item>
            <el-descriptions-item label="最新日期">
              {{ stock.latest_date || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="收藏时间">
              {{ formatDateTime(stock.collect_time) }}
            </el-descriptions-item>
          </el-descriptions>

          <!-- AI分析信息 -->
          <el-card
            v-if="stock.has_analysis && stock.analysis"
            shadow="never"
            class="analysis-card"
          >
            <template #header>
              <div class="analysis-header">
                <i class="fa fa-magic"></i>
                <span>AI 分析结果</span>
                <el-tag
                  :type="getActionTagType(stock.analysis.action)"
                  size="small"
                >
                  {{ stock.analysis.action }}
                </el-tag>
                <el-tag type="info" size="small">
                  信心度: {{ formatPercent(stock.analysis.confidence) }}
                </el-tag>
              </div>
            </template>
            <div class="analysis-content">
              <p class="analysis-reasoning">{{ stock.analysis.reasoning }}</p>
              <div class="analysis-meta">
                <span>分析日期: {{ stock.analysis.date }}</span>
                <el-button
                  type="primary"
                  size="small"
                  text
                  @click="viewAnalysis(stock)"
                >
                  查看完整分析 <i class="fa fa-arrow-right"></i>
                </el-button>
              </div>
            </div>
          </el-card>

          <!-- 操作按钮 -->
          <div class="stock-actions-bottom">
            <el-button-group>
              <el-button @click="viewKline(stock)">
                <i class="fa fa-line-chart"></i> 查看K线
              </el-button>
              <el-button @click="viewAnalysis(stock)" :disabled="!stock.has_analysis">
                <i class="fa fa-magic"></i> AI分析
              </el-button>
            </el-button-group>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import http from '@/api/http';

interface StockAnalysis {
  action: string;
  confidence: number;
  reasoning: string;
  date: string;
  created_at: string;
}

interface FavoriteStock {
  code: string;
  name: string;
  collect_time: string;
  latest_date: string;
  new_price: number;
  change_rate: number;
  volume: number;
  deal_amount: number;
  has_analysis: boolean;
  analysis: StockAnalysis | null;
}

const router = useRouter();
const favorites = ref<FavoriteStock[]>([]);
const loading = ref(false);

const formatNumber = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  return value.toFixed(2);
};

const formatPercent = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
};

const formatVolume = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  if (value >= 100000000) {
    return `${(value / 100000000).toFixed(2)}亿`;
  } else if (value >= 10000) {
    return `${(value / 10000).toFixed(2)}万`;
  }
  return value.toString();
};

const formatAmount = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  if (value >= 100000000) {
    return `${(value / 100000000).toFixed(2)}亿`;
  } else if (value >= 10000) {
    return `${(value / 10000).toFixed(2)}万`;
  }
  return value.toString();
};

const formatDateTime = (value: string | null | undefined): string => {
  if (!value) return '-';
  try {
    const date = new Date(value);
    return date.toLocaleString('zh-CN');
  } catch {
    return value;
  }
};

const getPriceClass = (changeRate: number | null | undefined): string => {
  if (changeRate === null || changeRate === undefined) return '';
  if (changeRate > 0) return 'price-up';
  if (changeRate < 0) return 'price-down';
  return '';
};

const getActionTagType = (action: string): 'success' | 'danger' | 'info' => {
  if (action === '买入') return 'success';
  if (action === '卖出') return 'danger';
  return 'info';
};

const fetchFavorites = async () => {
  loading.value = true;
  try {
    const response = await http.get('/api/favorites');
    // 处理不同的响应格式
    if (response && typeof response === 'object') {
      const responseData = response as any;
      if (responseData.status === 'success') {
        favorites.value = responseData.data || [];
      } else if (Array.isArray(responseData.data)) {
        favorites.value = responseData.data;
      } else if (Array.isArray(response)) {
        favorites.value = response;
      } else {
        favorites.value = [];
      }
    } else {
      favorites.value = [];
    }
  } catch (error: any) {
    console.error('获取收藏列表失败:', error);
    const errorMsg = error.response?.data?.message || error.message || '获取收藏列表失败';
    ElMessage.error(errorMsg);
    favorites.value = [];
  } finally {
    loading.value = false;
  }
};

const refreshFavorites = () => {
  fetchFavorites();
};

const removeFavorite = async (code: string) => {
  try {
    const response = await http.get('/control/attention', {
      params: {
        code,
        otype: '1'
      }
    });
    
    // 检查响应状态
    if (response && typeof response === 'object' && (response as any).status === 'success') {
      ElMessage.success('已取消收藏');
      fetchFavorites();
    } else {
      const errorMsg = (response as any)?.message || '取消收藏失败';
      ElMessage.error(errorMsg);
    }
  } catch (error: any) {
    console.error('取消收藏失败:', error);
    const errorMsg = error.response?.data?.message || error.message || '取消收藏失败';
    ElMessage.error(errorMsg);
  }
};

const viewKline = (stock: FavoriteStock) => {
  router.push({
    path: '/indicators',
    query: {
      code: stock.code,
      name: stock.name,
      date: stock.latest_date
    }
  });
};

const viewAnalysis = (stock: FavoriteStock) => {
  router.push({
    path: '/ai-analysis',
    query: {
      code: stock.code,
      name: stock.name,
      date: stock.latest_date || stock.analysis?.date
    }
  });
};

const viewStock = (stock: FavoriteStock) => {
  viewKline(stock);
};

onMounted(() => {
  fetchFavorites();
});
</script>

<style scoped>
.favorites-view {
  padding: 20px;
  background-color: var(--el-bg-color-page);
}

/* hero-banner 和 hero-content 样式已使用全局样式 */
.header-card {
  margin-top: 24px;
  margin-bottom: 20px;
  border-radius: 12px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 1.1rem;
}

.card-header i {
  color: #f39c12;
  font-size: 1.2rem;
}

.empty-icon {
  font-size: 4rem;
  color: #c0c4cc;
}

.favorites-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.stock-card {
  border-radius: 12px;
  transition: all 0.3s ease;
}

.stock-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stock-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stock-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.stock-code-link {
  font-size: 1.2rem;
  font-weight: 700;
}

.stock-name {
  font-size: 1rem;
  color: #606266;
}

.stock-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stock-info {
  margin-top: 8px;
}

.price-up {
  color: #f56c6c;
  font-weight: 600;
}

.price-down {
  color: #67c23a;
  font-weight: 600;
}

.analysis-card {
  margin-top: 8px;
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border-left: 4px solid #667eea;
}

.analysis-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.analysis-header i {
  color: #667eea;
}

.analysis-content {
  padding: 8px 0;
}

.analysis-reasoning {
  margin: 0 0 12px 0;
  line-height: 1.8;
  color: #606266;
  max-height: 100px;
  overflow-y: auto;
}

.analysis-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.9rem;
  color: #909399;
}

.stock-actions-bottom {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
  padding-top: 12px;
  border-top: 1px solid #e8ecf0;
}

@media (max-width: 768px) {
  .favorites-view {
    padding: 12px;
  }

  .stock-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .stock-actions {
    width: 100%;
    display: flex;
    justify-content: flex-end;
  }
}
</style>

