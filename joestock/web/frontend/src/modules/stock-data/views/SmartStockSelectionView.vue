<template>
  <!--
    SmartStockSelectionView - 智能选股视图
    
    用途：基于多维度数据分析和AI评分，为用户推荐优质股票
    功能：设置筛选条件、生成推荐、查看结果、批量AI分析、导出数据等
  -->
  <div class="smart-stock-selection-view">
    <!-- 顶部横幅：显示页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-magic banner-icon"></i>
          智能选股
        </h1>
        <p class="banner-subtitle">
          基于多维度数据分析和AI评分，为您推荐优质股票
        </p>
      </div>
    </el-card>

    <!-- 筛选条件 -->
    <el-card shadow="hover" class="filter-card">
      <el-form :model="filters" label-width="120px" inline>
        <el-form-item label="分析日期">
          <el-date-picker
            :model-value="filters.dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 300px"
            @update:model-value="onDateRangeChange"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">
            （默认最近一周，系统使用结束日期；建议选择交易日，或留空使用最新交易日）
          </span>
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="filters.marketType" placeholder="选择市场" clearable>
            <el-option key="a_stock" label="A股" value="A股" />
          </el-select>
        </el-form-item>
        <el-form-item label="最低评分">
          <el-input-number
            v-model="filters.minScore"
            :min="0"
            :max="100"
            :step="5"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">（0表示不过滤，显示所有股票）</span>
        </el-form-item>
        <el-form-item label="推荐类型">
          <el-select
            v-model="filters.recommendationTypes"
            multiple
            placeholder="选择推荐类型"
          >
            <el-option key="strong_buy" label="强烈买入" value="strong_buy" />
            <el-option key="buy" label="买入" value="buy" />
            <el-option key="hold" label="持有" value="hold" />
            <el-option key="sell" label="卖出" value="sell" />
            <el-option key="strong_sell" label="强烈卖出" value="strong_sell" />
          </el-select>
        </el-form-item>
        <el-form-item label="最大数量">
          <el-input-number
            v-model="filters.maxRecommendations"
            :min="10"
            :max="200"
            :step="10"
          />
        </el-form-item>
        <el-form-item label="投资风格">
          <el-select v-model="investmentStyle" placeholder="选择投资风格" style="width: 200px" @change="applyInvestmentStyle">
            <el-option key="short_term" label="短期（1-7天）" value="short_term">
              <span>短期（1-7天）</span>
              <el-tag type="warning" size="small" style="margin-left: 8px">技术面优先</el-tag>
            </el-option>
            <el-option key="medium_term" label="中期（1-3个月）" value="medium_term">
              <span>中期（1-3个月）</span>
              <el-tag type="info" size="small" style="margin-left: 8px">平衡配置</el-tag>
            </el-option>
            <el-option key="long_term" label="长期（3个月以上）" value="long_term">
              <span>长期（3个月以上）</span>
              <el-tag type="success" size="small" style="margin-left: 8px">基本面优先</el-tag>
            </el-option>
            <el-option key="custom" label="自定义" value="custom">
              <span>自定义</span>
              <el-tag type="default" size="small" style="margin-left: 8px">手动调整</el-tag>
            </el-option>
          </el-select>
          <el-button 
            v-if="investmentStyle === 'custom'"
            type="text" 
            size="small" 
            style="margin-left: 8px"
            @click="openWeightSettingsDialog"
          >
            <i class="fa fa-cog"></i> 权重设置
          </el-button>
        </el-form-item>
        <el-form-item label="启用AI分析">
          <el-space>
            <el-switch v-model="filters.enableAIAnalysis" />
            <el-button 
              type="primary" 
              size="small" 
              :disabled="!filters.enableAIAnalysis"
              @click="openAIAnalysisDialog"
            >
              <i class="fa fa-cog"></i> 设置
            </el-button>
          </el-space>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="generateRecommendations">
            <i class="fa fa-search"></i> 生成推荐
          </el-button>
          <el-button @click="resetFilters">
            <i class="fa fa-refresh"></i> 重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>



    <!-- 市场环境信息 -->
    <el-card v-if="marketData" shadow="hover" class="market-card">
      <template #header>
        <div class="card-header">
          <span><i class="fa fa-bar-chart"></i> 市场环境</span>
        </div>
      </template>
      <el-descriptions :column="4" border>
        <el-descriptions-item label="市场情绪">
          <el-tag :type="getSentimentType(marketData.sentiment)">
            {{ formatSentiment(marketData.sentiment) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="市场趋势">
          <el-tag :type="getTrendType(marketData.trend)">
            {{ formatTrend(marketData.trend) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="行业表现">
          <el-tag :type="marketData.industry_performance > 0 ? 'success' : 'danger'">
            {{ (marketData.industry_performance * 100).toFixed(2) }}%
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="分析日期">
          {{ marketData.analysis_date || analysisDate }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 推荐结果 -->
    <el-card shadow="hover" class="result-card">
      <template #header>
        <div class="card-header">
          <span><i class="fa fa-list"></i> 推荐结果</span>
          <div class="header-actions">
            <span class="result-count">共 {{ recommendations.length }} 只股票</span>
            <el-button-group style="margin-left: 12px">
              <el-button size="small" :disabled="!recommendations.length" @click="exportToExcel">
                <i class="fa fa-file-excel-o"></i> 导出Excel
              </el-button>
            </el-button-group>
          </div>
        </div>
      </template>

      <!-- 统计信息 -->
      <div v-if="recommendations.length" class="statistics-section">
        <el-row :gutter="16">
          <el-col :span="6">
            <el-statistic title="平均综合分" :value="averageFinalScore.toFixed(1)">
              <template #suffix>
                <span style="font-size: 14px">分</span>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="强烈买入" :value="recommendationStats.strong_buy">
              <template #suffix>
                <span style="font-size: 14px">只</span>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="买入" :value="recommendationStats.buy">
              <template #suffix>
                <span style="font-size: 14px">只</span>
              </template>
            </el-statistic>
          </el-col>
          <el-col :span="6">
            <el-statistic title="持有" :value="recommendationStats.hold">
              <template #suffix>
                <span style="font-size: 14px">只</span>
              </template>
            </el-statistic>
          </el-col>
        </el-row>
      </div>

      <!-- 筛选栏 -->
      <div v-if="recommendations.length" class="filter-bar">
        <el-input
          v-model="searchText"
          placeholder="搜索股票代码或名称"
          clearable
          style="width: 200px; margin-right: 12px"
        >
          <template #prefix>
            <i class="fa fa-search"></i>
          </template>
        </el-input>
        <el-select
          v-model="filterRecommendation"
          placeholder="筛选推荐类型"
          clearable
          style="width: 150px; margin-right: 12px"
        >
          <el-option key="filter_strong_buy" label="强烈买入" value="strong_buy" />
          <el-option key="filter_buy" label="买入" value="buy" />
          <el-option key="filter_hold" label="持有" value="hold" />
        </el-select>

        <el-select
          v-model="filterRiskLevel"
          placeholder="筛选风险等级"
          clearable
          style="width: 150px"
        >
          <el-option key="risk_low" label="低风险" value="low" />
          <el-option key="risk_medium" label="中风险" value="medium" />
          <el-option key="risk_high" label="高风险" value="high" />
        </el-select>
        <el-switch v-model="filters.onlyAI" active-text="仅显示有AI建议" style="margin-left: 12px" />
        <div class="batch-actions">
          <el-tag type="info">已选 {{ selectedStocks.length }} 项</el-tag>
          <el-button
            type="primary"
            :disabled="selectedStocks.length === 0"
            @click="openBatchDialog"
          >
            <i class="fa fa-rocket"></i> 批量AI分析
          </el-button>
          <el-button
            :disabled="selectedStocks.length === 0"
            @click="clearSelection"
          >
            清除选择
          </el-button>
        </div>
      </div>

      <el-table
        v-loading="loading"
        :data="filteredRecommendations"
        stripe
        border
        style="width: 100%"
        :default-sort="{ prop: 'final_score', order: 'descending' }"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="code" label="代码" width="100" fixed="left">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click="viewStockDetail(row.code, row.name)">
              {{ row.code }}
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="120" fixed="left" />

        <el-table-column prop="total_score" label="总分" width="100" sortable>
          <template #default="{ row }">
            <el-progress
              :percentage="row.total_score"
              :color="getScoreColor(row.total_score)"
              :stroke-width="20"
              :format="() => row.total_score.toFixed(1)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="fundamental_score" label="基本面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.fundamental_score) }">
              {{ row.fundamental_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="technical_score" label="技术面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.technical_score) }">
              {{ row.technical_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="capital_score" label="资金面" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.capital_score) }">
              {{ row.capital_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="news_score" label="新闻" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.news_score) }">
              {{ row.news_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="market_score" label="市场" width="100" sortable>
          <template #default="{ row }">
            <span :style="{ color: getScoreColor(row.market_score) }">
              {{ row.market_score.toFixed(1) }}
            </span>
          </template>
        </el-table-column>
        <!-- <el-table-column prop="final_recommendation_cn" label="推荐等级" width="130" sortable>
          <template #default="{ row }">
            <div style="display: flex; flex-direction: column; gap: 4px;">
              <el-tag 
                :type="getRecommendationType(row.final_recommendation || row.recommendation)" 
                size="large"
                effect="dark"
              >
                {{ row.final_recommendation_cn || row.recommendation_cn || '持有' }}
              </el-tag>
              <div style="font-size: 11px; color: #909399; text-align: center;">
                综合分数: {{ (row.final_score || row.total_score || 0).toFixed(1) }}
              </div>
            </div>
          </template>
        </el-table-column> -->
        <!-- <el-table-column prop="risk_level_cn" label="风险等级" width="110" sortable>
          <template #default="{ row }">
            <el-tag 
              :type="getRiskType(row.risk_level)" 
              size="default"
              effect="plain"
            >
              {{ row.risk_level_cn || '中风险' }}
            </el-tag>
          </template>
        </el-table-column> -->
        <el-table-column prop="recommendation_cn" label="综合推荐" width="140">
          <template #default="{ row }">
            <div style="display: flex; flex-direction: column; gap: 4px;">
              <el-tooltip 
                :content="row.overvaluation_warning || '综合考虑评分和高估风险的推荐等级'" 
                placement="top"
              >
                <el-tag 
                  :type="getRecommendationType(row.recommendation)" 
                  size="small"
                  effect="plain"
                >
                  {{ row.recommendation_cn || '持有' }}
                </el-tag>
              </el-tooltip>
              <el-tag 
                v-if="row.overvaluation_warning" 
                type="warning" 
                size="small" 
                effect="plain"
                style="font-size: 11px;"
              >
                ⚠️ 高估风险
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="recommendation_reason" label="推荐原因" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <el-tooltip :content="row.recommendation_reason || '暂无推荐原因'" placement="top">
              <span class="reason-text">{{ row.recommendation_reason || '-' }}</span>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column v-if="filters.enableAIAnalysis" prop="ai_decision" label="AI建议" width="140">
          <template #default="{ row }">
            <div v-if="row.ai_analysis && row.ai_analysis.decision">
              <el-tag 
                :type="getAIDecisionType(row.ai_analysis.decision.action)" 
                size="large"
                effect="dark"
              >
                {{ formatAIDecision(row.ai_analysis.decision.action) }}
              </el-tag>
              <div style="margin-top: 4px; font-size: 11px; color: #909399;">
                置信度: {{ (row.ai_analysis.decision.confidence * 100).toFixed(0) }}%
              </div>
            </div>
            <div v-else-if="row.ai_analysis && row.ai_analysis.decision === undefined" style="color: #e6a23c;">
              <i class="fa fa-spinner fa-spin"></i> 分析中...
            </div>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="viewDetails(row)"
            >
              <i class="fa fa-eye"></i> 详情
            </el-button>
            <el-button
              type="success"
              size="small"
              @click="goToAIAnalysis(row.code, row.name)"
            >
              <i class="fa fa-chart-line"></i> 分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 批量AI分析对话框 -->
    <el-dialog
      v-model="batchDialogVisible"
      title="批量AI分析"
      width="720px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form label-width="100px">
        <el-form-item label="市场类型">
          <el-select v-model="batchForm.market_type" style="width: 200px">
            <el-option key="batch_a_stock" label="A股" value="A股" />
            <el-option key="batch_hk_stock" label="港股" value="港股" />
            <el-option key="batch_us_stock" label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM提供商">
          <el-select v-model="batchForm.llm_provider" style="width: 220px">
            <el-option key="batch_deepseek" label="DeepSeek" value="deepseek" />
            <el-option key="batch_dashscope" label="DashScope" value="dashscope" />
            <el-option key="batch_google" label="Google" value="google" />
            <el-option key="batch_anthropic" label="Anthropic" value="anthropic" />
            <el-option key="batch_openai" label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM模型">
          <el-input v-model="batchForm.llm_model" placeholder="留空使用默认模型" style="width: 300px" />
        </el-form-item>
        <el-form-item label="研究深度">
          <el-select v-model="batchForm.research_depth" style="width: 220px">
            <el-option key="batch_depth_1" :value="1" label="快速 (1级)" />
            <el-option key="batch_depth_2" :value="2" label="标准 (2级)" />
            <el-option key="batch_depth_3" :value="3" label="深度 (3级)" />
          </el-select>
        </el-form-item>
        <el-form-item label="分析师">
          <el-checkbox-group v-model="batchForm.analysts">
            <el-checkbox label="market">市场</el-checkbox>
            <el-checkbox label="social">社交</el-checkbox>
            <el-checkbox label="news">新闻</el-checkbox>
            <el-checkbox label="fundamentals">基本面</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>

      <div v-if="batchAnalysisLoading || batchResults.length > 0" class="batch-progress">
        <div class="progress-header">
          <el-tag type="info">进度 {{ batchProgress.current }}/{{ batchProgress.total }}</el-tag>
          <el-tag :type="batchErrorCount > 0 ? 'danger' : 'success'">
            成功 {{ batchSuccessCount }} | 失败 {{ batchErrorCount }}
          </el-tag>
        </div>
        <el-table :data="batchResults" size="small" style="width: 100%">
          <el-table-column prop="code" label="代码" width="90" />
          <el-table-column prop="name" label="名称" width="120" />
          <el-table-column label="建议" width="120">
            <template #default="{ row }">
              <el-tag v-if="row.decision?.action" :type="getAIDecisionTypeForBatch(row.decision.action) as any" size="small">
                {{ formatAIDecisionForBatch(row.decision.action) }}
              </el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="信心度" width="120">
            <template #default="{ row }">
              <el-progress
                v-if="row.decision?.confidence !== undefined"
                :percentage="Math.round(row.decision.confidence * 100)"
                :color="getScoreColor(row.decision.confidence * 100)"
                :stroke-width="8"
              />
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
                {{ row.status === 'success' ? '成功' : '失败' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="message" label="说明" />
        </el-table>
      </div>

      <template #footer>
        <el-button :disabled="batchAnalysisLoading" @click="batchDialogVisible = false">关闭</el-button>
        <el-button type="primary" :loading="batchAnalysisLoading" :disabled="selectedStocks.length === 0" @click="startBatchAnalysis">
          开始分析
        </el-button>
      </template>
    </el-dialog>

    <!-- AI分析设置对话框 -->
    <el-dialog
      v-model="aiAnalysisDialogVisible"
      title="AI分析条件设置"
      width="800px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form label-width="120px">
        <el-form-item label="分析范围">
          <el-radio-group v-model="aiAnalysisSettings.aiAnalysisScope" size="small">
            <el-radio-button label="top">前N只</el-radio-button>
            <el-radio-button label="score">分数≥X</el-radio-button>
            <el-radio-button label="all">全部</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="aiAnalysisSettings.aiAnalysisScope === 'top'" label="分析数量">
          <el-input-number
            v-model="aiAnalysisSettings.aiAnalysisCount"
            :min="1"
            :max="50"
            :step="1"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">只（按分数排序）</span>
        </el-form-item>
        <el-form-item v-if="aiAnalysisSettings.aiAnalysisScope === 'score'" label="最低分数">
          <el-input-number
            v-model="aiAnalysisSettings.aiMinScore"
            :min="0"
            :max="100"
            :step="5"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">分</span>
        </el-form-item>
        <el-form-item label="分析速度">
          <el-radio-group v-model="aiAnalysisSettings.aiAnalysisSpeed" size="small">
            <el-radio-button label="fast">快速（深度1）</el-radio-button>
            <el-radio-button label="normal">标准（深度2）</el-radio-button>
            <el-radio-button label="deep">深度（深度3）</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="超时设置（秒）">
          <el-input-number
            v-model="aiAnalysisSettings.timeoutSec"
            :min="0"
            :max="3600"
            :step="10"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #999; font-size: 12px;">0表示不限制</span>
        </el-form-item>
        <el-form-item label="LLM提供商">
          <el-select v-model="aiAnalysisSettings.llmProvider" style="width: 220px">
            <el-option key="ai_deepseek" label="DeepSeek" value="deepseek" />
            <el-option key="ai_dashscope" label="DashScope" value="dashscope" />
            <el-option key="ai_google" label="Google" value="google" />
            <el-option key="ai_anthropic" label="Anthropic" value="anthropic" />
            <el-option key="ai_openai" label="OpenAI" value="openai" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM模型">
          <el-input v-model="aiAnalysisSettings.llmModel" placeholder="留空使用默认模型" style="width: 300px" />
        </el-form-item>
        <el-form-item label="分析师">
          <el-checkbox-group v-model="aiAnalysisSettings.analysts">
            <el-checkbox label="market">市场</el-checkbox>
            <el-checkbox label="social">社交</el-checkbox>
            <el-checkbox label="news">新闻</el-checkbox>
            <el-checkbox label="fundamentals">基本面</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="aiAnalysisDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="saveAIAnalysisSettings">保存设置</el-button>
      </template>
    </el-dialog>

    <!-- 权重设置对话框 -->
    <el-dialog
      v-model="weightSettingsDialogVisible"
      title="权重设置"
      width="600px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form label-width="140px">
        <el-alert
          type="info"
          :closable="false"
          style="margin-bottom: 20px"
        >
          <template #title>
            <div>
              <p>权重总和应为100%，系统会自动归一化</p>
              <p style="margin-top: 8px; font-size: 12px;">
                当前总和：<strong>{{ totalWeight }}%</strong>
                <el-button 
                  v-if="Math.abs(totalWeight - 100) > 0.1" 
                  type="text" 
                  size="small" 
                  style="margin-left: 8px"
                  @click="normalizeWeights"
                >
                  自动归一化
                </el-button>
              </p>
            </div>
          </template>
        </el-alert>
        
        <el-form-item label="基本面权重">
          <el-slider
            v-model="weights.fundamental"
            :min="0"
            :max="100"
            :step="1"
            show-input
            :show-input-controls="false"
            style="width: 400px"
          />
          <span style="margin-left: 12px; color: #909399; font-size: 12px;">{{ weights.fundamental }}%</span>
        </el-form-item>
        
        <el-form-item label="技术面权重">
          <el-slider
            v-model="weights.technical"
            :min="0"
            :max="100"
            :step="1"
            show-input
            :show-input-controls="false"
            style="width: 400px"
          />
          <span style="margin-left: 12px; color: #909399; font-size: 12px;">{{ weights.technical }}%</span>
        </el-form-item>
        
        <el-form-item label="资金面权重">
          <el-slider
            v-model="weights.capital"
            :min="0"
            :max="100"
            :step="1"
            show-input
            :show-input-controls="false"
            style="width: 400px"
          />
          <span style="margin-left: 12px; color: #909399; font-size: 12px;">{{ weights.capital }}%</span>
        </el-form-item>
        
        <el-form-item label="新闻权重">
          <el-slider
            v-model="weights.news"
            :min="0"
            :max="100"
            :step="1"
            show-input
            :show-input-controls="false"
            style="width: 400px"
          />
          <span style="margin-left: 12px; color: #909399; font-size: 12px;">{{ weights.news }}%</span>
        </el-form-item>
        
        <el-form-item label="市场权重">
          <el-slider
            v-model="weights.market"
            :min="0"
            :max="100"
            :step="1"
            show-input
            :show-input-controls="false"
            style="width: 400px"
          />
          <span style="margin-left: 12px; color: #909399; font-size: 12px;">{{ weights.market }}%</span>
        </el-form-item>
        
        <el-divider />
        
        <el-form-item label="中风险惩罚">
          <el-input-number
            v-model="weights.riskPenaltyMedium"
            :min="0"
            :max="50"
            :step="1"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #909399; font-size: 12px;">分</span>
        </el-form-item>
        
        <el-form-item label="高风险惩罚">
          <el-input-number
            v-model="weights.riskPenaltyHigh"
            :min="0"
            :max="50"
            :step="1"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #909399; font-size: 12px;">分</span>
        </el-form-item>
        
        <el-form-item label="AI增强系数">
          <el-input-number
            v-model="weights.aiBoostBuy"
            :min="0"
            :max="20"
            :step="1"
            style="width: 120px"
          />
          <span style="margin-left: 8px; color: #909399; font-size: 12px;">分</span>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="weightSettingsDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveWeightSettings">保存</el-button>
      </template>
    </el-dialog>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="评分详情"
      width="800px"
      :modal-append-to-body="true"
      :append-to-body="true"
      :lock-scroll="true"
    >
      <div v-if="selectedStock">
        <el-descriptions title="基本信息" :column="2" border>
          <el-descriptions-item label="股票代码">{{ selectedStock.code }}</el-descriptions-item>
          <el-descriptions-item label="股票名称">{{ selectedStock.name }}</el-descriptions-item>
          <el-descriptions-item label="分析日期">{{ selectedStock.date }}</el-descriptions-item>
          <el-descriptions-item label="总分">
            <el-tag type="success" size="large">{{ selectedStock.total_score }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="推荐原因">
            {{ selectedStock.recommendation_reason }}
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <el-descriptions title="评分详情" :column="1" border>
          <el-descriptions-item label="基本面评分">
            {{ selectedStock.fundamental_score }} / 30
            <el-progress
              :percentage="formatPercentage(selectedStock.fundamental_score, 30)"
              :color="getScoreColor(selectedStock.fundamental_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="技术面评分">
            {{ selectedStock.technical_score }} / 55
            <el-progress
              :percentage="formatPercentage(selectedStock.technical_score, 55)"
              :color="getScoreColor(selectedStock.technical_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="资金面评分">
            {{ selectedStock.capital_score }} / 15
            <el-progress
              :percentage="formatPercentage(selectedStock.capital_score, 15)"
              :color="getScoreColor(selectedStock.capital_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="新闻评分">
            {{ selectedStock.news_score }} / 15
            <el-progress
              :percentage="formatPercentage(selectedStock.news_score, 15)"
              :color="getScoreColor(selectedStock.news_score)"
            />
          </el-descriptions-item>
          <el-descriptions-item label="市场环境评分">
            {{ selectedStock.market_score }} / 15
            <el-progress
              :percentage="formatPercentage(selectedStock.market_score, 15)"
              :color="getScoreColor(selectedStock.market_score)"
            />
          </el-descriptions-item>
        </el-descriptions>

        <el-divider />

        <el-descriptions title="推荐信息" :column="2" border>
          <!-- <el-descriptions-item label="综合推荐">
            <div style="display: flex; flex-direction: column; gap: 8px;">
              <el-tag 
                :type="getRecommendationType(selectedStock.final_recommendation || selectedStock.recommendation)" 
                size="large"
                effect="dark"
              >
                {{ selectedStock.final_recommendation_cn || selectedStock.recommendation_cn || '持有' }}
              </el-tag>
              <div style="font-size: 12px; color: #909399;">
                综合分数: <strong style="color: #409eff;">{{ (selectedStock.final_score || selectedStock.total_score || 0).toFixed(2) }}</strong>
                <span v-if="selectedStock.final_score !== selectedStock.total_score" style="margin-left: 8px;">
                  (基础: {{ selectedStock.total_score.toFixed(2) }})
                </span>
              </div>
            </div>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getRiskType(selectedStock.risk_level)" size="large">
              {{ selectedStock.risk_level_cn || '中风险' }}
            </el-tag>
          </el-descriptions-item> -->
          <el-descriptions-item label="综合推荐">
            <div style="display: flex; flex-direction: column; gap: 8px;">
              <el-tooltip 
                :content="selectedStock.overvaluation_warning || '综合考虑评分和高估风险的推荐等级'" 
                placement="top"
              >
                <el-tag 
                  :type="getRecommendationType(selectedStock.recommendation)" 
                  size="default"
                  effect="plain"
                >
                  {{ selectedStock.recommendation_cn || '持有' }}
                </el-tag>
              </el-tooltip>
              <div v-if="selectedStock.overvaluation_warning" style="color: #E6A23C; font-size: 12px;">
                {{ selectedStock.overvaluation_warning }}
              </div>
              <div v-if="selectedStock.overvaluation_risk_score > 0" style="font-size: 12px; color: #909399;">
                高估风险评分: {{ selectedStock.overvaluation_risk_score }}分
                <el-tag 
                  :type="selectedStock.overvaluation_risk_level === 'high' ? 'danger' : selectedStock.overvaluation_risk_level === 'medium' ? 'warning' : 'success'" 
                  size="small" 
                  style="margin-left: 8px;"
                >
                  {{ selectedStock.overvaluation_risk_level === 'high' ? '高风险' : selectedStock.overvaluation_risk_level === 'medium' ? '中风险' : '低风险' }}
                </el-tag>
              </div>
            </div>
          </el-descriptions-item>
        </el-descriptions>
        
        <el-divider />

        <!-- AI 分析结论 -->
        <div v-if="selectedStock.ai_analysis">
          <el-descriptions title="AI 分析结论" :column="1" border>
            <el-descriptions-item label="AI 建议">
              <el-tag :type="getAIDecisionType(selectedStock.ai_analysis.decision?.action)" size="large">
                {{ formatAIDecision(selectedStock.ai_analysis.decision?.action) }}
              </el-tag>
            </el-descriptions-item>

            <el-descriptions-item label="分析理由" :span="1">
              <div v-if="selectedStock.ai_analysis.decision?.reasoning" class="reasoning-text" v-html="formatAIReasoning(selectedStock.ai_analysis.decision?.reasoning)"></div>
              <div v-else-if="selectedStock.ai_analysis.summary" class="reasoning-text" v-html="formatAIReasoning(selectedStock.ai_analysis.summary)"></div>
              <div v-else-if="selectedStock.ai_analysis.state && selectedStock.ai_analysis.state.fundamentals_report" class="reasoning-text" v-html="formatAIReasoning(selectedStock.ai_analysis.state.fundamentals_report)"></div>
              <div v-else style="color:#909399">暂无分析理由</div>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
    </el-dialog>

  </div>
</template>

<script setup lang="ts">
/**
 * SmartStockSelectionView 智能选股视图组件
 *
 * 功能说明：
 * 本组件是智能选股功能的核心页面，基于多维度数据分析和AI评分，为用户推荐优质股票。
 *
 * 核心功能：
 * 1. 筛选条件设置：支持日期范围、市场类型、评分范围、推荐类型等条件
 * 2. AI分析配置：可配置AI分析范围、速度、模型等参数
 * 3. 智能推荐生成：调用后端API生成股票推荐列表
 * 4. 结果展示：以表格形式展示推荐结果，包含评分、技术指标等
 * 5. 批量AI分析：支持对推荐结果进行批量AI深度分析
 * 6. 数据导出：支持导出推荐结果到Excel
 * 7. 详情查看：点击股票查看详细信息和AI分析结论
 *
 * 数据流向：
 * 1. 用户设置筛选条件和AI分析参数
 * 2. 点击"生成推荐"调用getStockRecommendations API
 * 3. 后端返回推荐列表，更新recommendations数据
 * 4. 展示推荐结果，支持排序和筛选
 * 5. 可选择股票进行批量AI分析
 *
 * 使用场景：
 * - 日常选股：基于技术指标和基本面筛选优质股票
 * - AI辅助决策：使用AI分析获取投资建议
 * - 批量分析：对多只股票进行批量深度分析
 *
 * 依赖API：
 * - getStockRecommendations: 获取智能推荐列表
 * - analyzeSingleStock: 单只股票AI分析
 * - saveAIAnalysis: 保存AI分析结果
 * - exportStockRecommendations: 导出推荐结果
 */

import { ref, reactive, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { getStockRecommendations } from '@/api/modules/stockData';
import http from '@/api/http';
import { analyzeSingleStock, saveAIAnalysis } from '@/api/modules/aiAnalysis';

const router = useRouter();

/**
 * 获取最近一周的日期范围
 * @returns [startDate, endDate] 格式的日期数组，格式为 YYYY-MM-DD
 */
const getLastWeekDateRange = (): [string, string] => {
  const today = new Date();
  const endDate = new Date(today);
  const startDate = new Date(today);
  
  // 计算最近一周（7天前）
  startDate.setDate(today.getDate() - 7);
  
  // 格式化日期为 YYYY-MM-DD
  const formatDate = (date: Date): string => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };
  
  return [formatDate(startDate), formatDate(endDate)];
};

// 筛选条件（默认参数已放松）
// 注意：dateRange 的初始值在 onMounted 中设置，因为 getLastWeekDateRange 函数定义在后面
const filters = reactive({
  date: '',  // 保留单个日期字段用于向后兼容
  dateRange: null as [string, string] | null,  // 日期范围，默认最近一周（在 onMounted 中初始化）
  marketType: 'A股' as string,
  minScore: 0,
  maxRecommendations: 30,
  recommendationTypes: [] as string[],  // 空数组表示不过滤，包含所有类型
  enableAIAnalysis: false,  // 默认启用AI分析（快速模式）
  aiAnalysisScope: 'top' as 'top' | 'score' | 'all',  // 分析范围：前N只、分数≥X、全部
  aiAnalysisCount: 10,  // 前N只的数量
  aiMinScore: 65,  // 最低分数阈值
  aiAnalysisSpeed: 'fast' as 'fast' | 'normal' | 'deep',  // 分析速度：快速、标准、深度
  timeoutSec: 0,
  saveToDatabase: true,  // 默认保存到数据库
  llmProvider: 'deepseek',  // LLM提供商
  llmModel: '',  // LLM模型
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[],  // 分析师类型
  onlyAI: false,
  minTechnicalPercent: 0,
  minCapitalPercent: 0
});

// 数据
const loading = ref(false);
const recommendations = ref<any[]>([]);
const marketData = ref<any>(null);
const analysisDate = ref('');

const weights = reactive({
  fundamental: 25,
  technical: 40,
  capital: 15,
  news: 10,
  market: 10,
  riskPenaltyMedium: 6,    // 中风险惩罚：从8降低到6，适当放宽
  riskPenaltyHigh: 12,      // 高风险惩罚：从18降低到12，大幅放宽（降低33%）
  aiBoostBuy: 8
});

// 投资风格权重配置
const investmentStyleWeights: Record<string, any> = {
  // 短期（1-7天）：技术面权重高，适合短线交易
  short_term: { 
    fundamental: 15,   // 基本面权重降低
    technical: 50,     // 技术面权重提高（最高）
    capital: 20,       // 资金面权重提高（关注资金流动）
    news: 10,          // 新闻权重保持
    market: 5,         // 市场权重降低
    riskPenaltyMedium: 4,   // 风险惩罚降低（短线更激进）：从6降到4
    riskPenaltyHigh: 8,     // 高风险惩罚：从14降到8，大幅放宽（降低43%）
    aiBoostBuy: 10     // AI增强提高
  },
  // 中期（1-3个月）：平衡配置
  medium_term: { 
    fundamental: 25,   // 基本面权重适中
    technical: 40,     // 技术面权重适中
    capital: 15,       // 资金面权重适中
    news: 10,          // 新闻权重保持
    market: 10,        // 市场权重适中
    riskPenaltyMedium: 6,  // 中风险惩罚：从8降到6
    riskPenaltyHigh: 12,    // 高风险惩罚：从18降到12，大幅放宽（降低33%）
    aiBoostBuy: 8
  },
  // 长期（3个月以上）：基本面权重高，适合长线投资
  long_term: { 
    fundamental: 45,   // 基本面权重提高（最高）
    technical: 25,     // 技术面权重降低
    capital: 10,       // 资金面权重降低
    news: 10,          // 新闻权重保持
    market: 10,        // 市场权重保持
    riskPenaltyMedium: 8,   // 风险惩罚：从12降到8，适当放宽
    riskPenaltyHigh: 16,   // 高风险惩罚：从22降到16，适当放宽（降低27%）
    aiBoostBuy: 6      // AI增强降低
  },
  // 自定义：保持当前权重
  custom: null
};

const investmentStyle = ref<'short_term'|'medium_term'|'long_term'|'custom'>('medium_term');

const weightSettingsDialogVisible = ref(false);

const applyInvestmentStyle = (style: 'short_term'|'medium_term'|'long_term'|'custom') => {
  if (style === 'custom') {
    // 自定义模式，不自动应用权重
    return;
  }
  const styleWeights = investmentStyleWeights[style];
  if (styleWeights) {
    Object.assign(weights, styleWeights);
    applyEnhancement();
  }
};

// 打开权重设置对话框
const openWeightSettingsDialog = () => {
  weightSettingsDialogVisible.value = true;
};

// 保存权重设置
const saveWeightSettings = () => {
  // 归一化权重
  normalizeWeights();
  // 标记为自定义模式
  investmentStyle.value = 'custom';
  weightSettingsDialogVisible.value = false;
  ElMessage.success('权重设置已保存');
};



const totalWeight = computed(() => {
  return Math.round((weights.fundamental + weights.technical + weights.capital + weights.news + weights.market) * 100) / 100;
});

const normalizeWeights = () => {
  const sum = weights.fundamental + weights.technical + weights.capital + weights.news + weights.market;
  if (sum <= 0) return;
  weights.fundamental = Math.round((weights.fundamental / sum) * 100);
  weights.technical = Math.round((weights.technical / sum) * 100);
  weights.capital = Math.round((weights.capital / sum) * 100);
  weights.news = Math.round((weights.news / sum) * 100);
  weights.market = Math.round((weights.market / sum) * 100);
  applyEnhancement();
};

/**
 * 计算最终综合分数
 * 考虑权重、风险惩罚、AI增强等因素
 * 
 * 注意：后端评分满分为：
 * - 基本面：25分
 * - 技术面：40分
 * - 资金面：10分
 * - 新闻：0分（已移除）
 * - 市场：25分
 * 总分：100分
 * 
 * 但前端计算时使用的分母是旧版本的满分，需要保持一致
 */
const computeFinalScore = (item: any): number => {
  // 将各维度分数归一化到0-100分（使用旧版本满分作为分母，保持兼容）
  const f = (item.fundamental_score || 0) / 30 * 100;  // 基本面：30分满分
  const t = (item.technical_score || 0) / 55 * 100;   // 技术面：55分满分（旧版本）
  const c = (item.capital_score || 0) / 15 * 100;      // 资金面：15分满分
  const n = (item.news_score || 0) / 15 * 100;         // 新闻：15分满分（已移除，但保留兼容）
  const m = (item.market_score || 0) / 15 * 100;       // 市场：15分满分（旧版本）
  
  const W = getEffectiveWeights();
  
  // 根据AI分析的数据质量动态调整新闻和社交媒体权重
  let newsWeight = W.news;
  let marketWeight = W.market;
  
  // 检查AI分析结果中的数据质量
  if (item.ai_analysis && item.ai_analysis.state) {
    const dataQuality = item.ai_analysis.state.data_quality || {};
    
    // 如果社交媒体分析师开启但没有获取到有价值的信息，降低其权重
    if (dataQuality.social && !dataQuality.social.has_valuable_info) {
      // 降低市场权重（社交媒体情绪影响市场评分）
      const qualityScore = dataQuality.social.score || 0;
      marketWeight = W.market * Math.max(0.3, qualityScore);  // 最低保留30%权重
      console.debug(`[权重调整] 社交媒体数据质量低，市场权重从 ${W.market}% 调整为 ${marketWeight.toFixed(1)}%`);
    }
    
    // 如果新闻分析师开启但没有获取到有价值的信息，降低其权重
    if (dataQuality.news && !dataQuality.news.has_valuable_info) {
      // 降低新闻权重
      const qualityScore = dataQuality.news.score || 0;
      newsWeight = W.news * Math.max(0.3, qualityScore);  // 最低保留30%权重
      console.debug(`[权重调整] 新闻数据质量低，新闻权重从 ${W.news}% 调整为 ${newsWeight.toFixed(1)}%`);
    }
  }
  
  // 加权计算基础分数（使用调整后的权重）
  let score = (
    f * (W.fundamental / 100) +
    t * (W.technical / 100) +
    c * (W.capital / 100) +
    n * (newsWeight / 100) +
    m * (marketWeight / 100)
  );
  
  // 风险惩罚
  if (item.risk_level === 'high') {
    score -= W.riskPenaltyHigh;
  } else if (item.risk_level === 'medium') {
    score -= W.riskPenaltyMedium;
  }
  
  // AI增强/减弱
  const ai = item.ai_analysis?.decision;
  if (ai && ai.action) {
    const conf = typeof ai.confidence === 'number' ? ai.confidence : 0;
    if (String(ai.action).toLowerCase().includes('buy') || ai.action === '买入') {
      score += W.aiBoostBuy * conf;
    }
    if (String(ai.action).toLowerCase().includes('sell') || ai.action === '卖出') {
      score -= W.aiBoostBuy * conf;
    }
  }
  
  // 限制分数范围
  if (score < 0) score = 0;
  if (score > 100) score = 100;
  
  return Math.round(score * 10) / 10;
};

const getEffectiveWeights = () => {
  return { ...weights };
};

/**
 * 应用权重增强，重新计算综合分数和推荐等级
 * 确保所有推荐项都有综合推荐信息
 */
const applyEnhancement = () => {
  recommendations.value = recommendations.value.map(item => {
    // 计算最终分数（考虑权重、风险惩罚、AI增强）
    const final = computeFinalScore(item);
    
    // 根据最终分数和风险等级确定推荐等级（与后端算法保持一致）
    const rec = getFinalRecommendation(final, item.risk_level || 'medium');
    
    return { 
      ...item, 
      final_score: final, 
      final_recommendation: rec.value, 
      final_recommendation_cn: rec.cn 
    };
  });
};

/**
 * 根据最终分数和风险等级确定推荐等级
 * 与后端算法保持一致：根据总分和风险等级综合判定
 * 
 * @param score 最终分数（考虑权重、风险惩罚、AI增强后的分数）
 * @param risk 风险等级 (low, medium, high)
 * @returns 推荐等级对象 {value, cn}
 */
const getFinalRecommendation = (score: number, risk: string) => {
  let value = 'hold';
  let cn = '持有';
  
  // 与后端算法保持一致：根据总分和风险等级综合判定
  // 后端标准：总分 >= 60 且 风险=低风险 → 强烈买入
  //           总分 >= 50 且 风险∈[低风险,中风险] → 买入
  //           总分 >= 30 → 持有
  //           总分 >= 15 → 卖出
  //           总分 < 15 → 强烈卖出
  
  if (score >= 60 && risk === 'low') {
    value = 'strong_buy';
    cn = '强烈买入';
  } else if (score >= 50 && (risk === 'low' || risk === 'medium')) {
    value = 'buy';
    cn = '买入';
  } else if (score >= 30) {
    value = 'hold';
    cn = '持有';
  } else if (score >= 15) {
    value = 'sell';
    cn = '卖出';
  } else {
    value = 'strong_sell';
    cn = '强烈卖出';
  }
  
  // 高风险股票降级处理：适当放宽，不再过于严厉
  // 高风险股票如果分数足够高（>=75），仍可以买入；只有分数较低时才降级
  if (risk === 'high') {
    if (value === 'strong_buy') {
      // 如果分数很高（>=80），高风险股票仍可以强烈买入
      if (score >= 80) {
        value = 'strong_buy';
        cn = '强烈买入';
      } else {
        value = 'buy';
        cn = '买入';
      }
    } else if (value === 'buy' && score < 65) {
      // 只有分数较低（<65）时才降级为持有
      value = 'hold';
      cn = '持有';
    }
    // 如果分数 >= 65，高风险股票仍可以买入，不再强制降级
  }
  
  return { value, cn };
};

// 详情对话框
const detailDialogVisible = ref(false);
const selectedStock = ref<any>(null);

// 筛选和搜索
const searchText = ref('');
const filterRecommendation = ref('');
const filterRiskLevel = ref('');

// 历史记录对话框
const historyDialogVisible = ref(false);
const historyData = ref<any[]>([]);
const historyLoading = ref(false);

// 生成推荐
const generateRecommendations = async () => {
  loading.value = true;
  try {
    // 确定使用的日期：优先使用日期范围的结束日期，否则使用单个日期
    // 注意：后端只支持单个日期，不支持日期范围查询
    // 如果指定的日期是周末或节假日（非交易日），数据库可能没有数据
    // 因此，如果用户选择了日期范围，我们使用结束日期，但建议用户选择交易日
    let analysisDate = filters.date;
    if (filters.dateRange && filters.dateRange.length === 2) {
      analysisDate = filters.dateRange[1];  // 使用结束日期
    }
    
    // 如果没有指定日期，不传递date参数，让后端自动使用最新日期
    const response = await getStockRecommendations({
      filters: {
        date: analysisDate || undefined,  // 如果为空，后端会自动使用最新日期
        marketType: filters.marketType || undefined
        // 注意：后端目前不支持日期范围查询（dateStart/dateEnd）
        // 如果需要支持日期范围，需要修改后端 _get_stocks_data 方法
      },
      minScore: filters.minScore,
      maxRecommendations: filters.maxRecommendations,
      recommendationTypes: filters.recommendationTypes,
      enableAIAnalysis: filters.enableAIAnalysis,
      saveToDatabase: filters.saveToDatabase,
      // AI分析配置
      llmProvider: filters.llmProvider,
      llmModel: filters.llmModel,
      analysts: filters.analysts,
      researchDepth: filters.aiAnalysisSpeed === 'fast' ? 1 : (filters.aiAnalysisSpeed === 'normal' ? 2 : 3),
      aiAnalysisScope: filters.aiAnalysisScope,
      aiAnalysisCount: filters.aiAnalysisCount,
      aiMinScore: filters.aiMinScore,
      timeoutSec: filters.timeoutSec || 0
    });

    // http.ts的响应拦截器已经返回了response.data，所以这里直接访问response
    if (response && response.status === 'success') {
      const data = response?.data;
      const rawRecommendations = Array.isArray(data?.recommendations) ? data.recommendations : [];
      
      // 确保所有推荐项都有必要的字段
      recommendations.value = rawRecommendations.map((item: any) => ({
        ...item,
        // 确保风险等级存在，默认为中风险
        risk_level: item.risk_level || 'medium',
        risk_level_cn: item.risk_level_cn || (item.risk_level === 'low' ? '低风险' : item.risk_level === 'high' ? '高风险' : '中风险'),
        // 确保推荐等级存在
        recommendation: item.recommendation || 'hold',
        recommendation_cn: item.recommendation_cn || '持有',
        // 确保各维度分数存在
        fundamental_score: item.fundamental_score || 0,
        technical_score: item.technical_score || 0,
        capital_score: item.capital_score || 0,
        news_score: item.news_score || 0,
        market_score: item.market_score || 0,
        total_score: item.total_score || 0
      }));
      
      marketData.value = data?.market_data ?? null;
      analysisDate.value = data?.analysis_date ?? '';
      
      // 应用权重增强，计算综合分数和推荐等级
      applyEnhancement();
      
      // 检查实际使用的交易日是否与请求的日期不同
      const requestedDate = filters.dateRange && filters.dateRange.length === 2 
        ? filters.dateRange[1] 
        : filters.date;
      const actualDate = analysisDate.value;
      
      if (requestedDate && actualDate && requestedDate !== actualDate) {
        ElMessage({
          message: `成功生成 ${recommendations.value.length} 条推荐。注意：请求日期 ${requestedDate} 是周末或节假日（非交易日），系统已自动使用最近交易日 ${actualDate} 的数据。`,
          type: 'success',
          duration: 6000,
          showClose: true
        });
      } else {
        ElMessage.success(`成功生成 ${recommendations.value.length} 条推荐`);
      }
    } else {
      const errorMsg = response?.message || '生成推荐失败';
      console.error('推荐生成失败:', response);
      
      // 如果是"未找到股票数据"错误，提供更详细的提示
      if (errorMsg.includes('未找到股票数据')) {
        const dateInfo = filters.dateRange && filters.dateRange.length === 2 
          ? `选择的日期范围：${filters.dateRange[0]} 至 ${filters.dateRange[1]}（系统使用结束日期 ${filters.dateRange[1]}）`
          : filters.date 
            ? `选择的日期：${filters.date}`
            : '未指定日期';
        
        ElMessage({
          message: `未找到股票数据。${dateInfo}。可能原因：1) 选择的日期是周末或节假日（非交易日）；2) 数据库中没有该日期的数据。建议：清空日期选择，让系统自动使用最新交易日。`,
          type: 'error',
          duration: 8000,
          showClose: true
        });
      } else {
        ElMessage.error(errorMsg);
      }
    }
  } catch (error: any) {
    console.error('生成推荐异常:', error);
    const errorMsg = error.response?.data?.message || error.message || '生成推荐失败，请检查网络连接';
    ElMessage.error(errorMsg);
  } finally {
    loading.value = false;
  }
};

/**
 * 日期范围变化处理
 * 当用户选择日期范围时，使用结束日期作为分析日期（向后兼容）
 */
const onDateRangeChange = (value: [string, string] | null | string) => {
  // 确保 value 是正确的格式
  if (value === null || value === undefined) {
    filters.dateRange = null;
    filters.date = '';
    return;
  }
  
  // 如果是字符串，说明格式错误，重置为 null
  if (typeof value === 'string') {
    console.warn('日期范围选择器返回了字符串而不是数组，重置为 null');
    filters.dateRange = null;
    filters.date = '';
    return;
  }
  
  // 确保是数组且长度为 2
  if (Array.isArray(value) && value.length === 2) {
    // 确保两个元素都是字符串
    if (typeof value[0] === 'string' && typeof value[1] === 'string') {
      filters.dateRange = [value[0], value[1]];
      // 使用结束日期作为分析日期（向后兼容后端API）
      filters.date = value[1];
    } else {
      console.warn('日期范围数组元素不是字符串，重置为 null');
      filters.dateRange = null;
      filters.date = '';
    }
  } else {
    filters.dateRange = null;
    filters.date = '';
  }
};

// 重置筛选条件
const resetFilters = () => {
  filters.date = '';
  filters.dateRange = getLastWeekDateRange();  // 重置为最近一周
  filters.marketType = 'A股';
  filters.minScore = 0; 
  filters.maxRecommendations = 30;
  filters.recommendationTypes = [];  // 空数组表示不过滤
  filters.enableAIAnalysis = false;
  filters.aiAnalysisScope = 'top';
  filters.aiAnalysisCount = 10;
  filters.aiMinScore = 0;
  filters.aiAnalysisSpeed = 'fast';
  filters.saveToDatabase = true;
  filters.onlyAI = false;
  recommendations.value = [];
  marketData.value = null;
};

// 查看详情
const viewDetails = (row: any) => {
  selectedStock.value = row;
  detailDialogVisible.value = true;
};

// 查看股票详情
const viewStockDetail = (code: string, name: string) => {
  router.push({
    path: `/stock-data/detail/${code}`,
    query: {
      name: name
    }
  });
};

// 查看股票分析
const goToAIAnalysis = (code: string, name: string) => {
  router.push({
    path: '/ai-analysis',
    query: {
      code: code,
      name: name
    }
  });
};

// 查看股票分析
const viewStock = (code: string, name: string) => {
  router.push({
    path: '/ai-analysis',
    query: { code, name }
  });
};



// 获取评分颜色
// 格式化百分比，保留两位小数，避免精度问题
const formatPercentage = (value: number, max: number): number => {
  if (max === 0) return 0;
  const percentage = (value / max) * 100;
  // 保留两位小数，避免浮点数精度问题
  return Math.round(percentage * 100) / 100;
};

const getScoreColor = (score: number): string => {
  if (score >= 80) return '#67c23a';
  if (score >= 60) return '#409eff';
  if (score >= 40) return '#e6a23c';
  return '#f56c6c';
};

// 获取推荐类型
const getRecommendationType = (recommendation: string): string => {
  const typeMap: Record<string, string> = {
    strong_buy: 'success',
    buy: 'success',
    hold: 'info',
    sell: 'warning',
    strong_sell: 'danger'
  };
  return typeMap[recommendation] || 'info';
};

// 获取风险类型
const getRiskType = (riskLevel: string): string => {
  const typeMap: Record<string, string> = {
    low: 'success',
    medium: 'warning',
    high: 'danger'
  };
  return typeMap[riskLevel] || 'info';
};

// 检查是否有AI分析结果
const hasAIAnalysis = computed(() => {
  return recommendations.value.some(item => item.ai_analysis && item.ai_analysis.decision);
});

// 格式化AI决策
const formatAIDecision = (action: string): string => {
  const actionMap: Record<string, string> = {
    '买入': '买入',
    '卖出': '卖出',
    '持有': '持有',
    'BUY': '买入',
    'SELL': '卖出',
    'HOLD': '持有',
    'buy': '买入',
    'sell': '卖出',
    'hold': '持有'
  };
  return actionMap[action] || action || '持有';
};

// 获取AI决策类型
const getAIDecisionType = (action: string): string => {
  const actionStr = formatAIDecision(action);
  if (actionStr === '买入') return 'success';
  if (actionStr === '卖出') return 'danger';
  return 'info';
};

// 格式化 AI 分析理由（简单处理换行显示）
const formatAIReasoning = (text: any): string => {
  if (!text) return '';
  if (typeof text === 'object') {
    // 如果是对象尝试取常见字段
    if (text.content) return ('' + text.content).replace(/\n/g, '<br/>');
    if (text.raw) return ('' + text.raw).replace(/\n/g, '<br/>');
    return JSON.stringify(text).replace(/\n/g, '<br/>');
  }
  // 转义基本的 HTML 再将换行替换为 <br/>
  const escaped = String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  return escaped.replace(/\n/g, '<br/>');
};

// 过滤后的推荐列表
const filteredRecommendations = computed(() => {
  let filtered = [...recommendations.value];
  
  // 搜索过滤
  if (searchText.value) {
    const search = searchText.value.toLowerCase();
    filtered = filtered.filter(item => 
      item.code.toLowerCase().includes(search) || 
      item.name.toLowerCase().includes(search)
    );
  }
  
  // 推荐类型过滤
  if (filterRecommendation.value) {
    filtered = filtered.filter(item => item.recommendation === filterRecommendation.value);
  }
  
  // 风险等级过滤
  if (filterRiskLevel.value) {
    filtered = filtered.filter(item => item.risk_level === filterRiskLevel.value);
  }
  if (filters.onlyAI) {
    filtered = filtered.filter(item => item.ai_analysis && item.ai_analysis.decision);
  }
  
  return filtered;
});

const selectedStocks = ref<any[]>([]);

// AI分析设置对话框
const aiAnalysisDialogVisible = ref(false);
const aiAnalysisSettings = reactive({
  aiAnalysisScope: 'top' as 'top' | 'score' | 'all',
  aiAnalysisCount: 10,
  aiMinScore: 65,
  aiAnalysisSpeed: 'fast' as 'fast' | 'normal' | 'deep',
  timeoutSec: 0,
  llmProvider: 'deepseek',
  llmModel: '',
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[]
});

const handleSelectionChange = (rows: any[]) => {
  selectedStocks.value = rows;
};

// 批量AI分析
const batchDialogVisible = ref(false);
const batchForm = reactive({
  market_type: 'A股',
  llm_provider: 'deepseek',
  llm_model: '',
  research_depth: 2,
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[]
});
const batchAnalysisLoading = ref(false);
const batchResults = ref<any[]>([]);
const batchProgress = ref({ current: 0, total: 0 });
const batchSuccessCount = ref(0);
const batchErrorCount = ref(0);

const openBatchDialog = () => {
  batchDialogVisible.value = true;
  batchResults.value = [];
  batchProgress.value = { current: 0, total: selectedStocks.value.length };
  batchSuccessCount.value = 0;
  batchErrorCount.value = 0;
};

const startBatchAnalysis = async () => {
  if (selectedStocks.value.length === 0) {
    ElMessage.warning('请先选择股票');
    return;
  }
  batchAnalysisLoading.value = true;
  batchResults.value = [];
  batchProgress.value = { current: 0, total: selectedStocks.value.length };
  batchSuccessCount.value = 0;
  batchErrorCount.value = 0;
  
  for (const item of selectedStocks.value) {
    // 先标记为分析中，列表显示"分析中..."
    try {
      item.ai_analysis = {}; 
      const baseIdx = recommendations.value.findIndex(r => r.code === item.code);
      if (baseIdx !== -1) {
        recommendations.value[baseIdx].ai_analysis = item.ai_analysis;
      }
    } catch {}
    
    batchProgress.value.current += 1;
    
    try {
      const params: any = {
        code: item.code,
        name: item.name,
        market_type: batchForm.market_type,
        llm_provider: batchForm.llm_provider,
        llm_model: batchForm.llm_model || undefined,
        research_depth: String(batchForm.research_depth),
        analysts: batchForm.analysts.join(',')
      };
      
      const res: any = await analyzeSingleStock(params);
      
      if (res && res.status === 'success') {
        batchSuccessCount.value += 1;
        const decision = res.decision || {};
        batchResults.value.push({
          code: item.code,
          name: item.name,
          decision,
          status: 'success',
          message: ''
        });
        
        // 将分析结果写入列表与详情使用的数据源
        try {
          item.ai_analysis = res;
          const baseIdx2 = recommendations.value.findIndex(r => r.code === item.code);
          if (baseIdx2 !== -1) {
            recommendations.value[baseIdx2].ai_analysis = res;
          }
        } catch {}
        
        // 保存分析结果到数据库
        const saveBody: any = {
          code: item.code,
          name: item.name,
          date: res?.date || new Date().toISOString().slice(0, 10),
          market_type: batchForm.market_type,
          llm_provider: batchForm.llm_provider,
          llm_model: batchForm.llm_model || undefined,
          research_depth: batchForm.research_depth,
          analysts: batchForm.analysts,
          result: res
        };
        saveAIAnalysis(saveBody).catch(() => {});
      } else {
        batchErrorCount.value += 1;
        batchResults.value.push({
          code: item.code,
          name: item.name,
          status: 'error',
          message: res?.message || '分析失败'
        });
      }
    } catch (e: any) {
      batchErrorCount.value += 1;
      batchResults.value.push({
        code: item.code,
        name: item.name,
        status: 'error',
        message: e?.message || '分析异常'
      });
    }
  }
  
  batchAnalysisLoading.value = false;
  ElMessage.success('批量分析已完成');
};

// 批量分析专用的AI决策格式化函数（与现有的formatAIDecision不同，用于批量分析对话框）
const formatAIDecisionForBatch = (action: string) => {
  const actionMap: Record<string, string> = {
    'strong_buy': '强烈买入',
    'buy': '买入',
    'hold': '持有',
    'sell': '卖出',
    'strong_sell': '强烈卖出'
  };
  return actionMap[action] || action;
};

const getAIDecisionTypeForBatch = (action: string) => {
  const typeMap: Record<string, string> = {
    'strong_buy': 'success',
    'buy': 'success',
    'hold': 'info',
    'sell': 'warning',
    'strong_sell': 'danger'
  };
  return typeMap[action] || 'info';
};

const clearSelection = () => {
  selectedStocks.value = [];
};

const openAIAnalysisDialog = () => {
  // 打开对话框前，将当前设置同步到对话框表单
  aiAnalysisSettings.aiAnalysisScope = filters.aiAnalysisScope;
  aiAnalysisSettings.aiAnalysisCount = filters.aiAnalysisCount;
  aiAnalysisSettings.aiMinScore = filters.aiMinScore;
  aiAnalysisSettings.aiAnalysisSpeed = filters.aiAnalysisSpeed;
  aiAnalysisSettings.timeoutSec = filters.timeoutSec;
  aiAnalysisSettings.llmProvider = filters.llmProvider;
  aiAnalysisSettings.llmModel = filters.llmModel;
  aiAnalysisSettings.analysts = [...filters.analysts];
  aiAnalysisDialogVisible.value = true;
};

const saveAIAnalysisSettings = () => {
  // 保存设置到主过滤器
  filters.aiAnalysisScope = aiAnalysisSettings.aiAnalysisScope;
  filters.aiAnalysisCount = aiAnalysisSettings.aiAnalysisCount;
  filters.aiMinScore = aiAnalysisSettings.aiMinScore;
  filters.aiAnalysisSpeed = aiAnalysisSettings.aiAnalysisSpeed;
  filters.timeoutSec = aiAnalysisSettings.timeoutSec;
  filters.llmProvider = aiAnalysisSettings.llmProvider;
  filters.llmModel = aiAnalysisSettings.llmModel;
  filters.analysts = [...aiAnalysisSettings.analysts];
  
  // 关闭对话框
  aiAnalysisDialogVisible.value = false;
};

// 统计信息
const averageScore = computed(() => {
  if (recommendations.value.length === 0) return 0;
  const sum = recommendations.value.reduce((acc, item) => acc + (item.total_score ?? 0), 0);
  return sum / recommendations.value.length;
});

// 平均综合分数（考虑权重调整后的分数）
const averageFinalScore = computed(() => {
  if (recommendations.value.length === 0) return 0;
  const sum = recommendations.value.reduce((acc, item) => acc + (item.final_score ?? item.total_score ?? 0), 0);
  return sum / recommendations.value.length;
});

const recommendationStats = computed(() => {
  const stats = {
    strong_buy: 0,
    buy: 0,
    hold: 0,
    sell: 0,
    strong_sell: 0
  };
  recommendations.value.forEach(item => {
    // 使用综合推荐（考虑权重调整后的推荐）进行统计
    const rec = item.final_recommendation || item.recommendation;
    if (rec && stats.hasOwnProperty(rec)) {
      stats[rec as keyof typeof stats]++;
    }
  });
  return stats;
});

// 导出到Excel
const exportToExcel = () => {
  if (!recommendations.value.length) {
    ElMessage.warning('没有可导出的数据');
    return;
  }
  
  try {
    // 构建导出数据
    const exportData = recommendations.value.map(item => ({
      '股票代码': item.code,
      '股票名称': item.name,
      '分析日期': item.date || analysisDate.value,
      '综合分': (item.final_score ?? 0).toFixed(2),
      '综合推荐': item.final_recommendation_cn || '',
      '总分': item.total_score.toFixed(2),
      '基本面评分': item.fundamental_score.toFixed(2),
      '技术面评分': item.technical_score.toFixed(2),
      '资金面评分': item.capital_score.toFixed(2),
      '新闻评分': item.news_score.toFixed(2),
      '市场评分': item.market_score.toFixed(2),
      '推荐等级': item.recommendation_cn,
      '风险等级': item.risk_level_cn,
      '推荐原因': item.recommendation_reason || ''
    }));
    
    // 转换为CSV格式（Excel可以打开CSV）
    const headers = Object.keys(exportData[0]);
    const csvContent = [
      headers.join(','),
      ...exportData.map(row => 
        headers.map(header => {
          const value = row[header as keyof typeof row];
          // 处理包含逗号的值
          return typeof value === 'string' && value.includes(',') 
            ? `"${value}"` 
            : value;
        }).join(',')
      )
    ].join('\n');
    
    // 添加BOM以支持中文
    const BOM = '\uFEFF';
    const blob = new Blob([BOM + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `股票推荐_${analysisDate.value || new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    URL.revokeObjectURL(url);
    
    ElMessage.success('导出成功');
  } catch (error) {
    console.error('导出失败:', error);
    ElMessage.error('导出失败，请重试');
  }
};

// 导出到CSV
const exportToCsv = () => {
  exportToExcel(); // 使用相同的逻辑
};

// 查看历史记录
const viewHistory = async () => {
  historyLoading.value = true;
  try {
    // 调用历史记录API
    const response = await http.get('/api/stock/recommendation/history', {
      params: {
        date: analysisDate.value || undefined,
        limit: 100
      }
    });
    
    if (response && response.status === 'success') {
      const raw = response?.data?.recommendations;
      historyData.value = Array.isArray(raw) ? raw : [];
    } else {
      ElMessage.warning('暂无历史记录');
      historyData.value = [];
    }
  } catch (error: any) {
    console.error('获取历史记录失败:', error);
    ElMessage.error('获取历史记录失败');
    historyData.value = [];
  } finally {
    historyLoading.value = false;
  }
};

// 格式化市场情绪
const formatSentiment = (sentiment: number): string => {
  if (sentiment > 0.3) return '非常乐观';
  if (sentiment > 0.1) return '乐观';
  if (sentiment > -0.1) return '中性';
  if (sentiment > -0.3) return '悲观';
  return '非常悲观';
};

// 获取市场情绪类型
const getSentimentType = (sentiment: number): string => {
  if (sentiment > 0.1) return 'success';
  if (sentiment < -0.1) return 'danger';
  return 'info';
};

// 格式化市场趋势
const formatTrend = (trend: string): string => {
  const trendMap: Record<string, string> = {
    bull: '牛市',
    bear: '熊市',
    neutral: '震荡'
  };
  return trendMap[trend] || '未知';
};

// 获取市场趋势类型
const getTrendType = (trend: string): string => {
  const typeMap: Record<string, string> = {
    bull: 'success',
    bear: 'danger',
    neutral: 'info'
  };
  return typeMap[trend] || 'info';
};

// 组件挂载时初始化
onMounted(() => {
  // 初始化日期范围（默认最近一周）
  if (!filters.dateRange) {
    filters.dateRange = getLastWeekDateRange();
  }
  // 设置分析日期为结束日期
  if (filters.dateRange && filters.dateRange.length === 2) {
    filters.date = filters.dateRange[1];
  }
  
  // 应用默认投资风格（中期）
  applyInvestmentStyle('medium_term');
});

watch(() => [weights.fundamental, weights.technical, weights.capital, weights.news, weights.market, weights.riskPenaltyMedium, weights.riskPenaltyHigh, weights.aiBoostBuy], () => {
  if (recommendations.value.length) applyEnhancement();
});
</script>

<style scoped>
.smart-stock-selection-view {
  padding: 20px;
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
  color: #fff;
}

.banner-icon {
  font-size: 2.5rem;
}

.banner-subtitle {
  font-size: 1.2rem;
  margin: 0;
  opacity: 0.9;
}

.filter-card {
  margin-bottom: 20px;
}

.market-card {
  margin-bottom: 20px;
}

.result-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-count {
  color: #666;
  font-size: 14px;
}

:deep(.el-table) {
  font-size: 14px;
}

:deep(.el-progress-bar__outer) {
  background-color: #f0f0f0;
}

.header-actions {
  display: flex;
  align-items: center;
}

.statistics-section {
  margin-bottom: 16px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 4px;
}

.filter-bar {
  margin-bottom: 16px;
  display: flex;
  align-items: center;
}
.batch-actions {
  display: flex;
  gap: 10px;
  margin-left: auto;
  align-items: center;
}

.reason-text {
  color: #606266;
  font-size: 12px;
  cursor: help;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}
</style>
