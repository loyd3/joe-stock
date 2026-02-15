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
        <div v-if="hotTopicsData.hot_industries.length > 0" class="topics-list">
          <div
            v-for="(topic, index) in hotTopicsData.hot_industries"
            :key="index"
            class="topic-item"
          >
            <div class="topic-rank" :class="getRankClass(index)">{{ index + 1 }}</div>
            <div class="topic-info">
              <div class="topic-name">{{ topic.name }}</div>
              <div class="topic-stats">
                <span class="stat-item">
                  <i class="fa fa-arrow-up"></i> {{ topic.up_count }}
                </span>
                <span class="stat-item">
                  <i class="fa fa-arrow-down"></i> {{ topic.down_count }}
                </span>
              </div>
            </div>
            <div class="topic-flow">
              <div class="flow-amount" :class="topic.net_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(topic.net_inflow) }}
              </div>
              <div class="flow-rate" :class="topic.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ topic.net_inflow_rate.toFixed(2) }}%
              </div>
            </div>
          </div>
        </div>
        <el-empty v-else description="暂无热门行业数据" :image-size="100" />
      </el-tab-pane>

      <el-tab-pane label="热门概念 TOP5" name="concept">
        <div v-if="hotTopicsData.hot_concepts.length > 0" class="topics-list">
          <div
            v-for="(topic, index) in hotTopicsData.hot_concepts"
            :key="index"
            class="topic-item"
          >
            <div class="topic-rank" :class="getRankClass(index)">{{ index + 1 }}</div>
            <div class="topic-info">
              <div class="topic-name">{{ topic.name }}</div>
              <div class="topic-stats">
                <span class="stat-item">
                  <i class="fa fa-arrow-up"></i> {{ topic.up_count }}
                </span>
                <span class="stat-item">
                  <i class="fa fa-arrow-down"></i> {{ topic.down_count }}
                </span>
              </div>
            </div>
            <div class="topic-flow">
              <div class="flow-amount" :class="topic.net_inflow >= 0 ? 'positive' : 'negative'">
                {{ formatAmount(topic.net_inflow) }}
              </div>
              <div class="flow-rate" :class="topic.net_inflow_rate >= 0 ? 'positive' : 'negative'">
                {{ topic.net_inflow_rate.toFixed(2) }}%
              </div>
            </div>
          </div>
        </div>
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

// Props
interface Props {
  hotTopicsData: HotTopicsData;
}

defineProps<Props>();

// 响应式数据
const activeTab = ref('industry');

// 获取排名样式类
const getRankClass = (index: number): string => {
  if (index === 0) return 'rank-1';
  if (index === 1) return 'rank-2';
  if (index === 2) return 'rank-3';
  return '';
};

// 格式化金额
const formatAmount = (amount: number): string => {
  const absAmount = Math.abs(amount);
  let formatted = '';

  if (absAmount >= 100000000) {
    formatted = (absAmount / 100000000).toFixed(2) + '亿';
  } else if (absAmount >= 10000) {
    formatted = (absAmount / 10000).toFixed(2) + '万';
  } else {
    formatted = absAmount.toFixed(2);
  }

  return amount >= 0 ? '+' + formatted : '-' + formatted;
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

/* 题材列表 */
.topics-list {
  max-height: 500px;
  overflow-y: auto;
}

.topic-item {
  display: flex;
  align-items: center;
  padding: 15px;
  margin-bottom: 10px;
  background-color: #f5f7fa;
  border-radius: 8px;
  transition: all 0.3s;
}

.topic-item:hover {
  background-color: #e8eaf0;
  transform: translateX(5px);
}

.topic-rank {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #909399;
  color: white;
  border-radius: 50%;
  font-weight: bold;
  font-size: 16px;
  margin-right: 15px;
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

.topic-info {
  flex: 1;
}

.topic-name {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 8px;
}

.topic-stats {
  display: flex;
  gap: 15px;
}

.stat-item {
  font-size: 14px;
  color: #909399;
}

.stat-item i {
  margin-right: 4px;
}

.topic-flow {
  text-align: right;
}

.flow-amount {
  font-size: 16px;
  font-weight: bold;
  margin-bottom: 4px;
}

.flow-rate {
  font-size: 14px;
}

.positive {
  color: #f56c6c;
}

.negative {
  color: #67c23a;
}

/* 新闻列表 */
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
