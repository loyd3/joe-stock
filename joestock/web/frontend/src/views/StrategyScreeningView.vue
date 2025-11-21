<template>
  <div class="strategy-screening-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-filter banner-icon"></i>
          策略筛选分析
        </h1>
        <p class="banner-subtitle">
          基于11种选股策略的智能股票筛选 | 整合数据 · 策略参考 · AI分析
        </p>
      </div>
    </el-card>

    <!-- 策略筛选配置 -->
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-filter"></i>
          <span>策略筛选配置</span>
          <el-tag v-if="dataStats.totalStocks > 0" type="success" style="margin-left: 10px">
            已加载 {{ dataStats.totalStocks }} 只股票
          </el-tag>
        </div>
      </template>
      
      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 20px"
      >
        <template #default>
          <span>请先到<strong>股票数据</strong>模块进行数据整合，然后将整合后的数据用于策略筛选</span>
        </template>
      </el-alert>

      <el-form label-width="120px" class="screening-form">
        <el-form-item label="整合数据">
          <div class="data-input-wrapper">
            <el-input
              v-model="screeningDataJson"
              type="textarea"
              :rows="8"
              placeholder="请粘贴从数据整合页面导出的JSON数据，或从数据整合页面点击'发送给AI分析'按钮，或上传JSON文件"
              class="data-input"
              @input="validateAndParseData"
            />
            <div class="data-input-actions">
              <el-upload
                :auto-upload="false"
                :on-change="handleFileUpload"
                :show-file-list="false"
                accept=".json"
                style="display: inline-block; margin-right: 10px"
              >
                <template #trigger>
                  <el-button type="primary" size="small">
                    <i class="fa fa-upload"></i>
                    上传JSON文件
                  </el-button>
                </template>
              </el-upload>
              <el-button
                type="primary"
                link
                size="small"
                @click="loadFromIntegration"
              >
                <i class="fa fa-link"></i>
                从数据整合页面获取
              </el-button>
              <el-button
                type="primary"
                link
                size="small"
                @click="formatJsonData"
                :disabled="!screeningDataJson"
              >
                <i class="fa fa-code"></i>
                格式化JSON
              </el-button>
              <el-button
                type="danger"
                link
                size="small"
                @click="clearData"
                :disabled="!screeningDataJson"
              >
                <i class="fa fa-trash"></i>
                清空数据
              </el-button>
            </div>
            <!-- 数据统计信息 -->
            <div v-if="dataStats.totalStocks > 0" class="data-stats">
              <el-descriptions :column="3" border size="small">
                <el-descriptions-item label="股票数量">
                  <el-tag type="success">{{ dataStats.totalStocks }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="日期范围" v-if="dataStats.dateRange">
                  {{ dataStats.dateRange }}
                </el-descriptions-item>
                <el-descriptions-item label="数据来源" v-if="dataStats.hasIndicators">
                  <el-tag size="small" type="info">包含技术指标</el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </div>
        </el-form-item>

        <el-form-item label="选择策略" required>
          <div class="strategy-selector">
            <div class="strategy-toolbar">
              <el-input
                v-model="strategySearchText"
                placeholder="搜索策略..."
                clearable
                size="small"
                style="width: 250px; margin-right: 10px"
              >
                <template #prefix>
                  <i class="fa fa-search"></i>
                </template>
              </el-input>
              <el-button
                type="primary"
                link
                size="small"
                @click="selectAllStrategies"
              >
                <i class="fa fa-check-square"></i>
                全选
              </el-button>
              <el-button
                type="primary"
                link
                size="small"
                @click="clearAllStrategies"
              >
                <i class="fa fa-square-o"></i>
                清空
              </el-button>
              <el-tag type="info" style="margin-left: 10px">
                已选择 {{ selectedStrategies.length }} / {{ filteredStrategies.length }}
              </el-tag>
            </div>
            <el-checkbox-group v-model="selectedStrategies" class="strategy-group">
              <el-row :gutter="16">
                <el-col :xs="24" :sm="12" :md="8" :lg="6" v-for="strategy in filteredStrategies" :key="strategy.name">
                  <el-card 
                    shadow="hover" 
                    class="strategy-card"
                    :class="{ 'strategy-selected': selectedStrategies.includes(strategy.name) }"
                  >
                    <el-checkbox :label="strategy.name" class="strategy-checkbox">
                      <div class="strategy-content">
                        <div class="strategy-header">
                          <i class="fa fa-check-square-o strategy-icon"></i>
                          <span class="strategy-name">{{ strategy.cn }}</span>
                        </div>
                        <div class="strategy-desc">
                          <el-tooltip :content="strategy.description" placement="top" :disabled="!strategy.description">
                            <span class="strategy-desc-text">
                              {{ strategy.description || '暂无描述' }}
                            </span>
                          </el-tooltip>
                        </div>
                      </div>
                    </el-checkbox>
                  </el-card>
                </el-col>
              </el-row>
            </el-checkbox-group>
          </div>
        </el-form-item>

        <el-form-item label="分析日期">
          <el-date-picker
            v-model="screeningDate"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="可选，默认使用整合数据中的日期"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="LLM 提供商">
          <el-select 
            v-model="query.llmProvider" 
            style="width: 100%; min-width: 250px;"
            placeholder="请选择 LLM 提供商"
            clearable
          >
            <el-option label="DashScope (通义千问)" value="dashscope">
              <span class="option-content">
                <i class="fa fa-cloud option-icon"></i>
                <span>DashScope (通义千问)</span>
              </span>
            </el-option>
            <el-option label="DeepSeek" value="deepseek">
              <span class="option-content">
                <i class="fa fa-magic option-icon"></i>
                <span>DeepSeek</span>
              </span>
            </el-option>
            <el-option label="Google AI" value="google">
              <span class="option-content">
                <i class="fa fa-google option-icon"></i>
                <span>Google AI</span>
              </span>
            </el-option>
            <el-option label="OpenAI" value="openai">
              <span class="option-content">
                <i class="fa fa-openai option-icon"></i>
                <span>OpenAI</span>
              </span>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="研究深度">
          <el-select 
            v-model="query.researchDepth" 
            style="width: 100%; min-width: 250px;"
            placeholder="请选择研究深度"
            clearable
          >
            <el-option 
              v-for="depth in depthOptions" 
              :key="depth.value"
              :label="depth.label" 
              :value="depth.value"
            >
              <span class="option-content">
                <i :class="depth.icon" class="option-icon"></i>
                <span>{{ depth.label }}</span>
                <span class="option-desc">{{ depth.desc }}</span>
              </span>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            :loading="screeningLoading"
            @click="startScreening"
            size="large"
            :disabled="!screeningDataJson || selectedStrategies.length === 0"
            class="action-button"
          >
            <i class="fa fa-filter"></i>
            <span>开始分析</span>
          </el-button>
          <el-button
            @click="resetScreening"
            size="large"
            class="secondary-action"
          >
            <i class="fa fa-refresh"></i>
            <span>重置</span>
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 策略筛选结果 -->
    <el-card v-if="screeningResult && screeningResult.status === 'success'" shadow="hover" class="screening-results-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-list"></i>
          <span>策略分析结果</span>
          <el-tag type="success" style="margin-left: 10px">
            共 {{ screeningResult.data.totalStocks }} 只股票
          </el-tag>
        </div>
      </template>

      <el-descriptions :column="4" border size="small" style="margin-bottom: 20px">
        <el-descriptions-item label="分析日期">
          {{ screeningResult.data.analysisDate }}
        </el-descriptions-item>
        <el-descriptions-item label="总股票数">
          {{ screeningResult.data.totalStocks }}
        </el-descriptions-item>
        <el-descriptions-item label="参考策略">
          <el-tag
            v-for="strategy in screeningResult.data.selectedStrategies"
            :key="strategy"
            type="primary"
            style="margin-right: 5px"
          >
            {{ strategy }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="LLM提供商">
          {{ screeningResult.data.llmProvider }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 策略说明 -->
      <el-card shadow="never" style="margin-bottom: 20px; background-color: #f5f7fa">
        <template #header>
          <div style="font-weight: bold">
            <i class="fa fa-info-circle"></i>
            策略说明
          </div>
        </template>
        <div style="white-space: pre-line; line-height: 1.8">
          {{ screeningResult.data.strategyContext }}
        </div>
      </el-card>

      <!-- AI提示词预览 -->
      <el-card shadow="never" style="margin-bottom: 20px">
        <template #header>
          <div style="font-weight: bold">
            <i class="fa fa-comment"></i>
            AI分析提示词
          </div>
        </template>
        <el-input
          type="textarea"
          :value="screeningResult.data.aiPrompt"
          :rows="15"
          readonly
          style="font-family: 'Consolas', 'Monaco', monospace; font-size: 0.9rem"
        />
      </el-card>

      <!-- 股票数据预览 -->
      <el-card shadow="never" style="margin-bottom: 20px">
        <template #header>
          <div class="stock-table-header">
            <div>
              <i class="fa fa-database"></i>
              <span>股票数据预览</span>
              <el-tag type="info" size="small" style="margin-left: 10px">
                显示前 {{ Math.min(displayedStocks.length, screeningResult.data.totalStocks) }} 只，共 {{ screeningResult.data.totalStocks }} 只
              </el-tag>
            </div>
            <div class="table-actions">
              <el-button
                type="primary"
                size="small"
                @click="exportResults"
                :disabled="!displayedStocks || displayedStocks.length === 0"
              >
                <i class="fa fa-download"></i>
                导出结果
              </el-button>
              <el-button
                type="info"
                size="small"
                @click="toggleTableExpand"
              >
                <i class="fa" :class="tableExpanded ? 'fa-compress' : 'fa-expand'"></i>
                {{ tableExpanded ? '收起' : '展开' }}
              </el-button>
            </div>
          </div>
        </template>
        <el-table
          :data="displayedStocks"
          border
          stripe
          :max-height="tableExpanded ? 600 : 400"
          style="width: 100%"
          v-loading="tableLoading"
          @sort-change="handleSortChange"
        >
          <el-table-column type="index" label="序号" width="60" fixed="left" />
          <el-table-column prop="code" label="代码" width="100" fixed="left" sortable="custom">
            <template #default="{ row }">
              <el-tag type="primary" size="small">{{ row.code }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="名称" width="120" fixed="left" show-overflow-tooltip />
          <el-table-column prop="close" label="收盘价" width="100" sortable="custom" align="right">
            <template #default="{ row }">
              <span class="price-text">{{ row.close ? row.close.toFixed(2) : '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="changeRate" label="涨跌幅" width="110" sortable="custom" align="right">
            <template #default="{ row }">
              <span 
                :class="['change-rate', (row.changeRate || 0) >= 0 ? 'positive' : 'negative']"
              >
                {{ row.changeRate ? (row.changeRate > 0 ? '+' : '') + row.changeRate.toFixed(2) + '%' : '-' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="volume" label="成交量" width="130" sortable="custom" align="right">
            <template #default="{ row }">
              <span>{{ formatVolume(row.volume) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="技术指标" min-width="250">
            <template #default="{ row }">
              <div v-if="row.indicators && Object.keys(row.indicators).length > 0" class="indicators-wrapper">
                <el-tag v-if="row.indicators.macd !== undefined && row.indicators.macd !== null" size="small" type="info" style="margin-right: 5px; margin-bottom: 5px">
                  MACD: {{ formatIndicator(row.indicators.macd) }}
                </el-tag>
                <el-tag v-if="row.indicators.rsi !== undefined && row.indicators.rsi !== null" size="small" type="warning" style="margin-right: 5px; margin-bottom: 5px">
                  RSI: {{ formatIndicator(row.indicators.rsi) }}
                </el-tag>
                <el-tag v-if="row.indicators.kdj_k !== undefined && row.indicators.kdj_k !== null" size="small" type="success" style="margin-right: 5px; margin-bottom: 5px">
                  KDJ-K: {{ formatIndicator(row.indicators.kdj_k) }}
                </el-tag>
                <el-tag v-if="row.indicators.boll !== undefined && row.indicators.boll !== null" size="small" type="primary" style="margin-right: 5px; margin-bottom: 5px">
                  BOLL: {{ formatIndicator(row.indicators.boll) }}
                </el-tag>
              </div>
              <span v-else class="no-indicators">-</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{ row }">
              <el-button
                type="primary"
                size="small"
                @click="analyzeStockWithStrategy(row.code, row.name, screeningResult.data.analysisDate, screeningResult.data)"
              >
                <i class="fa fa-magic"></i>
                AI分析
              </el-button>
              <el-button
                type="info"
                size="small"
                @click="viewStockDetail(row)"
              >
                <i class="fa fa-eye"></i>
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="displayedStocks.length < screeningResult.data.totalStocks" class="table-footer">
          <el-alert
            type="info"
            :closable="false"
            show-icon
          >
            <template #default>
              <span>仅显示前 {{ displayedStocks.length }} 只股票，完整数据包含 {{ screeningResult.data.totalStocks }} 只股票</span>
            </template>
          </el-alert>
        </div>
      </el-card>

      <!-- 提示信息 -->
      <el-alert
        v-if="screeningResult.data.aiAnalysisNote"
        type="info"
        :closable="false"
        style="margin-top: 20px"
      >
        <template #default>
          <span>{{ screeningResult.data.aiAnalysisNote }}</span>
        </template>
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus';
import { onMounted, reactive, ref, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { strategyScreening, getAllStrategies } from '@/api/modules/aiAnalysis';

const route = useRoute();
const router = useRouter();

// 策略筛选相关
const allStrategies = getAllStrategies().map(s => ({
  ...s,
  description: getStrategyDescription(s.name)
}));
const selectedStrategies = ref<string[]>([]);
const screeningDataJson = ref('');
const screeningDate = ref('');
const screeningLoading = ref(false);
const screeningResult = ref<any>(null);
const strategySearchText = ref('');
const tableExpanded = ref(false);
const tableLoading = ref(false);
const tableSort = ref<{ prop: string; order: string } | null>(null);

// 数据统计
const dataStats = ref({
  totalStocks: 0,
  dateRange: '',
  hasIndicators: false
});

const query = reactive({
  llmProvider: 'deepseek',
  researchDepth: 3
});

// 研究深度选项
const depthOptions = [
  { value: 1, label: '快速 (1级)', desc: '快速分析', icon: 'fa fa-bolt' },
  { value: 2, label: '基础 (2级)', desc: '基础分析', icon: 'fa fa-chart-line' },
  { value: 3, label: '标准 (3级)', desc: '标准分析', icon: 'fa fa-chart-bar' },
  { value: 4, label: '深度 (4级)', desc: '深度分析', icon: 'fa fa-chart-area' },
  { value: 5, label: '全面 (5级)', desc: '全面分析', icon: 'fa fa-chart-pie' }
];

// 策略描述映射
function getStrategyDescription(name: string): string {
  const descriptions: Record<string, string> = {
    'cn_stock_strategy_enter': '当日比前一天上涨小于2%或收盘价小于开盘价，当日成交额不低于2亿，当日成交量/5日平均成交量>=2',
    'cn_stock_strategy_keep_increasing': '30日前的30日均线<20日前的30日均线<10日前的30日均线<当日的30日均线，且当日的30日均线/30日前的30日均线>1.2',
    'cn_stock_strategy_parking_apron': '连续涨停后出现平台整理，成交量萎缩，等待突破',
    'cn_stock_strategy_backtrace_ma250': '股价回调至250日均线附近，获得支撑后反弹',
    'cn_stock_strategy_breakthrough_platform': '60日内某日收盘价>=60日均线>开盘价，且放量上涨，且之前时间任意一天收盘价与60日均线偏离在-5%~20%之间',
    'cn_stock_strategy_low_backtrace_increase': '股价持续上涨，回调幅度较小，趋势稳定',
    'cn_stock_strategy_turtle_trade': '当日收盘价>=最近60日最高收盘价',
    'cn_stock_strategy_high_tight_flag': '股价在高位形成窄幅整理，龙虎榜上有机构',
    'cn_stock_strategy_climax_limitdown': '出现放量跌停，可能是洗盘或反转信号',
    'cn_stock_strategy_low_atr': 'ATR（平均真实波幅）较低，但股价持续上涨',
    'cn_stock_strategy_n_shape_low_buy': '第一天涨停（首板），第二天继续冲高，第三天低开低走（洗盘，缩量），第四天低开但有资金介入快速拉升'
  };
  return descriptions[name] || '';
}

// 过滤策略
const filteredStrategies = computed(() => {
  if (!strategySearchText.value) {
    return allStrategies;
  }
  const search = strategySearchText.value.toLowerCase();
  return allStrategies.filter(s => 
    s.cn.toLowerCase().includes(search) || 
    s.name.toLowerCase().includes(search) ||
    (s.description && s.description.toLowerCase().includes(search))
  );
});

// 显示的股票列表
const displayedStocks = computed(() => {
  if (!screeningResult.value || !screeningResult.value.data?.stockSummary?.sampleStocks) {
    return [];
  }
  let stocks = [...screeningResult.value.data.stockSummary.sampleStocks];
  
  // 排序
  if (tableSort.value) {
    const { prop, order } = tableSort.value;
    stocks.sort((a, b) => {
      const aVal = a[prop];
      const bVal = b[prop];
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;
      if (order === 'ascending') {
        return aVal > bVal ? 1 : -1;
      } else {
        return aVal < bVal ? 1 : -1;
      }
    });
  }
  
  return stocks;
});

// 验证和解析数据
const validateAndParseData = () => {
  if (!screeningDataJson.value) {
    dataStats.value = { totalStocks: 0, dateRange: '', hasIndicators: false };
    return;
  }
  
  try {
    const data = JSON.parse(screeningDataJson.value);
    const basicData = data.basicData || [];
    const indicatorsData = data.indicators || [];
    
    // 统计股票数量
    const totalStocks = basicData.length;
    
    // 提取日期范围
    const dates = basicData.map((item: any) => item.date).filter(Boolean) as string[];
    let dateRange = '';
    if (dates.length > 0) {
      const uniqueDates = [...new Set(dates)].sort();
      if (uniqueDates.length === 1) {
        dateRange = uniqueDates[0];
      } else {
        dateRange = `${uniqueDates[0]} ~ ${uniqueDates[uniqueDates.length - 1]}`;
      }
    }
    
    // 检查是否有技术指标
    const hasIndicators = indicatorsData.length > 0;
    
    dataStats.value = {
      totalStocks,
      dateRange,
      hasIndicators
    };
  } catch (e) {
    // JSON格式错误，不更新统计信息
    dataStats.value = { totalStocks: 0, dateRange: '', hasIndicators: false };
  }
};

// 文件上传处理
const handleFileUpload = (file: any) => {
  const reader = new FileReader();
  reader.onload = (e) => {
    try {
      const content = e.target?.result as string;
      const data = JSON.parse(content);
      screeningDataJson.value = JSON.stringify(data, null, 2);
      validateAndParseData();
      ElMessage.success('文件上传成功');
    } catch (error) {
      ElMessage.error('文件格式错误，请上传有效的JSON文件');
    }
  };
  reader.readAsText(file.raw);
};

// 格式化JSON数据
const formatJsonData = () => {
  try {
    const data = JSON.parse(screeningDataJson.value);
    screeningDataJson.value = JSON.stringify(data, null, 2);
    validateAndParseData();
    ElMessage.success('JSON格式化成功');
  } catch (e) {
    ElMessage.error('JSON格式错误，无法格式化');
  }
};

// 清空数据
const clearData = () => {
  ElMessageBox.confirm('确定要清空所有数据吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    screeningDataJson.value = '';
    dataStats.value = { totalStocks: 0, dateRange: '', hasIndicators: false };
    ElMessage.success('数据已清空');
  }).catch(() => {});
};

// 表格排序
const handleSortChange = (sort: { prop: string; order: string }) => {
  tableSort.value = sort;
};

// 切换表格展开/收起
const toggleTableExpand = () => {
  tableExpanded.value = !tableExpanded.value;
};

// 格式化成交量
const formatVolume = (volume: number | null | undefined): string => {
  if (!volume) return '-';
  if (volume >= 100000000) {
    return (volume / 100000000).toFixed(2) + '亿';
  } else if (volume >= 10000) {
    return (volume / 10000).toFixed(2) + '万';
  }
  return volume.toString();
};

// 格式化指标
const formatIndicator = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  return value.toFixed(2);
};

// 导出结果
const exportResults = () => {
  if (!screeningResult.value || !displayedStocks.value.length) {
    ElMessage.warning('没有可导出的数据');
    return;
  }
  
  try {
    const exportData = {
      analysisDate: screeningResult.value.data.analysisDate,
      selectedStrategies: screeningResult.value.data.selectedStrategies,
      totalStocks: screeningResult.value.data.totalStocks,
      stocks: displayedStocks.value.map((stock: any) => ({
        代码: stock.code,
        名称: stock.name,
        收盘价: stock.close,
        涨跌幅: stock.changeRate ? `${stock.changeRate > 0 ? '+' : ''}${stock.changeRate.toFixed(2)}%` : '-',
        成交量: stock.volume,
        技术指标: stock.indicators || {}
      }))
    };
    
    const dataStr = JSON.stringify(exportData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `策略筛选结果_${screeningResult.value.data.analysisDate}_${new Date().getTime()}.json`;
    link.click();
    URL.revokeObjectURL(url);
    ElMessage.success('导出成功');
  } catch (error) {
    ElMessage.error('导出失败');
  }
};

// 查看股票详情
const viewStockDetail = (row: any) => {
  ElMessageBox.alert(
    `<div style="text-align: left;">
      <p><strong>代码：</strong>${row.code}</p>
      <p><strong>名称：</strong>${row.name}</p>
      <p><strong>收盘价：</strong>${row.close || '-'}</p>
      <p><strong>涨跌幅：</strong>${row.changeRate ? (row.changeRate > 0 ? '+' : '') + row.changeRate.toFixed(2) + '%' : '-'}</p>
      <p><strong>成交量：</strong>${formatVolume(row.volume)}</p>
      <p><strong>技术指标：</strong></p>
      <pre style="margin: 10px 0; padding: 10px; background: #f5f5f5; border-radius: 4px;">${JSON.stringify(row.indicators || {}, null, 2)}</pre>
    </div>`,
    '股票详情',
    {
      dangerouslyUseHTMLString: true,
      confirmButtonText: '关闭'
    }
  );
};

// 从路由参数初始化
onMounted(() => {
  const params = route.query;
  
  // 检查是否从数据整合页面跳转过来
  if (params.integratedData) {
    try {
      const data = JSON.parse(params.integratedData as string);
      screeningDataJson.value = JSON.stringify(data, null, 2);
      validateAndParseData();
      // 从数据中提取日期
      if (data.basicData && data.basicData.length > 0) {
        const dates = data.basicData.map((item: any) => item.date).filter(Boolean);
        if (dates.length > 0) {
          screeningDate.value = dates[0];
        }
      }
    } catch (e) {
      ElMessage.error('数据格式错误');
    }
  }
});

// 策略筛选相关函数
const selectAllStrategies = () => {
  selectedStrategies.value = allStrategies.map(s => s.name);
};

const clearAllStrategies = () => {
  selectedStrategies.value = [];
};

const loadFromIntegration = () => {
  // 从路由参数中获取整合数据（如果从数据整合页面跳转过来）
  const params = route.query;
  if (params.integratedData) {
    try {
      const data = JSON.parse(params.integratedData as string);
      screeningDataJson.value = JSON.stringify(data, null, 2);
      ElMessage.success('已从数据整合页面加载数据');
    } catch (e) {
      ElMessage.error('数据格式错误，请重新整合数据');
    }
  } else {
    ElMessage.info('请先到数据整合页面进行数据整合，然后点击"发送给AI分析"按钮');
  }
};

const startScreening = async () => {
  if (!screeningDataJson.value) {
    ElMessage.warning('请先输入整合数据');
    return;
  }

  if (selectedStrategies.value.length === 0) {
    ElMessage.warning('请至少选择一个策略');
    return;
  }

  screeningLoading.value = true;
  screeningResult.value = null;
  tableSort.value = null;

  try {
    // 解析JSON数据
    let integratedData;
    try {
      integratedData = JSON.parse(screeningDataJson.value);
    } catch (e) {
      throw new Error('整合数据格式错误，请检查JSON格式');
    }

    // 调用策略筛选API（获取策略信息和提示词）
    const result = await strategyScreening({
      data: integratedData,
      strategies: selectedStrategies.value,
      date: screeningDate.value || undefined,
      llmProvider: query.llmProvider,
      researchDepth: query.researchDepth
    });

    if (result.status === 'success') {
      screeningResult.value = result;
      // 滚动到结果区域
      setTimeout(() => {
        const resultsCard = document.querySelector('.screening-results-card');
        if (resultsCard) {
          resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }, 100);
      ElMessage.success(`策略信息已准备完成！共 ${result.data.totalStocks} 只股票，参考策略: ${result.data.selectedStrategies.join('、')}`);
    } else {
      throw new Error(result.message || '策略筛选失败');
    }
  } catch (error: any) {
    ElMessage.error(error.message || '策略筛选失败');
    screeningResult.value = null;
  } finally {
    screeningLoading.value = false;
  }
};

const resetScreening = () => {
  ElMessageBox.confirm('确定要重置所有配置吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    selectedStrategies.value = [];
    screeningDataJson.value = '';
    screeningDate.value = '';
    screeningResult.value = null;
    dataStats.value = { totalStocks: 0, dateRange: '', hasIndicators: false };
    strategySearchText.value = '';
    tableSort.value = null;
    tableExpanded.value = false;
    ElMessage.success('已重置');
  }).catch(() => {});
};

const analyzeStockWithStrategy = (code: string, name: string, date: string, strategyData: any) => {
  // 跳转到单个股票分析页面，并携带策略信息
  router.push({
    path: '/ai-analysis',
    query: {
      code,
      name,
      date,
      strategyContext: JSON.stringify(strategyData.strategyContext),
      selectedStrategies: strategyData.selectedStrategies.join(',')
    }
  });
  ElMessage.info(`将对 ${name}(${code}) 进行AI分析，参考策略: ${strategyData.selectedStrategies.join('、')}`);
};
</script>

<style scoped>
.strategy-screening-view {
  padding: 20px;
  max-width: 1400px;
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
  color:#fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.controls-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  align-items: center;
  font-size: 1.1rem;
  font-weight: bold;
  color: #333;
}

.card-header i {
  margin-right: 8px;
  color: #409eff;
}

.screening-form {
  padding: 20px 0;
}

/* 数据输入区域 */
.data-input-wrapper {
  width: 100%;
}

.data-input {
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 0.9rem;
}

.data-input-actions {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.data-stats {
  margin-top: 15px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

/* 策略选择区域 */
.strategy-selector {
  width: 100%;
}

.strategy-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.strategy-group {
  width: 100%;
}

.strategy-card {
  margin-bottom: 12px;
  transition: all 0.3s;
  cursor: pointer;
}

.strategy-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.strategy-card.strategy-selected {
  border-color: #409eff;
  background-color: #ecf5ff;
}

.strategy-checkbox {
  width: 100%;
}

.strategy-content {
  width: 100%;
}

.strategy-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.strategy-icon {
  color: #409eff;
  font-size: 1.1rem;
}

.strategy-name {
  font-size: 1rem;
  font-weight: 600;
  color: #333;
}

.strategy-desc {
  margin-top: 8px;
}

.strategy-desc-text {
  font-size: 0.85rem;
  color: #666;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.form-item-hint {
  margin-top: 8px;
  font-size: 0.85rem;
  color: #909399;
}

.screening-results-card {
  margin-top: 24px;
}

/* 表格相关 */
.stock-table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.table-actions {
  display: flex;
  gap: 10px;
}

.change-rate {
  font-weight: 600;
}

.change-rate.positive {
  color: #f56c6c;
}

.change-rate.negative {
  color: #67c23a;
}

.price-text {
  font-weight: 500;
}

.indicators-wrapper {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.no-indicators {
  color: #909399;
}

.table-footer {
  margin-top: 15px;
}

.option-content {
  display: flex;
  align-items: center;
  gap: 8px;
}

.option-icon {
  color: #409eff;
}

.option-desc {
  margin-left: auto;
  font-size: 0.85rem;
  color: #909399;
}

.action-button {
  min-width: 120px;
}

.secondary-action {
  margin-left: 10px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .strategy-screening-view {
    padding: 10px;
  }
  
  .banner-title {
    font-size: 1.8rem;
  }
  
  .strategy-toolbar {
    flex-direction: column;
    align-items: stretch;
  }
  
  .stock-table-header {
    flex-direction: column;
    align-items: stretch;
  }
  
  .table-actions {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>

