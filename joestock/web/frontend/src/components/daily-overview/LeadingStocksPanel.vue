<template>
  <el-card shadow="hover" class="leading-stocks-panel">
    <template #header>
      <div class="card-header">
        <span>
          <i class="fa fa-star"></i>
          龙头股票
        </span>
        <el-tag type="info" size="small">
          已爆发: {{ leadingStocksData.leading_count }} | 潜在: {{ leadingStocksData.potential_count }}
        </el-tag>
      </div>
    </template>

    <el-tabs v-model="activeTab" class="stocks-tabs">
      <el-tab-pane :label="`已爆发龙头 (${leadingStocksData.leading_count})`" name="leading">
        <div v-if="leadingStocksData.leading_stocks.length > 0" class="stocks-list">
          <div
            v-for="(stock, index) in leadingStocksData.leading_stocks"
            :key="index"
            class="stock-item"
          >
            <div class="stock-rank">{{ index + 1 }}</div>
            <div class="stock-info">
              <div class="stock-name">{{ stock.stock_name }}</div>
              <div class="stock-code">{{ stock.stock_code }}</div>
            </div>
            <el-button type="primary" size="small" text @click="viewStockDetail(stock.stock_code)">
              查看详情
            </el-button>
          </div>
        </div>
        <el-empty v-else description="暂无已爆发龙头股票" :image-size="100" />
      </el-tab-pane>

      <el-tab-pane :label="`潜在龙头 (${leadingStocksData.potential_count})`" name="potential">
        <div v-if="leadingStocksData.potential_stocks.length > 0" class="stocks-list">
          <div
            v-for="(stock, index) in leadingStocksData.potential_stocks"
            :key="index"
            class="stock-item potential"
          >
            <div class="stock-rank">{{ index + 1 }}</div>
            <div class="stock-info">
              <div class="stock-name">{{ stock.stock_name }}</div>
              <div class="stock-code">{{ stock.stock_code }}</div>
            </div>
            <el-button type="warning" size="small" text @click="viewStockDetail(stock.stock_code)">
              查看详情
            </el-button>
          </div>
        </div>
        <el-empty v-else description="暂无潜在龙头股票" :image-size="100" />
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import type { LeadingStocksData } from '@/api/modules/dailyOverview';

// Props
interface Props {
  leadingStocksData: LeadingStocksData;
}

defineProps<Props>();

// 响应式数据
const activeTab = ref('leading');
const router = useRouter();

// 查看股票详情
const viewStockDetail = (stockCode: string) => {
  router.push(`/stock-data/detail/${stockCode}`);
};
</script>

<style scoped>
.leading-stocks-panel {
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 16px;
}

.card-header i {
  margin-right: 8px;
}

.stocks-tabs {
  margin-top: 10px;
}

.stocks-list {
  max-height: 500px;
  overflow-y: auto;
}

.stock-item {
  display: flex;
  align-items: center;
  padding: 12px;
  margin-bottom: 10px;
  background-color: #f5f7fa;
  border-radius: 8px;
  transition: all 0.3s;
}

.stock-item:hover {
  background-color: #e8eaf0;
  transform: translateX(5px);
}

.stock-item.potential {
  border-left: 3px solid #e6a23c;
}

.stock-rank {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 50%;
  font-weight: bold;
  font-size: 16px;
  margin-right: 15px;
}

.stock-info {
  flex: 1;
}

.stock-name {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 4px;
}

.stock-code {
  font-size: 14px;
  color: #909399;
}
</style>
