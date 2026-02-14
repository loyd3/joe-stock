<template>
  <!--
    StockDataIntegrationView - 股票数据整合视图
    
    用途：整合股票基本数据和技术指标数据，为AI选股提供完整的数据源
    功能：选择数据源、设置筛选条件、执行数据整合、预览和导出整合结果
  -->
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
          <el-col v-for="source in dataSources" :key="source.key" :xs="24" :sm="12" :md="6">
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
          <span style="white-space: nowrap;">筛选条件</span>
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
              <el-button type="primary" :loading="integrating" @click="handleIntegrate">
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
    <el-card v-if="integratedData" shadow="hover" class="results-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-database"></i>
          <span>整合结果</span>
          <div class="header-actions">
            <el-button :disabled="!integratedData" @click="exportData">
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
            v-loading="loading"
            :data="integratedData?.basicData || []"
            border
            stripe
            max-height="400"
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
            v-loading="loading"
            :data="integratedData?.indicators || []"
            border
            stripe
            max-height="400"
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
/**
 * StockDataIntegrationView 股票数据整合视图组件
 *
 * 功能说明：
 * 本组件用于整合股票基本数据和技术指标数据，为AI选股提供完整的数据源。
 * 用户可以选择数据源、设置筛选条件，然后执行数据整合操作。
 *
 * 核心功能：
 * 1. 数据源选择：支持选择基本数据和技术指标数据源
 * 2. 筛选条件：支持按日期、日期范围、市场类型筛选
 * 3. 数据整合：调用后端API执行数据整合
 * 4. 结果预览：以表格和JSON格式展示整合结果
 * 5. 数据导出：支持导出整合后的数据
 *
 * 数据流向：
 * 1. 用户选择数据源和设置筛选条件
 * 2. 点击"整合数据"按钮调用integrateStockData API
 * 3. 后端返回整合结果，更新integratedData
 * 4. 在统计卡片和数据表格中展示结果
 * 5. 可选择导出数据
 *
 * 使用场景：
 * - AI选股前的数据准备工作
 * - 多维度股票数据整合
 * - 数据导出供外部使用
 *
 * 依赖组件：
 * - Element Plus: Card、Form、Table、Tabs等UI组件
 * - 自定义API: integrateStockData, exportIntegratedData
 */

import { ref, computed } from 'vue';
import { ElMessage } from 'element-plus';
import { integrateStockData, exportIntegratedData } from '@/api/modules/stockData';

/**
 * 数据源配置
 * 定义可用的数据源选项，包括基本数据和技术指标
 */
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

/**
 * 响应式数据：选中的数据源
 * 默认选中所有数据源
 */
const selectedDataSources = ref(['basic', 'indicators']);

/**
 * 响应式数据：筛选条件
 * 包括股票代码、名称、日期、日期范围和市场类型
 */
const filters = ref({
  code: '',
  name: '',
  date: '',
  dateRange: [] as string[],
  marketType: ''
});

/**
 * 响应式数据：整合状态
 * 控制整合按钮的loading状态
 */
const integrating = ref(false);

/**
 * 响应式数据：加载状态
 * 控制数据表格的loading状态
 */
const loading = ref(false);

/**
 * 响应式数据：整合结果
 * 存储后端返回的整合数据
 */
const integratedData = ref<any>(null);

/**
 * 响应式数据：当前激活的Tab
 * 控制数据预览的Tab切换
 */
const activeTab = ref('basic');

/**
 * 基本数据表格列配置
 * 定义基本数据表格的列结构和宽度
 */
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

/**
 * 技术指标表格列配置
 * 定义技术指标表格的列结构和宽度
 */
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

/**
 * 计算属性：JSON预览
 * 将整合结果格式化为JSON字符串供预览
 */
const jsonPreview = computed(() => {
  if (!integratedData.value) return '';
  return JSON.stringify(integratedData.value, null, 2);
});

/**
 * 执行数据整合
 *
 * 实现逻辑：
 * 1. 验证至少选择了一个数据源
 * 2. 验证必填的日期和市场类型
 * 3. 构建请求参数，移除undefined值
 * 4. 调用integrateStockData API
 * 5. 更新integratedData并显示成功消息
 * 6. 错误处理
 *
 * @async
 */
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

/**
 * 重置筛选条件
 * 将所有筛选条件重置为初始值
 */
const resetFilters = () => {
  filters.value = {
    code: '',
    name: '',
    date: '',
    dateRange: [],
    marketType: ''
  };
};

/**
 * 导出整合数据
 *
 * 实现逻辑：
 * 1. 验证是否有整合数据
 * 2. 调用exportIntegratedData API导出数据
 * 3. 显示成功或失败消息
 *
 * @async
 */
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
/**
 * StockDataIntegrationView 样式
 * 
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 中间为数据源选择和筛选条件卡片
 * - 底部为整合结果展示（统计卡片和数据表格）
 * - 支持响应式设计
 */

/* 主容器 */
.stock-data-integration-view {
  padding: 20px;
}

/* hero-content 样式已移至全局样式文件 @/styles/hero-content.css */

/* 数据源卡片、筛选卡片、结果卡片通用样式 */
.data-sources-card,
.filters-card,
.results-card {
  margin-bottom: 24px;
}

/* 卡片头部样式 */
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
  font-weight: 600;
}

/* 卡片头部图标样式 */
.card-header i {
  color: var(--color-primary);
}

/* 头部操作按钮区域 */
.header-actions {
  margin-left: auto;
  display: flex;
  gap: 12px;
}

/* 数据源组样式 */
.data-sources-group {
  width: 100%;
}

/* 数据源复选框样式 */
.data-source-checkbox {
  width: 100%;
  margin-bottom: 16px;
}

/* 复选框内容样式 */
.checkbox-content {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

/* 数据源图标样式 */
.source-icon {
  font-size: 2rem;
  color: var(--color-primary);
  width: 40px;
  text-align: center;
}

/* 数据源信息区域 */
.source-info {
  flex: 1;
}

/* 数据源名称样式 */
.source-name {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 4px;
}

/* 数据源描述样式 */
.source-desc {
  font-size: 0.85rem;
  color: #666;
}

/* 统计行样式 */
.stats-row {
  margin-bottom: 24px;
}

/* 数据Tab样式 */
.data-tabs {
  margin-top: 24px;
}

/* JSON预览样式 */
.json-preview {
  font-family: 'Courier New', monospace;
  font-size: 0.9rem;
}

/* 响应式设计：小屏幕适配 */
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
