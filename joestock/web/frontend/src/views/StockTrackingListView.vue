<template>
  <!--
    StockTrackingListView - 股票追踪列表视图
    用途：管理用户追踪的股票列表，查看每日AI分析和K线买卖信号
    功能：
    - 展示追踪股票列表
    - 显示股票基本信息（当前价格、涨跌幅）
    - 展示最新AI分析结果
    - 触发每日AI分析
    - 查看股票追踪详情
    - 取消追踪
  -->
  <div class="stock-tracking-list-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-eye banner-icon"></i>
          股票追踪
        </h1>
        <p class="banner-subtitle">
          管理追踪中的股票，查看每日 AI 分析与 K 线买卖信号
        </p>
      </div>
    </el-card>

    <el-card shadow="hover" class="list-card">
      <template #header>
        <div class="card-header">
          <span>追踪列表</span>
          <div class="header-actions">
            <el-button size="small" :loading="dailyRunLoading" @click="runDailyAnalysis">
              <i class="fa fa-magic"></i> 触发每日分析
            </el-button>
            <el-button type="primary" size="small" @click="loadList">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>
      <el-empty v-if="!loading && list.length === 0" description="暂无追踪股票，可在「我的收藏」中开启追踪">
        <template #image>
          <i class="fa fa-eye-slash empty-icon"></i>
        </template>
        <el-button type="primary" @click="goFavorites">去收藏页开启追踪</el-button>
      </el-empty>
      <el-skeleton v-else-if="loading" :rows="4" animated />
      <div v-else class="tracking-list">
        <el-card
          v-for="item in list"
          :key="item.id"
          shadow="hover"
          class="tracking-card"
          @click="goDetail(item)"
        >
          <div class="tracking-header">
            <div class="title-row">
              <el-link type="primary" :underline="false" class="code-link">
                {{ item.code }}
              </el-link>
              <span class="name">{{ item.name || '-' }}</span>
            </div>
            <div class="meta-row">
              <span class="price" :class="getPriceClass(item.change_rate)">
                {{ formatPrice(item.current_price) }}
              </span>
              <span class="change" :class="getPriceClass(item.change_rate)">
                {{ formatChangeRate(item.change_rate) }}
              </span>
            </div>
          </div>
          <div v-if="item.latest_analysis" class="analysis-badge">
            <el-tag :type="getDecisionType(item.latest_analysis.decision)" size="small">
              {{ getDecisionText(item.latest_analysis.decision) }}
            </el-tag>
            <span class="analysis-date">分析: {{ item.latest_analysis.analysis_date || '-' }}</span>
          </div>
          <div v-else class="no-analysis">
            <el-tag type="info" size="small">待分析</el-tag>
          </div>
          <div class="actions">
            <el-button size="small" text @click.stop="goDetail(item)">
              <i class="fa fa-line-chart"></i> K线与信号
            </el-button>
            <el-button size="small" text type="danger" @click.stop="removeTracking(item)">
              <i class="fa fa-trash"></i> 取消追踪
            </el-button>
          </div>
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * StockTrackingListView 股票追踪列表视图组件
 * 
 * 功能说明：
 * 本组件用于管理用户追踪的股票列表，展示每日AI分析和K线买卖信号。
 * 
 * 核心功能：
 * 1. 追踪列表：
 *    - 展示所有追踪的股票
 *    - 显示股票基本信息（当前价格、涨跌幅）
 *    - 展示最新AI分析结果
 * 
 * 2. 每日分析：
 *    - 手动触发每日AI分析
 *    - 批量分析追踪的股票
 * 
 * 3. 追踪管理：
 *    - 查看追踪详情
 *    - 取消追踪
 * 
 * 数据流向：
 * 1. 组件挂载时加载追踪列表
 * 2. 用户操作后更新数据
 * 
 * 依赖API：
 * - 获取追踪列表
 * - 触发每日分析
 * - 取消追踪
 */

import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import http from '@/api/http';

interface TrackingItem {
  id: number;
  code: string;
  name: string;
  current_price?: number;
  change_rate?: number;
  latest_analysis?: {
    decision?: string;
    analysis_date?: string;
  };
}

const router = useRouter();
const loading = ref(false);
const dailyRunLoading = ref(false);
const list = ref<TrackingItem[]>([]);

const loadList = async () => {
  loading.value = true;
  try {
    const res: any = await http.get('/api/stock-tracking', { params: { is_active: 1 } });
    if (res?.status === 'success' && Array.isArray(res.data)) {
      list.value = res.data;
    } else {
      list.value = [];
    }
  } catch (e) {
    console.error(e);
    ElMessage.error('加载追踪列表失败');
    list.value = [];
  } finally {
    loading.value = false;
  }
};

const formatPrice = (v: number | undefined) => (v != null ? Number(v).toFixed(2) : '-');
const formatChangeRate = (v: number | undefined) =>
  v != null ? (v >= 0 ? '+' : '') + Number(v).toFixed(2) + '%' : '-';
const getPriceClass = (v: number | undefined) =>
  v == null ? '' : v > 0 ? 'up' : v < 0 ? 'down' : '';
const getDecisionType = (d: string | undefined) => {
  const t = (d || '').toLowerCase();
  if (t === 'buy' || t === '买入') return 'success';
  if (t === 'sell' || t === '卖出') return 'danger';
  return 'info';
};
const getDecisionText = (d: string | undefined) => {
  const t = (d || '').toLowerCase();
  if (t === 'buy' || t === '买入') return '买入';
  if (t === 'sell' || t === '卖出') return '卖出';
  if (t === 'hold' || t === '持有') return '持有';
  return d || '-';
};

const goDetail = (item: TrackingItem) => {
  router.push({ path: `/stock-tracking/${item.code}`, query: { name: item.name } });
};

const goFavorites = () => {
  router.push('/favorites');
};

const removeTracking = async (item: TrackingItem) => {
  try {
    await ElMessageBox.confirm(`确定取消对 ${item.code} ${item.name || ''} 的追踪？`, '取消追踪');
    await http.delete('/api/stock-tracking', { params: { code: item.code } });
    ElMessage.success('已取消追踪');
    loadList();
  } catch (e) {
    if ((e as string) !== 'cancel') {
      ElMessage.error('操作失败');
    }
  }
};

/** 触发每日 AI 分析（后台执行，可配合定时任务每天自动调用） */
const runDailyAnalysis = async () => {
  dailyRunLoading.value = true;
  try {
    const res: any = await http.post('/api/stock-tracking/analysis/run-daily');
    if (res?.status === 'success') {
      ElMessage.success(res.message || `已提交 ${res.count ?? 0} 只股票分析`);
      loadList();
    } else {
      ElMessage.warning(res?.message || '提交失败');
    }
  } catch (e) {
    ElMessage.error('触发每日分析失败');
  } finally {
    dailyRunLoading.value = false;
  }
};

onMounted(() => {
  loadList();
});
</script>

<style scoped>
.stock-tracking-list-view {
  padding: 16px;
}
.hero-banner {
  margin-bottom: 16px;
}
.hero-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.banner-title {
  font-size: 1.5rem;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}
.banner-icon {
  color: var(--el-color-primary);
}
.banner-subtitle {
  margin: 8px 0 0 0;
  color: var(--el-text-color-secondary);
  font-size: 0.95rem;
}
.list-card .card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-actions {
  display: flex;
  gap: 8px;
}
.tracking-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}
.tracking-card {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}
.tracking-card:hover {
  transform: translateY(-2px);
}
.tracking-header {
  margin-bottom: 12px;
}
.title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.code-link {
  font-weight: 600;
}
.name {
  color: var(--el-text-color-regular);
  font-size: 0.9rem;
}
.meta-row {
  display: flex;
  gap: 12px;
  align-items: baseline;
}
.price {
  font-size: 1.25rem;
  font-weight: 600;
}
.price.up { color: #f56c6c; }
.price.down { color: #67c23a; }
.change {
  font-size: 0.9rem;
}
.change.up { color: #f56c6c; }
.change.down { color: #67c23a; }
.analysis-badge {
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.analysis-date {
  font-size: 0.85rem;
  color: var(--el-text-color-secondary);
}
.no-analysis {
  margin-bottom: 10px;
}
.actions {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--el-border-color-lighter);
}
.empty-icon {
  font-size: 4rem;
  color: var(--el-text-color-placeholder);
}
</style>
