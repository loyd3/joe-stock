<template>
  <!--
    HotspotOverviewView - 热点一览视图
    用途：展示全网热点新闻，帮助用户掌握市场动态
    功能：
    - 搜索关键词筛选热点新闻
    - 按日期筛选新闻
    - 设置展示新闻条数
    - 新闻列表展示（标题、摘要、热度、发布时间）
    - 新闻详情查看
  -->
  <div class="hotspot-overview-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-fire banner-icon"></i>
          热点一览
        </h1>
        <p class="banner-subtitle">
          实时追踪全网热点新闻，掌握市场动态
        </p>
      </div>
    </el-card>

    <!-- 搜索和筛选 -->
    <el-card shadow="hover" class="search-card">
      <el-form :inline="true" class="search-form">
        <el-form-item label="搜索关键词">
          <el-input
            v-model="searchKeyword"
            placeholder="输入关键词搜索热点"
            clearable
            style="width: 300px"
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <i class="fa fa-search"></i>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker
            v-model="selectedDate"
            type="date"
            placeholder="选择日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 200px"
            @change="handleDateChange"
          />
        </el-form-item>
        <el-form-item label="新闻条数">
          <el-input-number
            v-model="newsLimit"
            :min="10"
            :max="500"
            :step="10"
            style="width: 150px"
            @change="handleLimitChange"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <i class="fa fa-search"></i> 搜索
          </el-button>
          <el-button @click="handleReset">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
          <el-button @click="loadHotspots">
            <i class="fa fa-refresh"></i> 刷新
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 热门话题 -->
    <el-card v-if="trendingTopics.length > 0" shadow="hover" class="trending-card">
      <template #header>
        <div class="card-header">
          <span>
            <i class="fa fa-trending-up"></i>
            热门话题
          </span>
        </div>
      </template>
      <div class="trending-topics">
        <el-tag
          v-for="(topic, index) in trendingTopics"
          :key="index"
          :type="getTopicTagType(index)"
          size="large"
          class="topic-tag"
          @click="searchTopic(topic.keyword)"
        >
          {{ topic.keyword }} ({{ topic.frequency }})
        </el-tag>
      </div>
    </el-card>

    <!-- 热点列表 -->
    <el-card shadow="hover" class="list-card">
      <template #header>
        <div class="card-header">
          <span>
            <i class="fa fa-list"></i>
            热点新闻
            <el-tag type="info" style="margin-left: 10px">
              共 {{ total }} 条
            </el-tag>
          </span>
          <div class="header-actions">
            <el-button text size="small" @click="loadHotspots">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-skeleton v-if="loading" :rows="10" animated />

      <el-empty
        v-else-if="hotspotList.length === 0"
        description="暂无热点新闻"
      >
        <template #image>
          <i class="fa fa-inbox empty-icon"></i>
        </template>
      </el-empty>

      <div v-else class="hotspot-list">
        <div
          v-for="(item, index) in paginatedList"
          :key="index"
          class="hotspot-item"
        >
          <div class="hotspot-rank">
            <el-tag :type="getRankTagType(item.rank)" size="small">
              {{ item.rank }}
            </el-tag>
          </div>
          <div class="hotspot-content">
            <div class="hotspot-title">
              <el-link
                v-if="item.url"
                :href="item.url"
                target="_blank"
                type="primary"
                :underline="false"
              >
                {{ item.title }}
              </el-link>
              <span v-else>{{ item.title }}</span>
            </div>
            <div class="hotspot-meta">
              <el-tag type="info" size="small" class="platform-tag">
                {{ item.platform_name || item.platform }}
              </el-tag>
              <span class="timestamp">{{ item.timestamp || item.date }}</span>
            </div>
          </div>
        </div>

        <!-- 分页 -->
        <div v-if="hotspotList.length > 0" class="pagination-container">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[20, 50, 100, 200]"
            :total="hotspotList.length"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="handleSizeChange"
            @current-change="handlePageChange"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * HotspotOverviewView 热点一览视图组件
 * 
 * 功能说明：
 * 本组件用于展示全网热点新闻，帮助用户掌握市场动态。
 * 
 * 核心功能：
 * 1. 新闻搜索：
 *    - 关键词搜索
 *    - 日期筛选
 *    - 新闻条数限制
 * 
 * 2. 新闻列表：
 *    - 展示新闻标题、摘要、热度、发布时间
 *    - 支持点击查看详情
 * 
 * 数据流向：
 * 1. 组件挂载时加载热点新闻
 * 2. 用户筛选条件变化时重新加载
 * 
 * 依赖API：
 * - getHotspotOverview: 获取热点新闻列表
 * - searchHotspots: 搜索热点新闻
 * - getTrendingTopics: 获取热门话题
 */

import { ref, onMounted, computed } from 'vue';
import { ElMessage } from 'element-plus';
import { getHotspotOverview, searchHotspots, getTrendingTopics } from '@/api/modules/hotspot';

// 数据
const loading = ref(false);
const hotspotList = ref<any[]>([]);
const trendingTopics = ref<any[]>([]);
const total = ref(0);
const currentPage = ref(1);
const pageSize = ref(50);
const newsLimit = ref(50); // 动态指定获取新闻条数，默认50
const searchKeyword = ref('');
const selectedDate = ref<string | null>(null);

// 计算分页后的列表
const paginatedList = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value;
  const end = start + pageSize.value;
  return hotspotList.value.slice(start, end);
});

// 加载热点列表
const loadHotspots = async () => {
  loading.value = true;
  try {
    const params: any = {
      limit: newsLimit.value, // 使用动态指定的新闻条数
      filter_finance: true // 默认过滤财经、股票、时政相关新闻
    };
    
    if (selectedDate.value) {
      params.date = selectedDate.value;
    }

    const response = await getHotspotOverview(params);
    
    if (response.status === 'success') {
      hotspotList.value = response.data || [];
      total.value = response.total || hotspotList.value.length;
      // 重置到第一页
      currentPage.value = 1;
    } else {
      ElMessage.error(response.message || '加载失败');
    }
  } catch (error: any) {
    console.error('加载热点列表失败:', error);
    ElMessage.error('加载热点列表失败: ' + (error.message || '未知错误'));
  } finally {
    loading.value = false;
  }
};

// 加载热门话题
const loadTrendingTopics = async () => {
  try {
    const response = await getTrendingTopics({ top_n: 10, mode: 'current' });
    
    if (response.status === 'success') {
      trendingTopics.value = response.data?.topics || [];
    }
  } catch (error: any) {
    console.error('加载热门话题失败:', error);
  }
};

// 搜索
const handleSearch = async () => {
  if (!searchKeyword.value.trim()) {
    loadHotspots();
    return;
  }
  
  loading.value = true;
  try {
    const response = await searchHotspots({
      keyword: searchKeyword.value,
      days: 7,
      limit: newsLimit.value // 使用动态指定的新闻条数
    });
    
    if (response.status === 'success') {
      hotspotList.value = response.data?.results || [];
      total.value = response.data?.total || 0;
      currentPage.value = 1;
    } else {
      ElMessage.error(response.message || '搜索失败');
    }
  } catch (error: any) {
    console.error('搜索失败:', error);
    ElMessage.error('搜索失败: ' + (error.message || '未知错误'));
  } finally {
    loading.value = false;
  }
};

// 新闻条数变化
const handleLimitChange = () => {
  currentPage.value = 1;
  if (searchKeyword.value) {
    handleSearch();
  } else {
    loadHotspots();
  }
};

// 重置
const handleReset = () => {
  searchKeyword.value = '';
  selectedDate.value = null;
  newsLimit.value = 50; // 重置为默认值
  currentPage.value = 1;
  loadHotspots();
};

// 日期变化
const handleDateChange = () => {
  currentPage.value = 1;
  loadHotspots();
};

// 分页变化（前端分页，不需要重新请求）
const handlePageChange = (page: number) => {
  currentPage.value = page;
  // 滚动到顶部
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

const handleSizeChange = (size: number) => {
  pageSize.value = size;
  currentPage.value = 1;
  // 滚动到顶部
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

// 搜索话题
const searchTopic = (keyword: string) => {
  searchKeyword.value = keyword;
  handleSearch();
};

// 获取排名标签类型
const getRankTagType = (rank: number) => {
  if (rank <= 3) return 'danger';
  if (rank <= 10) return 'warning';
  return 'info';
};

// 获取话题标签类型
const getTopicTagType = (index: number) => {
  if (index < 3) return 'danger';
  if (index < 6) return 'warning';
  return 'info';
};

// 初始化
onMounted(() => {
  loadHotspots();
  loadTrendingTopics();
});
</script>

<style scoped lang="scss">
.hotspot-overview-view {
  padding: 20px;
  min-height: calc(100vh - 100px);
  background: #f5f7fa;

  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
    border: none;
    border-radius: 8px;
    overflow: hidden;

    :deep(.el-card__body) {
      padding: 30px 20px;
    }

    .hero-content {
      text-align: center;
      color: white;

      .banner-title {
        font-size: 32px;
        font-weight: bold;
        margin: 0 0 10px 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 15px;

        .banner-icon {
          font-size: 36px;
        }
      }

      .banner-subtitle {
        font-size: 16px;
        margin: 0;
        opacity: 0.9;
      }
    }
  }

  .search-card {
    margin-bottom: 20px;
    border-radius: 8px;
    border: 1px solid #dcdfe6;
    background: linear-gradient(to bottom, #ffffff 0%, #fafbfc 100%);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);

    :deep(.el-card__body) {
      padding: 20px;
    }

    .search-form {
      margin: 0;

      .el-form-item {
        margin-bottom: 0;
      }
    }
  }

  .trending-card {
    margin-bottom: 20px;
    border-radius: 8px;
    border: 1px solid #dcdfe6;
    background: linear-gradient(to bottom, #ffffff 0%, #fafbfc 100%);

    :deep(.el-card__header) {
      background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
      border-bottom: 1.5px solid #dcdfe6;
      padding: 18px 20px;
      
      .card-header {
        i {
          background: linear-gradient(135deg, #ff6b6b 0%, #ffa726 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
      }
    }

    .trending-topics {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;

      .topic-tag {
        cursor: pointer;
        transition: all 0.3s;
        font-weight: 500;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        color: #fff;

        &:hover {
          transform: scale(1.05) translateY(-2px);
          box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
        }

        // 为不同排名的标签添加渐变色
        &:nth-child(1) {
          background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
          border: none;
        }
        &:nth-child(2) {
          background: linear-gradient(135deg, #ffa726 0%, #fb8c00 100%);
          border: none;
        }
        &:nth-child(3) {
          background: linear-gradient(135deg, #ffd54f 0%, #ffc107 100%);
          border: none;
        }
        &:nth-child(4),
        &:nth-child(5) {
          background: linear-gradient(135deg, #66bb6a 0%, #4caf50 100%);
          border: none;
        }
        &:nth-child(6),
        &:nth-child(7) {
          background: linear-gradient(135deg, #42a5f5 0%, #2196f3 100%);
          border: none;
        }
        &:nth-child(8),
        &:nth-child(9),
        &:nth-child(10) {
          background: linear-gradient(135deg, #ab47bc 0%, #9c27b0 100%);
          border: none;
        }
      }
    }
  }

  .list-card {
    border-radius: 8px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
    border: 1px solid #dcdfe6;
    background: linear-gradient(to bottom, #ffffff 0%, #fafbfc 100%);

    :deep(.el-card__header) {
      background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
      border-bottom: 1.5px solid #dcdfe6;
      padding: 18px 20px;
    }

    :deep(.el-card__body) {
      padding: 20px;
    }

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 600;
      font-size: 16px;
      color: #1d1d1d;

      i {
        margin-right: 8px;
        color: #409eff;
        font-size: 18px;
        background: linear-gradient(135deg, #409eff 0%, #66b3ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
      }

      .header-actions {
        display: flex;
        gap: 10px;
        align-items: center;
      }
    }

    .hotspot-list {
      .hotspot-item {
        display: flex;
        gap: 15px;
        padding: 15px;
        margin-bottom: 10px;
        background: #fff;
        border-radius: 8px;
        border: 1.5px solid #dcdfe6;
        border-left: 4px solid #dcdfe6;
        transition: all 0.3s;
        position: relative;

        // 为不同排名的项添加左侧彩色边框
        &:nth-child(1),
        &:nth-child(2),
        &:nth-child(3) {
          border-left-color: #ff6b6b;
          background: linear-gradient(to right, #fff5f5 0%, #fff 10%);
        }
        &:nth-child(4),
        &:nth-child(5),
        &:nth-child(6),
        &:nth-child(7),
        &:nth-child(8),
        &:nth-child(9),
        &:nth-child(10) {
          border-left-color: #ffa726;
          background: linear-gradient(to right, #fff8f0 0%, #fff 10%);
        }
        &:nth-child(11),
        &:nth-child(12),
        &:nth-child(13),
        &:nth-child(14),
        &:nth-child(15) {
          border-left-color: #66bb6a;
          background: linear-gradient(to right, #f1f8f4 0%, #fff 10%);
        }
        &:nth-child(16),
        &:nth-child(17),
        &:nth-child(18),
        &:nth-child(19),
        &:nth-child(20) {
          border-left-color: #42a5f5;
          background: linear-gradient(to right, #f0f7ff 0%, #fff 10%);
        }

        &:hover {
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
          transform: translateY(-2px);
          border-color: #c0c4cc;
          border-left-width: 5px;
        }

        .hotspot-rank {
          flex-shrink: 0;
          
          :deep(.el-tag) {
            font-weight: 600;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.15);
            border: none;
            min-width: 32px;
            text-align: center;
          }
          
          // 为不同排名添加渐变色
          :deep(.el-tag--danger) {
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
            color: #fff;
          }
          :deep(.el-tag--warning) {
            background: linear-gradient(135deg, #ffa726 0%, #fb8c00 100%);
            color: #fff;
          }
          :deep(.el-tag--info) {
            background: linear-gradient(135deg, #42a5f5 0%, #2196f3 100%);
            color: #fff;
          }
        }

        .hotspot-content {
          flex: 1;

          .hotspot-title {
            font-size: 16px;
            font-weight: 500;
            color: #1d1d1d;
            margin-bottom: 8px;
            line-height: 1.6;

            :deep(.el-link) {
              font-weight: 500;
              color: #1d1d1d;
              transition: all 0.2s;
              
              &:hover {
                text-decoration: underline;
                color: #409eff;
                text-shadow: 0 0 8px rgba(64, 158, 255, 0.2);
              }
            }

            span {
              color: #1d1d1d;
            }
          }

          .hotspot-meta {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 12px;
            color: #606266;

            .platform-tag {
              margin-right: 5px;
              font-weight: 500;
              background: linear-gradient(135deg, #409eff 0%, #66b3ff 100%);
              border: none;
              color: #fff;
              box-shadow: 0 2px 4px rgba(64, 158, 255, 0.3);
            }

            .timestamp {
              color: #606266;
              font-weight: 400;
              padding: 2px 8px;
              background: #f5f7fa;
              border-radius: 4px;
            }
          }
        }
      }

      .pagination-container {
        margin-top: 20px;
        padding: 20px 0;
        display: flex;
        justify-content: center;
        background: #fff;
        border-radius: 4px;
      }
    }
  }

  .empty-icon {
    font-size: 64px;
    color: #909399;
    margin-bottom: 20px;
  }

  // 响应式设计
  @media (max-width: 768px) {
    padding: 10px;

    .hero-banner {
      .hero-content {
        .banner-title {
          font-size: 24px;
          flex-direction: column;
          gap: 10px;

          .banner-icon {
            font-size: 28px;
          }
        }

        .banner-subtitle {
          font-size: 14px;
        }
      }
    }

    .search-card {
      :deep(.el-card__body) {
        padding: 15px;
      }

      .search-form {
        .el-form-item {
          width: 100%;
          margin-bottom: 10px;
        }
      }
    }

    .hotspot-list {
      .hotspot-item {
        flex-direction: column;
        gap: 10px;
      }
    }
  }
}
</style>

