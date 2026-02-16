<template>
  <el-card shadow="hover" class="hot-topics-panel">
    <template #header>
      <div class="card-header">
        <span>
          <i class="fa fa-fire"></i>
          热门题材
        </span>
      </div>
    </template>

    <el-tabs v-model="activeTab" class="topics-tabs">
      <el-tab-pane label="热门行业 TOP5" name="industry">
        <el-table
          v-if="hotTopicsData.hot_industries.length > 0"
          :data="hotTopicsData.hot_industries"
          stripe
          size="small"
          class="topics-table"
        >
          <el-table-column type="index" label="排名" width="60" align="center">
            <template #default="{ $index }">
              <div class="topic-rank" :class="getRankClass($index)">{{ $index + 1 }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="行业" min-width="100" show-overflow-tooltip />
          <el-table-column label="涨/跌" width="80" align="center">
            <template #default="{ row }">
              <span class="up-count">{{ row.up_count }}</span>/<span class="down-count">{{ row.down_count }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="net_inflow" label="净流入" min-width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.net_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.net_inflow_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无热门行业数据" :image-size="100" />
      </el-tab-pane>

      <el-tab-pane label="热门概念 TOP5" name="concept">
        <el-table
          v-if="hotTopicsData.hot_concepts.length > 0"
          :data="hotTopicsData.hot_concepts"
          stripe
          size="small"
          class="topics-table"
        >
          <el-table-column type="index" label="排名" width="60" align="center">
            <template #default="{ $index }">
              <div class="topic-rank" :class="getRankClass($index)">{{ $index + 1 }}</div>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="概念" min-width="100" show-overflow-tooltip />
          <el-table-column label="涨/跌" width="80" align="center">
            <template #default="{ row }">
              <span class="up-count">{{ row.up_count }}</span>/<span class="down-count">{{ row.down_count }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="net_inflow" label="净流入" min-width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.net_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(row.net_inflow) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="net_inflow_rate" label="净流入率" width="100" align="right" sortable>
            <template #default="{ row }">
              <span :class="row.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ formatPercent(row.net_inflow_rate, 2, false) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="暂无热门概念数据" :image-size="100" />
      </el-tab-pane>

      <el-tab-pane label="热点新闻" name="news">
        <div v-if="hotTopicsData.hot_news.length > 0" class="news-list">
          <div
            v-for="(news, index) in hotTopicsData.hot_news"
            :key="index"
            class="news-item"
          >
            <div class="news-title">
              <i class="fa fa-newspaper-o"></i>
              {{ news.title }}
            </div>
            <div class="news-content">{{ news.content }}</div>
            <div class="news-date">{{ news.date }}</div>
          </div>
        </div>
        <el-empty v-else description="暂无热点新闻" :image-size="100" />
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import type { HotTopicsData } from '@/api/modules/dailyOverview';
import { formatAmount, formatPercent } from '@/utils/formatters';

interface Props {
  hotTopicsData: HotTopicsData;
}

defineProps<Props>();

const activeTab = ref('industry');

const getRankClass = (index: number): string => {
  if (index === 0) return 'rank-1';
  if (index === 1) return 'rank-2';
  if (index === 2) return 'rank-3';
  return '';
};
</script>

<style scoped>
.hot-topics-panel {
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

.topics-tabs {
  margin-top: 10px;
}

.topics-table {
  width: 100%;
}

.topic-rank {
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background-color: #909399;
  color: white;
  border-radius: 50%;
  font-weight: bold;
  font-size: 14px;
}

.topic-rank.rank-1 {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.topic-rank.rank-2 {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.topic-rank.rank-3 {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.up-count {
  color: #f56c6c;
  font-weight: 500;
}

.down-count {
  color: #67c23a;
  font-weight: 500;
}

.positive {
  color: #f56c6c;
}

.negative {
  color: #67c23a;
}

.news-list {
  max-height: 500px;
  overflow-y: auto;
}

.news-item {
  padding: 15px;
  margin-bottom: 10px;
  background-color: #f5f7fa;
  border-radius: 8px;
  border-left: 3px solid #409eff;
  transition: all 0.3s;
}

.news-item:hover {
  background-color: #e8eaf0;
  transform: translateX(5px);
}

.news-title {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 8px;
}

.news-title i {
  margin-right: 8px;
  color: #409eff;
}

.news-content {
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.news-date {
  font-size: 12px;
  color: #909399;
}
</style>
