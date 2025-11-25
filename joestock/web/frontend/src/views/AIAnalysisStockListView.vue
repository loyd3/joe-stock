<template>
  <div class="ai-analysis-stock-list-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-list banner-icon"></i>
          AI 分析记录
        </h1>
        <p class="banner-subtitle">
          查看所有有 AI 分析记录的股票列表
        </p>
      </div>
    </el-card>

    <!-- 搜索和筛选 -->
    <el-card shadow="hover" class="search-card">
      <el-form :inline="true" class="search-form">
        <el-form-item label="搜索股票代码">
          <el-input
            v-model="searchCode"
            placeholder="输入股票代码搜索"
            clearable
            @keyup.enter="handleSearch"
            style="width: 300px"
          >
            <template #prefix>
              <i class="fa fa-search"></i>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <i class="fa fa-search"></i> 搜索
          </el-button>
          <el-button @click="handleReset">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 股票列表 -->
    <el-card shadow="hover" class="list-card">
      <template #header>
        <div class="card-header">
          <span>
            <i class="fa fa-list"></i>
            股票列表
            <el-tag type="info" style="margin-left: 10px">
              共 {{ total }} 只股票
            </el-tag>
          </span>
          <div class="header-actions">
            <el-button text size="small" @click="loadStockList">
              <i class="fa fa-refresh"></i> 刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-skeleton v-if="loading" :rows="10" animated />

      <el-empty
        v-else-if="stockList.length === 0"
        description="暂无 AI 分析记录"
      >
        <template #image>
          <i class="fa fa-inbox empty-icon"></i>
        </template>
      </el-empty>

      <div v-else class="stock-list">
        <el-table
          :data="stockList"
          stripe
          style="width: 100%"
          @row-click="handleRowClick"
        >
          <el-table-column prop="code" label="股票代码" width="120" fixed="left">
            <template #default="{ row }">
              <el-link type="primary" :underline="false" @click.stop="viewAnalysis(row)">
                {{ row.code }}
              </el-link>
            </template>
          </el-table-column>

          <el-table-column prop="name" label="股票名称" width="150">
            <template #default="{ row }">
              <span>{{ row.name || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="latest_action" label="最新决策" width="100" align="center">
            <template #default="{ row }">
              <el-tag
                :type="getActionTagType(row.latest_action)"
                size="small"
              >
                {{ row.latest_action || '-' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="latest_confidence" label="信心度" width="120" align="center">
            <template #default="{ row }">
              <el-progress
                :percentage="Math.round(row.latest_confidence * 100)"
                :color="getConfidenceColor(row.latest_confidence)"
                :stroke-width="8"
                :show-text="true"
                :format="(percentage) => `${percentage}%`"
              />
            </template>
          </el-table-column>

          <el-table-column prop="analysis_count" label="分析次数" width="100" align="center">
            <template #default="{ row }">
              <el-tag type="info" size="small">
                {{ row.analysis_count }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column prop="latest_date" label="最新分析日期" width="120" align="center">
            <template #default="{ row }">
              <span>{{ row.latest_date || '-' }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="latest_updated_at" label="最后更新时间" width="160" align="center">
            <template #default="{ row }">
              <span>{{ formatDateTime(row.latest_updated_at) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="250" fixed="right" align="center">
            <template #default="{ row }">
              <div class="action-buttons">
                <el-button
                  type="primary"
                  size="small"
                  @click.stop="viewAnalysis(row)"
                  :icon="'View'"
                >
                  查看分析
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  @click.stop="handleDelete(row, false)"
                  :icon="'Delete'"
                >
                  删除
                </el-button>
                <el-dropdown
                  v-if="row.analysis_count > 1"
                  @command="(cmd) => handleDeleteCommand(row, cmd)"
                  trigger="click"
                >
                  <el-button size="small" type="info">
                    更多 <i class="fa fa-chevron-down"></i>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="delete-all" divided>
                        <i class="fa fa-trash"></i> 删除所有记录 ({{ row.analysis_count }})
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div class="pagination-container" v-if="total > 0">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50, 100]"
            :total="total"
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
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { getAIAnalysisStockList, deleteAIAnalysis, type AIAnalysisStockItem } from '@/api/modules/aiAnalysis';

const router = useRouter();

// 数据
const loading = ref(false);
const stockList = ref<AIAnalysisStockItem[]>([]);
const total = ref(0);
const currentPage = ref(1);
const pageSize = ref(20);
const searchCode = ref('');

// 加载股票列表
const loadStockList = async () => {
  loading.value = true;
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value
    };
    
    if (searchCode.value) {
      params.search = searchCode.value;
    }

    const response = await getAIAnalysisStockList(params);
    
    if (response.status === 'success') {
      stockList.value = response.data.list;
      total.value = response.data.total;
    } else {
      ElMessage.error(response.message || '加载失败');
    }
  } catch (error: any) {
    console.error('加载股票列表失败:', error);
    ElMessage.error('加载股票列表失败: ' + (error.message || '未知错误'));
  } finally {
    loading.value = false;
  }
};

// 搜索
const handleSearch = () => {
  currentPage.value = 1;
  loadStockList();
};

// 重置
const handleReset = () => {
  searchCode.value = '';
  currentPage.value = 1;
  loadStockList();
};

// 分页变化
const handlePageChange = (page: number) => {
  currentPage.value = page;
  loadStockList();
};

const handleSizeChange = (size: number) => {
  pageSize.value = size;
  currentPage.value = 1;
  loadStockList();
};

// 行点击
const handleRowClick = (row: AIAnalysisStockItem) => {
  viewAnalysis(row);
};

// 查看分析
const viewAnalysis = (stock: AIAnalysisStockItem) => {
  router.push({
    path: '/ai-analysis',
    query: {
      code: stock.code,
      name: stock.name,
      date: stock.latest_date
    }
  });
};

// 格式化日期时间
const formatDateTime = (dateTime: string) => {
  if (!dateTime) return '-';
  try {
    const date = new Date(dateTime);
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return dateTime;
  }
};

// 获取决策标签类型
const getActionTagType = (action: string) => {
  const actionMap: Record<string, string> = {
    '买入': 'success',
    '持有': 'warning',
    '卖出': 'danger',
    '观望': 'info'
  };
  return actionMap[action] || 'info';
};

// 获取信心度颜色
const getConfidenceColor = (confidence: number) => {
  if (confidence >= 0.8) return '#67c23a';
  if (confidence >= 0.6) return '#e6a23c';
  if (confidence >= 0.4) return '#f56c6c';
  return '#909399';
};

// 删除记录
const handleDelete = async (stock: AIAnalysisStockItem, deleteAll: boolean = false) => {
  try {
    const confirmMessage = deleteAll
      ? `确定要删除股票 ${stock.code} (${stock.name || '未知'}) 的所有 ${stock.analysis_count} 条分析记录吗？\n\n此操作不可恢复！`
      : `确定要删除股票 ${stock.code} (${stock.name || '未知'}) 在 ${stock.latest_date} 的分析记录吗？`;
    
    await ElMessageBox.confirm(
      confirmMessage,
      '确认删除',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: false,
        center: true
      }
    );

    // 执行删除
    const params: any = {
      code: stock.code,
      delete_all: deleteAll
    };
    
    if (!deleteAll && stock.latest_date) {
      params.date = stock.latest_date;
    }

    const response = await deleteAIAnalysis(params);
    
    if (response.status === 'success') {
      ElMessage.success({
        message: response.message || '删除成功',
        type: 'success',
        duration: 2000
      });
      // 重新加载列表
      loadStockList();
    } else {
      ElMessage.error({
        message: response.message || '删除失败',
        duration: 3000
      });
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除失败:', error);
      ElMessage.error({
        message: '删除失败: ' + (error.message || '未知错误'),
        duration: 3000
      });
    }
  }
};

// 处理删除命令（来自下拉菜单）
const handleDeleteCommand = (stock: AIAnalysisStockItem, command: string) => {
  if (command === 'delete-all') {
    handleDelete(stock, true);
  }
};

// 初始化
onMounted(() => {
  loadStockList();
});
</script>

<style scoped lang="scss">
.ai-analysis-stock-list-view {
  padding: 20px;
  min-height: calc(100vh - 100px);
  background: #f5f7fa;

  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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

  .list-card {
    border-radius: 8px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

    :deep(.el-card__header) {
      background: #fff;
      border-bottom: 1px solid #ebeef5;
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
      color: #303133;

      i {
        margin-right: 8px;
        color: #409eff;
      }

      .header-actions {
        display: flex;
        gap: 10px;
        align-items: center;
      }
    }

    .stock-list {
      .el-table {
        border-radius: 4px;
        overflow: hidden;

        :deep(.el-table__header) {
          background: #fafafa;
          
          th {
            background: #fafafa;
            color: #606266;
            font-weight: 600;
          }
        }

        :deep(.el-table__row) {
          cursor: pointer;
          transition: all 0.3s;

          &:hover {
            background-color: #f5f7fa;
            transform: translateY(-1px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
          }

          &.el-table__row--striped {
            background-color: #fafafa;
          }
        }

        :deep(.el-table__cell) {
          padding: 12px 0;
        }

        :deep(.el-link) {
          font-weight: 500;
          
          &:hover {
            text-decoration: underline;
          }
        }

        :deep(.el-progress) {
          .el-progress__text {
            font-size: 12px;
            color: #606266;
          }
        }

        .action-buttons {
          display: flex;
          gap: 8px;
          justify-content: center;
          align-items: center;
          flex-wrap: wrap;

          .el-button {
            margin: 0;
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
    color: #c0c4cc;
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

          .el-form-item__content {
            width: 100%;

            .el-input {
              width: 100% !important;
            }
          }
        }
      }
    }

    .list-card {
      .stock-list {
        .el-table {
          font-size: 12px;

          :deep(.el-table__cell) {
            padding: 8px 0;
          }
        }
      }
    }
  }
}
</style>

