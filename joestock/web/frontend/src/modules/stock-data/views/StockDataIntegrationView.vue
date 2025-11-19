<template>
  <div class="stock-data-integration-view">
    <!-- 顶部说明卡片 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-puzzle-piece banner-icon"></i>
          股票数据整合
        </h1>
        <p class="banner-subtitle">
          整合股票基本数据和技术指标，为AI选股提供完整数据源
        </p>
      </div>
    </el-card>

    <!-- 数据源选择 -->
    <el-card shadow="hover" class="data-sources-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-check-square-o"></i>
          <span>选择数据源</span>
        </div>
      </template>
      <el-checkbox-group v-model="selectedDataSources" class="data-sources-group">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="6" v-for="source in dataSources" :key="source.key">
            <el-checkbox :label="source.key" class="data-source-checkbox">
              <div class="checkbox-content">
                <i :class="source.icon" class="source-icon"></i>
                <div class="source-info">
                  <div class="source-name">{{ source.name }}</div>
                  <div class="source-desc">{{ source.description }}</div>
                </div>
              </div>
            </el-checkbox>
          </el-col>
        </el-row>
      </el-checkbox-group>
    </el-card>

    <!-- 筛选条件 -->
    <el-card shadow="hover" class="filters-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-filter"></i>
          <span>筛选条件</span>
          <el-alert
            type="info"
            :closable="false"
            style="margin-top: 10px"
          >
            <template #default>
              <span>请至少选择<strong>日期</strong>或<strong>日期范围</strong>，以及<strong>市场类型</strong>，系统将整合该日期和市场的所有相关股票数据</span>
            </template>
          </el-alert>
        </div>
      </template>
      <el-form :model="filters" :inline="true" label-width="100px">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="日期" required>
              <el-date-picker
                v-model="filters.date"
                type="date"
                placeholder="选择日期（必填）"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="日期范围">
              <el-date-picker
                v-model="filters.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="市场类型" required>
              <el-select v-model="filters.marketType" placeholder="选择市场（必填）" clearable style="min-width: 150px">
                <el-option label="A股" value="A股" />
                <el-option label="港股" value="港股" />
                <el-option label="美股" value="美股" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item>
              <el-button type="primary" @click="handleIntegrate" :loading="integrating">
                <i class="fa fa-magic"></i>
                整合数据
              </el-button>
              <el-button @click="resetFilters">重置</el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 整合结果 -->
    <el-card shadow="hover" class="results-card" v-if="integratedData">
      <template #header>
        <div class="card-header">
          <i class="fa fa-database"></i>
          <span>整合结果</span>
          <div class="header-actions">
            <el-button type="primary" @click="sendToAI" :disabled="!integratedData">
              发送给AI分析
            </el-button>
            <el-button @click="exportData" :disabled="!integratedData">
              导出数据
            </el-button>
          </div>
        </div>
      </template>

      <!-- 数据统计 -->
      <el-row :gutter="20" class="stats-row">
        <el-col :xs="24" :sm="12" :md="6">
          <el-statistic title="股票数量" :value="integratedData?.stockCount || 0" />
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <el-statistic title="数据源数量" :value="selectedDataSources.length" />
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <el-statistic title="指标数量" :value="integratedData?.indicatorCount || 0" />
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <el-statistic title="K线形态" :value="integratedData?.patternCount || 0" />
        </el-col>
      </el-row>

      <!-- 数据预览 -->
      <el-tabs v-model="activeTab" class="data-tabs">
        <el-tab-pane label="基本数据" name="basic">
          <el-table
            :data="integratedData?.basicData || []"
            border
            stripe
            max-height="400"
            v-loading="loading"
          >
            <el-table-column
              v-for="col in basicDataColumns"
              :key="col.prop"
              :prop="col.prop"
              :label="col.label"
              :width="col.width"
            />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="技术指标" name="indicators">
          <el-table
            :data="integratedData?.indicators || []"
            border
            stripe
            max-height="400"
            v-loading="loading"
          >
            <el-table-column
              v-for="col in indicatorColumns"
              :key="col.prop"
              :prop="col.prop"
              :label="col.label"
              :width="col.width"
            />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="整合JSON" name="json">
          <el-input
            type="textarea"
            :value="jsonPreview"
            :rows="15"
            readonly
            class="json-preview"
          />
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { integrateStockData, exportIntegratedData } from '@/api/modules/stockData';

const router = useRouter();

// 数据源配置
const dataSources = [
  {
    key: 'basic',
    name: '基本数据',
    description: '股票基本信息、行情数据',
    icon: 'fa fa-database'
  },
  {
    key: 'indicators',
    name: '技术指标',
    description: 'MACD、KDJ、RSI等技术指标',
    icon: 'fa fa-line-chart'
  }
];

const selectedDataSources = ref(['basic', 'indicators']);

// 筛选条件
const filters = ref({
  code: '',
  name: '',
  date: '',
  dateRange: [] as string[],
  marketType: ''
});

// 整合状态
const integrating = ref(false);
const loading = ref(false);
const integratedData = ref<any>(null);
const activeTab = ref('basic');

// 表格列配置
const basicDataColumns = [
  { prop: 'code', label: '代码', width: 100 },
  { prop: 'name', label: '名称', width: 120 },
  { prop: 'date', label: '日期', width: 120 },
  { prop: 'open', label: '开盘', width: 100 },
  { prop: 'close', label: '收盘', width: 100 },
  { prop: 'high', label: '最高', width: 100 },
  { prop: 'low', label: '最低', width: 100 },
  { prop: 'pre_close', label: '昨收', width: 100 },
  { prop: 'volume', label: '成交量', width: 120 },
  { prop: 'amount', label: '成交额', width: 120 },
  { prop: 'change_rate', label: '涨跌幅', width: 100 },
  { prop: 'volume_ratio', label: '量比', width: 100 },
  { prop: 'turnoverrate', label: '换手率', width: 100 },
  { prop: 'pe', label: '市盈率', width: 100 },
  { prop: 'pb', label: '市净率', width: 100 },
  { prop: 'total_market_cap', label: '总市值', width: 120 },
  { prop: 'free_cap', label: '流通市值', width: 120 },
  { prop: 'industry', label: '行业', width: 120 }
];

const indicatorColumns = [
  { prop: 'code', label: '代码', width: 100 },
  { prop: 'name', label: '名称', width: 120 },
  { prop: 'date', label: '日期', width: 120 },
  { prop: 'macd', label: 'MACD', width: 100 },
  { prop: 'macds', label: 'MACDS', width: 100 },
  { prop: 'macdh', label: 'MACDH', width: 100 },
  { prop: 'kdj_k', label: 'KDJ-K', width: 100 },
  { prop: 'kdj_d', label: 'KDJ-D', width: 100 },
  { prop: 'kdj_j', label: 'KDJ-J', width: 100 },
  { prop: 'rsi', label: 'RSI', width: 100 },
  { prop: 'rsi_6', label: 'RSI6', width: 100 },
  { prop: 'rsi_12', label: 'RSI12', width: 100 },
  { prop: 'boll', label: 'BOLL', width: 100 },
  { prop: 'boll_ub', label: 'BOLL上轨', width: 100 },
  { prop: 'boll_lb', label: 'BOLL下轨', width: 100 },
  { prop: 'cci', label: 'CCI', width: 100 },
  { prop: 'atr', label: 'ATR', width: 100 },
  { prop: 'adx', label: 'ADX', width: 100 },
  { prop: 'obv', label: 'OBV', width: 100 }
];

// JSON预览
const jsonPreview = computed(() => {
  if (!integratedData.value) return '';
  return JSON.stringify(integratedData.value, null, 2);
});

// 整合数据
const handleIntegrate = async () => {
  if (selectedDataSources.value.length === 0) {
    ElMessage.warning('请至少选择一个数据源');
    return;
  }

  // 验证必填项
  if (!filters.value.date && (!filters.value.dateRange || filters.value.dateRange.length === 0)) {
    ElMessage.warning('请选择日期或日期范围');
    return;
  }

  if (!filters.value.marketType) {
    ElMessage.warning('请选择市场类型');
    return;
  }

  integrating.value = true;
  loading.value = true;

  try {
    const params: any = {
      dataSources: selectedDataSources.value,
      filters: {
        code: filters.value.code || undefined,
        name: filters.value.name || undefined,
        date: filters.value.date || undefined,
        dateStart: filters.value.dateRange?.[0] || undefined,
        dateEnd: filters.value.dateRange?.[1] || undefined,
        marketType: filters.value.marketType || undefined
      }
    };

    // 移除 undefined 值
    Object.keys(params.filters).forEach(key => {
      if (params.filters[key] === undefined) {
        delete params.filters[key];
      }
    });

    const result = await integrateStockData(params);
    integratedData.value = result.data;
    ElMessage.success(`数据整合成功！共整合 ${result.data.stockCount || 0} 只股票的数据`);
  } catch (error: any) {
    ElMessage.error(error.message || '数据整合失败');
  } finally {
    integrating.value = false;
    loading.value = false;
  }
};

// 重置筛选条件
const resetFilters = () => {
  filters.value = {
    code: '',
    name: '',
    date: '',
    dateRange: [],
    marketType: ''
  };
};

// 发送给AI分析
const sendToAI = () => {
  if (!integratedData.value) {
    ElMessage.warning('请先整合数据');
    return;
  }

  // 将整合的数据传递给AI分析页面，并切换到策略筛选模式
  router.push({
    path: '/ai-analysis',
    query: {
      integratedData: JSON.stringify(integratedData.value),
      mode: 'screening' // 指定使用策略筛选模式
    }
  });
};

// 导出数据
const exportData = async () => {
  if (!integratedData.value) {
    ElMessage.warning('请先整合数据');
    return;
  }

  try {
    await exportIntegratedData(integratedData.value);
    ElMessage.success('数据导出成功');
  } catch (error: any) {
    ElMessage.error(error.message || '数据导出失败');
  }
};
</script>

<style scoped>
.stock-data-integration-view {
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

.data-sources-card,
.filters-card,
.results-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
  font-weight: 600;
}

.card-header i {
  color: var(--color-primary);
}

.header-actions {
  margin-left: auto;
  display: flex;
  gap: 12px;
}

.data-sources-group {
  width: 100%;
}

.data-source-checkbox {
  width: 100%;
  margin-bottom: 16px;
}

.checkbox-content {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.source-icon {
  font-size: 2rem;
  color: var(--color-primary);
  width: 40px;
  text-align: center;
}

.source-info {
  flex: 1;
}

.source-name {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 4px;
}

.source-desc {
  font-size: 0.85rem;
  color: #666;
}

.stats-row {
  margin-bottom: 24px;
}

.data-tabs {
  margin-top: 24px;
}

.json-preview {
  font-family: 'Courier New', monospace;
  font-size: 0.9rem;
}

@media (max-width: 768px) {
  .banner-title {
    font-size: 1.8rem;
  }

  .banner-subtitle {
    font-size: 1rem;
  }

  .header-actions {
    flex-direction: column;
    width: 100%;
  }

  .header-actions .el-button {
    width: 100%;
  }
}
</style>

