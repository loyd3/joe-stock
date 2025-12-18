<template>
  <div class="data-table-view">
    <el-card shadow="never" class="page-section">
      <template #header>
        <div class="card-header filter-card-header">
          <span>数据筛选</span>
          <el-button :loading="loading" class="filter-query-btn" @click="fetchData">
            <i class="fa fa-search" />
          </el-button>
        </div>
      </template>
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="关键词">
          <el-input
            v-model="filters.keyword"
            placeholder="输入关键词搜索"
            clearable
            style="width: 200px"
          />
        </el-form-item>

        <el-form-item label="日期">
          <el-date-picker
            v-model="filters.date"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="filters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 240px"
          />
        </el-form-item>
        <el-form-item label="代码">
          <el-input
            v-model="filters.code"
            placeholder="股票代码"
            clearable
            style="width: 150px"
          />
        </el-form-item>
        <el-form-item label="名称">
          <el-input
            v-model="filters.name"
            placeholder="股票名称"
            clearable
            style="width: 150px"
          />
        </el-form-item>
        <el-form-item>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>{{ tableDisplayName }}</span>
          <el-button-group>
            <!-- <el-button @click="refresh">刷新</el-button> -->
            <!-- <el-button @click="exportCsv">导出 CSV</el-button> -->
          </el-button-group>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="rows"
        border
        stripe
        style="width: 100%"
        height="540"
        :default-sort="sort.prop && sort.order ? { prop: sort.prop, order: sort.order as 'ascending' | 'descending' } : undefined"
        class="data-table"
        @sort-change="handleSortChange"
      >
        <el-table-column
          v-for="column in tableColumns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :min-width="column.minWidth"
          :fixed="column.fixed"
          sortable="custom"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <el-link
              v-if="column.prop === 'code'"
              type="primary"
              :underline="false"
              @click="openIndicator(row)"
            >
              {{ row[column.prop] }}
            </el-link>
            <span v-else>
              {{ formatNumber(row[column.prop]) }}
            </span>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <div class="footer-left">
          <el-button
            v-if="isStockData && chartData.length > 0"
            type="primary"
            :icon="'Chart'"
            @click="chartDialogVisible = true"
          >
            <i class="fa fa-line-chart"></i> 显示图表
          </el-button>
        </div>
        <div class="footer-right">
          <el-pagination
            :page-size="pagination.pageSize"
            :current-page="pagination.page"
            :page-sizes="[20, 50, 100, 200]"
            background
            layout="total, sizes, prev, pager, next"
            :total="pagination.total"
            @size-change="handleSizeChange"
            @current-change="handlePageChange"
          />
        </div>
      </div>
    </el-card>

    <!-- 图表弹窗 -->
    <el-dialog
      v-model="chartDialogVisible"
      title="量价关系与资金流动分析"
      width="90%"
      :modal-append-to-body="true"
      :append-to-body="true"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <template #header>
        <div class="chart-dialog-header">
          <div class="header-left">
            <span class="chart-title">量价关系与资金流动分析</span>
            <el-tag v-if="hasFundFlowData" type="success" size="small" style="margin-left: 8px;">
              含资金流向数据
            </el-tag>
            <el-tag v-else type="info" size="small" style="margin-left: 8px;">
              仅基础数据
            </el-tag>
          </div>
          <el-button-group>
            <el-button
              :type="chartType === 'candle' ? 'primary' : 'default'"
              size="small"
              @click="chartType = 'candle'"
            >
              K线图
            </el-button>
            <el-button
              :type="chartType === 'line' ? 'primary' : 'default'"
              size="small"
              @click="chartType = 'line'"
            >
              折线图
            </el-button>
          </el-button-group>
        </div>
      </template>
      <div v-if="chartData.length > 0" class="chart-info-bar">
        <div class="info-item">
          <span class="info-label">数据说明：</span>
          <span class="info-text">成交量、成交额、价格反映的是<strong>当前股票</strong>的历史数据</span>
        </div>
        <div v-if="hasFundFlowData" class="info-item">
          <span class="info-label">资金流向：</span>
          <span class="info-text">包含主力资金（超大单+大单）流动方向</span>
        </div>
      </div>
      <div v-if="chartData.length > 0" class="chart-container">
        <v-chart
          :option="chartOption"
          class="stock-chart"
          :loading="loading"
          autoresize
        />
      </div>
      <div v-else class="chart-empty">
        <el-empty description="暂无图表数据" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { fetchTableData, getModuleMeta, getModuleMetaByMenuId } from '@/api/modules/dashboard';
import type { MenuItem } from '@/types/menu';

const route = useRoute();
const router = useRouter();

// 格式化数字，最多保留两位小数
const formatNumber = (value: unknown): string => {
  if (value === null || value === undefined || value === '') {
    return '-';
  }
  
  // 如果是字符串，尝试转换为数字
  if (typeof value === 'string') {
    // 如果是日期字符串，直接返回
    if (/^\d{4}-\d{2}-\d{2}/.test(value)) {
      return value;
    }
    // 尝试转换为数字
    const num = parseFloat(value);
    if (isNaN(num)) {
      return value; // 无法转换为数字，返回原值
    }
    value = num;
  }
  
  // 如果是数字
  if (typeof value === 'number') {
    // 如果是整数，直接返回
    if (Number.isInteger(value)) {
      return value.toString();
    }
    // 如果是小数，保留最多两位小数，去除末尾的0
    return parseFloat(value.toFixed(2)).toString();
  }
  
  // 其他类型直接返回字符串
  return String(value);
};

const props = defineProps<{
  tableName?: string;
  menuId?: number;
}>();

// 解析菜单ID（优先使用菜单ID，更安全）
const resolveMenuId = (): number | null => {
  const menuIdFromProps = props.menuId;
  let menuIdFromRoute: number | null = null;
  let menuIdFromQuery: number | null = null;
  
  if (route.params.menuId) {
    const parsed = typeof route.params.menuId === 'string' ? parseInt(route.params.menuId, 10) : Number(route.params.menuId);
    menuIdFromRoute = isNaN(parsed) ? null : parsed;
  }
  
  if (route.query.menu_id) {
    const parsed = typeof route.query.menu_id === 'string' ? parseInt(route.query.menu_id, 10) : Number(route.query.menu_id);
    menuIdFromQuery = isNaN(parsed) ? null : parsed;
  }
  
  return menuIdFromProps || menuIdFromRoute || menuIdFromQuery || null;
};

// 注意：不再支持通过表名获取数据，必须使用菜单ID
// 保留此函数仅用于显示目的，不再用于数据获取
const resolveTableName = (): string | null => {
  if (resolveMenuId()) {
    return null; // 如果有菜单ID，不使用表名
  }
  // 不再支持通过表名获取数据，但保留用于显示
  return (
    props.tableName ||
    (route.params.tableName as string) ||
    (route.query.table_name as string) ||
    null
  );
};

const currentMenuId = ref<number | null>(resolveMenuId());
const currentTable = ref<string | null>(resolveTableName());
const moduleInfo = ref<MenuItem>();
const rows = ref<Record<string, unknown>[]>([]);
const loading = ref(false);
const chartType = ref<'candle' | 'line'>('candle');
const chartDialogVisible = ref(false);

const pagination = reactive({
  page: 1,
  pageSize: 50,
  total: 0
});

const sort = reactive({
  prop: '',  // 初始为空，在 ensureModuleMeta 中根据表结构设置
  order: ''  // 初始为空，在 ensureModuleMeta 中根据表结构设置
});

const filters = reactive({
  keyword: '',
  date: '',
  dateRange: null as [string, string] | null,
  code: '',
  name: ''
});

// 计算列的实际内容最大长度
const calculateColumnWidth = (prop: string, label: string, data: Record<string, unknown>[]) => {
  // 计算表头宽度：考虑中文字符和英文字符，确保完整显示
  const headerChineseChars = (label.match(/[\u4e00-\u9fa5]/g) || []).length;
  const headerOtherChars = label.length - headerChineseChars;
  // 增加表头宽度计算，确保长文字也能完整显示（允许换行）
  const headerWidth = headerChineseChars * 14 + headerOtherChars * 8 + 60; // 中文字符14px，其他8px，加上内边距和排序图标，增加一些余量
  
  // 计算数据内容的最大宽度
  let maxContentWidth = 0;
  if (data && data.length > 0) {
    // 取前100条数据计算，避免性能问题
    const sampleData = data.slice(0, 100);
    for (const row of sampleData) {
      const value = row[prop];
      if (value !== null && value !== undefined) {
        const valueStr = String(value);
        // 中文字符和英文字符分别计算
        const chineseChars = (valueStr.match(/[\u4e00-\u9fa5]/g) || []).length;
        const otherChars = valueStr.length - chineseChars;
        // 数字和日期通常较短，特殊处理
        if (prop === 'date' || /^\d+$/.test(valueStr)) {
          const estimatedWidth = chineseChars * 14 + otherChars * 7 + 40;
          maxContentWidth = Math.max(maxContentWidth, estimatedWidth);
        } else {
          const estimatedWidth = chineseChars * 14 + otherChars * 8 + 40; // 中文字符14px，其他8px，加上内边距
          maxContentWidth = Math.max(maxContentWidth, estimatedWidth);
        }
      }
    }
  }
  
  // 特殊列的基础宽度
  if (prop === 'code') {
    return Math.max(100, Math.max(headerWidth, maxContentWidth || 100));
  } else if (prop === 'date') {
    return Math.max(110, Math.max(headerWidth, maxContentWidth || 110));
  } else if (prop === 'name') {
    return Math.max(120, Math.max(headerWidth, maxContentWidth || 150));
  }
  
  // 其他列：取表头宽度和内容宽度的较大值，但设置最小宽度
  const finalWidth = Math.max(headerWidth, maxContentWidth || headerWidth);
  return Math.max(100, finalWidth);
};

const tableColumns = computed(() => {
  // 优先使用 menu 提供的 columns 和 columnNames（从后端获取）
  if (moduleInfo.value?.columns && moduleInfo.value.columns.length > 0) {
    const fixedColumns = ['date', 'code', 'name'];
    const fixedCols: Array<{ prop: string; index: number }> = [];
    const otherCols: Array<{ prop: string; index: number }> = [];

    moduleInfo.value.columns.forEach((prop, index) => {
      if (fixedColumns.includes(prop.toLowerCase())) {
        fixedCols.push({ prop, index });
      } else {
        otherCols.push({ prop, index });
      }
    });

    const fixedOrder = ['date', 'code', 'name'];
    fixedCols.sort((a, b) => {
      const aIndex = fixedOrder.indexOf(a.prop.toLowerCase());
      const bIndex = fixedOrder.indexOf(b.prop.toLowerCase());
      if (aIndex === -1 && bIndex === -1) return 0;
      if (aIndex === -1) return 1;
      if (bIndex === -1) return -1;
      return aIndex - bIndex;
    });

    const allCols = [...fixedCols, ...otherCols];

    return allCols.map(({ prop, index }) => {
      // 优先使用 columnNames，如果没有则尝试生成中文名称
      let label = moduleInfo.value?.columnNames?.[index];
      if (!label || label === prop) {
        // 如果没有中文名称，尝试根据字段名生成
        label = generateChineseLabel(prop);
      }
      const calculatedWidth = calculateColumnWidth(prop, label, rows.value);
      const isFixed = fixedColumns.includes(prop.toLowerCase());
      return {
        prop,
        label,
        minWidth: calculatedWidth,
        width: undefined,
        fixed: isFixed ? 'left' : false
      };
    });
  }

  // 如果后端没有返回列信息，返回空数组
  // 正常情况下，后端应该总是返回列信息
  return [];
});

// 根据字段名生成中文标签
const generateChineseLabel = (prop: string): string => {
  // 常见字段的中文映射
  const commonLabels: Record<string, string> = {
    'date': '日期',
    'code': '代码',
    'name': '名称',
    'id': 'ID'
  };
  
  // 如果已有映射，直接返回
  if (commonLabels[prop.toLowerCase()]) {
    return commonLabels[prop.toLowerCase()];
  }
  
  // 处理 rate_N 格式的字段（N日收益率）
  const rateMatch = prop.match(/^rate_(\d+)$/i);
  if (rateMatch) {
    const days = rateMatch[1];
    return `${days}日收益率`;
  }
  
  // 处理其他常见模式
  if (prop.includes('_')) {
    // 尝试将下划线分隔的字段名转换为中文
    // 例如：open_price -> 开盘价
    const parts = prop.split('_');
    const partLabels: Record<string, string> = {
      'open': '开盘',
      'close': '收盘',
      'high': '最高',
      'low': '最低',
      'price': '价',
      'rate': '率',
      'amount': '额',
      'volume': '量',
      'change': '涨跌',
      'total': '总',
      'free': '流通',
      'market': '市值',
      'cap': '市值'
    };
    
    const translated = parts.map(part => partLabels[part.toLowerCase()] || part).join('');
    if (translated !== prop) {
      return translated;
    }
  }

  // 如果无法生成，返回原字段名
  return prop;
};

const tableDisplayName = computed(() => {
  if (moduleInfo.value?.name) {
    return moduleInfo.value.name;
  }
  if (currentMenuId.value) {
    return `菜单ID: ${currentMenuId.value}`;
  }
  return currentTable.value || '未知表';
});

// 判断是否为股票数据
const isStockData = computed(() => {
  if (!rows.value || rows.value.length === 0) return false;
  const firstRow = rows.value[0];
  // 检查是否包含股票数据的关键字段
  return !!(firstRow && (
    'code' in firstRow &&
    'date' in firstRow &&
    ('new_price' in firstRow || 'close_price' in firstRow || 'close' in firstRow) &&
    ('volume' in firstRow || 'turnover' in firstRow) &&
    ('deal_amount' in firstRow || 'amount' in firstRow)
  ));
});

// 处理图表数据
const chartData = computed(() => {
  if (!isStockData.value || !rows.value || rows.value.length === 0) {
    return [];
  }

  return rows.value
    .filter((row: any) => {
      // 确保有必要的字段
      const hasPrice = row.new_price !== undefined || row.close_price !== undefined || row.close !== undefined;
      const hasVolume = row.volume !== undefined || row.turnover !== undefined;
      const hasAmount = row.deal_amount !== undefined || row.amount !== undefined;
      return hasPrice && hasVolume && hasAmount && row.date;
    })
    .map((row: any) => {
      const price = row.new_price || row.close_price || row.close || 0;
      const volume = row.volume || row.turnover || 0;
      const amount = row.deal_amount || row.amount || 0;
      const open = row.open_price || row.open || price;
      const high = row.high_price || row.high || price;
      const low = row.low_price || row.low || price;
      
      // 资金流向数据（如果存在）
      const fundAmount = row.fund_amount || 0; // 主力净流入
      const fundAmountSuper = row.fund_amount_super || 0; // 超大单净流入
      const fundAmountLarge = row.fund_amount_large || 0; // 大单净流入
      const fundAmountMedium = row.fund_amount_medium || 0; // 中单净流入
      const fundAmountSmall = row.fund_amount_small || 0; // 小单净流入
      
      // 计算主流资金（超大单+大单）
      const mainFundFlow = Number(fundAmountSuper) + Number(fundAmountLarge);
      
      // 行业字段（如果存在）
      const industry = row.industry || '';
      
      return {
        date: row.date,
        price: Number(price),
        volume: Number(volume),
        amount: Number(amount),
        open: Number(open),
        high: Number(high),
        low: Number(low),
        close: Number(price),
        // 资金流向数据
        fundAmount: Number(fundAmount),
        fundAmountSuper: Number(fundAmountSuper),
        fundAmountLarge: Number(fundAmountLarge),
        fundAmountMedium: Number(fundAmountMedium),
        fundAmountSmall: Number(fundAmountSmall),
        mainFundFlow: Number(mainFundFlow), // 主流资金（超大单+大单）
        industry: industry
      };
    })
    .sort((a, b) => {
      // 按日期排序
      return a.date.localeCompare(b.date);
    });
});

// 检查是否有资金流向数据
const hasFundFlowData = computed(() => {
  if (chartData.value.length === 0) return false;
  return chartData.value.some(item => 
    item.fundAmount !== 0 || 
    item.fundAmountSuper !== 0 || 
    item.fundAmountLarge !== 0
  );
});

// ECharts 配置
const chartOption = computed(() => {
  if (chartData.value.length === 0) {
    return {};
  }

  const dates = chartData.value.map(item => item.date);
  const prices = chartData.value.map(item => item.price);
  const volumes = chartData.value.map(item => item.volume);
  const amounts = chartData.value.map(item => item.amount);
  
  // 主流资金流动数据（如果有）
  const mainFundFlows = chartData.value.map(item => item.mainFundFlow || 0);
  const fundAmounts = chartData.value.map(item => item.fundAmount || 0);
  
  // K线数据 [开盘, 收盘, 最低, 最高]
  const candleData = chartData.value.map(item => [
    item.open,
    item.close,
    item.low,
    item.high
  ]);
  
  // 量价关系：计算价格变化率和成交量变化率
  const priceChanges = chartData.value.map((item, index) => {
    if (index === 0) return 0;
    const prevPrice = chartData.value[index - 1].price;
    return prevPrice > 0 ? ((item.price - prevPrice) / prevPrice) * 100 : 0;
  });
  
  const volumeChanges = chartData.value.map((item, index) => {
    if (index === 0) return 0;
    const prevVolume = chartData.value[index - 1].volume;
    return prevVolume > 0 ? ((item.volume - prevVolume) / prevVolume) * 100 : 0;
  });

  if (chartType.value === 'candle') {
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'cross'
        },
        formatter: (params: any) => {
          if (!params || params.length === 0) return '';
          const dataIndex = params[0].dataIndex;
          const item = chartData.value[dataIndex];
          if (!item) return '';
          
          let result = `<div style="margin-bottom: 8px;"><strong>${item.date}</strong></div>`;
          params.forEach((param: any) => {
            if (!param || param.value === undefined || param.value === null) return;
            
            if (param.seriesName === '价格') {
              // K线图的价格值是数组 [open, close, low, high]，使用收盘价（索引1）
              let priceValue: number;
              if (Array.isArray(param.value)) {
                priceValue = Number(param.value[1]) || 0; // 收盘价
              } else {
                priceValue = Number(param.value) || 0;
              }
              if (!isNaN(priceValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${priceValue.toFixed(2)}</strong></div>`;
              }
            } else if (param.seriesName === '成交量') {
              const volumeValue = Number(param.value) || 0;
              if (!isNaN(volumeValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${(volumeValue / 10000).toFixed(2)}万</strong></div>`;
              }
            } else if (param.seriesName === '成交额') {
              const amountValue = Number(param.value) || 0;
              if (!isNaN(amountValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${(amountValue / 100000000).toFixed(2)}亿</strong></div>`;
              }
            } else if (param.seriesName === '主流资金流向') {
              const fundValue = Number(param.value) || 0;
              if (!isNaN(fundValue)) {
                const fundText = fundValue >= 0 ? '流入' : '流出';
                const fundColor = fundValue >= 0 ? '#ef5350' : '#26a69a';
                const fundDisplay = Math.abs(fundValue) >= 100000000 
                  ? (Math.abs(fundValue) / 100000000).toFixed(2) + '亿'
                  : (Math.abs(fundValue) / 10000).toFixed(2) + '万';
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong style="color: ${fundColor}">${fundText} ${fundDisplay}</strong></div>`;
              }
            }
          });
          
          // 添加量价关系分析
          if (item && dataIndex > 0) {
            const prevItem = chartData.value[dataIndex - 1];
            if (prevItem) {
              const priceChange = prevItem.price > 0 ? ((item.price - prevItem.price) / prevItem.price) * 100 : 0;
              const volumeChange = prevItem.volume > 0 ? ((item.volume - prevItem.volume) / prevItem.volume) * 100 : 0;
              result += `<div style="margin-top: 8px; padding-top: 8px; border-top: 1px solid #e0e0e0;">`;
              result += `<div style="font-size: 12px; color: #666;">量价关系：价格${priceChange >= 0 ? '↑' : '↓'}${Math.abs(priceChange).toFixed(2)}%，成交量${volumeChange >= 0 ? '↑' : '↓'}${Math.abs(volumeChange).toFixed(2)}%</div>`;
              result += `</div>`;
            }
          }
          
          return result;
        }
      },
      legend: {
        data: hasFundFlowData.value 
          ? ['价格', '成交量', '成交额', '主流资金流向']
          : ['价格', '成交量', '成交额'],
        top: 10,
        selected: {
          '价格': true,
          '成交量': true,
          '成交额': true,
          '主流资金流向': hasFundFlowData.value
        }
      },
      grid: hasFundFlowData.value ? [
        {
          left: '10%',
          right: '8%',
          top: '15%',
          height: '45%'
        },
        {
          left: '10%',
          right: '8%',
          top: '62%',
          height: '15%'
        },
        {
          left: '10%',
          right: '8%',
          top: '79%',
          height: '15%'
        }
      ] : [
        {
          left: '10%',
          right: '8%',
          top: '15%',
          height: '50%'
        },
        {
          left: '10%',
          right: '8%',
          top: '70%',
          height: '20%'
        }
      ],
      xAxis: [
        {
          type: 'category',
          data: dates,
          scale: true,
          boundaryGap: false,
          axisLine: { onZero: false },
          splitLine: { show: false },
          min: 'dataMin',
          max: 'dataMax',
          axisLabel: {
            formatter: (value: string) => {
              // 只显示日期部分，不显示时间
              return value.split(' ')[0];
            }
          }
        },
        {
          type: 'category',
          gridIndex: 1,
          data: dates,
          scale: true,
          boundaryGap: false,
          axisLine: { onZero: false },
          axisTick: { show: false },
          splitLine: { show: false },
          min: 'dataMin',
          max: 'dataMax',
          axisLabel: {
            formatter: (value: string) => {
              return value.split(' ')[0];
            }
          }
        },
        ...(hasFundFlowData.value ? [{
          type: 'category',
          gridIndex: 2,
          data: dates,
          scale: true,
          boundaryGap: false,
          axisLine: { onZero: false },
          axisTick: { show: false },
          splitLine: { show: false },
          min: 'dataMin',
          max: 'dataMax',
          axisLabel: {
            formatter: (value: string) => {
              return value.split(' ')[0];
            }
          }
        }] : [])
      ],
      yAxis: [
        {
          scale: true,
          splitArea: {
            show: true
          },
          position: 'right',
          name: '价格',
          axisLabel: {
            formatter: (value: number) => {
              if (typeof value === 'number' && !isNaN(value)) {
                return value.toFixed(2);
              }
              return String(value || '');
            }
          }
        },
        {
          scale: true,
          gridIndex: 1,
          splitNumber: 2,
          axisLabel: { show: false },
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: { show: false },
          name: '成交量',
          position: 'right'
        },
        ...(hasFundFlowData.value ? [{
          scale: true,
          gridIndex: 2,
          splitNumber: 2,
          axisLabel: {
            formatter: (value: number) => {
              if (typeof value !== 'number' || isNaN(value)) return '';
              if (Math.abs(value) >= 100000000) {
                return (value / 100000000).toFixed(2) + '亿';
              } else if (Math.abs(value) >= 10000) {
                return (value / 10000).toFixed(2) + '万';
              }
              return value.toFixed(0);
            }
          },
          axisLine: { show: true, lineStyle: { color: '#ff9800' } },
          axisTick: { show: false },
          splitLine: { show: true, lineStyle: { type: 'dashed' } },
          name: '资金流向（元）',
          position: 'right',
          nameTextStyle: { color: '#ff9800' }
        }] : [])
      ],
      dataZoom: [
        {
          type: 'inside',
          xAxisIndex: hasFundFlowData.value ? [0, 1, 2] : [0, 1],
          start: Math.max(0, (chartData.value.length - 30) / chartData.value.length * 100),
          end: 100
        },
        {
          show: true,
          xAxisIndex: hasFundFlowData.value ? [0, 1, 2] : [0, 1],
          type: 'slider',
          top: hasFundFlowData.value ? '97%' : '95%',
          start: Math.max(0, (chartData.value.length - 30) / chartData.value.length * 100),
          end: 100
        }
      ],
      series: [
        {
          name: '价格',
          type: 'candlestick',
          data: candleData,
          itemStyle: {
            color: '#26a69a',
            color0: '#ef5350',
            borderColor: '#26a69a',
            borderColor0: '#ef5350'
          }
        },
        {
          name: '成交量',
          type: 'bar',
          xAxisIndex: 1,
          yAxisIndex: 1,
          data: volumes,
          itemStyle: {
            color: (params: any) => {
              const dataIndex = params.dataIndex;
              const item = chartData.value[dataIndex];
              if (!item) return '#5470c6';
              // 上涨为红色，下跌为绿色（中国股市习惯）
              return item.close >= item.open ? '#ef5350' : '#26a69a';
            }
          }
        },
        {
          name: '成交额',
          type: 'line',
          smooth: true,
          data: amounts,
          lineStyle: {
            color: '#ff9800',
            width: 2
          },
          itemStyle: {
            color: '#ff9800'
          },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(255, 152, 0, 0.3)' },
                { offset: 1, color: 'rgba(255, 152, 0, 0.05)' }
              ]
            }
          }
        },
        ...(hasFundFlowData.value ? [{
          name: '主流资金流向',
          type: 'bar',
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: mainFundFlows,
          itemStyle: {
            color: (params: any) => {
              const value = params.value;
              // 流入为红色，流出为绿色
              return value >= 0 ? '#ef5350' : '#26a69a';
            }
          },
          label: {
            show: false
          },
          emphasis: {
            focus: 'series'
          }
        }] : [])
      ]
    };
  } else {
    // 折线图
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'cross'
        },
        formatter: (params: any) => {
          if (!params || params.length === 0) return '';
          const dataIndex = params[0].dataIndex;
          const item = chartData.value[dataIndex];
          if (!item) return '';
          
          let result = `<div style="margin-bottom: 8px;"><strong>${item.date}</strong></div>`;
          params.forEach((param: any) => {
            if (!param || param.value === undefined || param.value === null) return;
            
            if (param.seriesName === '价格') {
              const priceValue = Number(param.value) || 0;
              if (!isNaN(priceValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${priceValue.toFixed(2)}</strong></div>`;
              }
            } else if (param.seriesName === '成交量') {
              const volumeValue = Number(param.value) || 0;
              if (!isNaN(volumeValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${(volumeValue / 10000).toFixed(2)}万</strong></div>`;
              }
            } else if (param.seriesName === '成交额') {
              const amountValue = Number(param.value) || 0;
              if (!isNaN(amountValue)) {
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong>${(amountValue / 100000000).toFixed(2)}亿</strong></div>`;
              }
            } else if (param.seriesName === '主流资金流向') {
              const fundValue = Number(param.value) || 0;
              if (!isNaN(fundValue)) {
                const fundText = fundValue >= 0 ? '流入' : '流出';
                const fundColor = fundValue >= 0 ? '#ef5350' : '#26a69a';
                const fundDisplay = Math.abs(fundValue) >= 100000000 
                  ? (Math.abs(fundValue) / 100000000).toFixed(2) + '亿'
                  : (Math.abs(fundValue) / 10000).toFixed(2) + '万';
                result += `<div>${param.marker || ''} ${param.seriesName}: <strong style="color: ${fundColor}">${fundText} ${fundDisplay}</strong></div>`;
              }
            }
          });
          
          // 添加量价关系分析
          if (item && dataIndex > 0) {
            const prevItem = chartData.value[dataIndex - 1];
            if (prevItem) {
              const priceChange = prevItem.price > 0 ? ((item.price - prevItem.price) / prevItem.price) * 100 : 0;
              const volumeChange = prevItem.volume > 0 ? ((item.volume - prevItem.volume) / prevItem.volume) * 100 : 0;
              result += `<div style="margin-top: 8px; padding-top: 8px; border-top: 1px solid #e0e0e0;">`;
              result += `<div style="font-size: 12px; color: #666;">量价关系：价格${priceChange >= 0 ? '↑' : '↓'}${Math.abs(priceChange).toFixed(2)}%，成交量${volumeChange >= 0 ? '↑' : '↓'}${Math.abs(volumeChange).toFixed(2)}%</div>`;
              result += `</div>`;
            }
          }
          
          return result;
        }
      },
      legend: {
        data: hasFundFlowData.value 
          ? ['价格', '成交量', '成交额', '主流资金流向']
          : ['价格', '成交量', '成交额'],
        top: 10,
        selected: {
          '价格': true,
          '成交量': true,
          '成交额': true,
          '主流资金流向': hasFundFlowData.value
        }
      },
      grid: {
        left: '10%',
        right: '8%',
        top: '15%',
        bottom: '15%'
      },
      xAxis: {
        type: 'category',
        data: dates,
        boundaryGap: false,
        axisLabel: {
          formatter: (value: string) => {
            return value.split(' ')[0];
          }
        }
      },
      yAxis: [
        {
          type: 'value',
          name: '价格',
          position: 'left',
          axisLabel: {
            formatter: (value: number) => {
              if (typeof value === 'number' && !isNaN(value)) {
                return value.toFixed(2);
              }
              return String(value || '');
            }
          }
        },
        {
          type: 'value',
          name: '成交量/成交额',
          position: 'right',
          axisLabel: {
            formatter: (value: number) => {
              if (typeof value !== 'number' || isNaN(value)) {
                return String(value || '');
              }
              if (value >= 100000000) {
                return (value / 100000000).toFixed(2) + '亿';
              } else if (value >= 10000) {
                return (value / 10000).toFixed(2) + '万';
              }
              return value.toFixed(0);
            }
          }
        }
      ],
      dataZoom: [
        {
          type: 'inside',
          start: Math.max(0, (chartData.value.length - 30) / chartData.value.length * 100),
          end: 100
        },
        {
          show: true,
          type: 'slider',
          top: '90%',
          start: Math.max(0, (chartData.value.length - 30) / chartData.value.length * 100),
          end: 100
        }
      ],
      series: [
        {
          name: '价格',
          type: 'line',
          data: prices,
          smooth: true,
          lineStyle: {
            color: '#5470c6',
            width: 2
          },
          itemStyle: {
            color: '#5470c6'
          },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(84, 112, 198, 0.3)' },
                { offset: 1, color: 'rgba(84, 112, 198, 0.05)' }
              ]
            }
          }
        },
        {
          name: '成交量',
          type: 'bar',
          yAxisIndex: 1,
          data: volumes,
          itemStyle: {
            color: '#91cc75'
          }
        },
        {
          name: '成交额',
          type: 'line',
          yAxisIndex: 1,
          smooth: true,
          data: amounts,
          lineStyle: {
            color: '#ff9800',
            width: 2
          },
          itemStyle: {
            color: '#ff9800'
          }
        },
        ...(hasFundFlowData.value ? [{
          name: '主流资金流向',
          type: 'bar',
          yAxisIndex: 1,
          data: mainFundFlows,
          itemStyle: {
            color: (params: any) => {
              const value = params.value;
              // 流入为红色，流出为绿色
              return value >= 0 ? '#ef5350' : '#26a69a';
            }
          },
          label: {
            show: false
          },
          emphasis: {
            focus: 'series'
          }
        }] : [])
      ]
    };
  }
});

// 解析 orderBy 字符串，提取排序字段和方向
const parseOrderBy = (orderBy: string | null | undefined): { prop: string; order: 'ascending' | 'descending' } | null => {
  if (!orderBy || typeof orderBy !== 'string') {
    return null;
  }
  
  // 去除首尾空格
  const trimmed = orderBy.trim();
  if (!trimmed) {
    return null;
  }
  
  // 匹配格式：`字段名` DESC 或 `字段名` ASC 或 字段名 DESC 等
  // 支持反引号包裹的字段名，也支持普通字段名
  const match = trimmed.match(/^[`]?([^`\s]+)[`]?\s+(DESC|ASC|desc|asc)$/i);
  if (match) {
    const prop = match[1].replace(/[`]/g, ''); // 移除反引号
    const direction = match[2].toUpperCase();
    return {
      prop: prop,
      order: direction === 'DESC' ? 'descending' : 'ascending'
    };
  }
  
  // 如果没有匹配到，尝试只提取字段名（假设是 DESC）
  const fieldMatch = trimmed.match(/^[`]?([^`\s]+)[`]?/);
  if (fieldMatch) {
    const prop = fieldMatch[1].replace(/[`]/g, '');
    // 默认降序（因为大多数情况下 orderBy 都是 DESC）
    return {
      prop: prop,
      order: 'descending'
    };
  }
  
  return null;
};

const ensureModuleMeta = async () => {
  try {
    let meta: MenuItem | undefined;
    
    // 优先通过菜单ID获取元数据
    if (currentMenuId.value) {
      meta = await getModuleMetaByMenuId(currentMenuId.value);
    } else if (currentTable.value) {
      // 向后兼容：如果没有菜单ID，使用表名
      meta = await getModuleMeta(currentTable.value);
    }
    
    if (!meta) {
      // provide a safe fallback so templates and code don't break when menu metadata is missing
      const fallbackName = currentMenuId.value 
        ? `菜单ID: ${currentMenuId.value}` 
        : (currentTable.value || '未知表');
      moduleInfo.value = {
        type: '其他',
        name: fallbackName,
        url: '',
        tableName: currentTable.value || undefined,
        columns: [],
        columnNames: [],
        isRealtime: false
      } as unknown as MenuItem;
    } else {
      moduleInfo.value = meta;
    }
    
    // 优先使用 menu 中的 orderBy 字段设置默认排序
    // 这是主要的默认排序逻辑：优先使用 menu 配置的 orderBy
    if (moduleInfo.value?.orderBy && moduleInfo.value.orderBy.trim()) {
      const parsedSort = parseOrderBy(moduleInfo.value.orderBy);
      if (parsedSort) {
        // 检查排序字段是否在表的列中
        const availableColumns = moduleInfo.value.columns || [];
        const isValidField = availableColumns.includes(parsedSort.prop);
        
        if (isValidField) {
          // 设置前端的排序状态（用于UI显示），但实际排序由后端处理
          sort.prop = parsedSort.prop;
          sort.order = parsedSort.order;
        } else {
          // 即使字段不在当前列中，也允许（可能是计算列，后端会处理）
          // 设置前端的排序状态，但实际排序由后端根据 order_by 处理
          sort.prop = parsedSort.prop;
          sort.order = parsedSort.order;
        }
      }
    } else {
      // 如果没有 menu 的 orderBy，且表有 date 字段，则默认按 date 倒序排序（最新时间在前）
      // 这是回退逻辑：当 menu 没有配置 orderBy 时使用
      if (moduleInfo.value?.columns && moduleInfo.value.columns.includes('date')) {
        sort.prop = 'date';
        sort.order = 'descending';
      }
    }
    
    // 如果列信息是从API响应中更新的，再次检查默认排序
    // 这确保在数据返回后，如果之前没有设置排序，现在可以设置
    if ((!sort.prop || sort.prop === '') && moduleInfo.value?.orderBy && moduleInfo.value.orderBy.trim()) {
      const parsedSort = parseOrderBy(moduleInfo.value.orderBy);
      if (parsedSort) {
        sort.prop = parsedSort.prop;
        sort.order = parsedSort.order;
      }
    } else if ((!sort.prop || sort.prop === '') && moduleInfo.value?.columns && moduleInfo.value.columns.includes('date')) {
      sort.prop = 'date';
      sort.order = 'descending';
    }
  } catch (error: any) {
    console.error('ensureModuleMeta 错误:', error);
    // 提供安全的回退
    moduleInfo.value = {
      type: '其他',
      name: currentTable.value,
      url: '',
      tableName: currentTable.value,
      columns: [],
      columnNames: [],
      isRealtime: false
    } as unknown as MenuItem;
  }
};

const fetchData = async () => {
  loading.value = true;
  try {
    // 检查是否需要重新获取元数据
    const needRefreshMeta = !moduleInfo.value || 
      (currentMenuId.value && moduleInfo.value.id !== currentMenuId.value) ||
      (currentTable.value && moduleInfo.value.tableName !== currentTable.value);
    
    if (needRefreshMeta) {
      await ensureModuleMeta();
    }
    
    // 如果 moduleInfo 中没有列信息，先获取基本元数据（但列信息会从数据API响应中获取）
    if (!moduleInfo.value) {
      await ensureModuleMeta();
    }
    
    // 构建查询参数
    // 注意：后端逻辑是：
    // 1. 如果前端传递了 sort_by 且该字段在 columns 中，使用 sort_by 排序
    // 2. 否则，如果 order_by 存在，使用 order_by 排序
    // 3. 否则，如果表有 date 字段，默认按 date DESC 排序
    // 
    // 为了确保默认排序正确，如果 menu 中有 orderBy，不传递 sortBy，让后端使用 order_by
    // 只有当用户手动点击表头排序时，才传递 sortBy 参数（覆盖默认排序）
    const params: any = {
      page: pagination.page,
      pageSize: pagination.pageSize
    };
    
    // 强制使用菜单ID（安全措施：不暴露表名）
    // 不再支持通过表名查找菜单ID，必须直接提供菜单ID
    if (currentMenuId.value !== null && currentMenuId.value !== undefined) {
      // 确保 menuId 是数字
      const menuIdNum = typeof currentMenuId.value === 'string' ? parseInt(currentMenuId.value, 10) : currentMenuId.value;
      if (isNaN(menuIdNum)) {
        const errorMsg = '菜单ID参数无效。';
        ElMessage.error(errorMsg);
        throw new Error(errorMsg);
      }
      params.menuId = menuIdNum;
    } else {
      // 如果没有菜单ID，返回明确的错误提示
      const errorMsg = '缺少菜单ID参数。为了安全，此接口不再接受表名，请使用菜单ID来获取数据。';
      ElMessage.error(errorMsg);
      throw new Error(errorMsg);
    }
    
    // 优先使用 menu 中的 orderBy 字段作为默认排序
    const hasDefaultOrderBy = moduleInfo.value?.orderBy && moduleInfo.value.orderBy.trim();
    const parsedDefaultSort = hasDefaultOrderBy ? parseOrderBy(moduleInfo.value!.orderBy!) : null;
    
    // 排序优先级：
    // 1. 用户手动点击表头排序（传递 sortBy）
    // 2. menu 配置的 orderBy（不传递 sortBy，让后端使用 order_by）
    // 3. 默认 date DESC（不传递 sortBy，让后端使用默认逻辑）
    
    if (sort.prop && sort.order) {
      // 检查是否是用户手动排序（与 menu 的 orderBy 不同）
      const isUserManualSort = !parsedDefaultSort || 
                                parsedDefaultSort.prop !== sort.prop || 
                                parsedDefaultSort.order !== sort.order;
      
      if (isUserManualSort) {
        // 用户手动排序，传递 sortBy 参数覆盖默认排序
        params.sortBy = sort.prop;
        params.sortDir = sort.order === 'ascending' ? 'asc' : sort.order === 'descending' ? 'desc' : undefined;
      } else {
        // 如果与 menu 的 orderBy 相同，不传递 sortBy，让后端使用 order_by
      }
    } else {
      // 如果没有设置排序，不传递 sortBy，让后端使用默认排序逻辑：
      // 1. 优先使用 menu 的 order_by
      // 2. 如果没有 order_by，使用 date DESC
    }
    
    // 处理日期范围
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.dateStart = filters.dateRange[0];
      params.dateEnd = filters.dateRange[1];
    } else if (filters.date) {
      params.date = filters.date;
    }
    
    // 处理关键词和其他搜索条件
    let keywordParts: string[] = [];
    if (filters.keyword) {
      keywordParts.push(filters.keyword);
    }
    if (filters.code) {
      keywordParts.push(`code:${filters.code}`);
    }
    if (filters.name) {
      keywordParts.push(`name:${filters.name}`);
    }
    if (keywordParts.length > 0) {
      params.keyword = keywordParts.join(' ');
    }
    
    const result = await fetchTableData(params);
    
    // 确保 rows 是数组
    if (Array.isArray(result.rows)) {
      rows.value = result.rows;
    } else {
      console.error('result.rows 不是数组:', result.rows);
      rows.value = [];
    }
    
    // 从 API 响应中更新列信息（数据API返回的列信息是最准确的）
    if (result.columns && result.columns.length > 0) {
      if (!moduleInfo.value) {
        moduleInfo.value = {
          type: '其他',
          name: '',
          url: '',
          columns: [],
          columnNames: [],
          isRealtime: false
        } as unknown as MenuItem;
      }
      // 更新列信息
      moduleInfo.value.columns = result.columns;
      moduleInfo.value.columnNames = result.columnNames && result.columnNames.length > 0 
        ? result.columnNames 
        : result.columns; // 如果没有 columnNames，使用 columns 作为回退
      
      
      // 如果之前没有设置排序，且现在有 date 字段，设置默认排序为 date 降序
      if ((!sort.prop || sort.prop === '') && result.columns.includes('date')) {
        sort.prop = 'date';
        sort.order = 'descending';
      }
    } else {
      console.warn('API响应中没有列信息');
      // 当后端未返回列信息时，从数据行中推断列
      if (rows.value && rows.value.length > 0) {
        const inferredColumns = Object.keys(rows.value[0]);
        if (!moduleInfo.value) {
          moduleInfo.value = {
            type: '其他',
            name: '',
            url: '',
            columns: [],
            columnNames: [],
            isRealtime: false
          } as unknown as MenuItem;
        }
        moduleInfo.value.columns = inferredColumns;
        // 为推断的列生成中文名称
        moduleInfo.value.columnNames = inferredColumns.map(col => generateChineseLabel(col));
        // 设置默认排序
        if ((!sort.prop || sort.prop === '') && inferredColumns.includes('date')) {
          sort.prop = 'date';
          sort.order = 'descending';
        }
      }
    }
    
    pagination.total = result.total || 0;
  } catch (error: any) {
    console.error('加载表数据失败:', error);
    ElMessage.error(error.message || '加载表数据失败');
    rows.value = [];
    pagination.total = 0;
  } finally {
    loading.value = false;
  }
};

const resetFilters = () => {
  filters.keyword = '';
  filters.date = '';
  filters.dateRange = null;
  filters.code = '';
  filters.name = '';
  pagination.page = 1;
  fetchData();
};

const handlePageChange = (page: number) => {
  pagination.page = page;
  fetchData();
};

const handleSizeChange = (size: number) => {
  pagination.pageSize = size;
  pagination.page = 1;
  fetchData();
};

const handleSortChange = ({ prop, order }: { prop: string; order: string }) => {
  sort.prop = prop;
  sort.order = order;
  fetchData();
};

const refresh = () => fetchData();

const exportCsv = () => {
  // 强制使用菜单ID（安全措施：不暴露表名）
  if (currentMenuId.value) {
    window.open(`/joestock/api/data/export?menu_id=${currentMenuId.value}`, '_blank');
  } else {
    ElMessage.error('无法导出：缺少菜单ID参数。为了安全，此接口不再接受表名，请使用菜单ID。');
  }
};

const openIndicator = (row: Record<string, any>) => {
  // 跳转到股票详情页面
  if (row.code) {
    router.push({
      path: `/stock-data/detail/${row.code}`,
      query: {
        name: row.name || ''
      }
    });
  }
};

watch(
  () => [props.menuId, props.tableName, route.params.menuId, route.params.tableName, route.query.menu_id, route.query.table_name],
  () => {
    const nextMenuId = resolveMenuId();
    const nextTable = resolveTableName();
    
    // 检查是否有变化
    const menuIdChanged = nextMenuId !== currentMenuId.value;
    const tableChanged = nextTable !== currentTable.value;
    
    if (menuIdChanged || tableChanged) {
      currentMenuId.value = nextMenuId;
      currentTable.value = nextTable;
      
      // 如果没有菜单ID，提示错误
      if (!nextMenuId) {
        ElMessage.error('缺少菜单ID参数。为了安全，此接口不再接受表名，请使用菜单ID来获取数据。');
        return;
      }
      
      pagination.page = 1;
      filters.keyword = '';
      filters.date = '';
      filters.dateRange = null;
      filters.code = '';
      filters.name = '';
      // 重置排序，让 ensureModuleMeta 根据新表结构设置默认排序
      sort.prop = '';
      sort.order = '';
      fetchData();
    }
  }
);

onMounted(() => {
  // 检查是否有菜单ID，如果没有则提示错误
  if (!currentMenuId.value) {
    ElMessage.error('缺少菜单ID参数。为了安全，此接口不再接受表名，请使用菜单ID来获取数据。');
    return;
  }
  fetchData();
});

const __dataRefreshHandler = () => {
  fetchData();
};
onMounted(() => {
  window.addEventListener('data-refresh', __dataRefreshHandler as EventListener);
});
onUnmounted(() => {
  window.removeEventListener('data-refresh', __dataRefreshHandler as EventListener);
});
</script>

<style scoped>
.data-table-view {
  padding: 0;
  background: transparent;
}

.page-section {
  margin-bottom: 20px;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  transition: box-shadow 0.3s ease;
}

.page-section:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.page-section :deep(.el-card__body) {
  padding: 20px;
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
}

/* 筛选卡片header样式 - 与表格卡片保持一致 */
.page-section :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  padding: 16px 20px;
  border-bottom: none;
}

.page-section :deep(.el-card__header .filter-card-header) {
  color: #ffffff;
}

.page-section :deep(.el-card__header .filter-card-header span) {
  color: #ffffff;
  font-size: 17px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

/* 查询按钮样式 - 与导出CSV按钮保持一致 */
.page-section :deep(.el-card__header .filter-query-btn) {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.3);
  color: #ffffff;
  backdrop-filter: blur(10px);
  transition: all 0.2s ease;
  font-weight: 500;
}

.page-section :deep(.el-card__header .filter-query-btn:hover) {
  background: rgba(255, 255, 255, 0.3);
  border-color: rgba(255, 255, 255, 0.4);
  transform: translateY(-1px);
}

.page-section :deep(.el-card__header .filter-query-btn:active) {
  transform: translateY(0);
}

.page-section :deep(.el-card__header .filter-query-btn.is-loading) {
  background: rgba(255, 255, 255, 0.25);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  font-weight: 600;
  font-size: 16px;
  color: #1a202c;
  padding: 4px 0;
}

.card-header span {
  color: #2d3748;
  letter-spacing: 0.3px;
}

.filter-form {
  margin-top: 8px;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
  margin-right: 20px;
}

.filter-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #4a5568;
  font-size: 13px;
  padding-bottom: 6px;
}

.filter-form :deep(.el-input__wrapper) {
  border-radius: 6px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  transition: all 0.2s ease;
}

.filter-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}

.filter-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(93, 109, 252, 0.2);
}

.filter-form :deep(.el-date-editor) {
  border-radius: 6px;
}

.filter-form :deep(.el-button) {
  border-radius: 6px;
  transition: all 0.2s ease;
}

.filter-form :deep(.el-button:hover) {
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
}

/* 表格卡片样式 */
.data-table-view :deep(.el-card) {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  border: 1px solid #e2e8f0;
  transition: box-shadow 0.3s ease;
}

.data-table-view :deep(.el-card:hover) {
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.12);
}

.data-table-view :deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  padding: 16px 20px;
  border-bottom: none;
}

.data-table-view :deep(.el-card__header .card-header) {
  color: #ffffff;
}

.data-table-view :deep(.el-card__header .card-header span) {
  color: #ffffff;
  font-size: 17px;
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.data-table-view :deep(.el-card__header .el-button-group .el-button) {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.3);
  color: #ffffff;
  backdrop-filter: blur(10px);
  transition: all 0.2s ease;
}

.data-table-view :deep(.el-card__header .el-button-group .el-button:hover) {
  background: rgba(255, 255, 255, 0.3);
  border-color: rgba(255, 255, 255, 0.4);
  transform: translateY(-1px);
}

.data-table {
  font-size: 13px;
  border-radius: 0;
}

/* 表头样式优化 */
.data-table :deep(.el-table__header) {
  background: linear-gradient(to bottom, #f8fafc, #f1f5f9);
}

.data-table :deep(.el-table__header-wrapper) {
  border-radius: 0;
}

.data-table :deep(.el-table__header th) {
  background: linear-gradient(to bottom, #f8fafc, #f1f5f9);
  color: #2d3748;
  font-weight: 600;
  padding: 14px 12px;
  white-space: normal;
  word-break: break-word;
  line-height: 1.5;
  height: auto;
  min-height: 42px;
  border-bottom: 2px solid #e2e8f0;
  position: relative;
}

.data-table :deep(.el-table__header th::after) {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, #cbd5e0, transparent);
}

.data-table :deep(.el-table__header th .cell) {
  white-space: normal;
  word-break: break-word;
  overflow: visible;
  line-height: 1.5;
  color: #2d3748;
  font-weight: 600;
  display: flex;
  align-items: flex-start;
  gap: 6px;
  width: 100%;
}

/* 表头文字部分 */
.data-table :deep(.el-table__header th .cell > span) {
  flex: 1;
  min-width: 0;
  line-height: 1.5;
}

/* 排序图标样式 - 放在右侧 */
.data-table :deep(.el-table__header th .caret-wrapper) {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  margin-left: auto;
  margin-top: 2px;
}

.data-table :deep(.el-table__header th .sort-caret.ascending) {
  border-bottom-color: #5d6dfc;
}

.data-table :deep(.el-table__header th .sort-caret.descending) {
  border-top-color: #5d6dfc;
}

/* 表格主体样式 */
.data-table :deep(.el-table__body-wrapper) {
  background: #ffffff;
}

.data-table :deep(.el-table__body td) {
  padding: 14px 12px;
  border-bottom: 1px solid #f1f5f9;
  color: #4a5568;
  transition: background-color 0.2s ease;
}

.data-table :deep(.el-table__row) {
  transition: all 0.2s ease;
}

.data-table :deep(.el-table__row:hover) {
  background-color: #f7fafc !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transform: translateY(-1px);
}

.data-table :deep(.el-table__row--striped) {
  background-color: #fafbfc;
}

.data-table :deep(.el-table__row--striped:hover) {
  background-color: #f0f4f8 !important;
}

/* 链接样式优化 */
.data-table :deep(.el-link) {
  font-weight: 500;
  transition: all 0.2s ease;
  padding: 2px 4px;
  border-radius: 4px;
}

.data-table :deep(.el-link:hover) {
  background-color: rgba(93, 109, 252, 0.1);
  transform: translateX(2px);
}

/* 边框优化 */
.data-table :deep(.el-table--border) {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
}

.data-table :deep(.el-table--border::after) {
  background-color: #e2e8f0;
}

.data-table :deep(.el-table--border th) {
  border-right: 1px solid #e2e8f0;
}

.data-table :deep(.el-table--border td) {
  border-right: 1px solid #f1f5f9;
}

.data-table :deep(.el-table--border th:last-child),
.data-table :deep(.el-table--border td:last-child) {
  border-right: none;
}

/* 分页器样式优化 */
.table-footer {
  margin-top: 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
  border-top: 1px solid #f1f5f9;
}

.footer-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.footer-left .el-button {
  border-radius: 8px;
  padding: 10px 20px;
  font-weight: 500;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
  transition: all 0.3s ease;
}

.footer-left .el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
}

.footer-right {
  display: flex;
  align-items: center;
}

.table-footer :deep(.el-pagination) {
  padding: 0;
}

.table-footer :deep(.el-pagination .el-pager li) {
  border-radius: 6px;
  margin: 0 2px;
  transition: all 0.2s ease;
  font-weight: 500;
}

.table-footer :deep(.el-pagination .el-pager li:hover) {
  background-color: #e2e8f0;
  transform: translateY(-1px);
}

.table-footer :deep(.el-pagination .el-pager li.is-active) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #ffffff;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.table-footer :deep(.el-pagination .btn-prev),
.table-footer :deep(.el-pagination .btn-next) {
  border-radius: 6px;
  transition: all 0.2s ease;
}

.table-footer :deep(.el-pagination .btn-prev:hover),
.table-footer :deep(.el-pagination .btn-next:hover) {
  background-color: #e2e8f0;
  transform: translateY(-1px);
}

.table-footer :deep(.el-pagination .el-select .el-input__wrapper) {
  border-radius: 6px;
}

/* 加载状态优化 */
.data-table :deep(.el-loading-mask) {
  background-color: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(4px);
}

.data-table :deep(.el-loading-spinner) {
  color: #5d6dfc;
}

/* 空数据样式 */
.data-table :deep(.el-table__empty-block) {
  background: linear-gradient(to bottom, #ffffff, #fafbfc);
  padding: 40px 0;
}

.data-table :deep(.el-table__empty-text) {
  color: #94a3b8;
  font-size: 14px;
}

/* 响应式优化 */
@media (max-width: 768px) {
  .filter-form :deep(.el-form-item) {
    margin-right: 0;
    width: 100%;
  }
  
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .table-footer {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;
  }
  
  .footer-left,
  .footer-right {
    justify-content: center;
  }
}

/* 图表弹窗样式 */
.chart-dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  padding-right: 8px;
}

.chart-dialog-header span {
  font-size: 18px;
  font-weight: 600;
  color: #2d3748;
}

.chart-container {
  width: 100%;
  min-height: 500px;
  padding: 10px 0;
}

.stock-chart {
  width: 100%;
  height: 600px;
  min-height: 500px;
}

.chart-empty {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
}

.chart-info-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding: 12px 16px;
  background: linear-gradient(to right, #f8f9fa, #ffffff);
  border-bottom: 1px solid #e9ecef;
  margin-bottom: 16px;
  border-radius: 6px;
}

.chart-info-bar .info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.chart-info-bar .info-label {
  color: #6c757d;
  font-weight: 500;
}

.chart-info-bar .info-text {
  color: #495057;
}

.chart-info-bar .info-text strong {
  color: #212529;
  font-weight: 600;
}

.chart-dialog-header .header-left {
  display: flex;
  align-items: center;
}

.chart-dialog-header .chart-title {
  font-size: 18px;
  font-weight: 600;
  color: #2d3748;
}

/* 图表弹窗响应式 */
@media (max-width: 768px) {
  .chart-dialog-header {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }
  
  .stock-chart {
    height: 400px;
    min-height: 400px;
  }
}
</style>

