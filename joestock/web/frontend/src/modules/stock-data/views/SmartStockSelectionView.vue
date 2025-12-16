<template>
  <div class="smart-stock-selection-view">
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
            v-model="filters.date"
            type="date"
            placeholder="选择日期（默认最新）"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 200px"
          />
        </el-form-item>
        <el-form-item label="市场类型">
          <el-select v-model="filters.marketType" placeholder="选择市场">
            <el-option label="全部" value="" />
            <el-option label="A股" value="A股" />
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
            <el-option label="强烈买入" value="strong_buy" />
            <el-option label="买入" value="buy" />
            <el-option label="持有" value="hold" />
            <el-option label="卖出" value="sell" />
            <el-option label="强烈卖出" value="strong_sell" />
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

    <el-card shadow="hover" class="filter-card">
      <template #header>
        <div class="card-header">
          <span><i class="fa fa-sliders"></i> 评分权重</span>
          <div class="header-actions">
            <el-select v-model="weightTemplate" size="small" style="width: 160px; margin-right: 8px">
              <el-option label="平衡" value="balanced" />
              <el-option label="进取" value="aggressive" />
              <el-option label="稳健" value="conservative" />
              <el-option label="自定义" value="custom" />
            </el-select>
            <el-button size="small" @click="normalizeWeights">归一化权重到100%</el-button>
            <el-button size="small" type="text" style="margin-left:8px" @click="weightsHelpVisible = true">
              <i class="fa fa-question-circle"></i>
            </el-button>
          </div>
        </div>
      </template>
      <el-row :gutter="16">
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="基本面">
            <el-slider v-model="weights.fundamental" :min="0" :max="100" :step="1" show-input />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="技术面">
            <el-slider v-model="weights.technical" :min="0" :max="100" :step="1" show-input />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="资金面">
            <el-slider v-model="weights.capital" :min="0" :max="100" :step="1" show-input />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="新闻">
            <el-slider v-model="weights.news" :min="0" :max="100" :step="1" show-input />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="市场">
            <el-slider v-model="weights.market" :min="0" :max="100" :step="1" show-input />
          </el-form-item>
        </el-col>
      </el-row>
      <el-row :gutter="16" style="margin-top: 8px">
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="风险惩罚(中)">
            <el-input-number v-model="weights.riskPenaltyMedium" :min="0" :max="50" :step="1" />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="风险惩罚(高)">
            <el-input-number v-model="weights.riskPenaltyHigh" :min="0" :max="50" :step="1" />
          </el-form-item>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <el-form-item label="AI加成(买入)">
            <el-input-number v-model="weights.aiBoostBuy" :min="-50" :max="50" :step="1" />
          </el-form-item>
        </el-col>
      </el-row>
      <div style="margin-top:8px;color:#666">权重合计：{{ totalWeight }}%</div>
    </el-card>

    <el-dialog v-model="weightsHelpVisible" title="评分权重说明" width="720px" :append-to-body="true">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="基本面">
          用于衡量公司长期价值与稳健性；长期策略建议提高该权重。
        </el-descriptions-item>
        <el-descriptions-item label="技术面">
          反映价格趋势与形态强度；短期与中期策略适当提高该权重。
        </el-descriptions-item>
        <el-descriptions-item label="资金面">
          体现成交量与资金活跃度；短期策略提高该权重，结合最低资金阈值过滤。
        </el-descriptions-item>
        <el-descriptions-item label="新闻">
          近期信息影响；作为辅助维度，避免过度依赖。
        </el-descriptions-item>
        <el-descriptions-item label="市场">
          大盘/行业环境评分；在熊市可适当提高以增强稳健性。
        </el-descriptions-item>
        <el-descriptions-item label="风险惩罚">
          中风险/高风险扣分，提升组合稳健性；长期策略建议提高。
        </el-descriptions-item>
        <el-descriptions-item label="AI加成">
          对 AI “买入/卖出”建议按置信度加/减分；建议控制在 5–10。
        </el-descriptions-item>
      </el-descriptions>
      <el-divider />
      <div style="color:#666; line-height:1.8">
        使用方法：
        <br />1）选择策略周期（短期/中期/长期），系统自动应用对应模板与最低阈值；
        <br />2）需要自定义时选择“自定义”，调整滑块并点击“归一化权重到100%”；
        <br />3）结合“最低技术/资金百分比”和“最低综合分”过滤，提升推荐质量。
      </div>
      <template #footer>
        <el-button @click="weightsHelpVisible = false">关闭</el-button>
      </template>
    </el-dialog>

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
            <el-statistic title="平均评分" :value="averageScore.toFixed(1)">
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
          <el-option label="强烈买入" value="strong_buy" />
          <el-option label="买入" value="buy" />
          <el-option label="持有" value="hold" />
        </el-select>
        <el-select
          v-model="filters.strategyHorizon"
          placeholder="策略周期"
          clearable
          style="width: 140px; margin-left: 12px"
        >
          <el-option label="短期" value="short" />
          <el-option label="中期" value="mid" />
          <el-option label="长期" value="long" />
        </el-select>
        <el-select
          v-model="filterRiskLevel"
          placeholder="筛选风险等级"
          clearable
          style="width: 150px"
        >
          <el-option label="低风险" value="low" />
          <el-option label="中风险" value="medium" />
          <el-option label="高风险" value="high" />
        </el-select>
        <el-switch v-model="filters.onlyAI" active-text="仅显示有AI建议" style="margin-left: 12px" />
        <el-switch v-model="filters.autoAdjustWeights" active-text="自动调权" style="margin-left: 12px" />
        <el-button type="text" style="margin-left: 8px" @click="applyRelaxedFilters">
          <i class="fa fa-magic"></i> 一键放宽
        </el-button>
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
        <el-table-column prop="final_score" label="综合分" width="110" sortable>
          <template #default="{ row }">
            <el-progress
              :percentage="row.final_score"
              :color="getScoreColor(row.final_score)"
              :stroke-width="20"
              :format="() => (row.final_score ?? 0).toFixed(1)"
            />
          </template>
        </el-table-column>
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
        <el-table-column prop="recommendation_cn" label="推荐" width="120">
          <template #default="{ row }">
            <el-tag :type="getRecommendationType(row.recommendation)" size="large">
              {{ row.recommendation_cn }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="final_recommendation_cn" label="综合推荐" width="120">
          <template #default="{ row }">
            <el-tag :type="getRecommendationType(row.final_recommendation)" size="large">
              {{ row.final_recommendation_cn || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="risk_level_cn" label="风险" width="100">
          <template #default="{ row }">
            <el-tag :type="getRiskType(row.risk_level)" size="small">
              {{ row.risk_level_cn }}
            </el-tag>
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

    <el-dialog
v-model="batchDialogVisible" title="批量AI分析" width="720px" :modal-append-to-body="true"
      :append-to-body="true">
      <el-form label-width="100px">
        <el-form-item label="市场类型">
          <el-select v-model="batchForm.market_type" style="width: 200px">
            <el-option label="A股" value="A股" />
            <el-option label="港股" value="港股" />
            <el-option label="美股" value="美股" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM提供商">
          <el-select v-model="batchForm.llm_provider" style="width: 220px">
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="DashScope" value="dashscope" />
            <el-option label="OpenAI" value="openai" />
            <el-option label="Google" value="google" />
            <el-option label="Anthropic" value="anthropic" />
          </el-select>
        </el-form-item>
        <el-form-item label="LLM模型">
          <el-input v-model="batchForm.llm_model" placeholder="留空使用默认模型" style="width: 300px" />
        </el-form-item>
        <el-form-item label="研究深度">
          <el-select v-model="batchForm.research_depth" style="width: 220px">
            <el-option :value="1" label="快速 (1级)" />
            <el-option :value="2" label="标准 (2级)" />
            <el-option :value="3" label="深度 (3级)" />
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
        <el-form-item label="辩论分析">
          <el-switch v-model="batchForm.enable_debate" active-text="开启" inactive-text="关闭" />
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
              <el-tag v-if="row.decision?.action" :type="getAIDecisionType(row.decision.action) as any" size="small">
                {{ formatAIDecision(row.decision.action) }}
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
            <el-option label="DeepSeek" value="deepseek" />
            <el-option label="DashScope" value="dashscope" />
            <el-option label="OpenAI" value="openai" />
            <el-option label="Google" value="google" />
            <el-option label="Anthropic" value="anthropic" />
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
        <el-form-item label="辩论分析">
          <el-switch v-model="aiAnalysisSettings.enableDebate" active-text="开启" inactive-text="关闭" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="aiAnalysisDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="saveAIAnalysisSettings">保存设置</el-button>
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
          <el-descriptions-item label="推荐等级">
            <el-tag :type="getRecommendationType(selectedStock.recommendation)" size="large">
              {{ selectedStock.recommendation_cn }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="getRiskType(selectedStock.risk_level)" size="large">
              {{ selectedStock.risk_level_cn }}
            </el-tag>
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
            <el-descriptions-item label="置信度">
              <span>{{ Math.round((selectedStock.ai_analysis.decision?.confidence || 0) * 100) }}%</span>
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
import { ref, reactive, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { getStockRecommendations } from '@/api/modules/stockData';
import http from '@/api/http';
import { analyzeSingleStock, saveAIAnalysis } from '@/api/modules/aiAnalysis';

const router = useRouter();

// 缓存键名
const CACHE_KEY = 'smart_stock_selection_cache';

// 筛选条件（默认参数已放松）
const filters = reactive({
  date: '',
  marketType: 'A股',
  minScore: 0,
  maxRecommendations: 100,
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
  enableDebate: false,  // 辩论分析开关
  autoAdjustWeights: true,
  finalMinScore: 0,
  onlyAI: false,
  minTechnicalPercent: 0,
  minCapitalPercent: 0,
  strategyHorizon: 'mid' as 'short' | 'mid' | 'long'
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
  riskPenaltyMedium: 8,
  riskPenaltyHigh: 18,
  aiBoostBuy: 8
});

const weightTemplates: Record<string, any> = {
  balanced: { fundamental: 25, technical: 40, capital: 15, news: 10, market: 10, riskPenaltyMedium: 8, riskPenaltyHigh: 18, aiBoostBuy: 8 },
  aggressive: { fundamental: 20, technical: 50, capital: 20, news: 5, market: 5, riskPenaltyMedium: 6, riskPenaltyHigh: 14, aiBoostBuy: 10 },
  conservative: { fundamental: 40, technical: 30, capital: 10, news: 10, market: 10, riskPenaltyMedium: 12, riskPenaltyHigh: 22, aiBoostBuy: 6 }
};
const weightTemplate = ref<'balanced'|'aggressive'|'conservative'|'custom'>('balanced');
const weightsHelpVisible = ref(false);

const applyWeightTemplate = (name: 'balanced'|'aggressive'|'conservative'|'custom') => {
  if (name === 'custom') return;
  const tpl = weightTemplates[name];
  Object.assign(weights, tpl);
  applyEnhancement();
};

watch(weightTemplate, (val) => applyWeightTemplate(val));

const applyHorizon = (h: 'short'|'mid'|'long') => {
  if (h === 'short') {
    weightTemplate.value = 'aggressive';
    filters.minTechnicalPercent = 60;
    filters.minCapitalPercent = 50;
  } else if (h === 'mid') {
    weightTemplate.value = 'balanced';
    filters.minTechnicalPercent = 50;
    filters.minCapitalPercent = 40;
  } else {
    weightTemplate.value = 'conservative';
    filters.minTechnicalPercent = 40;
    filters.minCapitalPercent = 30;
  }
  applyEnhancement();
};

watch(() => filters.strategyHorizon, (val) => applyHorizon(val));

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

const computeFinalScore = (item: any): number => {
  const f = (item.fundamental_score || 0) / 30 * 100;
  const t = (item.technical_score || 0) / 55 * 100;
  const c = (item.capital_score || 0) / 15 * 100;
  const n = (item.news_score || 0) / 15 * 100;
  const m = (item.market_score || 0) / 15 * 100;
  const W = getEffectiveWeights();
  let score = (
    f * (W.fundamental / 100) +
    t * (W.technical / 100) +
    c * (W.capital / 100) +
    n * (W.news / 100) +
    m * (W.market / 100)
  );
  if (item.risk_level === 'high') score -= W.riskPenaltyHigh;
  else if (item.risk_level === 'medium') score -= W.riskPenaltyMedium;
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
  if (score < 0) score = 0;
  if (score > 100) score = 100;
  return Math.round(score * 10) / 10;
};

const getEffectiveWeights = () => {
  const base = { ...weights };
  if (filters.autoAdjustWeights && marketData.value) {
    const trend = marketData.value.trend;
    const sentiment = marketData.value.sentiment || 0;
    if (trend === 'bull') {
      base.technical *= 1.1;
      base.capital *= 1.05;
      base.riskPenaltyMedium *= 0.85;
      base.riskPenaltyHigh *= 0.85;
    } else if (trend === 'bear') {
      base.technical *= 0.85;
      base.capital *= 0.9;
      base.fundamental *= 1.1;
      base.riskPenaltyMedium *= 1.25;
      base.riskPenaltyHigh *= 1.25;
    }
    if (sentiment > 0.1) {
      base.technical *= 1.05;
      base.capital *= 1.05;
    } else if (sentiment < -0.1) {
      base.technical *= 0.95;
      base.capital *= 0.95;
      base.riskPenaltyMedium *= 1.1;
      base.riskPenaltyHigh *= 1.1;
    }
  }
  return base;
};

const applyEnhancement = () => {
  recommendations.value = recommendations.value.map(item => {
    const final = computeFinalScore(item);
    const rec = getFinalRecommendation(final, item.risk_level);
    return { ...item, final_score: final, final_recommendation: rec.value, final_recommendation_cn: rec.cn };
  });
};

const getFinalRecommendation = (score: number, risk: string) => {
  let value = 'hold';
  let cn = '持有';
  if (score >= 85) { value = 'strong_buy'; cn = '强烈买入'; }
  else if (score >= 75) { value = 'buy'; cn = '买入'; }
  else if (score >= 60) { value = 'hold'; cn = '持有'; }
  else if (score >= 45) { value = 'sell'; cn = '卖出'; }
  else { value = 'strong_sell'; cn = '强烈卖出'; }
  if (risk === 'high' && (value === 'strong_buy' || value === 'buy')) {
    value = 'hold';
    cn = '持有';
  }
  return { value, cn };
};
// 缓存管理函数
const saveToCache = (data: {
  recommendations: any[];
  marketData: any;
  analysisDate: string;
}) => {
  try {
    const cacheData = {
      ...data,
      timestamp: Date.now() // 保存时间戳，可用于判断缓存是否过期
    };
    localStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
  } catch (error) {
    console.error('保存缓存失败:', error);
  }
};

const loadFromCache = (): {
  recommendations: any[];
  marketData: any;
  analysisDate: string;
} | null => {
  try {
    const cached = localStorage.getItem(CACHE_KEY);
    if (cached) {
      const cacheData = JSON.parse(cached);
      return {
        recommendations: cacheData.recommendations || [],
        marketData: cacheData.marketData || null,
        analysisDate: cacheData.analysisDate || ''
      };
    }
  } catch (error) {
    console.error('读取缓存失败:', error);
  }
  return null;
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
    const response = await getStockRecommendations({
      filters: {
        date: filters.date || undefined,
        marketType: filters.marketType || undefined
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
      enableDebate: filters.enableDebate,
      researchDepth: filters.aiAnalysisSpeed === 'fast' ? 1 : (filters.aiAnalysisSpeed === 'normal' ? 2 : 3),
      aiAnalysisScope: filters.aiAnalysisScope,
      aiAnalysisCount: filters.aiAnalysisCount,
      aiMinScore: filters.aiMinScore,
      timeoutSec: filters.timeoutSec || 0
    });

    // http.ts的响应拦截器已经返回了response.data，所以这里直接访问response
    if (response && response.status === 'success') {
      recommendations.value = response.data.recommendations || [];
      marketData.value = response.data.market_data;
      analysisDate.value = response.data.analysis_date;
      applyEnhancement();
      
      // 保存到缓存
      saveToCache({
        recommendations: recommendations.value,
        marketData: marketData.value,
        analysisDate: analysisDate.value
      });
      
      ElMessage.success(`成功生成 ${recommendations.value.length} 条推荐`);
    } else {
      const errorMsg = response?.message || '生成推荐失败';
      console.error('推荐生成失败:', response);
      ElMessage.error(errorMsg);
    }
  } catch (error: any) {
    console.error('生成推荐异常:', error);
    const errorMsg = error.response?.data?.message || error.message || '生成推荐失败，请检查网络连接';
    ElMessage.error(errorMsg);
  } finally {
    loading.value = false;
  }
};

// 重置筛选条件
const resetFilters = () => {
  filters.date = '';
  filters.marketType = 'A股';
  filters.minScore = 0; 
  filters.maxRecommendations = 100;
  filters.recommendationTypes = [];  // 空数组表示不过滤
  filters.enableAIAnalysis = false;
  filters.aiAnalysisScope = 'top';
  filters.aiAnalysisCount = 10;
  filters.aiMinScore = 0;
  filters.aiAnalysisSpeed = 'fast';
  filters.saveToDatabase = true;
  filters.finalMinScore = 0;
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

// 一键放宽筛选
const applyRelaxedFilters = () => {
  searchText.value = '';
  filterRecommendation.value = '';
  filterRiskLevel.value = '';
  filters.finalMinScore = 0;
  filters.onlyAI = false;
  // 不改变策略周期和权重，仅放宽筛选条件
  ElMessage.success('已放宽筛选条件，显示更多股票');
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
const aiAnalysisSettings = ref({
  aiAnalysisScope: 'top',
  aiAnalysisCount: 10,
  aiMinScore: 65,
  aiAnalysisSpeed: 'fast',
  timeoutSec: 0,
  llmProvider: 'deepseek',
  llmModel: '',
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[],
  enableDebate: false
});

// 批量分析
const batchDialogVisible = ref(false);
const batchForm = ref({
  market_type: 'A股',
  llm_provider: 'deepseek',
  llm_model: '',
  research_depth: 2,
  analysts: ['market', 'social', 'news', 'fundamentals'] as string[]
  , enable_debate: false
});
const batchAnalysisLoading = ref(false);
const batchResults = ref<any[]>([]);
const batchProgress = ref({ current: 0, total: 0 });
const batchSuccessCount = ref(0);
const batchErrorCount = ref(0);

const handleSelectionChange = (rows: any[]) => {
  selectedStocks.value = rows;
};

const clearSelection = () => {
  selectedStocks.value = [];
};

const openAIAnalysisDialog = () => {
  // 打开对话框前，将当前设置同步到对话框表单
  aiAnalysisSettings.value.aiAnalysisScope = filters.aiAnalysisScope;
  aiAnalysisSettings.value.aiAnalysisCount = filters.aiAnalysisCount;
  aiAnalysisSettings.value.aiMinScore = filters.aiMinScore;
  aiAnalysisSettings.value.aiAnalysisSpeed = filters.aiAnalysisSpeed;
  aiAnalysisSettings.value.timeoutSec = filters.timeoutSec;
  aiAnalysisSettings.value.llmProvider = filters.llmProvider;
  aiAnalysisSettings.value.llmModel = filters.llmModel;
  aiAnalysisSettings.value.analysts = [...filters.analysts];
  aiAnalysisSettings.value.enableDebate = filters.enableDebate;
  aiAnalysisDialogVisible.value = true;
};

const saveAIAnalysisSettings = () => {
  // 保存设置到主过滤器
  filters.aiAnalysisScope = aiAnalysisSettings.value.aiAnalysisScope;
  filters.aiAnalysisCount = aiAnalysisSettings.value.aiAnalysisCount;
  filters.aiMinScore = aiAnalysisSettings.value.aiMinScore;
  filters.aiAnalysisSpeed = aiAnalysisSettings.value.aiAnalysisSpeed;
  filters.timeoutSec = aiAnalysisSettings.value.timeoutSec;
  filters.llmProvider = aiAnalysisSettings.value.llmProvider;
  filters.llmModel = aiAnalysisSettings.value.llmModel;
  filters.analysts = [...aiAnalysisSettings.value.analysts];
  filters.enableDebate = aiAnalysisSettings.value.enableDebate;
  
  // 关闭对话框
  aiAnalysisDialogVisible.value = false;
};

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
    // 先标记为分析中，列表显示“分析中...”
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
        market_type: batchForm.value.market_type,
        llm_provider: batchForm.value.llm_provider,
        llm_model: batchForm.value.llm_model || undefined,
        research_depth: String(batchForm.value.research_depth),
        analysts: batchForm.value.analysts.join(',')
        , enable_debate: batchForm.value.enable_debate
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
          saveToCache({
            recommendations: recommendations.value,
            marketData: marketData.value,
            analysisDate: analysisDate.value
          });
        } catch {}
        const saveBody: any = {
          code: item.code,
          name: item.name,
          date: res?.date || new Date().toISOString().slice(0, 10),
          market_type: batchForm.value.market_type,
          llm_provider: batchForm.value.llm_provider,
          llm_model: batchForm.value.llm_model || undefined,
          research_depth: batchForm.value.research_depth,
          analysts: batchForm.value.analysts,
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
  saveToCache({
    recommendations: recommendations.value,
    marketData: marketData.value,
    analysisDate: analysisDate.value
  });
};

// 统计信息
const averageScore = computed(() => {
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
    const rec = item.recommendation;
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
      historyData.value = response.data.recommendations || [];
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

// 组件挂载时从缓存加载数据
onMounted(() => {
  const cachedData = loadFromCache();
  if (cachedData) {
    recommendations.value = cachedData.recommendations;
    marketData.value = cachedData.marketData;
    analysisDate.value = cachedData.analysisDate;
    console.log('已从缓存加载推荐结果');
    applyEnhancement();
  }
});

watch(() => [weights.fundamental, weights.technical, weights.capital, weights.news, weights.market, weights.riskPenaltyMedium, weights.riskPenaltyHigh, weights.aiBoostBuy, filters.autoAdjustWeights, marketData.value?.trend, marketData.value?.sentiment], () => {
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
