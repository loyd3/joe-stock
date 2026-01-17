<template>
  <div class="company-profile-view">
    <!-- 顶部横幅 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-folder-open banner-icon"></i>
          公司档案系统
        </h1>
        <p class="banner-subtitle">
          建立公司档案，按时间归档数据、信息、新闻，支持AI分析
        </p>
      </div>
    </el-card>

    <!-- 档案列表 -->
    <el-card shadow="hover" class="profile-list-card">
      <template #header>
        <div class="card-header">
          <span>公司档案列表</span>
          <el-button type="primary" @click="showCreateDialog = true">
            <i class="fa fa-plus"></i> 新建档案
          </el-button>
        </div>
      </template>

      <!-- 搜索和筛选 -->
      <!-- 最近一键建档 -->
      <div v-if="recentOneClick.length > 0" style="margin-bottom: 12px">
        <el-card shadow="never" class="recent-card">
          <template #header>
            <div style="display:flex;align-items:center;justify-content:space-between">
              <div><i class="fa fa-clock-o"></i> 最近一键建档（24小时）</div>
            </div>
          </template>
          <div style="display:flex;gap:12px;flex-wrap:wrap">
            <el-tag v-for="p in recentOneClick" :key="p.code" type="info" style="cursor:pointer" @click="viewProfile(p)">
              {{ p.code }} {{ p.name }}
            </el-tag>
          </div>
        </el-card>
      </div>
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="搜索">
          <el-input
            v-model="filters.search"
            placeholder="股票代码或公司名称"
            clearable
            style="width: 200px"
            @keyup.enter="loadProfileList"
          />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="filters.market_type" clearable placeholder="全部" style="width: 120px">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadProfileList">搜索</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 档案表格 -->
      <el-table
        v-loading="loading"
        :data="profileList"
        stripe
        border
        style="width: 100%"
        @row-click="viewProfile"
      >
        <el-table-column prop="code" label="股票代码" width="120" fixed="left">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click.stop="viewProfile(row)">
              {{ row.code }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="公司名称" min-width="150" />
        <el-table-column prop="market_type" label="市场类型" width="100" />
        <el-table-column prop="industry" label="行业" width="120" />
        <el-table-column label="数据统计" width="200">
          <template #default="{ row }">
            <div v-if="row.stats">
              <el-tag size="small">数据: {{ row.stats.data_count }}</el-tag>
              <el-tag size="small" type="success">新闻: {{ row.stats.news_count }}</el-tag>
              <el-tag size="small" type="warning">分析: {{ row.stats.analysis_count }}</el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click.stop="viewProfile(row)">查看</el-button>
            <el-button size="small" type="primary" @click.stop="archiveData(row)">归档数据</el-button>
            <el-button size="small" type="success" @click.stop="runAnalysis(row)">AI分析</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        style="margin-top: 20px; justify-content: center"
        @size-change="loadProfileList"
        @current-change="loadProfileList"
      />
    </el-card>

    <!-- 创建/编辑档案对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="editingProfile ? '编辑档案' : '新建档案'"
      width="600px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form :model="profileForm" label-width="100px">
        <el-form-item label="股票代码" required>
          <el-input v-model="profileForm.code" placeholder="如：000001" :disabled="editingProfile" />
        </el-form-item>
        <el-form-item label="公司名称" required>
          <el-input v-model="profileForm.name" placeholder="公司全称" />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="profileForm.market_type" style="width: 100%">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属行业">
          <el-input v-model="profileForm.industry" placeholder="如：银行、房地产" />
        </el-form-item>
        <el-form-item label="上市日期">
          <el-date-picker
            v-model="profileForm.listing_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="公司简介">
          <el-input
            v-model="profileForm.description"
            type="textarea"
            :rows="4"
            placeholder="公司简介"
          />
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="profileForm.tags" placeholder="逗号分隔，如：蓝筹,金融,银行" />
        </el-form-item>
        <el-divider />
        <el-form-item label="AI摘要">
          <el-input v-model="profileForm.ai_summary" type="textarea" :rows="3" placeholder="可选：AI摘要" />
        </el-form-item>
        <el-form-item label="关键发现">
          <el-input v-model="profileForm.key_findings" type="textarea" :rows="3" placeholder="可选：关键发现" />
        </el-form-item>
        <el-form-item label="投资建议">
          <el-input v-model="profileForm.ai_recommendations" type="textarea" :rows="3" placeholder="可选：投资建议" />
        </el-form-item>
        <el-form-item label="风险评估">
          <el-input v-model="profileForm.risk_assessment" type="textarea" :rows="3" placeholder="可选：风险评估" />
        </el-form-item>
        <el-form-item label="风险等级">
          <el-select v-model="profileForm.ai_risk_level" style="width: 100%" placeholder="可选">
            <el-option label="高" value="高" />
            <el-option label="中" value="中" />
            <el-option label="低" value="低" />
            <el-option label="未知" value="未知" />
          </el-select>
        </el-form-item>
        <el-form-item label="最近分析日期">
          <el-date-picker
            v-model="profileForm.last_analysis_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%"
            placeholder="可选"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveProfile">保存</el-button>
      </template>
    </el-dialog>

    <!-- 档案详情对话框 -->
    <el-dialog
      v-model="showDetailDialog"
      :title="`${currentProfile?.name || ''} (${currentProfile?.code || ''}) - 档案详情`"
      width="90%"
      :close-on-click-modal="false"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <div v-if="currentProfile" class="profile-detail">
        <!-- 档案信息 -->
        <el-card shadow="never" class="detail-section">
          <template #header>
            <span>档案信息</span>
            <div>
              <el-button type="primary" size="small" @click="editProfile">编辑</el-button>
              <el-button type="success" size="small" style="margin-left: 8px" @click="archiveData(currentProfile)">一键归档</el-button>
            </div>
          </template>
          <el-descriptions :column="3" border>
            <el-descriptions-item label="股票代码">{{ currentProfile.code }}</el-descriptions-item>
            <el-descriptions-item label="公司名称">{{ currentProfile.name }}</el-descriptions-item>
            <el-descriptions-item label="市场类型">{{ currentProfile.market_type }}</el-descriptions-item>
            <el-descriptions-item label="所属行业">{{ currentProfile.industry || 'N/A' }}</el-descriptions-item>
            <el-descriptions-item label="上市日期">{{ currentProfile.listing_date || 'N/A' }}</el-descriptions-item>
            <el-descriptions-item label="档案状态">
              <el-tag :type="currentProfile.profile_status === 'active' ? 'success' : 'info'">
                {{ currentProfile.profile_status === 'active' ? '活跃' : '已归档' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="最近分析">{{ currentProfile.last_analysis_date || 'N/A' }}</el-descriptions-item>
            <el-descriptions-item label="风险等级">
              <el-tag
                :type="currentProfile.ai_risk_level === '高' ? 'danger' : currentProfile.ai_risk_level === '中' ? 'warning' : currentProfile.ai_risk_level === '低' ? 'success' : 'info'"
              >
                {{ currentProfile.ai_risk_level || '未知' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="创建时间" :span="3">
              {{ currentProfile.created_at }}
            </el-descriptions-item>
            <el-descriptions-item label="公司简介" :span="3">
              {{ currentProfile.description || '暂无' }}
            </el-descriptions-item>
            <el-descriptions-item label="AI摘要" :span="3">
              {{ currentProfile.ai_summary || '暂无' }}
            </el-descriptions-item>
            <el-descriptions-item label="关键发现" :span="3">
              <span style="white-space: pre-wrap">{{ currentProfile.key_findings || '暂无' }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="投资建议" :span="3">
              {{ currentProfile.ai_recommendations || '暂无' }}
            </el-descriptions-item>
            <el-descriptions-item label="风险评估" :span="3">
              <span style="white-space: pre-wrap">{{ currentProfile.risk_assessment || '暂无' }}</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 标签页 -->
        <el-tabs v-model="activeTab" class="detail-tabs">
          <!-- 数据标签页 -->
          <el-tab-pane label="数据记录" name="data">
            <div class="tab-content">
              <el-form :inline="true" class="filter-form">
                <el-form-item label="日期范围">
                  <el-date-picker
                    v-model="dataFilters.dateRange"
                    type="daterange"
                    range-separator="至"
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    value-format="YYYY-MM-DD"
                    @change="loadProfileData"
                  />
                </el-form-item>
                <el-form-item label="数据类型">
                  <el-select v-model="dataFilters.data_type" clearable placeholder="全部" @change="loadProfileData">
                    <el-option label="股票数据" value="stock_data" />
                    <el-option label="技术指标" value="indicators" />
                    <el-option label="K线数据" value="kline" />
                    <el-option label="新闻" value="news" />
                    <el-option label="分析" value="analysis" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button @click="loadProfileData">刷新</el-button>
                </el-form-item>
              </el-form>

              <el-table v-loading="dataLoading" :data="profileData" border stripe max-height="500">
                <el-table-column prop="date" label="日期" width="120" />
                <el-table-column prop="data_type" label="数据类型" width="120" />
                <el-table-column prop="data_category" label="数据分类" width="120" />
                <el-table-column prop="data_key" label="数据键" width="150" />
                <el-table-column prop="data_source" label="数据来源" width="150" />
                <el-table-column label="数据预览" min-width="200">
                  <template #default="{ row }">
                    <span v-if="row.data_value">
                      {{ typeof row.data_value === 'object' ? JSON.stringify(row.data_value).substring(0, 100) + '...' : String(row.data_value).substring(0, 100) }}
                    </span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-tab-pane>

          <!-- 新闻标签页 -->
          <el-tab-pane label="新闻记录" name="news">
            <div class="tab-content">
              <el-form :inline="true" class="filter-form">
                <el-form-item>
                  <el-radio-group v-model="newsFilters.news_type" @change="loadProfileNews">
                    <el-radio-button label="news">新闻</el-radio-button>
                    <el-radio-button label="social">社媒</el-radio-button>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="日期范围">
                  <el-date-picker
                    v-model="newsFilters.dateRange"
                    type="daterange"
                    range-separator="至"
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    value-format="YYYY-MM-DD"
                    @change="loadProfileNews"
                  />
                </el-form-item>
                <el-form-item>
                  <el-button @click="loadProfileNews">刷新</el-button>
                </el-form-item>
              </el-form>

              <el-table v-loading="newsLoading" :data="profileNews" border stripe max-height="500">
                <el-table-column prop="news_date" label="日期" width="120" />
                <el-table-column prop="title" label="标题" min-width="300" show-overflow-tooltip />
                <el-table-column prop="source" label="来源" width="150" />
                <el-table-column prop="sentiment" label="情感" width="100">
                  <template #default="{ row }">
                    <el-tag
                      :type="row.sentiment === 'positive' ? 'success' : row.sentiment === 'negative' ? 'danger' : 'info'"
                      size="small"
                    >
                      {{ row.sentiment === 'positive' ? '正面' : row.sentiment === 'negative' ? '负面' : '中性' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="importance" label="重要性" width="100" sortable />
                <el-table-column label="操作" width="100">
                  <template #default="{ row }">
                    <el-button size="small" @click="viewNewsDetail(row)">详情</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-tab-pane>

          <!-- AI分析标签页 -->
          <el-tab-pane label="AI分析" name="analysis">
            <div class="tab-content">
              <el-card shadow="never" class="analysis-control-card">
              <el-form :inline="true">
                <el-form-item label="分析类型">
                  <el-select v-model="analysisForm.analysis_type" style="width: 200px">
                    <el-option label="综合分析" value="comprehensive" />
                    <el-option label="基本面分析" value="fundamental" />
                    <el-option label="技术分析" value="technical" />
                    <el-option label="新闻分析" value="news" />
                    <el-option label="情绪分析" value="sentiment" />
                  </el-select>
                </el-form-item>
                <el-form-item label="分析范围">
                  <el-select v-model="analysisForm.analysis_scope" style="width: 200px">
                    <el-option label="最近7天" value="最近7天" />
                    <el-option label="最近30天" value="最近30天" />
                    <el-option label="最近90天" value="最近90天" />
                    <el-option label="最近1年" value="最近1年" />
                  </el-select>
                </el-form-item>
                <el-form-item label="同步到主表">
                  <el-switch v-model="analysisForm.sync_to_profile" active-text="是" inactive-text="否" />
                </el-form-item>
                <el-form-item v-if="analysisForm.sync_to_profile" label="同步字段">
                  <el-checkbox-group v-model="analysisForm.sync_fields">
                    <el-checkbox label="ai_summary">AI摘要</el-checkbox>
                    <el-checkbox label="key_findings">关键发现</el-checkbox>
                    <el-checkbox label="risk_assessment">风险评估</el-checkbox>
                    <el-checkbox label="ai_recommendations">投资建议</el-checkbox>
                    <el-checkbox label="ai_risk_level">风险等级</el-checkbox>
                    <el-checkbox label="last_analysis_date">最近分析日期</el-checkbox>
                  </el-checkbox-group>
                </el-form-item>
                <el-form-item v-if="analysisForm.sync_to_profile" label="字段策略">
                  <el-row :gutter="8" style="width: 100%">
                    <el-col :span="8">
                      <el-form-item label="AI摘要">
                        <el-select v-model="analysisForm.strategies.ai_summary" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="关键发现">
                        <el-select v-model="analysisForm.strategies.key_findings" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="风险评估">
                        <el-select v-model="analysisForm.strategies.risk_assessment" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="投资建议">
                        <el-select v-model="analysisForm.strategies.ai_recommendations" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="风险等级">
                        <el-select v-model="analysisForm.strategies.ai_risk_level" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="最近分析日期">
                        <el-select v-model="analysisForm.strategies.last_analysis_date" style="width: 160px">
                          <el-option label="补空" value="fill" />
                          <el-option label="覆盖" value="overwrite" />
                          <el-option label="追加" value="append" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                </el-form-item>
                <el-form-item v-if="analysisForm.sync_to_profile" label="风险等级策略">
                  <el-select v-model="analysisForm.risk_strategy" style="width: 180px">
                    <el-option label="自动" value="auto" />
                    <el-option label="基于状态" value="state" />
                    <el-option label="基于文本" value="text" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" :loading="analysisLoading" @click="createAnalysis">
                    <i class="fa fa-magic"></i> 开始分析
                  </el-button>
                </el-form-item>
                </el-form>
                <el-form-item label="自定义提示词" style="width: 100%">
                  <el-input
                    v-model="analysisForm.analysis_prompt"
                    type="textarea"
                    :rows="3"
                    placeholder="可选：输入自定义分析要求"
                  />
                </el-form-item>
              </el-card>

              <el-table v-loading="analysisListLoading" :data="profileAnalysis" border stripe style="margin-top: 20px">
                <el-table-column prop="analysis_date" label="分析日期" width="120" />
                <el-table-column prop="analysis_type" label="分析类型" width="120" />
                <el-table-column prop="analysis_scope" label="分析范围" width="120" />
                <el-table-column prop="status" label="状态" width="100">
                  <template #default="{ row }">
                    <el-tag
                      :type="row.status === 'completed' ? 'success' : row.status === 'processing' ? 'warning' : 'info'"
                    >
                      {{ row.status === 'completed' ? '已完成' : row.status === 'processing' ? '处理中' : '待处理' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="analysis_summary" label="分析摘要" min-width="300" show-overflow-tooltip />
                <el-table-column label="操作" width="150">
                  <template #default="{ row }">
                    <el-button size="small" @click="viewAnalysisDetail(row)">查看</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>

    <!-- 新闻详情对话框 -->
    <el-dialog
v-model="showNewsDialog" title="新闻详情" width="800px" :modal-append-to-body="true"
      :append-to-body="true">
      <div v-if="currentNews">
        <h3>{{ currentNews.title }}</h3>
        <el-descriptions :column="2" border style="margin-top: 20px">
          <el-descriptions-item label="日期">{{ currentNews.news_date }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ currentNews.source || 'N/A' }}</el-descriptions-item>
          <el-descriptions-item label="情感">
            <el-tag
              :type="currentNews.sentiment === 'positive' ? 'success' : currentNews.sentiment === 'negative' ? 'danger' : 'info'"
            >
              {{ currentNews.sentiment === 'positive' ? '正面' : currentNews.sentiment === 'negative' ? '负面' : '中性' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="重要性">{{ currentNews.importance || 0 }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top: 20px">
          <h4>摘要</h4>
          <p>{{ currentNews.summary || '暂无摘要' }}</p>
          <h4 style="margin-top: 20px">内容</h4>
          <p style="white-space: pre-wrap">{{ currentNews.content || '暂无内容' }}</p>
          <div v-if="currentNews.url" style="margin-top: 20px">
            <el-link :href="currentNews.url" target="_blank" type="primary">查看原文</el-link>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 分析结果对话框 -->
    <el-dialog
v-model="showAnalysisDialog" title="AI分析结果" width="90%" :modal-append-to-body="true"
      :append-to-body="true">
      <div v-if="currentAnalysis" class="analysis-result">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="分析日期">{{ currentAnalysis.analysis_date }}</el-descriptions-item>
          <el-descriptions-item label="分析类型">{{ currentAnalysis.analysis_type }}</el-descriptions-item>
          <el-descriptions-item label="分析范围">{{ currentAnalysis.analysis_scope }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag
              :type="currentAnalysis.status === 'completed' ? 'success' : currentAnalysis.status === 'processing' ? 'warning' : 'info'"
            >
              {{ currentAnalysis.status === 'completed' ? '已完成' : currentAnalysis.status === 'processing' ? '处理中' : '待处理' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="currentAnalysis.analysis_result" style="margin-top: 20px">
          <el-card shadow="never">
            <div class="markdown-content" v-html="formatAnalysisResult(currentAnalysis.analysis_result)"></div>
          </el-card>
        </div>

        <div v-if="currentAnalysis.analysis_summary" style="margin-top: 20px">
          <h4>分析摘要</h4>
          <p>{{ currentAnalysis.analysis_summary }}</p>
        </div>

        <div v-if="currentAnalysis.key_findings" style="margin-top: 20px">
          <h4>关键发现</h4>
          <p style="white-space: pre-wrap">{{ currentAnalysis.key_findings }}</p>
        </div>

        <div v-if="currentAnalysis.recommendations" style="margin-top: 20px">
          <h4>投资建议</h4>
          <p style="white-space: pre-wrap">{{ currentAnalysis.recommendations }}</p>
        </div>

        <div v-if="currentAnalysis.risk_assessment" style="margin-top: 20px">
          <h4>风险评估</h4>
          <p style="white-space: pre-wrap">{{ currentAnalysis.risk_assessment }}</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import http from '@/api/http'

// 响应式数据
const loading = ref(false)
const saving = ref(false)
const dataLoading = ref(false)
const newsLoading = ref(false)
const analysisLoading = ref(false)
const analysisListLoading = ref(false)

const profileList = ref<any[]>([])
const profileData = ref<any[]>([])
const profileNews = ref<any[]>([])
const profileAnalysis = ref<any[]>([])

const showCreateDialog = ref(false)
const showDetailDialog = ref(false)
const showNewsDialog = ref(false)
const showAnalysisDialog = ref(false)

const currentProfile = ref<any>(null)
const currentNews = ref<any>(null)
const currentAnalysis = ref<any>(null)
const editingProfile = ref(false)

const activeTab = ref('data')

const route = useRoute()

// 最近一键建档条目（基于 updated_at 在近 24 小时内的档案）
const recentOneClick = ref<any[]>([])

const loadRecentOneClick = async () => {
  try {
    const response: any = await http.get('/api/company-profile/list', { params: { page: 1, page_size: 100 } })
    if (response && response.status === 'success' && response.data) {
      const list = response.data.list || []
      const now = new Date()
      const result = list.filter((p: any) => {
        if (!p.updated_at) return false
        const t = new Date(p.updated_at)
        const diff = (now.getTime() - t.getTime()) / (1000 * 60 * 60) // hours
        return diff <= 24 // within 24 hours
      })
      recentOneClick.value = result
    }
  } catch (e) {
    // ignore
  }
}

const filters = reactive({
  search: '',
  market_type: '',
  status: 'active'
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const profileForm = reactive({
  code: '',
  name: '',
  market_type: 'A股',
  industry: '',
  listing_date: '',
  description: '',
  tags: '',
  ai_summary: '',
  key_findings: '',
  risk_assessment: '',
  ai_recommendations: '',
  ai_risk_level: '',
  last_analysis_date: ''
})

const dataFilters = reactive({
  dateRange: null as [string, string] | null,
  data_type: ''
})

const newsFilters = reactive({
  dateRange: null as [string, string] | null,
  news_type: 'news'
})

const analysisForm = reactive({
  analysis_type: 'comprehensive',
  analysis_scope: '最近30天',
  analysis_prompt: '',
  sync_to_profile: true,
  sync_fields: ['ai_summary', 'key_findings', 'risk_assessment', 'ai_recommendations', 'ai_risk_level', 'last_analysis_date'],
  risk_strategy: 'auto',
  strategies: {
    ai_summary: 'fill',
    key_findings: 'fill',
    risk_assessment: 'fill',
    ai_recommendations: 'fill',
    ai_risk_level: 'fill',
    last_analysis_date: 'fill'
  }
})

// 加载档案列表
const loadProfileList = async () => {
  try {
    loading.value = true
    const params: any = {
      page: pagination.page,
      page_size: pagination.page_size,
      status: filters.status
    }
    if (filters.search) params.search = filters.search
    if (filters.market_type) params.market_type = filters.market_type

    const response = await http.get('/api/company-profile/list', { params })
    if (response.status === 'success' && response.data) {
      profileList.value = response.data.list || []
      pagination.total = response.data.total || 0
    }
  } catch (error: any) {
    ElMessage.error('加载档案列表失败: ' + (error.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

// 重置筛选
const resetFilters = () => {
  filters.search = ''
  filters.market_type = ''
  pagination.page = 1
  loadProfileList()
}

// 保存档案
const saveProfile = async () => {
  try {
    saving.value = true
    const response = await http.post('/api/company-profile', profileForm)
    if (response.status === 'success') {
      ElMessage.success(editingProfile.value ? '档案更新成功' : '档案创建成功')
      showCreateDialog.value = false
      resetProfileForm()
      loadProfileList()
    }
  } catch (error: any) {
    ElMessage.error('保存失败: ' + (error.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

// 重置表单
const resetProfileForm = () => {
  profileForm.code = ''
  profileForm.name = ''
  profileForm.market_type = 'A股'
  profileForm.industry = ''
  profileForm.listing_date = ''
  profileForm.description = ''
  profileForm.tags = ''
  profileForm.ai_summary = ''
  profileForm.key_findings = ''
  profileForm.risk_assessment = ''
  profileForm.ai_recommendations = ''
  profileForm.ai_risk_level = ''
  profileForm.last_analysis_date = ''
  editingProfile.value = false
}

// 查看档案详情
const viewProfile = async (profile: any) => {
  try {
    currentProfile.value = profile
    showDetailDialog.value = true
    activeTab.value = 'data'
    
    // 加载档案详情
    const response = await http.get('/api/company-profile', {
      params: { code: profile.code }
    })
    if (response.status === 'success' && response.data) {
      currentProfile.value = response.data
    }
    
    // 加载数据
    loadProfileData()
    loadProfileNews()
    loadProfileAnalysis()
  } catch (error: any) {
    ElMessage.error('加载档案详情失败: ' + (error.message || '未知错误'))
  }
}

// 编辑档案
const editProfile = () => {
  if (currentProfile.value) {
    profileForm.code = currentProfile.value.code
    profileForm.name = currentProfile.value.name
    profileForm.market_type = currentProfile.value.market_type || 'A股'
    profileForm.industry = currentProfile.value.industry || ''
    profileForm.listing_date = currentProfile.value.listing_date || ''
    profileForm.description = currentProfile.value.description || ''
    profileForm.tags = currentProfile.value.tags || ''
    profileForm.ai_summary = currentProfile.value.ai_summary || ''
    profileForm.key_findings = currentProfile.value.key_findings || ''
    profileForm.risk_assessment = currentProfile.value.risk_assessment || ''
    profileForm.ai_recommendations = currentProfile.value.ai_recommendations || ''
    profileForm.ai_risk_level = currentProfile.value.ai_risk_level || ''
    profileForm.last_analysis_date = currentProfile.value.last_analysis_date || ''
    editingProfile.value = true
    showCreateDialog.value = true
  }
}

// 加载档案数据
const loadProfileData = async () => {
  if (!currentProfile.value) return
  
  try {
    dataLoading.value = true
    const params: any = {
      code: currentProfile.value.code,
      page: 1,
      page_size: 100
    }
    
    if (dataFilters.dateRange && dataFilters.dateRange.length === 2) {
      params.start_date = dataFilters.dateRange[0]
      params.end_date = dataFilters.dateRange[1]
    }
    
    if (dataFilters.data_type) {
      params.data_type = dataFilters.data_type
    }
    
    const response = await http.get('/api/company-profile/data', { params })
    if (response.status === 'success' && response.data) {
      profileData.value = response.data.list || []
    }
  } catch (error: any) {
    ElMessage.error('加载数据失败: ' + (error.message || '未知错误'))
  } finally {
    dataLoading.value = false
  }
}

// 加载档案新闻
const loadProfileNews = async () => {
  if (!currentProfile.value) return
  
  try {
    newsLoading.value = true
    const params: any = {
      code: currentProfile.value.code,
      page: 1,
      page_size: 50,
      news_type: newsFilters.news_type
    }
    
    if (newsFilters.dateRange && newsFilters.dateRange.length === 2) {
      params.start_date = newsFilters.dateRange[0]
      params.end_date = newsFilters.dateRange[1]
    }
    
    const response = await http.get('/api/company-profile/news', { params })
    if (response.status === 'success' && response.data) {
      profileNews.value = response.data.list || []
    }
  } catch (error: any) {
    ElMessage.error('加载新闻失败: ' + (error.message || '未知错误'))
  } finally {
    newsLoading.value = false
  }
}

// 加载分析列表
const loadProfileAnalysis = async () => {
  if (!currentProfile.value) return
  
  try {
    analysisListLoading.value = true
    const params: any = {
      code: currentProfile.value.code,
      page: 1,
      page_size: 20
    }
    
    const response = await http.get('/api/company-profile/analysis', { params })
    if (response.status === 'success' && response.data) {
      profileAnalysis.value = response.data.list || []
    }
  } catch (error: any) {
    ElMessage.error('加载分析列表失败: ' + (error.message || '未知错误'))
  } finally {
    analysisListLoading.value = false
  }
}

// 归档数据
const archiveData = async (profile: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要归档 ${profile.name} (${profile.code}) 的数据吗？这将自动收集最近30天的数据、新闻等信息。`,
      '确认归档',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )
    const payload: any = {
      code: profile.code,
      name: profile.name,
      market_type: profile.market_type || 'A股',
      background: true
    }
    const resp = await http.post('/api/company-profile', payload)
    if (resp && resp.status === 'success') {
      ElMessage.success('已开始归档，稍后刷新查看数据')
      loadProfileList()
      if (currentProfile.value && currentProfile.value.code === profile.code) {
        loadProfileData()
        loadProfileNews()
      }
    } else {
      ElMessage.info('归档请求已发送')
    }
  } catch {
    // 用户取消
  }
}

// 创建AI分析
const createAnalysis = async () => {
  if (!currentProfile.value) {
    ElMessage.warning('请先选择档案')
    return
  }
  
  try {
    analysisLoading.value = true
    const response = await http.post('/api/company-profile/analysis', {
      code: currentProfile.value.code,
      profile_id: currentProfile.value.id,
      analysis_type: analysisForm.analysis_type,
      analysis_scope: analysisForm.analysis_scope,
      analysis_prompt: analysisForm.analysis_prompt,
      sync_to_profile: analysisForm.sync_to_profile,
      sync_options: {
        fields: analysisForm.sync_fields,
        risk_strategy: analysisForm.risk_strategy,
        strategies: analysisForm.strategies
      }
    })
    
    if (response.status === 'success') {
      ElMessage.success('分析任务已创建，请稍后查看结果')
      analysisForm.analysis_prompt = ''
      // 延迟后刷新分析列表
      setTimeout(() => {
        loadProfileAnalysis()
      }, 2000)
    }
  } catch (error: any) {
    ElMessage.error('创建分析失败: ' + (error.message || '未知错误'))
  } finally {
    analysisLoading.value = false
  }
}

// 运行AI分析
const runAnalysis = (profile: any) => {
  currentProfile.value = profile
  showDetailDialog.value = true
  activeTab.value = 'analysis'
  loadProfileAnalysis()
}

// 查看新闻详情
const viewNewsDetail = (news: any) => {
  currentNews.value = news
  showNewsDialog.value = true
}

// 查看分析详情
const viewAnalysisDetail = async (analysis: any) => {
  try {
    const response = await http.get('/api/company-profile/analysis', {
      params: { id: analysis.id }
    })
    if (response.status === 'success' && response.data) {
      currentAnalysis.value = response.data
      showAnalysisDialog.value = true
    }
  } catch (error: any) {
    ElMessage.error('加载分析详情失败: ' + (error.message || '未知错误'))
  }
}

// 格式化分析结果
const formatAnalysisResult = (result: any): string => {
  const escapeHtml = (str: string) => {
    const map: Record<string, string> = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;'
    }
    return str.replace(/[&<>"']/g, (m) => map[m])
  }
  const convertTables = (input: string) => {
    const lines = input.split('\n')
    const out: string[] = []
    let i = 0
    const isSeparator = (s: string) => /^\s*\|?\s*(:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/.test(s.trim())
    while (i < lines.length) {
      const line = lines[i]
      const isHeader = line.includes('|') && !line.trim().startsWith('>') && !/^#{1,6}\s/.test(line.trim())
      if (isHeader && i + 1 < lines.length && isSeparator(lines[i + 1])) {
        const headerCells = line.split('|').map((c) => c.trim()).filter((c) => c.length > 0)
        const alignTokens = lines[i + 1].split('|').map((c) => c.trim()).filter((c) => c.length > 0)
        const aligns = alignTokens.map((t) => (t.startsWith(':') && t.endsWith(':')) ? 'center' : (t.endsWith(':')) ? 'right' : (t.startsWith(':')) ? 'left' : 'left')
        const rows: string[][] = []
        let j = i + 2
        while (j < lines.length && lines[j].includes('|')) {
          const rowCells = lines[j].split('|').map((c) => c.trim()).filter((c) => c.length > 0)
          rows.push(rowCells)
          j++
        }
        let tableHtml = '<table class="md-table"><thead><tr>'
        headerCells.forEach((h, idx) => {
          const align = aligns[idx] || 'left'
          tableHtml += `<th style="text-align:${align}">${h}</th>`
        })
        tableHtml += '</tr></thead><tbody>'
        rows.forEach((r) => {
          tableHtml += '<tr>'
          r.forEach((cell, idx) => {
            const align = aligns[idx] || 'left'
            tableHtml += `<td style="text-align:${align}">${cell}</td>`
          })
          tableHtml += '</tr>'
        })
        tableHtml += '</tbody></table>'
        out.push(tableHtml)
        i = j
        continue
      }
      out.push(line)
      i++
    }
    return out.join('\n')
  }
  const toHtml = (text: string): string => {
    let html = escapeHtml(text)
    html = convertTables(html)
    html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>')
    html = html.replace(/^###### (.*$)/gim, '<h6>$1</h6>')
    html = html.replace(/^##### (.*$)/gim, '<h5>$1</h5>')
    html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>')
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>')
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>')
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>')
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    html = html.replace(/__(.*?)__/g, '<strong>$1</strong>')
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>')
    html = html.replace(/_(.*?)_/g, '<em>$1</em>')
    html = html.replace(/~~(.*?)~~/g, '<del>$1</del>')
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    html = html.replace(/^\d+\.\s+(.+)$/gim, '<li>$1</li>')
    html = html.replace(/(<li>.*<\/li>)/s, (match) => {
      if (!match.includes('<ol>')) {
        return '<ol>' + match + '</ol>'
      }
      return match
    })
    html = html.replace(/^[*+-]\s+(.+)$/gim, '<li>$1</li>')
    html = html.replace(/(<li>.*<\/li>)/s, (match) => {
      if (!match.includes('<ul>') && !match.includes('<ol>')) {
        return '<ul>' + match + '</ul>'
      }
      return match
    })
    html = html.replace(/^---$/gim, '<hr>')
    html = html.replace(/^\*\*\*$/gim, '<hr>')
    html = html.replace(/^>\s+(.+)$/gim, '<blockquote>$1</blockquote>')
    html = html.replace(/\n\n/g, '</p><p>')
    html = html.replace(/\n/g, '<br>')
    if (!html.startsWith('<')) {
      html = '<p>' + html + '</p>'
    }
    return html
  }
  if (typeof result === 'string') {
    return toHtml(result)
  } else if (typeof result === 'object') {
    return `<pre><code>${escapeHtml(JSON.stringify(result, null, 2))}</code></pre>`
  }
  return toHtml(String(result))
}

// 初始化
onMounted(() => {
  loadProfileList()
  loadRecentOneClick()

  // 如果带有 ?code=xxx，自动打开对应档案详情
  const params: any = route.query
  if (params && params.code) {
    // Try to open profile detail for code
    viewProfile({ code: params.code, name: params.name })
  }
})
</script>

<style scoped lang="scss">
.company-profile-view {
  padding: 20px;

  .markdown-content {
    line-height: 1.8;
    color: #606266;
  }

  .markdown-content :deep(h1) {
    font-size: 1.8rem;
    font-weight: 700;
    margin: 1.5rem 0 1rem 0;
    color: #2c3e50;
    border-bottom: 2px solid #e4e7ed;
    padding-bottom: 0.5rem;
  }

  .markdown-content :deep(h2) {
    font-size: 1.5rem;
    font-weight: 600;
    margin: 1.5rem 0 1rem 0;
    color: #2c3e50;
    border-bottom: 1px solid #e4e7ed;
    padding-bottom: 0.3rem;
  }

  .markdown-content :deep(h3) {
    font-size: 1.2rem;
    font-weight: 600;
    margin: 1.2rem 0 0.8rem 0;
    color: #2c3e50;
  }

  .markdown-content :deep(p) {
    margin: 1rem 0;
    color: #606266;
  }

  .markdown-content :deep(ul),
  .markdown-content :deep(ol) {
    margin: 1rem 0;
    padding-left: 2rem;
  }

  .markdown-content :deep(li) {
    margin: 0.5rem 0;
    color: #606266;
  }

  .markdown-content :deep(strong) {
    color: #2c3e50;
    font-weight: 600;
  }

  .markdown-content :deep(em) {
    font-style: italic;
    color: #606266;
  }

  .markdown-content :deep(code) {
    background: rgba(102, 126, 234, 0.1);
    padding: 0.2rem 0.4rem;
    border-radius: 4px;
    font-family: 'Courier New', monospace;
    font-size: 0.9em;
    color: #667eea;
  }

  .markdown-content :deep(pre) {
    background: #f5f7fa;
    padding: 1rem;
    border-radius: 8px;
    overflow-x: auto;
    margin: 1rem 0;
    border-left: 4px solid #667eea;
  }

  .markdown-content :deep(pre code) {
    background: transparent;
    padding: 0;
    color: #2c3e50;
  }

  .markdown-content :deep(blockquote) {
    border-left: 4px solid #667eea;
    padding-left: 1rem;
    margin: 1rem 0;
    color: #909399;
    font-style: italic;
  }

  .markdown-content :deep(a) {
    color: #667eea;
    text-decoration: none;
    border-bottom: 1px solid transparent;
    transition: all 0.3s;
  }

  .markdown-content :deep(a:hover) {
    border-bottom-color: #667eea;
  }

  .markdown-content :deep(hr) {
    border: none;
    border-top: 2px solid #e4e7ed;
    margin: 2rem 0;
  }

  .markdown-content :deep(del) {
    text-decoration: line-through;
    color: #909399;
  }

  .markdown-content :deep(table) {
    width: 100%;
    border-collapse: collapse;
    margin: 1rem 0;
    border: 1px solid #e4e7ed;
    background: #fff;
    border-radius: 8px;
    overflow: hidden;
  }

  .markdown-content :deep(thead th) {
    background: #f5f7fa;
    color: #2c3e50;
    font-weight: 600;
    border-bottom: 1px solid #e4e7ed;
    padding: 10px 12px;
  }

  .markdown-content :deep(tbody td) {
    border-top: 1px solid #ebeef5;
    padding: 8px 12px;
    color: #606266;
  }

  .markdown-content :deep(tbody tr:nth-child(even)) {
    background: rgba(102, 126, 234, 0.03);
  }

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
        opacity: 0.9;
        margin: 0;
      }
    }
  }

  .profile-list-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .filter-form {
      margin-bottom: 20px;
    }
  }

  .profile-detail {
    .detail-section {
      margin-bottom: 20px;
    }

    .detail-tabs {
      margin-top: 20px;

      .tab-content {
        padding: 20px 0;

        .filter-form {
          margin-bottom: 20px;
        }
      }
    }

    .analysis-control-card {
      margin-bottom: 20px;
    }
  }
}
</style>
