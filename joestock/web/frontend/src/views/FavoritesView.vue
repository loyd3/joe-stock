<template>
  <!--
    FavoritesView - 我的收藏视图
    用途：管理用户收藏的股票，展示股票信息和AI分析
    功能：
    - 展示收藏股票列表
    - 显示股票基本信息（最新价、涨跌幅、成交量等）
    - 股票追踪功能（开启/关闭追踪）
    - 展示追踪分析结果（买卖建议、目标价、止损价等）
    - 展示AI分析结果
    - 快速跳转到K线图、AI分析、追踪详情
    - 取消收藏功能
  -->
  <div class="favorites-view">
    <!-- 顶部横幅：页面标题和说明 -->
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
                class="stock-code-link"
                @click="viewStock(stock)"
              >
                {{ stock.code }}
              </el-link>
              <span class="stock-name">{{ stock.name || '-' }}</span>
            </div>
            <div class="stock-actions">
              <el-button
                :type="stock.is_tracking ? 'success' : 'info'"
                size="small"
                :loading="stock.trackingLoading"
                @click="toggleTracking(stock)"
              >
                <i :class="stock.is_tracking ? 'fa fa-eye' : 'fa fa-eye-slash'" style="margin-right: 5px;"></i>
                {{ stock.is_tracking ? '追踪中' : '开启追踪' }}
              </el-button>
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

          <!-- 追踪分析信息 -->
          <el-card
            v-if="stock.is_tracking && stock.tracking_analysis"
            shadow="never"
            class="tracking-analysis-card"
          >
            <template #header>
              <div class="analysis-header">
                <i class="fa fa-eye"></i>
                <span>追踪分析结果</span>
                <el-tag
                  :type="getTrackingDecisionType(stock.tracking_analysis.decision)"
                  size="small"
                >
                  {{ getTrackingDecisionText(stock.tracking_analysis.decision) }}
                </el-tag>
                <el-tag v-if="stock.tracking_analysis.confidence" type="info" size="small">
                  置信度: {{ stock.tracking_analysis.confidence }}%
                </el-tag>
                <el-tag v-if="stock.tracking_analysis.risk_level" :type="getRiskType(stock.tracking_analysis.risk_level)" size="small">
                  {{ getRiskText(stock.tracking_analysis.risk_level) }}
                </el-tag>
              </div>
            </template>
            <div class="analysis-content">
              <!-- 买卖建议价格 -->
              <el-descriptions :column="2" border size="small" style="margin-bottom: 12px;">
                <el-descriptions-item v-if="stock.tracking_analysis.buy_price" label="建议买入价">
                  <span style="color: #67C23A; font-weight: bold">
                    ¥{{ formatNumber(stock.tracking_analysis.buy_price) }}
                  </span>
                </el-descriptions-item>
                <el-descriptions-item v-if="stock.tracking_analysis.sell_price" label="建议卖出价">
                  <span style="color: #F56C6C; font-weight: bold">
                    ¥{{ formatNumber(stock.tracking_analysis.sell_price) }}
                  </span>
                </el-descriptions-item>
                <el-descriptions-item v-if="stock.tracking_analysis.target_price" label="目标价">
                  <span style="color: #409EFF; font-weight: bold">
                    ¥{{ formatNumber(stock.tracking_analysis.target_price) }}
                  </span>
                </el-descriptions-item>
                <el-descriptions-item v-if="stock.tracking_analysis.stop_loss_price" label="止损价">
                  <span style="color: #E6A23C; font-weight: bold">
                    ¥{{ formatNumber(stock.tracking_analysis.stop_loss_price) }}
                  </span>
                </el-descriptions-item>
              </el-descriptions>
              
              <!-- 分析理由 -->
              <div v-if="stock.tracking_analysis.reasoning" class="reasoning-section">
                <h4>分析理由：</h4>
                <p class="analysis-reasoning">{{ stock.tracking_analysis.reasoning }}</p>
              </div>
              
              <div class="analysis-meta">
                <span>分析日期: {{ stock.tracking_analysis.analysis_date || '-' }}</span>
                <el-button
                  type="primary"
                  size="small"
                  text
                  @click="viewTrackingDetail(stock)"
                >
                  查看详细追踪 <i class="fa fa-arrow-right"></i>
                </el-button>
              </div>
            </div>
          </el-card>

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
              <el-button :disabled="!stock.has_analysis" @click="viewAnalysis(stock)">
                <i class="fa fa-magic"></i> AI分析
              </el-button>
              <el-button v-if="stock.is_tracking" @click="viewTrackingDetail(stock)">
                <i class="fa fa-eye"></i> 追踪详情
              </el-button>
            </el-button-group>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * FavoritesView 我的收藏视图组件
 * 
 * 功能说明：
 * 本组件用于管理用户收藏的股票，展示股票详细信息和AI分析结果。
 * 
 * 核心功能：
 * 1. 收藏列表：
 *    - 展示所有收藏的股票
 *    - 显示股票基本信息（最新价、涨跌幅、成交量、成交额等）
 * 
 * 2. 股票追踪：
 *    - 开启/关闭股票追踪
 *    - 展示追踪分析结果（买卖建议、目标价、止损价、分析理由）
 * 
 * 3. AI分析：
 *    - 展示AI分析结果（操作建议、信心度、分析理由）
 * 
 * 4. 快捷操作：
 *    - 查看K线图
 *    - 查看AI分析
 *    - 查看追踪详情
 *    - 取消收藏
 * 
 * 数据流向：
 * 1. 组件挂载时并行获取收藏列表和追踪列表
 * 2. 合并数据展示
 * 3. 用户操作后更新数据
 * 
 * 依赖API：
 * - 获取收藏列表
 * - 获取追踪列表
 * - 切换追踪状态
 * - 取消收藏
 */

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

interface TrackingAnalysis {
  id: number;
  analysis_date: string;
  current_price: number;
  buy_signal: boolean;
  sell_signal: boolean;
  hold_signal: boolean;
  buy_price: number | null;
  sell_price: number | null;
  target_price: number | null;
  stop_loss_price: number | null;
  confidence: number | null;
  risk_level: string;
  decision: string;
  reasoning: string;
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
  is_tracking: boolean;
  tracking_id: number | null;
  tracking_analysis: TrackingAnalysis | null;
  trackingLoading: boolean;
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
    // 并行获取收藏列表和追踪列表
    const [favoritesRes, trackingRes] = await Promise.all([
      http.get('/api/favorites'),
      http.get('/api/stock-tracking')
    ]);
    
    // 处理收藏列表
    let favoritesList: any[] = [];
    if (favoritesRes && typeof favoritesRes === 'object') {
      const responseData = favoritesRes as any;
      if (responseData.status === 'success') {
        favoritesList = responseData.data || [];
      } else if (Array.isArray(responseData.data)) {
        favoritesList = responseData.data;
      } else if (Array.isArray(favoritesRes)) {
        favoritesList = favoritesRes;
      }
    }
    
    // 处理追踪列表
    let trackingList: any[] = [];
    if (trackingRes && typeof trackingRes === 'object') {
      const trackingData = trackingRes as any;
      if (trackingData.status === 'success') {
        trackingList = trackingData.data || [];
      } else if (Array.isArray(trackingData.data)) {
        trackingList = trackingData.data;
      } else if (Array.isArray(trackingRes)) {
        trackingList = trackingRes;
      }
    }
    
    // 建立追踪映射（按code）
    const trackingMap = new Map<string, any>();
    trackingList.forEach((track: any) => {
      if (track.code && track.is_active) {
        trackingMap.set(track.code, track);
      }
    });
    
    // 合并数据
    favorites.value = favoritesList.map((fav: any) => {
      const tracking = trackingMap.get(fav.code);
      return {
        ...fav,
        is_tracking: !!tracking,
        tracking_id: tracking?.id || null,
        tracking_analysis: tracking?.latest_analysis || null,
        trackingLoading: false
      };
    });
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
    path: '/stock-data/detail/' + stock.code,
    query: {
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

const toggleTracking = async (stock: FavoriteStock) => {
  if (!stock.code) return;
  
  stock.trackingLoading = true;
  try {
    if (stock.is_tracking) {
      // 关闭追踪
      await http.delete('/api/stock-tracking', {
        params: { code: stock.code }
      });
      stock.is_tracking = false;
      stock.tracking_id = null;
      stock.tracking_analysis = null;
      ElMessage.success('已关闭追踪');
    } else {
      // 开启追踪
      await http.post('/api/stock-tracking', {
        code: stock.code,
        name: stock.name,
        market_type: 'A股',
        tracking_type: 'manual',
        is_active: true,
        priority: 0
      });
      stock.is_tracking = true;
      ElMessage.success('已开启追踪');
      // 重新获取追踪信息
      await fetchTrackingInfo(stock);
    }
  } catch (error: any) {
    console.error('切换追踪状态失败:', error);
    const errorMsg = error.response?.data?.message || error.message || '操作失败';
    ElMessage.error(errorMsg);
  } finally {
    stock.trackingLoading = false;
  }
};

const fetchTrackingInfo = async (stock: FavoriteStock) => {
  if (!stock.code) return;
  
  try {
    const response = await http.get('/api/stock-tracking', {
      params: { code: stock.code }
    });
    
    if (response && typeof response === 'object') {
      const responseData = response as any;
      if (responseData.status === 'success' && responseData.data && responseData.data.length > 0) {
        const tracking = responseData.data[0];
        stock.tracking_id = tracking.id;
        stock.tracking_analysis = tracking.latest_analysis || null;
      }
    }
  } catch (error: any) {
    console.error('获取追踪信息失败:', error);
  }
};

const viewTrackingDetail = (stock: FavoriteStock) => {
  router.push({
    path: `/stock-tracking/${stock.code}`,
    query: {
      name: stock.name
    }
  });
};

const getTrackingDecisionType = (decision: string): 'success' | 'danger' | 'warning' | 'info' => {
  if (!decision) return 'info';
  const d = decision.toLowerCase();
  if (d.includes('buy') || d.includes('买入')) return 'success';
  if (d.includes('sell') || d.includes('卖出')) return 'danger';
  if (d.includes('hold') || d.includes('持有')) return 'warning';
  return 'info';
};

const getTrackingDecisionText = (decision: string): string => {
  if (!decision) return '持有';
  const d = decision.toLowerCase();
  if (d.includes('buy') || d.includes('买入')) return '买入';
  if (d.includes('sell') || d.includes('卖出')) return '卖出';
  if (d.includes('hold') || d.includes('持有')) return '持有';
  return decision;
};

const getRiskType = (risk: string): 'success' | 'warning' | 'danger' | 'info' => {
  if (!risk) return 'info';
  const r = risk.toLowerCase();
  if (r === 'low' || r === '低') return 'success';
  if (r === 'medium' || r === '中') return 'warning';
  if (r === 'high' || r === '高') return 'danger';
  return 'info';
};

const getRiskText = (risk: string): string => {
  if (!risk) return '';
  const r = risk.toLowerCase();
  if (r === 'low') return '低风险';
  if (r === 'medium') return '中风险';
  if (r === 'high') return '高风险';
  return risk;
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

.tracking-analysis-card {
  margin-top: 8px;
  background: linear-gradient(135deg, #e8f5e9 0%, #ffffff 100%);
  border-left: 4px solid #4caf50;
}

.analysis-card {
  margin-top: 8px;
  background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
  border-left: 4px solid #667eea;
}

.reasoning-section {
  margin-top: 12px;
}

.reasoning-section h4 {
  margin: 0 0 8px 0;
  color: #409EFF;
  font-size: 14px;
  font-weight: 600;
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

