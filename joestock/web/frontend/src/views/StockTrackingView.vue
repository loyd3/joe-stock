<template>
  <div class="stock-tracking-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-eye banner-icon"></i>
          股票追踪
        </h1>
        <p class="banner-subtitle">
          追踪您关注或持仓的股票，每日自动分析并给出买点和卖点建议
        </p>
      </div>
    </el-card>

    <!-- 追踪列表 -->
    <el-card shadow="hover" class="tracking-list-card">
      <template #header>
        <div class="card-header">
          <span>追踪股票列表</span>
          <div>
            <el-button @click="loadFromPositions" :loading="loadingPositions">
              <i class="fa fa-download"></i> 从持仓导入
            </el-button>
            <el-button type="primary" @click="showAddDialog = true">
              <i class="fa fa-plus"></i> 添加追踪
            </el-button>
            <el-button @click="batchAnalyze" :loading="batchAnalyzing" :disabled="selectedStocks.length === 0">
              <i class="fa fa-magic"></i> 批量分析 ({{ selectedStocks.length }})
            </el-button>
          </div>
        </div>
      </template>

      <!-- 筛选 -->
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filters.is_active" clearable placeholder="全部" style="width: 120px">
            <el-option label="激活" :value="1" />
            <el-option label="已停用" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item label="追踪类型">
          <el-select v-model="filters.tracking_type" clearable placeholder="全部" style="width: 150px">
            <el-option label="手动添加" value="manual" />
            <el-option label="持仓导入" value="position" />
            <el-option label="自动追踪" value="auto" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadTrackingList">搜索</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 追踪表格 -->
      <el-table
        v-loading="loading"
        :data="trackingList"
        stripe
        border
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="code" label="股票代码" width="120" fixed="left">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click="viewDetail(row)">
              {{ row.code }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="股票名称" min-width="150" />
        <el-table-column prop="market_type" label="市场类型" width="100" />
        <el-table-column prop="tracking_type" label="追踪类型" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.tracking_type === 'position'" type="success" size="small">持仓</el-tag>
            <el-tag v-else-if="row.tracking_type === 'auto'" type="warning" size="small">自动</el-tag>
            <el-tag v-else type="info" size="small">手动</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.is_active" type="success" size="small">激活</el-tag>
            <el-tag v-else type="info" size="small">停用</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="持仓信息" width="200" v-if="showPositions">
          <template #default="{ row }">
            <div v-if="row.position">
              <div>持仓: {{ row.position.amount }} 股</div>
              <div>成本: ¥{{ row.position.cost_price }}</div>
              <div v-if="row.position.profit_loss_ratio !== null">
                盈亏: 
                <span :style="{ color: row.position.profit_loss_ratio >= 0 ? 'red' : 'green' }">
                  {{ row.position.profit_loss_ratio >= 0 ? '+' : '' }}{{ row.position.profit_loss_ratio }}%
                </span>
              </div>
            </div>
            <span v-else style="color: #999">无持仓</span>
          </template>
        </el-table-column>
        <el-table-column label="最新分析" width="200">
          <template #default="{ row }">
            <div v-if="row.last_analysis_date">
              <div>日期: {{ row.last_analysis_date }}</div>
              <el-button size="small" type="primary" @click="viewDetail(row)">查看详情</el-button>
            </div>
            <el-button v-else size="small" type="success" @click="runAnalysis(row)">开始分析</el-button>
          </template>
        </el-table-column>
        <el-table-column prop="priority" label="优先级" width="100" sortable />
        <el-table-column prop="updated_at" label="更新时间" width="180" />
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="viewDetail(row)">
              查看详情
            </el-button>
            <el-button size="small" @click="runAnalysis(row)" :loading="analyzingStocks[row.id]">
              分析
            </el-button>
            <el-button size="small" @click="editTracking(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteTracking(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 添加/编辑追踪对话框 -->
    <el-dialog
      v-model="showAddDialog"
      :title="editingTracking ? '编辑追踪' : '添加追踪'"
      width="500px"
    >
      <el-form :model="trackingForm" label-width="100px">
        <el-form-item label="股票代码" required>
          <el-input v-model="trackingForm.code" placeholder="如：000001" :disabled="editingTracking" />
        </el-form-item>
        <el-form-item label="股票名称">
          <el-input v-model="trackingForm.name" placeholder="股票名称" />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="trackingForm.market_type" style="width: 100%">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="追踪类型">
          <el-select v-model="trackingForm.tracking_type" style="width: 100%">
            <el-option label="手动添加" value="manual" />
            <el-option label="持仓导入" value="position" />
            <el-option label="自动追踪" value="auto" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="trackingForm.priority" :min="0" :max="100" />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">数字越大优先级越高</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="trackingForm.notes" type="textarea" :rows="3" placeholder="备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveTracking">保存</el-button>
      </template>
    </el-dialog>

    <!-- 分析结果对话框 -->
    <el-dialog
      v-model="showAnalysisDialog"
      title="分析结果"
      width="900px"
      :close-on-click-modal="false"
    >
      <div v-if="currentAnalysis" class="analysis-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="股票代码">{{ currentAnalysis.code }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ currentAnalysis.stock_name || currentAnalysis.name }}</el-descriptions-item>
          <el-descriptions-item label="分析日期">{{ currentAnalysis.analysis_date }}</el-descriptions-item>
          <el-descriptions-item label="当前价格">
            <span v-if="currentAnalysis.current_price">¥{{ currentAnalysis.current_price }}</span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="决策">
            <el-tag v-if="currentAnalysis.decision === '买入' || currentAnalysis.buy_signal" type="success" size="large">
              买入
            </el-tag>
            <el-tag v-else-if="currentAnalysis.decision === '卖出' || currentAnalysis.sell_signal" type="danger" size="large">
              卖出
            </el-tag>
            <el-tag v-else type="info" size="large">持有</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="置信度">
            <span v-if="currentAnalysis.confidence">{{ currentAnalysis.confidence }}%</span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag v-if="currentAnalysis.risk_level === 'low'" type="success">{{ currentAnalysis.risk_level }}</el-tag>
            <el-tag v-else-if="currentAnalysis.risk_level === 'medium'" type="warning">{{ currentAnalysis.risk_level }}</el-tag>
            <el-tag v-else-if="currentAnalysis.risk_level === 'high'" type="danger">{{ currentAnalysis.risk_level }}</el-tag>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="建议买入价">
            <span v-if="currentAnalysis.buy_price" style="color: #67C23A; font-weight: bold">¥{{ currentAnalysis.buy_price }}</span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="建议卖出价">
            <span v-if="currentAnalysis.sell_price" style="color: #F56C6C; font-weight: bold">¥{{ currentAnalysis.sell_price }}</span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="目标价">
            <span v-if="currentAnalysis.target_price" style="color: #409EFF; font-weight: bold">¥{{ currentAnalysis.target_price }}</span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="止损价">
            <span v-if="currentAnalysis.stop_loss_price" style="color: #E6A23C; font-weight: bold">¥{{ currentAnalysis.stop_loss_price }}</span>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <div v-if="currentAnalysis.reasoning" class="analysis-section">
          <h3>分析理由</h3>
          <div class="analysis-text">{{ currentAnalysis.reasoning }}</div>
        </div>

        <div v-if="currentAnalysis.market_report" class="analysis-section">
          <h3>市场分析</h3>
          <div class="analysis-text">{{ currentAnalysis.market_report }}</div>
        </div>

        <div v-if="currentAnalysis.fundamentals_report" class="analysis-section">
          <h3>基本面分析</h3>
          <div class="analysis-text">{{ currentAnalysis.fundamentals_report }}</div>
        </div>

        <div v-if="currentAnalysis.sentiment_report" class="analysis-section">
          <h3>情绪分析</h3>
          <div class="analysis-text">{{ currentAnalysis.sentiment_report }}</div>
        </div>

        <div v-if="currentAnalysis.news_report" class="analysis-section">
          <h3>新闻分析</h3>
          <div class="analysis-text">{{ currentAnalysis.news_report }}</div>
        </div>
      </div>
      <div v-else-if="analysisLoading" style="text-align: center; padding: 40px">
        <el-icon class="is-loading"><Loading /></el-icon>
        <p>加载分析结果中...</p>
      </div>
      <template #footer>
        <el-button @click="showAnalysisDialog = false">关闭</el-button>
        <el-button type="primary" @click="runAnalysisForCurrent">重新分析</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Loading } from '@element-plus/icons-vue';
import http from '@/api/http';

const router = useRouter();

// 数据
const loading = ref(false);
const loadingPositions = ref(false);
const batchAnalyzing = ref(false);
const saving = ref(false);
const analysisLoading = ref(false);
const trackingList = ref<any[]>([]);
const selectedStocks = ref<any[]>([]);
const analyzingStocks = reactive<Record<number, boolean>>({});
const showAddDialog = ref(false);
const showAnalysisDialog = ref(false);
const editingTracking = ref(false);
const currentAnalysis = ref<any>(null);
const currentTracking = ref<any>(null);
const showPositions = ref(true);

// 筛选条件
const filters = reactive({
  is_active: null as number | null,
  tracking_type: '' as string
});

// 表单数据
const trackingForm = reactive({
  id: null as number | null,
  code: '',
  name: '',
  market_type: 'A股',
  tracking_type: 'manual',
  priority: 0,
  notes: ''
});

// 加载追踪列表
const loadTrackingList = async () => {
  loading.value = true;
  try {
    const params: any = { include_positions: showPositions.value };
    if (filters.is_active !== null) params.is_active = filters.is_active;
    if (filters.tracking_type) params.tracking_type = filters.tracking_type;
    
    const res: any = await http.get('/api/stock-tracking', { params });
    if (res && res.status === 'success') {
      trackingList.value = res.data || [];
    } else {
      ElMessage.error(res?.message || '加载失败');
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载失败');
  } finally {
    loading.value = false;
  }
};

// 从持仓导入
const loadFromPositions = async () => {
  loadingPositions.value = true;
  try {
    // 获取持仓列表
    const positionsRes: any = await http.get('/api/trade/positions');
    if (positionsRes && positionsRes.status === 'success' && positionsRes.data) {
      const positions = positionsRes.data;
      let addedCount = 0;
      
      for (const pos of positions) {
        if (pos.amount > 0) {
          try {
            await http.post('/api/stock-tracking', {
              code: pos.code,
              name: pos.name,
              market_type: 'A股',
              tracking_type: 'position',
              priority: 10, // 持仓股票优先级较高
              notes: `从持仓导入，持仓${pos.amount}股`
            });
            addedCount++;
          } catch (e) {
            // 可能已存在，忽略
          }
        }
      }
      
      ElMessage.success(`成功导入 ${addedCount} 只持仓股票`);
      loadTrackingList();
    }
  } catch (error: any) {
    ElMessage.error(error.message || '导入失败');
  } finally {
    loadingPositions.value = false;
  }
};

// 重置筛选
const resetFilters = () => {
  filters.is_active = null;
  filters.tracking_type = '';
  loadTrackingList();
};

// 保存追踪
const saveTracking = async () => {
  if (!trackingForm.code) {
    ElMessage.warning('请输入股票代码');
    return;
  }
  
  saving.value = true;
  try {
    if (editingTracking.value) {
      const res: any = await http.put('/api/stock-tracking', trackingForm);
      if (res && res.status === 'success') {
        ElMessage.success('更新成功');
        showAddDialog.value = false;
        loadTrackingList();
      } else {
        ElMessage.error(res?.message || '更新失败');
      }
    } else {
      const res: any = await http.post('/api/stock-tracking', trackingForm);
      if (res && res.status === 'success') {
        ElMessage.success('添加成功');
        showAddDialog.value = false;
        resetForm();
        loadTrackingList();
      } else {
        ElMessage.error(res?.message || '添加失败');
      }
    }
  } catch (error: any) {
    ElMessage.error(error.message || '保存失败');
  } finally {
    saving.value = false;
  }
};

// 编辑追踪
const editTracking = (row: any) => {
  editingTracking.value = true;
  trackingForm.id = row.id;
  trackingForm.code = row.code;
  trackingForm.name = row.name || '';
  trackingForm.market_type = row.market_type || 'A股';
  trackingForm.tracking_type = row.tracking_type || 'manual';
  trackingForm.priority = row.priority || 0;
  trackingForm.notes = row.notes || '';
  showAddDialog.value = true;
};

// 删除追踪
const deleteTracking = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个追踪吗？', '确认删除', {
      type: 'warning'
    });
    
    const res: any = await http.delete('/api/stock-tracking', {
      params: { id: row.id }
    });
    
    if (res && res.status === 'success') {
      ElMessage.success('删除成功');
      loadTrackingList();
    } else {
      ElMessage.error(res?.message || '删除失败');
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败');
    }
  }
};

// 运行分析
const runAnalysis = async (row: any) => {
  analyzingStocks[row.id] = true;
  try {
    const res: any = await http.post('/api/stock-tracking/analysis', {
      tracking_id: row.id,
      code: row.code,
      analysis_date: new Date().toISOString().split('T')[0]
    });
    
    if (res && res.status === 'success') {
      ElMessage.success('分析任务已启动，请稍后查看结果');
      // 等待2秒后刷新列表
      setTimeout(() => {
        loadTrackingList();
        viewAnalysis(row);
      }, 2000);
    } else {
      ElMessage.error(res?.message || '启动分析失败');
    }
  } catch (error: any) {
    ElMessage.error(error.message || '启动分析失败');
  } finally {
    analyzingStocks[row.id] = false;
  }
};

// 批量分析
const batchAnalyze = async () => {
  if (selectedStocks.value.length === 0) {
    ElMessage.warning('请先选择要分析的股票');
    return;
  }
  
  batchAnalyzing.value = true;
  try {
    let successCount = 0;
    for (const stock of selectedStocks.value) {
      try {
        await http.post('/api/stock-tracking/analysis', {
          tracking_id: stock.id,
          code: stock.code,
          analysis_date: new Date().toISOString().split('T')[0]
        });
        successCount++;
      } catch (e) {
        // 忽略单个失败
      }
    }
    ElMessage.success(`已启动 ${successCount} 个分析任务`);
    setTimeout(() => {
      loadTrackingList();
    }, 2000);
  } catch (error: any) {
    ElMessage.error(error.message || '批量分析失败');
  } finally {
    batchAnalyzing.value = false;
  }
};

// 查看详情页面
const viewDetail = (row: any) => {
  router.push({
    path: '/stock-tracking/detail',
    query: { code: row.code }
  });
};

// 查看分析结果
const viewAnalysis = async (row: any) => {
  currentTracking.value = row;
  showAnalysisDialog.value = true;
  analysisLoading.value = true;
  currentAnalysis.value = null;
  
  try {
    const res: any = await http.get('/api/stock-tracking/analysis', {
      params: {
        tracking_id: row.id,
        code: row.code,
        limit: 1
      }
    });
    
    if (res && res.status === 'success' && res.data && res.data.length > 0) {
      currentAnalysis.value = res.data[0];
    } else {
      ElMessage.warning('暂无分析结果，请先进行分析');
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载分析结果失败');
  } finally {
    analysisLoading.value = false;
  }
};

// 为当前股票重新分析
const runAnalysisForCurrent = () => {
  if (currentTracking.value) {
    runAnalysis(currentTracking.value);
  }
};

// 选择变化
const handleSelectionChange = (selection: any[]) => {
  selectedStocks.value = selection;
};

// 重置表单
const resetForm = () => {
  trackingForm.id = null;
  trackingForm.code = '';
  trackingForm.name = '';
  trackingForm.market_type = 'A股';
  trackingForm.tracking_type = 'manual';
  trackingForm.priority = 0;
  trackingForm.notes = '';
  editingTracking.value = false;
};

// 监听对话框关闭
const watchDialog = () => {
  if (!showAddDialog.value) {
    resetForm();
  }
};

onMounted(() => {
  loadTrackingList();
});
</script>

<style scoped lang="scss">
.stock-tracking-view {
  padding: 20px;

  .hero-banner {
    margin-bottom: 20px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;

    .hero-content {
      text-align: center;
      padding: 20px;

      .banner-title {
        font-size: 32px;
        margin: 0 0 10px 0;
        color: white;

        .banner-icon {
          margin-right: 10px;
        }
      }

      .banner-subtitle {
        font-size: 16px;
        margin: 0;
        opacity: 0.9;
      }
    }
  }

  .tracking-list-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .filter-form {
      margin-bottom: 20px;
    }
  }

  .analysis-content {
    .analysis-section {
      margin-bottom: 20px;

      h3 {
        margin: 0 0 10px 0;
        color: #409EFF;
        font-size: 16px;
      }

      .analysis-text {
        white-space: pre-wrap;
        line-height: 1.6;
        color: #606266;
        padding: 10px;
        background: #f5f7fa;
        border-radius: 4px;
      }
    }
  }
}
</style>
