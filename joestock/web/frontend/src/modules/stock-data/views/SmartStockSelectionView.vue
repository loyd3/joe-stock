<template>
  <div class="smart-stock-selection-view">
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-magic banner-icon"></i>
          智能选股
        </h1>
        <p class="banner-subtitle">
          基于多维度数据分析和AI评分，为您推荐优质股票
        </p>
      </div>
    </el-card>

    <!-- 筛选条件 -->
    <el-card shadow="hover" class="filter-card">
      <el-form :model="filters" label-width="120px" inline>
        <el-form-item label="分析日期">
          <el-date-picker
            v-model="filters.date"
            type="date"
            placeholder="选择日期（默认最新）"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 200px"
          />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="filters.marketType" placeholder="选择市场" style="width: 150px">
            <el-option label="全部" value="" />
            <el-option label="A股" value="A股" />
          </el-select>
        </el-form-item>
        <el-form-item label="最低评分">
          <el-input-number
            v-model="filters.minScore"
            :min="0"
            :max="100"
            :step="5"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">（建议：50-60）</span>
        </el-form-item>
        <el-form-item label="推荐类型">
          <el-select
            v-model="filters.recommendationTypes"
            multiple
            placeholder="选择推荐类型"
            style="width: 300px"
          >
            <el-option label="强烈买入" value="strong_buy" />
            <el-option label="买入" value="buy" />
            <el-option label="持有" value="hold" />
            <el-option label="卖出" value="sell" />
            <el-option label="强烈卖出" value="strong_sell" />
          </el-select>
        </el-form-item>
        <el-form-item label="最大数量">
          <el-input-number
            v-model="filters.maxRecommendations"
            :min="10"
            :max="200"
            :step="10"
            style="width: 120px"
          />
        </el-form-item>
        <el-form-item label="启用AI分析">
          <el-switch v-model="filters.enableAIAnalysis" />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">（分析前10只推荐股票）</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="generateRecommendations" :loading="loading">
            <i class="fa fa-search"></i> 生成推荐
          </el-button>
          <el-button @click="resetFilters">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 市场环境信息 -->
    <el-card v-if="marketData" shadow="hover" class="market-card">
      <template #header>
        <div class="card-header">
          <span><i class="fa fa-bar-chart"></i> 市场环境</span>
        </div>
      </template>
      <el-descriptions :column="4" border>
        <el-descriptions-item label="市场情绪">
          <el-tag :type="getSentimentType(marketData.sentiment)">
            {{ formatSentiment(marketData.sentiment) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="市场趋势">
          <el-tag :type="getTrendType(marketData.trend)">
            {{ formatTrend(marketData.trend) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="行业表现">
          <el-tag :type="marketData.industry_performance > 0 ? 'success' : 'danger'">
            {{ (marketData.industry_performance * 100).toFixed(2) }}%
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="分析日期">
          {{ marketData.analysis_date || analysisDate }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 推荐结果 -->
    <el-card shadow="hover" class="result-card">
      <template #header>
        <div class="card-header">
          <span><i class="fa fa-list"></i> 推荐结果</span>
          <span class="result-count">共 {{ recommendations.length }} 只股票</span>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="recommendations"
        stripe
        border
        style="width: 100%"
        :default-sort="{ prop: 'total_score', order: 'descending' }"
      >
        <el-table-column prop="code" label="代码" width="100" fixed="left" />
        <el-table-column prop="name" label="名称" width="120" fixed="left" />
        <el-table-column prop="total_score" label="总分" width="100" sortable>
          <template #default="{ row }">
            <el-progress
              :percentage="row.total_score"
              :color="getScoreColor(row.total_score)"
              :stroke-width="20"
              :format="() => row.total_score.toFixed(1)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="fundamental_score" label="基本面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.fundamental_score) }">
              {{ row.fundamental_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="technical_score" label="技术面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.technical_score) }">
              {{ row.technical_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="capital_score" label="资金面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.capital_score) }">
              {{ row.capital_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="news_score" label="新闻" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.news_score) }">
              {{ row.news_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="market_score" label="市场" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.market_score) }">
              {{ row.market_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="recommendation_cn" label="推荐" width="120">
          <template #default="{ row }">
            <el-tag :type="getRecommendationType(row.recommendation)" size="large">
              {{ row.recommendation_cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="risk_level_cn" label="风险" width="100">
          <template #default="{ row }">
            <el-tag :type="getRiskType(row.risk_level)" size="small">
              {{ row.risk_level_cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="viewDetails(row)"
            >
              <i class="fa fa-eye"></i> 详情
            </el-button>
            <el-button
              type="success"
              size="small"
              @click="viewStock(row.code, row.name)"
            >
              <i class="fa fa-chart-line"></i> 分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="评分详情"
      width="800px"
    >
      <div v-if="selectedStock">
        <el-descriptions title="基本信息" :column="2" border>
          <el-descriptions-item label="股票代码">{{ selectedStock.code }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ selectedStock.name }}</el-descriptions-item>
          <el-descriptions-item label="分析日期">{{ selectedStock.date }}</el-descriptions-item>
          <el-descriptions-item label="总分">
            <el-tag type="success" size="large">{{ selectedStock.total_score }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <el-descriptions title="评分详情" :column="1" border>
          <el-descriptions-item label="基本面评分">
            {{ selectedStock.fundamental_score }} / 30
            <el-progress
              :percentage="(selectedStock.fundamental_score / 30) * 100"
              :color="getScoreColor(selectedStock.fundamental_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="技术面评分">
            {{ selectedStock.technical_score }} / 25
            <el-progress
              :percentage="(selectedStock.technical_score / 25) * 100"
              :color="getScoreColor(selectedStock.technical_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="资金面评分">
            {{ selectedStock.capital_score }} / 15
            <el-progress
              :percentage="(selectedStock.capital_score / 15) * 100"
              :color="getScoreColor(selectedStock.capital_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="新闻评分">
            {{ selectedStock.news_score }} / 15
            <el-progress
              :percentage="(selectedStock.news_score / 15) * 100"
              :color="getScoreColor(selectedStock.news_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="市场环境评分">
            {{ selectedStock.market_score }} / 15
            <el-progress
              :percentage="(selectedStock.market_score / 15) * 100"
              :color="getScoreColor(selectedStock.market_score)"
            />
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <el-descriptions title="推荐信息" :column="2" border>
          <el-descriptions-item label="推荐等级">
            <el-tag :type="getRecommendationType(selectedStock.recommendation)" size="large">
              {{ selectedStock.recommendation_cn }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getRiskType(selectedStock.risk_level)" size="large">
              {{ selectedStock.risk_level_cn }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { getStockRecommendations } from '@/api/modules/stockData';

const router = useRouter();

// 筛选条件（默认参数已放松）
const filters = reactive({
  date: '',
  marketType: 'A股',
  minScore: 50,  // 降低默认评分阈值（从60降到50）
  maxRecommendations: 50,
  recommendationTypes: ['strong_buy', 'buy', 'hold'] as string[],
  enableAIAnalysis: false,  // 默认不启用AI分析（耗时较长）
  saveToDatabase: true  // 默认保存到数据库
});

// 数据
const loading = ref(false);
const recommendations = ref<any[]>([]);
const marketData = ref<any>(null);
const analysisDate = ref('');

// 详情对话框
const detailDialogVisible = ref(false);
const selectedStock = ref<any>(null);

// 生成推荐
const generateRecommendations = async () => {
  loading.value = true;
  try {
    const response = await getStockRecommendations({
      filters: {
        date: filters.date || undefined,
        marketType: filters.marketType || undefined
      },
      minScore: filters.minScore,
      maxRecommendations: filters.maxRecommendations,
      recommendationTypes: filters.recommendationTypes,
      enableAIAnalysis: filters.enableAIAnalysis,
      saveToDatabase: filters.saveToDatabase
    });

    console.log('API响应:', response);

    // http.ts的响应拦截器已经返回了response.data，所以这里直接访问response
    if (response && response.status === 'success') {
      recommendations.value = response.data.recommendations || [];
      marketData.value = response.data.market_data;
      analysisDate.value = response.data.analysis_date;
      ElMessage.success(`成功生成 ${recommendations.value.length} 条推荐`);
    } else {
      const errorMsg = response?.message || '生成推荐失败';
      console.error('推荐生成失败:', response);
      ElMessage.error(errorMsg);
    }
  } catch (error: any) {
    console.error('生成推荐异常:', error);
    const errorMsg = error.response?.data?.message || error.message || '生成推荐失败，请检查网络连接';
    ElMessage.error(errorMsg);
  } finally {
    loading.value = false;
  }
};

// 重置筛选条件
const resetFilters = () => {
  filters.date = '';
  filters.marketType = 'A股';
  filters.minScore = 50;  // 降低默认评分阈值
  filters.maxRecommendations = 50;
  filters.recommendationTypes = ['strong_buy', 'buy', 'hold'];
  filters.enableAIAnalysis = false;
  filters.saveToDatabase = true;
  recommendations.value = [];
  marketData.value = null;
};

// 查看详情
const viewDetails = (row: any) => {
  selectedStock.value = row;
  detailDialogVisible.value = true;
};

// 查看股票分析
const viewStock = (code: string, name: string) => {
  router.push({
    path: '/ai-analysis',
    query: { code, name }
  });
};

// 获取评分颜色
const getScoreColor = (score: number): string => {
  if (score >= 80) return '#67c23a';
  if (score >= 60) return '#409eff';
  if (score >= 40) return '#e6a23c';
  return '#f56c6c';
};

// 获取推荐类型
const getRecommendationType = (recommendation: string): string => {
  const typeMap: Record<string, string> = {
    strong_buy: 'success',
    buy: 'success',
    hold: 'info',
    sell: 'warning',
    strong_sell: 'danger'
  };
  return typeMap[recommendation] || 'info';
};

// 获取风险类型
const getRiskType = (riskLevel: string): string => {
  const typeMap: Record<string, string> = {
    low: 'success',
    medium: 'warning',
    high: 'danger'
  };
  return typeMap[riskLevel] || 'info';
};

// 格式化市场情绪
const formatSentiment = (sentiment: number): string => {
  if (sentiment > 0.3) return '非常乐观';
  if (sentiment > 0.1) return '乐观';
  if (sentiment > -0.1) return '中性';
  if (sentiment > -0.3) return '悲观';
  return '非常悲观';
};

// 获取市场情绪类型
const getSentimentType = (sentiment: number): string => {
  if (sentiment > 0.1) return 'success';
  if (sentiment < -0.1) return 'danger';
  return 'info';
};

// 格式化市场趋势
const formatTrend = (trend: string): string => {
  const trendMap: Record<string, string> = {
    bull: '牛市',
    bear: '熊市',
    neutral: '震荡'
  };
  return trendMap[trend] || '未知';
};

// 获取市场趋势类型
const getTrendType = (trend: string): string => {
  const typeMap: Record<string, string> = {
    bull: 'success',
    bear: 'danger',
    neutral: 'info'
  };
  return typeMap[trend] || 'info';
};
</script>

<style scoped>
.smart-stock-selection-view {
  padding: 20px;
  margin: 0 auto;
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
  color: #fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.2rem;
  margin: 0;
  opacity: 0.9;
}

.filter-card {
  margin-bottom: 20px;
}

.market-card {
  margin-bottom: 20px;
}

.result-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-count {
  color: #666;
  font-size: 14px;
}

:deep(.el-table) {
  font-size: 14px;
}

:deep(.el-progress-bar__outer) {
  background-color: #f0f0f0;
}
</style>

