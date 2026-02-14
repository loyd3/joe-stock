<template>
  <!--
    MarketTrendAnalysisView - AI市场趋势分析视图
    用途：基于大语言模型的大盘和市场趋势智能分析
    功能：
    - 市场类型选择（A股、港股、美股）
    - 分析日期选择
    - LLM提供商选择
    - 研究深度配置
    - 分析师团队选择
    - 执行市场分析
    - 展示分析结果（投资建议、市场情绪、趋势判断）
  -->
  <div class="market-trend-analysis-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-line-chart banner-icon"></i>
          AI 市场趋势分析
        </h1>
        <p class="banner-subtitle">
          基于大语言模型的大盘和市场趋势智能分析系统 | 指数分析 · 市场情绪 · 趋势判断 · 投资建议
        </p>
      </div>
    </el-card>

    <!-- 分析配置 -->
    <el-card shadow="hover" class="controls-card">
      <template #header>
        <div class="card-header">
          <i class="fa fa-cog"></i>
          <span>分析配置</span>
        </div>
      </template>
      
      <el-form label-width="100px" :inline="true" class="query-form">
        <el-row :gutter="20">
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="市场类型">
              <el-select 
                v-model="query.marketType" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择市场类型"
                :class="['market-select', `market-${getMarketClass(query.marketType)}`]"
              >
                <el-option label="A股" value="A股">
                  <span class="option-content">
                    <i class="fa fa-cny option-icon"></i>
                    <span>A股</span>
                  </span>
                </el-option>
                <el-option label="港股" value="港股">
                  <span class="option-content">
                    <i class="fa fa-hkd option-icon"></i>
                    <span>港股</span>
                  </span>
                </el-option>
                <el-option label="美股" value="美股">
                  <span class="option-content">
                    <i class="fa fa-usd option-icon"></i>
                    <span>美股</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="分析日期">
              <el-date-picker
                v-model="query.date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="可选，默认今天"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="LLM 提供商">
              <el-select 
                v-model="query.llmProvider" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择 LLM 提供商"
              >
                <el-option label="DashScope (通义千问)" value="dashscope">
                  <span class="option-content">
                    <i class="fa fa-cloud option-icon"></i>
                    <span>DashScope (通义千问)</span>
                  </span>
                </el-option>
                <el-option label="DeepSeek" value="deepseek">
                  <span class="option-content">
                    <i class="fa fa-magic option-icon"></i>
                    <span>DeepSeek</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12" :md="8">
            <el-form-item label="研究深度">
              <el-select 
                v-model="query.researchDepth" 
                style="width: 100%; min-width: 250px;"
                placeholder="请选择研究深度"
                :class="['depth-select', `depth-${query.researchDepth || ''}`]"
              >
                <el-option 
                  v-for="depth in depthOptions" 
                  :key="depth.value"
                  :label="depth.label" 
                  :value="depth.value"
                >
                  <span class="option-content">
                    <i :class="depth.icon" class="option-icon"></i>
                    <span>{{ depth.label }}</span>
                    <span class="option-desc">{{ depth.desc }}</span>
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item class="action-buttons-wrapper">
          <el-button 
            type="primary" 
            :loading="loading" 
            class="action-button primary-action"
            size="large"
            @click="startAnalysis"
          >
            <i class="fa fa-rocket"></i> 
            <span>{{ analysisResult && analysisResult.status === 'success' ? '重新分析' : '开始分析' }}</span>
          </el-button>
          <el-button 
            size="large" 
            class="secondary-action"
            @click="resetQuery"
          >
            <i class="fa fa-refresh"></i> 
            <span>重置</span>
          </el-button>
          <el-button 
            v-if="analysisResult && analysisResult.status === 'success'" 
            size="large"
            class="secondary-action"
            :disabled="!analysisResult || analysisResult.status !== 'success'"
            @click="scrollToResults"
          >
            <i class="fa fa-arrow-down"></i> 
            <span>查看结果</span>
          </el-button>
        </el-form-item>
      </el-form>
      
      <el-divider />
      
      <el-descriptions :column="3" border size="small" class="summary-descriptions">
        <el-descriptions-item label="市场类型">
          <el-tag type="info">{{ query.marketType }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="日期">
          <span v-if="query.date">{{ query.date }}</span>
          <span v-else class="empty-text">今天</span>
        </el-descriptions-item>
        <el-descriptions-item label="LLM">
          <el-tag type="success">{{ query.llmProvider }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="深度">
          <el-tag type="warning">{{ query.researchDepth }}级</el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 空状态 -->
    <el-card v-if="!analysisResult && !loading && !error" shadow="never" class="empty-card">
      <el-empty description="请选择市场类型并点击开始分析">
        <template #image>
          <i class="fa fa-line-chart empty-icon"></i>
        </template>
      </el-empty>
    </el-card>

    <!-- 加载状态 -->
    <el-card v-if="loading" shadow="hover" class="loading-card">
      <div class="loading-container">
        <div class="loading-spinner">
          <i class="fa fa-spinner fa-spin fa-3x"></i>
        </div>
        <div class="loading-content">
          <p class="loading-title">
            <i class="fa fa-magic"></i>
            AI 正在分析市场趋势，请稍候...
          </p>
          <p class="loading-hint">分析可能需要几分钟时间，请耐心等待</p>
          <p class="loading-tip">
            <i class="fa fa-lightbulb-o"></i>
            提示：如果分析时间过长，可以尝试降低研究深度
          </p>
        </div>
      </div>
    </el-card>

    <!-- 错误状态 -->
    <el-alert
      v-if="error"
      type="error"
      show-icon
      :closable="false"
      class="error-alert"
    >
      <template #default>
        <div class="error-content">
          <p class="error-title">{{ error }}</p>
          <p class="error-hint">提示：请检查配置或稍后重试</p>
        </div>
      </template>
    </el-alert>

    <!-- 分析结果 -->
    <div v-if="analysisResult && analysisResult.status === 'success'" class="results-container">
      <!-- 市场数据概览 -->
      <el-card v-if="analysisResult.market_data" shadow="hover" class="market-data-card">
        <template #header>
          <div class="card-header">
            <i class="fa fa-bar-chart"></i>
            <span>市场数据概览</span>
          </div>
        </template>
        <div class="market-data-content">
          <!-- 日期范围提示 -->
          <div v-if="analysisResult.market_data.date_range" class="date-range-info">
            <el-tag type="info" size="large">
              <i class="fa fa-calendar"></i>
              分析周期：{{ analysisResult.market_data.date_range.start }} 至 {{ analysisResult.market_data.date_range.end }}（最近一周）
            </el-tag>
          </div>
          
          <!-- 一周趋势 -->
          <div v-if="analysisResult.market_data.weekly_trend && analysisResult.market_data.weekly_trend.trend" class="weekly-trend-section">
            <h3 class="section-title">
              <i class="fa fa-trending-up"></i>
              一周整体趋势
            </h3>
            <div class="weekly-trend-card" :class="getWeeklyTrendClass(analysisResult.market_data.weekly_trend.trend)">
              <div class="trend-main">
                <span class="trend-label">整体趋势：</span>
                <span class="trend-value">{{ analysisResult.market_data.weekly_trend.trend }}</span>
              </div>
              <div class="trend-stats">
                <span>一周平均涨跌幅：<strong :class="getChangeClass(analysisResult.market_data.weekly_trend.avg_weekly_change)">
                  {{ analysisResult.market_data.weekly_trend.avg_weekly_change >= 0 ? '+' : '' }}{{ analysisResult.market_data.weekly_trend.avg_weekly_change?.toFixed(2) || '0.00' }}%
                </strong></span>
                <span>上涨指数：<el-tag type="success" size="small">{{ analysisResult.market_data.weekly_trend.up_indices || 0 }}</el-tag></span>
                <span>下跌指数：<el-tag type="danger" size="small">{{ analysisResult.market_data.weekly_trend.down_indices || 0 }}</el-tag></span>
              </div>
            </div>
          </div>
          
          <!-- 主要指数 -->
          <div v-if="analysisResult.market_data.indices && analysisResult.market_data.indices.length > 0" class="indices-section">
            <h3 class="section-title">主要指数（一周表现）</h3>
            <el-row :gutter="20">
              <el-col v-for="index in analysisResult.market_data.indices" :key="index.code" :xs="24" :sm="12" :md="6">
                <div class="index-card" :class="getIndexClass(index.weekly_change || index.p_change)">
                  <div class="index-name">{{ index.name }}</div>
                  <div class="index-value">{{ index.close?.toFixed(2) || '-' }}</div>
                  <div class="index-change" :class="getChangeClass(index.p_change)">
                    今日：{{ index.p_change >= 0 ? '+' : '' }}{{ index.p_change?.toFixed(2) || '0.00' }}%
                  </div>
                  <div class="index-weekly-change" :class="getChangeClass(index.weekly_change)">
                    一周：{{ index.weekly_change >= 0 ? '+' : '' }}{{ index.weekly_change?.toFixed(2) || '0.00' }}%
                  </div>
                  <div class="index-range">
                    区间：{{ index.low?.toFixed(2) || '-' }} - {{ index.high?.toFixed(2) || '-' }}
                  </div>
                </div>
              </el-col>
            </el-row>
          </div>
          
          <!-- 市场概览 -->
          <div v-if="analysisResult.market_data.market_summary" class="summary-section">
            <h3 class="section-title">
              <i class="fa fa-bar-chart"></i>
              市场概览（最新数据）
            </h3>
            <div class="market-summary-grid">
              <div class="summary-card">
                <div class="summary-card-label">总股票数</div>
                <div class="summary-card-value">{{ analysisResult.market_data.market_summary.total_stocks || 0 }}</div>
              </div>
              <div class="summary-card summary-card-up">
                <div class="summary-card-label">上涨股票</div>
                <div class="summary-card-value">
                  <el-tag type="success" size="large">{{ analysisResult.market_data.market_summary.up_count || 0 }}</el-tag>
                </div>
                <div v-if="analysisResult.market_data.market_summary.total_stocks" class="summary-card-ratio">
                  {{ ((analysisResult.market_data.market_summary.up_count || 0) / analysisResult.market_data.market_summary.total_stocks * 100).toFixed(1) }}%
                </div>
              </div>
              <div class="summary-card summary-card-down">
                <div class="summary-card-label">下跌股票</div>
                <div class="summary-card-value">
                  <el-tag type="danger" size="large">{{ analysisResult.market_data.market_summary.down_count || 0 }}</el-tag>
                </div>
                <div v-if="analysisResult.market_data.market_summary.total_stocks" class="summary-card-ratio">
                  {{ ((analysisResult.market_data.market_summary.down_count || 0) / analysisResult.market_data.market_summary.total_stocks * 100).toFixed(1) }}%
                </div>
              </div>
              <div class="summary-card" :class="getChangeClass(analysisResult.market_data.market_summary.avg_change)">
                <div class="summary-card-label">今日平均涨跌幅</div>
                <div class="summary-card-value">
                  {{ analysisResult.market_data.market_summary.avg_change >= 0 ? '+' : '' }}{{ analysisResult.market_data.market_summary.avg_change?.toFixed(2) || '0.00' }}%
                </div>
              </div>
              <div class="summary-card" :class="getChangeClass(analysisResult.market_data.market_summary.weekly_avg_change)">
                <div class="summary-card-label">一周平均涨跌幅</div>
                <div class="summary-card-value">
                  {{ analysisResult.market_data.market_summary.weekly_avg_change >= 0 ? '+' : '' }}{{ analysisResult.market_data.market_summary.weekly_avg_change?.toFixed(2) || '0.00' }}%
                </div>
              </div>
              <div class="summary-card">
                <div class="summary-card-label">一周平均成交量</div>
                <div class="summary-card-value">{{ formatNumber(Number(analysisResult.market_data.market_summary.weekly_avg_volume) || 0) }}</div>
              </div>
              <div class="summary-card">
                <div class="summary-card-label">一周平均成交额</div>
                <div class="summary-card-value">{{ formatNumber(Number(analysisResult.market_data.market_summary.weekly_avg_amount) || 0) }}</div>
              </div>
              <div class="summary-card">
                <div class="summary-card-label">数据天数</div>
                <div class="summary-card-value">{{ analysisResult.market_data.market_summary.data_days || 0 }} 天</div>
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- AI分析结果 - 使用Tabs组织内容 -->
      <el-card v-if="analysisResult.analysis" id="analysis-results" shadow="hover" class="analysis-card">
        <template #header>
          <div class="card-header">
            <div class="card-header-left">
              <i class="fa fa-lightbulb-o"></i>
              <span>AI 市场趋势分析</span>
            </div>
            <!-- <el-button
              type="primary"
              size="small"
              @click="exportAnalysis"
              class="export-btn"
            >
              导出
            </el-button> -->
          </div>
        </template>
        <div class="analysis-content">
          <el-tabs v-model="activeAnalysisTab" type="border-card" class="analysis-tabs">
            <!-- 概览Tab -->
            <el-tab-pane label="分析概览" name="overview">
              <div class="tab-content">
                <!-- 趋势判断 -->
                <div v-if="analysisResult.analysis.trend" class="trend-section">
                  <div class="trend-badge" :class="getTrendClass(analysisResult.analysis.trend)">
                    <i :class="getTrendIcon(analysisResult.analysis.trend)"></i>
                    <span>市场趋势：{{ getTrendText(analysisResult.analysis.trend) }}</span>
                  </div>
                </div>
                
                <!-- 关键发现 -->
                <div v-if="analysisResult.analysis.key_points && analysisResult.analysis.key_points.length > 0" class="key-points-section">
                  <h3 class="section-title">
                    <i class="fa fa-star"></i>
                    关键发现
                  </h3>
                  <ul class="key-points-list">
                    <li v-for="(point, index) in analysisResult.analysis.key_points" :key="index" v-html="formatMarkdown(point)"></li>
                  </ul>
                </div>
                
                <!-- 分析摘要 -->
                <div v-if="analysisResult.analysis.summary" class="summary-section">
                  <h3 class="section-title">
                    <i class="fa fa-file-text-o"></i>
                    分析摘要
                  </h3>
                  <div class="summary-content markdown-content" v-html="formatMarkdown(analysisResult.analysis.summary)"></div>
                </div>
                
                <!-- 风险评估 -->
                <div v-if="analysisResult.analysis.risk_assessment" class="risk-section">
                  <h3 class="section-title">
                    <i class="fa fa-exclamation-triangle"></i>
                    风险评估
                  </h3>
                  <el-tag :type="getRiskTagType(analysisResult.analysis.risk_assessment)" size="large">
                    风险等级：{{ getRiskText(analysisResult.analysis.risk_assessment) }}
                  </el-tag>
                </div>
                
                <!-- 投资建议 -->
                <div v-if="analysisResult.analysis.recommendations && analysisResult.analysis.recommendations.length > 0" class="recommendations-section">
                  <h3 class="section-title">
                    <i class="fa fa-bullseye"></i>
                    投资建议
                  </h3>
                  <ul class="recommendations-list">
                    <li v-for="(rec, index) in analysisResult.analysis.recommendations" :key="index" v-html="formatMarkdown(rec)"></li>
                  </ul>
                </div>
              </div>
            </el-tab-pane>
            
            <!-- 详细报告Tab -->
            <el-tab-pane 
              v-if="analysisResult.analysis.reports && Object.keys(analysisResult.analysis.reports).length > 0"
              label="详细报告" 
              name="reports"
            >
              <div class="tab-content">
                <el-tabs v-model="activeReportTab" type="card" class="report-tabs">
                  <el-tab-pane
                    v-for="(report, key) in analysisResult.analysis.reports"
                    :key="key"
                    :label="getReportTitle(String(key))"
                    :name="key"
                  >
                    <div class="report-content markdown-content" v-html="formatMarkdown(report)"></div>
                  </el-tab-pane>
                </el-tabs>
              </div>
            </el-tab-pane>
            
            <!-- 辩论分析Tab - 简化版 -->
            <el-tab-pane 
              v-if="analysisResult.analysis.debate && Object.keys(analysisResult.analysis.debate).length > 0"
              label="辩论分析" 
              name="debate"
            >
              <div class="tab-content debate-tab-content">
                <!-- 投资辩论 - 简化显示 -->
                <div v-if="analysisResult.analysis.debate.investment" class="debate-content">
                  <div class="debate-summary-card">
                    <div class="debate-summary-header">
                      <i class="fa fa-balance-scale"></i>
                      <span class="debate-summary-title">投资观点辩论</span>
                      <el-button 
                        v-if="analysisResult.analysis.debate.investment.bull_view || analysisResult.analysis.debate.investment.bear_view"
                        type="text" 
                        size="small"
                        class="debate-toggle-btn"
                        @click="showInvestmentDetails = !showInvestmentDetails"
                      >
                        <i :class="showInvestmentDetails ? 'fa fa-chevron-up' : 'fa fa-chevron-down'"></i>
                        {{ showInvestmentDetails ? '收起详细观点' : '展开详细观点' }}
                      </el-button>
                    </div>
                    
                    <!-- 详细观点（可折叠） -->
                    <el-collapse-transition>
                      <div v-show="showInvestmentDetails">
                        <div v-if="analysisResult.analysis.debate.investment.bull_view" class="debate-view debate-bull debate-view-compact">
                          <div class="debate-view-header-compact">
                            <i class="fa fa-arrow-up"></i>
                            <strong>看涨观点</strong>
                          </div>
                          <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(truncateText(analysisResult.analysis.debate.investment.bull_view, 300))"></div>
                        </div>
                        
                        <div v-if="analysisResult.analysis.debate.investment.bear_view" class="debate-view debate-bear debate-view-compact">
                          <div class="debate-view-header-compact">
                            <i class="fa fa-arrow-down"></i>
                            <strong>看跌观点</strong>
                          </div>
                          <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(truncateText(analysisResult.analysis.debate.investment.bear_view, 300))"></div>
                        </div>
                      </div>
                    </el-collapse-transition>
                    
                    <!-- 综合判断（始终显示） -->
                    <div v-if="analysisResult.analysis.debate.investment.judge_decision" class="debate-judge debate-judge-compact">
                      <div class="debate-view-header-compact">
                        <i class="fa fa-gavel"></i>
                        <strong>综合判断</strong>
                      </div>
                      <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(analysisResult.analysis.debate.investment.judge_decision)"></div>
                    </div>
                  </div>
                </div>
                
                <!-- 风险辩论 - 简化显示 -->
                <div v-if="analysisResult.analysis.debate.risk" class="debate-content">
                  <div class="debate-summary-card">
                    <div class="debate-summary-header">
                      <i class="fa fa-shield"></i>
                      <span class="debate-summary-title">风险评估辩论</span>
                      <el-button 
                        v-if="analysisResult.analysis.debate.risk.risky_view || analysisResult.analysis.debate.risk.safe_view || analysisResult.analysis.debate.risk.neutral_view"
                        type="text" 
                        size="small"
                        class="debate-toggle-btn"
                        @click="showRiskDetails = !showRiskDetails"
                      >
                        <i :class="showRiskDetails ? 'fa fa-chevron-up' : 'fa fa-chevron-down'"></i>
                        {{ showRiskDetails ? '收起详细观点' : '展开详细观点' }}
                      </el-button>
                    </div>
                    
                    <!-- 详细观点（可折叠） -->
                    <el-collapse-transition>
                      <div v-show="showRiskDetails">
                        <div v-if="analysisResult.analysis.debate.risk.risky_view" class="debate-view debate-risky debate-view-compact">
                          <div class="debate-view-header-compact">
                            <i class="fa fa-exclamation-triangle"></i>
                            <strong>激进观点</strong>
                          </div>
                          <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(truncateText(analysisResult.analysis.debate.risk.risky_view, 300))"></div>
                        </div>
                        
                        <div v-if="analysisResult.analysis.debate.risk.safe_view" class="debate-view debate-safe debate-view-compact">
                          <div class="debate-view-header-compact">
                            <i class="fa fa-shield"></i>
                            <strong>保守观点</strong>
                          </div>
                          <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(truncateText(analysisResult.analysis.debate.risk.safe_view, 300))"></div>
                        </div>
                        
                        <div v-if="analysisResult.analysis.debate.risk.neutral_view" class="debate-view debate-neutral debate-view-compact">
                          <div class="debate-view-header-compact">
                            <i class="fa fa-balance-scale"></i>
                            <strong>中性观点</strong>
                          </div>
                          <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(truncateText(analysisResult.analysis.debate.risk.neutral_view, 300))"></div>
                        </div>
                      </div>
                    </el-collapse-transition>
                    
                    <!-- 风险综合判断（始终显示） -->
                    <div v-if="analysisResult.analysis.debate.risk.judge_decision" class="debate-judge debate-judge-compact">
                      <div class="debate-view-header-compact">
                        <i class="fa fa-gavel"></i>
                        <strong>风险综合判断</strong>
                      </div>
                      <div class="debate-view-content-compact markdown-content" v-html="formatMarkdown(analysisResult.analysis.debate.risk.judge_decision)"></div>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * MarketTrendAnalysisView AI市场趋势分析视图组件
 *
 * 功能说明：
 * 本组件提供基于大语言模型的大盘和市场趋势智能分析功能。
 *
 * 核心功能：
 * 1. 分析配置：
 *    - 市场类型选择（A股、港股、美股）
 *    - 分析日期选择
 *    - LLM提供商选择
 *    - 研究深度配置
 *
 * 2. AI分析执行：
 *    - 提交市场分析请求
 *    - 显示加载状态
 *    - 支持取消分析
 *
 * 3. 分析结果展示：
 *    - 市场数据概览
 *    - 一周趋势分析
 *    - 主要指数表现
 *    - 投资建议
 *
 * 数据流向：
 * 1. 用户配置分析参数
 * 2. 提交分析请求到后端API
 * 3. 展示分析结果
 *
 * 依赖API：
 * - analyzeMarket: 执行市场分析
 * - getExistingMarketAnalysis: 获取已有分析结果
 */

import { ElMessage } from 'element-plus';
import { computed, onMounted, reactive, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import { aiAnalysisHttp } from '@/api/http';

const route = useRoute();

// 提供商默认模型映射
const providerDefaultModels: Record<string, string> = {
  'dashscope': 'qwen-plus',
  'deepseek': 'deepseek-chat',
};

const query = reactive({
  marketType: 'A股',
  date: '',
  llmProvider: 'deepseek',
  llmModel: 'deepseek-chat',
  researchDepth: 3
});

// 监听提供商变化，自动更新模型
watch(() => query.llmProvider, (newProvider) => {
  if (newProvider && providerDefaultModels[newProvider]) {
    query.llmModel = providerDefaultModels[newProvider];
  }
});

const loading = ref(false);
const error = ref('');
const analysisResult = ref<any>(null);
const activeAnalysisTab = ref('overview');
const activeReportTab = ref('');
const showInvestmentDetails = ref(false);
const showRiskDetails = ref(false);

// 研究深度选项（3级）
const depthOptions = [
  { value: 1, label: '快速 (1级)', desc: '快速分析，适合快速了解', icon: 'fa fa-bolt' },
  { value: 2, label: '标准 (2级)', desc: '标准分析，平衡速度与深度', icon: 'fa fa-chart-line' },
  { value: 3, label: '深度 (3级)', desc: '深度分析，全面深入研究', icon: 'fa fa-chart-bar' }
];

// 从路由参数初始化
onMounted(async () => {
  const params = route.query;
  
  if (params.market_type) {
    query.marketType = params.market_type as string;
  }
  if (params.date) {
    query.date = params.date as string;
  }
  
  // 如果有参数，尝试加载已有的分析结果
  if (query.marketType) {
    await loadExistingAnalysis();
  }
});

// 加载已有的分析结果
const loadExistingAnalysis = async () => {
  if (!query.marketType) return;
  
  try {
    const params: any = {
      market_type: query.marketType
    };
    if (query.date) {
      params.date = query.date;
    }
    
    const res: any = await aiAnalysisHttp.get('/api/ai/market-trend/existing', { params });
    
    if (res && res.status === 'success' && res.data) {
      analysisResult.value = res.data;
    }
  } catch (err: any) {
  }
};

const startAnalysis = async () => {
  if (!query.marketType) {
    ElMessage.warning('请选择市场类型');
    return;
  }
  
  loading.value = true;
  error.value = '';
  
  // 判断是否是重新分析
  const isReanalysis = analysisResult.value && analysisResult.value.status === 'success';
  
  if (isReanalysis) {
    analysisResult.value = null;
  }
  
  try {
    const params: any = {
      market_type: query.marketType,
      llm_provider: query.llmProvider,
      llm_model: query.llmModel,
      research_depth: query.researchDepth
    };
    
    if (query.date) params.date = query.date;
    params.format = 'json';
    
    // 如果是重新分析，传递 use_cache=false
    if (isReanalysis) {
      params.use_cache = 'false';
    }
    
    const res: any = await aiAnalysisHttp.get('/api/ai/market-trend', { params });
    
    if (res && res.status === 'success') {
      analysisResult.value = res;
      ElMessage.success('分析完成');
      // 设置默认激活的标签页
      activeAnalysisTab.value = 'overview';
      if (res.analysis && res.analysis.reports && Object.keys(res.analysis.reports).length > 0) {
        activeReportTab.value = Object.keys(res.analysis.reports)[0];
      }
    } else {
      error.value = (res && res.message) || '分析失败';
      ElMessage.error(error.value);
    }
  } catch (err: any) {
    let errorMessage = '分析失败，请稍后重试';
    
    if (err.response) {
      const errorData = err.response.data;
      if (errorData && typeof errorData === 'object') {
        errorMessage = errorData.message || errorData.error || errorMessage;
      } else if (typeof errorData === 'string') {
        errorMessage = errorData;
      }
    } else if (err.message) {
      errorMessage = err.message;
    }
    
    error.value = errorMessage;
    ElMessage.error(errorMessage);
    console.error('市场趋势分析请求失败:', err);
  } finally {
    loading.value = false;
  }
};

const resetQuery = () => {
  query.marketType = 'A股';
  query.date = '';
  query.llmProvider = 'deepseek';
  query.llmModel = 'deepseek-chat';
  query.researchDepth = 3;
  analysisResult.value = null;
  error.value = '';
  ElMessage.success('已重置所有配置');
};

const getMarketClass = (market: string): string => {
  if (market === 'A股') return 'a';
  if (market === '港股') return 'hk';
  if (market === '美股') return 'us';
  return '';
};

const getIndexClass = (pChange: number): string => {
  if (pChange > 0) return 'index-up';
  if (pChange < 0) return 'index-down';
  return 'index-flat';
};

const getChangeClass = (value: number): string => {
  if (value > 0) return 'change-up';
  if (value < 0) return 'change-down';
  return 'change-flat';
};

const getTrendClass = (trend: string): string => {
  if (trend === '上涨') return 'trend-up';
  if (trend === '下跌') return 'trend-down';
  return 'trend-flat';
};

const getTrendIcon = (trend: string): string => {
  if (trend === '上涨') return 'fa fa-arrow-up';
  if (trend === '下跌') return 'fa fa-arrow-down';
  return 'fa fa-minus';
};

const getTrendText = (trend: string): string => {
  const map: Record<string, string> = {
    '上涨': '上涨趋势',
    '下跌': '下跌趋势',
    '震荡': '震荡整理'
  };
  return map[trend] || trend;
};

const getRiskTagType = (risk: string): 'success' | 'warning' | 'danger' | 'info' => {
  if (risk === '低') return 'success';
  if (risk === '高') return 'danger';
  if (risk === '中') return 'warning';
  return 'info';
};

const getRiskText = (risk: string): string => {
  const map: Record<string, string> = {
    '低': '低风险',
    '中': '中等风险',
    '高': '高风险'
  };
  return map[risk] || risk;
};

const getWeeklyTrendClass = (trend: string): string => {
  if (trend.includes('上涨')) return 'trend-up';
  if (trend.includes('下跌')) return 'trend-down';
  return 'trend-flat';
};

const formatNumber = (num: number): string => {
  if (num >= 100000000) {
    return (num / 100000000).toFixed(2) + '亿';
  } else if (num >= 10000) {
    return (num / 10000).toFixed(2) + '万';
  }
  return num.toFixed(2);
};

const getReportTitle = (key: string): string => {
  const titles: Record<string, string> = {
    market_report: '📈 市场分析报告',
    news_report: '📰 新闻分析报告',
    sentiment_report: '💭 市场情绪分析'
  };
  return titles[key] || key;
};

const scrollToResults = () => {
  const element = document.getElementById('analysis-results');
  if (element) {
    element.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
};

// 导出分析结果
const exportAnalysis = () => {
  if (!analysisResult.value || analysisResult.value.status !== 'success') {
    ElMessage.warning('没有可导出的分析结果');
    return;
  }
  
  try {
    // 构建导出内容
    const exportData = {
      market: {
        marketType: query.marketType,
        date: query.date
      },
      analysis: {
        llmProvider: query.llmProvider,
        llmModel: query.llmModel,
        researchDepth: query.researchDepth,
        timestamp: new Date().toISOString()
      },
      result: analysisResult.value
    };
    
    // 转换为 JSON 字符串
    const jsonContent = JSON.stringify(exportData, null, 2);
    
    // 创建 Blob 对象
    const blob = new Blob([jsonContent], { type: 'application/json;charset=utf-8' });
    
    // 创建下载链接
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    
    // 生成文件名
    const fileName = `市场分析_${query.marketType || 'market'}_${query.date || new Date().toISOString().split('T')[0]}.json`;
    link.download = fileName;
    
    // 触发下载
    document.body.appendChild(link);
    link.click();
    
    // 清理
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    ElMessage.success('导出成功');
  } catch (error) {
    console.error('导出失败:', error);
    ElMessage.error('导出失败，请重试');
  }
};

// 截断文本，保留前N个字符
const truncateText = (text: string, maxLength: number = 300): string => {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  // 尝试在句号、问号、感叹号处截断
  const truncated = text.substring(0, maxLength);
  const lastPeriod = Math.max(
    truncated.lastIndexOf('。'),
    truncated.lastIndexOf('！'),
    truncated.lastIndexOf('？'),
    truncated.lastIndexOf('.'),
    truncated.lastIndexOf('!'),
    truncated.lastIndexOf('?')
  );
  if (lastPeriod > maxLength * 0.7) {
    return truncated.substring(0, lastPeriod + 1) + '...';
  }
  return truncated + '...';
};

const formatMarkdown = (text: string | string[]): string => {
  if (!text) return '';
  
  let html = Array.isArray(text) ? text.join('\n') : text;
  
  // 转义HTML特殊字符（防止XSS）
  const escapeHtml = (str: string) => {
    const map: Record<string, string> = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;'
    };
    return str.replace(/[&<>"']/g, (m) => map[m]);
  };
  
  // 先转义，再处理markdown
  html = escapeHtml(html);
  
  // 列表分组（支持 1. / 1、 / - * + • ·）
  const groupLists = (input: string) => {
    const lines = input.split('\n');
    const out: string[] = [];
    let inUL = false;
    let inOL = false;
    const closeLists = () => {
      if (inUL) {
        out.push('</ul>');
        inUL = false;
      }
      if (inOL) {
        out.push('</ol>');
        inOL = false;
      }
    };
    for (const line of lines) {
      const orderedMatch = line.match(/^\s*\d+[.\uFF0E、]\s+(.+)$/);
      const unorderedMatch = line.match(/^\s*(?:[*+-]|•|·)\s+(.+)$/);
      if (orderedMatch) {
        if (!inOL) {
          closeLists();
          out.push('<ol>');
          inOL = true;
        }
        out.push(`<li>${orderedMatch[1]}</li>`);
        continue;
      }
      if (unorderedMatch) {
        if (!inUL) {
          closeLists();
          out.push('<ul>');
          inUL = true;
        }
        out.push(`<li>${unorderedMatch[1]}</li>`);
        continue;
      }
      closeLists();
      out.push(line);
    }
    closeLists();
    return out.join('\n');
  };
  html = groupLists(html);
  
  const convertTables = (input: string) => {
    const lines = input.split('\n');
    const out: string[] = [];
    let i = 0;
    const isSeparator = (s: string) => /^\s*\|?\s*(:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/.test(s.trim());
    while (i < lines.length) {
      const line = lines[i];
      const isHeader = line.includes('|') && !line.trim().startsWith('>') && !/^#{1,6}\s/.test(line.trim());
      if (isHeader && i + 1 < lines.length && isSeparator(lines[i + 1])) {
        const headerCells = line.split('|').map((c) => c.trim()).filter((c) => c.length > 0);
        const alignTokens = lines[i + 1].split('|').map((c) => c.trim()).filter((c) => c.length > 0);
        const aligns = alignTokens.map((t) => (t.startsWith(':') && t.endsWith(':')) ? 'center' : (t.endsWith(':')) ? 'right' : (t.startsWith(':')) ? 'left' : 'left');
        const rows: string[][] = [];
        let j = i + 2;
        while (j < lines.length && lines[j].includes('|')) {
          const rowCells = lines[j].split('|').map((c) => c.trim()).filter((c) => c.length > 0);
          rows.push(rowCells);
          j++;
        }
        let tableHtml = '<table class="md-table"><thead><tr>';
        headerCells.forEach((h, idx) => {
          const align = aligns[idx] || 'left';
          tableHtml += `<th style="text-align:${align}">${h}</th>`;
        });
        tableHtml += '</tr></thead><tbody>';
        rows.forEach((r) => {
          tableHtml += '<tr>';
          r.forEach((cell, idx) => {
            const align = aligns[idx] || 'left';
            tableHtml += `<td style="text-align:${align}">${cell}</td>`;
          });
          tableHtml += '</tr>';
        });
        tableHtml += '</tbody></table>';
        out.push(tableHtml);
        i = j;
        continue;
      }
      out.push(line);
      i++;
    }
    return out.join('\n');
  };
  
  html = convertTables(html);
  
  // 代码块（```code```）
  html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
  
  // 行内代码（`code`）
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // 图片（![alt](url)）
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img alt="$1" src="$2">');
  
  // 标题（支持1-6级）
  html = html.replace(/^###### (.*$)/gim, '<h6>$1</h6>');
  html = html.replace(/^##### (.*$)/gim, '<h5>$1</h5>');
  html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>');
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
  html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
  
  // 粗体（**text** 或 __text__）
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
  
  // 斜体（*text* 或 _text_）
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
  html = html.replace(/_(.*?)_/g, '<em>$1</em>');
  
  // 删除线（~~text~~）
  html = html.replace(/~~(.*?)~~/g, '<del>$1</del>');
  
  // 链接（[text](url)）
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  
  // 纯URL自动链接
  html = html.replace(/(^|[\s>])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
  
  // 水平线（--- 或 ***）
  html = html.replace(/^---$/gim, '<hr>');
  html = html.replace(/^\*\*\*$/gim, '<hr>');
  
  // 引用（> text）
  html = html.replace(/^>\s+(.+)$/gim, '<blockquote>$1</blockquote>');
  
  // 换行（两个换行符为段落，单个换行符为<br>）
  html = html.replace(/\n\n/g, '</p><p>');
  html = html.replace(/\n/g, '<br>');
  
  // 包装段落
  if (!html.startsWith('<')) {
    html = '<p>' + html + '</p>';
  }
  
  return html;
};
</script>

<style scoped>
.market-trend-analysis-view {
  padding: 20px;
  min-height: 100vh;
  background: linear-gradient(180deg, #f5f7fa 0%, #ffffff 100%);
  background-attachment: fixed;
}

/* 顶部横幅 */
.hero-banner {
  margin-bottom: 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
}

.hero-banner :deep(.el-card__body) {
  padding: 2rem;
}

.hero-content {
  text-align: center;
  color: #fff;
}

.banner-title {
  font-size: 2rem;
  font-weight: 700;
  margin: 0 0 0.5rem 0;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  font-family: 'Inter', sans-serif;
}

.banner-icon {
  font-size: 2rem;
}

.banner-subtitle {
  font-size: 1.1rem;
  margin: 0;
  opacity: 0.9;
  color: rgba(255, 255, 255, 0.95);
  line-height: 1.6;
  font-weight: 400;
  font-family: 'Inter', sans-serif;
}

/* 配置卡片 */
.controls-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.controls-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 600;
  font-size: 1.1rem;
  color: #2c3e50;
  font-family: 'Inter', sans-serif;
  border-left: 4px solid #667eea;
  padding-left: 1rem;
  justify-content: space-between;
}

.card-header-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.card-header i {
  color: #667eea;
  font-size: 1.2rem;
}

.export-btn {
  margin-left: auto;
}

.query-form {
  margin-bottom: 1.5rem;
}

.action-buttons-wrapper {
  width: 100%;
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  margin-top: 1rem;
}

.action-button {
  min-width: 160px;
  min-height: 48px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
  border: none !important;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
  transition: all 0.3s ease;
  font-size: 1.1rem !important;
  font-weight: 600 !important;
  padding: 0.75rem 2rem !important;
  cursor: pointer;
}

.action-button:hover {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4) !important;
}

.action-button:active {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
}

.action-button i {
  margin-right: 0.5rem;
  font-size: 1.2rem;
}

.primary-action {
  flex: 1;
  min-width: 200px;
}

.secondary-action {
  min-width: 120px;
  min-height: 48px;
  padding: 0.75rem 1.5rem !important;
  font-size: 1rem !important;
  transition: all 0.3s ease;
  cursor: pointer;
}

.secondary-action:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15) !important;
}

.secondary-action:active {
  transform: translateY(0);
}

.secondary-action i {
  margin-right: 0.5rem;
}

/* 空状态 */
.empty-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
}

.empty-icon {
  font-size: 4rem;
  color: #c0c4cc;
}

/* 加载状态 */
.loading-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3rem 2rem;
  text-align: center;
}

.loading-spinner {
  margin-bottom: 2rem;
  color: #667eea;
}

.loading-title {
  font-size: 1.5rem;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 1rem;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
}

.loading-title i {
  color: #667eea;
  font-size: 1.8rem;
}

.loading-hint {
  font-size: 1rem;
  color: #606266;
  margin-bottom: 1rem;
  line-height: 1.6;
}

.loading-tip {
  font-size: 0.9rem;
  color: #909399;
  margin-top: 1.5rem;
  padding: 1rem;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.loading-tip i {
  color: #f39c12;
}

.loading-spinner {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.7;
    transform: scale(1.1);
  }
}

/* 错误状态 */
.error-alert {
  margin-bottom: 2rem;
  border-radius: 12px;
}

.error-title {
  margin: 0 0 8px 0;
  font-weight: 500;
}

.error-hint {
  margin: 0;
  font-size: 0.9rem;
  color: #909399;
}

.error-content {
  line-height: 1.6;
}

.error-title {
  margin: 0 0 8px 0;
  font-weight: 500;
  font-size: 1rem;
}

/* 结果容器 */
.results-container {
  animation: fadeIn 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(30px) scale(0.95);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* 卡片进入动画 */
.market-data-card,
.analysis-card {
  animation: slideInUp 0.6s cubic-bezier(0.4, 0, 0.2, 1) backwards;
}

.market-data-card {
  animation-delay: 0.1s;
}

.analysis-card {
  animation-delay: 0.2s;
}

@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(40px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 市场数据卡片 */
.market-data-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.market-data-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
}

.market-data-content {
  padding: 1rem 0;
}

.section-title {
  font-size: 1.3rem;
  font-weight: 700;
  margin-bottom: 1.5rem;
  color: #2c3e50;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-family: 'Inter', sans-serif;
  padding-bottom: 0.75rem;
  border-bottom: 2px solid rgba(102, 126, 234, 0.2);
  position: relative;
}

.section-title::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 60px;
  height: 2px;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 2px;
}

.section-title i {
  color: #667eea;
  font-size: 1.4rem;
}

.indices-section {
  margin-bottom: 2rem;
}

.index-card {
  padding: 1.5rem;
  border-radius: 16px;
  text-align: center;
  margin-bottom: 1rem;
  border: 2px solid #e4e7ed;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  background: #fff;
}

.index-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.4), transparent);
  transition: left 0.5s;
}

.index-card:hover::before {
  left: 100%;
}

.index-card:hover {
  transform: translateY(-8px) scale(1.02);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.15);
}

.index-card.index-up {
  border-color: #67c23a;
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.12) 0%, rgba(103, 194, 58, 0.05) 100%);
  box-shadow: 0 4px 15px rgba(103, 194, 58, 0.2);
}

.index-card.index-up:hover {
  box-shadow: 0 12px 35px rgba(103, 194, 58, 0.35);
  border-color: #5daf34;
}

.index-card.index-down {
  border-color: #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.12) 0%, rgba(245, 108, 108, 0.05) 100%);
  box-shadow: 0 4px 15px rgba(245, 108, 108, 0.2);
}

.index-card.index-down:hover {
  box-shadow: 0 12px 35px rgba(245, 108, 108, 0.35);
  border-color: #f45151;
}

.index-card.index-flat {
  border-color: #e6a23c;
  background: linear-gradient(135deg, rgba(230, 162, 60, 0.12) 0%, rgba(230, 162, 60, 0.05) 100%);
  box-shadow: 0 4px 15px rgba(230, 162, 60, 0.2);
}

.index-name {
  font-size: 0.95rem;
  color: #606266;
  margin-bottom: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.5px;
}

.index-value {
  font-size: 2rem;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 0.75rem;
  font-family: 'Inter', sans-serif;
  background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.index-change {
  font-size: 1rem;
  font-weight: 600;
  margin-top: 0.75rem;
  padding: 0.4rem 0.8rem;
  border-radius: 8px;
  display: inline-block;
  background: rgba(255, 255, 255, 0.6);
  transition: all 0.3s ease;
}

.index-card:hover .index-change {
  background: rgba(255, 255, 255, 0.9);
  transform: scale(1.05);
}

.index-weekly-change {
  font-size: 1.15rem;
  font-weight: 700;
  margin-top: 0.75rem;
  padding: 0.5rem 1rem;
  border-radius: 10px;
  display: inline-block;
  background: rgba(255, 255, 255, 0.7);
  transition: all 0.3s ease;
}

.index-card:hover .index-weekly-change {
  background: rgba(255, 255, 255, 0.95);
  transform: scale(1.05);
}

.index-range {
  font-size: 0.85rem;
  color: #909399;
  margin-top: 0.5rem;
}

.change-up {
  color: #67c23a;
}

.change-down {
  color: #f56c6c;
}

.change-flat {
  color: #909399;
}

/* 日期范围信息 */
.date-range-info {
  margin-bottom: 2rem;
  text-align: center;
}

.date-range-info .el-tag {
  padding: 0.75rem 1.5rem;
  font-size: 1.05rem;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
  transition: all 0.3s ease;
  font-weight: 500;
}

.date-range-info .el-tag:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 18px rgba(64, 158, 255, 0.3);
}

.date-range-info i {
  margin-right: 0.5rem;
  font-size: 1.1rem;
}

/* 一周趋势卡片 */
.weekly-trend-section {
  margin-bottom: 2rem;
}

.weekly-trend-card {
  padding: 2rem;
  border-radius: 16px;
  border: 2px solid #e4e7ed;
  background: #fff;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

.weekly-trend-card::after {
  content: '';
  position: absolute;
  top: -50%;
  right: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.3) 0%, transparent 70%);
  opacity: 0;
  transition: opacity 0.5s;
}

.weekly-trend-card:hover::after {
  opacity: 1;
}

.weekly-trend-card:hover {
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
  transform: translateY(-4px);
}

.weekly-trend-card.trend-up {
  border-color: #67c23a;
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.15) 0%, rgba(103, 194, 58, 0.08) 100%);
  box-shadow: 0 4px 20px rgba(103, 194, 58, 0.25);
}

.weekly-trend-card.trend-up:hover {
  box-shadow: 0 10px 35px rgba(103, 194, 58, 0.4);
}

.weekly-trend-card.trend-down {
  border-color: #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.15) 0%, rgba(245, 108, 108, 0.08) 100%);
  box-shadow: 0 4px 20px rgba(245, 108, 108, 0.25);
}

.weekly-trend-card.trend-down:hover {
  box-shadow: 0 10px 35px rgba(245, 108, 108, 0.4);
}

.weekly-trend-card.trend-flat {
  border-color: #e6a23c;
  background: linear-gradient(135deg, rgba(230, 162, 60, 0.15) 0%, rgba(230, 162, 60, 0.08) 100%);
  box-shadow: 0 4px 20px rgba(230, 162, 60, 0.25);
}

.weekly-trend-card.trend-flat:hover {
  box-shadow: 0 10px 35px rgba(230, 162, 60, 0.4);
}

.trend-main {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1rem;
  font-size: 1.2rem;
}

.trend-label {
  color: #606266;
  font-weight: 500;
}

.trend-value {
  font-size: 1.8rem;
  font-weight: 700;
  color: #2c3e50;
  font-family: 'Inter', sans-serif;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  letter-spacing: 1px;
}

.trend-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  font-size: 0.95rem;
  color: #606266;
}

.trend-stats span {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.trend-stats strong {
  font-size: 1.1rem;
  font-weight: 600;
}

/* 分析卡片 */
.analysis-card {
  margin-bottom: 2rem;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.analysis-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
}

.analysis-content {
  padding: 1rem 0;
}

/* 分析Tabs */
.analysis-tabs {
  margin-top: 1rem;
}

.tab-content {
  padding: 1.5rem 0;
  min-height: 300px;
}

.debate-tab-content {
  padding: 1rem 0;
}

.trend-section {
  margin-bottom: 2rem;
  text-align: center;
}

.trend-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1.25rem 2.5rem;
  border-radius: 16px;
  font-size: 1.3rem;
  font-weight: 700;
  color: #fff;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  font-family: 'Inter', sans-serif;
  letter-spacing: 0.5px;
}

.trend-badge::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.3) 0%, transparent 70%);
  animation: shimmer 3s infinite;
}

@keyframes shimmer {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.trend-badge:hover {
  transform: translateY(-3px) scale(1.05);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
}

.trend-badge.trend-up {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
  box-shadow: 0 6px 20px rgba(103, 194, 58, 0.4);
}

.trend-badge.trend-up:hover {
  box-shadow: 0 12px 35px rgba(103, 194, 58, 0.5);
}

.trend-badge.trend-down {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
  box-shadow: 0 6px 20px rgba(245, 108, 108, 0.4);
}

.trend-badge.trend-down:hover {
  box-shadow: 0 12px 35px rgba(245, 108, 108, 0.5);
}

.trend-badge.trend-flat {
  background: linear-gradient(135deg, #e6a23c 0%, #ebb563 100%);
  box-shadow: 0 6px 20px rgba(230, 162, 60, 0.4);
}

.trend-badge.trend-flat:hover {
  box-shadow: 0 12px 35px rgba(230, 162, 60, 0.5);
}

.key-points-section,
.summary-section,
.risk-section,
.recommendations-section {
  margin-bottom: 2rem;
}

.key-points-list,
.recommendations-list {
  list-style: none;
  padding: 0;
}

.key-points-list li,
.recommendations-list li {
  padding: 1rem 1.25rem;
  margin-bottom: 0.75rem;
  background: linear-gradient(90deg, rgba(102, 126, 234, 0.08) 0%, rgba(102, 126, 234, 0.03) 100%);
  border-radius: 12px;
  border-left: 4px solid #667eea;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.key-points-list li::before,
.recommendations-list li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 0;
  background: linear-gradient(90deg, rgba(102, 126, 234, 0.2), transparent);
  transition: width 0.3s ease;
}

.key-points-list li:hover::before,
.recommendations-list li:hover::before {
  width: 100%;
}

.key-points-list li:hover,
.recommendations-list li:hover {
  transform: translateX(5px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
  border-left-width: 6px;
}

.summary-content {
  padding: 2rem;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.08) 0%, rgba(118, 75, 162, 0.05) 100%);
  border-radius: 16px;
  line-height: 1.8;
  border: 1px solid rgba(102, 126, 234, 0.1);
  box-shadow: inset 0 2px 8px rgba(102, 126, 234, 0.05);
  transition: all 0.3s ease;
}

.summary-content:hover {
  box-shadow: inset 0 2px 12px rgba(102, 126, 234, 0.1);
  border-color: rgba(102, 126, 234, 0.2);
}

/* Markdown内容样式 */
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

.markdown-content :deep(h4),
.markdown-content :deep(h5),
.markdown-content :deep(h6) {
  font-size: 1.1rem;
  font-weight: 600;
  margin: 1rem 0 0.5rem 0;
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

/* 报告标签页 */
.reports-section {
  margin-top: 2rem;
}

.report-tabs {
  margin-top: 1rem;
}

.report-content {
  padding: 1.5rem;
  background: rgba(102, 126, 234, 0.02);
  border-radius: 12px;
  min-height: 200px;
}

/* 辩论分析 */
.debate-section {
  margin-top: 2rem;
}

.debate-subtitle {
  font-size: 1.25rem;
  font-weight: 700;
  margin: 2rem 0 1.5rem 0;
  color: #2c3e50;
  padding-bottom: 0.75rem;
  border-bottom: 3px solid #e4e7ed;
  font-family: 'Inter', sans-serif;
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.debate-subtitle::after {
  content: '';
  position: absolute;
  bottom: -3px;
  left: 0;
  width: 80px;
  height: 3px;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 3px;
}

.debate-subtitle i {
  color: #667eea;
  font-size: 1.3rem;
}

.debate-content {
  margin-bottom: 2rem;
}

.debate-view {
  margin-bottom: 1.5rem;
  padding: 2rem;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
  border-left: 5px solid transparent;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

.debate-view::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 5px;
  height: 100%;
  background: inherit;
  transition: width 0.4s ease;
}

.debate-view:hover::before {
  width: 8px;
}

.debate-view:hover {
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
  transform: translateY(-4px) scale(1.01);
}

.debate-view.debate-bull {
  border-left-color: #67c23a;
  background: linear-gradient(to right, rgba(103, 194, 58, 0.08), rgba(103, 194, 58, 0.03), #fff);
  box-shadow: 0 4px 15px rgba(103, 194, 58, 0.15);
}

.debate-view.debate-bull:hover {
  box-shadow: 0 8px 25px rgba(103, 194, 58, 0.25);
}

.debate-view.debate-bear {
  border-left-color: #f56c6c;
  background: linear-gradient(to right, rgba(245, 108, 108, 0.08), rgba(245, 108, 108, 0.03), #fff);
  box-shadow: 0 4px 15px rgba(245, 108, 108, 0.15);
}

.debate-view.debate-bear:hover {
  box-shadow: 0 8px 25px rgba(245, 108, 108, 0.25);
}

.debate-view.debate-risky {
  border-left-color: #e6a23c;
  background: linear-gradient(to right, rgba(230, 162, 60, 0.08), rgba(230, 162, 60, 0.03), #fff);
  box-shadow: 0 4px 15px rgba(230, 162, 60, 0.15);
}

.debate-view.debate-risky:hover {
  box-shadow: 0 8px 25px rgba(230, 162, 60, 0.25);
}

.debate-view.debate-safe {
  border-left-color: #409eff;
  background: linear-gradient(to right, rgba(64, 158, 255, 0.08), rgba(64, 158, 255, 0.03), #fff);
  box-shadow: 0 4px 15px rgba(64, 158, 255, 0.15);
}

.debate-view.debate-safe:hover {
  box-shadow: 0 8px 25px rgba(64, 158, 255, 0.25);
}

.debate-view.debate-neutral {
  border-left-color: #909399;
  background: linear-gradient(to right, rgba(144, 147, 153, 0.08), rgba(144, 147, 153, 0.03), #fff);
  box-shadow: 0 4px 15px rgba(144, 147, 153, 0.15);
}

.debate-view.debate-neutral:hover {
  box-shadow: 0 8px 25px rgba(144, 147, 153, 0.25);
}

.debate-judge {
  margin-top: 2rem;
  padding: 2rem;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.12), rgba(118, 75, 162, 0.08));
  border-left: 5px solid #667eea;
  font-weight: 600;
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.2);
  transition: all 0.4s ease;
  position: relative;
  overflow: hidden;
}

.debate-judge::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.2) 0%, transparent 70%);
  animation: shimmer 4s infinite;
}

.debate-judge:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
  border-left-width: 6px;
}

.debate-view-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1.25rem;
  font-size: 1.2rem;
  color: #2c3e50;
  font-weight: 700;
  font-family: 'Inter', sans-serif;
  padding-bottom: 0.75rem;
  border-bottom: 2px solid rgba(0, 0, 0, 0.08);
  position: relative;
}

.debate-view-header::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 50px;
  height: 2px;
  background: currentColor;
  border-radius: 2px;
}

.debate-view-header i {
  font-size: 1.4rem;
}

.debate-bull .debate-view-header {
  color: #67c23a;
}

.debate-bear .debate-view-header {
  color: #f56c6c;
}

.debate-risky .debate-view-header {
  color: #e6a23c;
}

.debate-safe .debate-view-header {
  color: #409eff;
}

.debate-neutral .debate-view-header {
  color: #909399;
}

.debate-view-content {
  line-height: 1.8;
  color: #606266;
}

/* 简化版辩论分析样式 */
.debate-summary-card {
  margin-bottom: 2rem;
  padding: 1.5rem;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(102, 126, 234, 0.1);
  transition: all 0.3s ease;
}

.debate-summary-card:hover {
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.debate-summary-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid rgba(102, 126, 234, 0.1);
}

.debate-summary-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #2c3e50;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-family: 'Inter', sans-serif;
}

.debate-summary-header i {
  color: #667eea;
  font-size: 1.3rem;
}

.debate-toggle-btn {
  color: #667eea;
  font-size: 0.9rem;
  padding: 0.25rem 0.5rem;
  transition: all 0.3s ease;
}

.debate-toggle-btn:hover {
  color: #764ba2;
  background: rgba(102, 126, 234, 0.1);
  border-radius: 6px;
}

.debate-view-compact {
  margin-bottom: 1rem;
  padding: 1rem 1.25rem;
  border-radius: 12px;
  background: rgba(102, 126, 234, 0.03);
  border-left: 3px solid transparent;
  transition: all 0.3s ease;
}

.debate-view-compact:hover {
  background: rgba(102, 126, 234, 0.06);
  transform: translateX(3px);
}

.debate-view-compact.debate-bull {
  border-left-color: #67c23a;
  background: rgba(103, 194, 58, 0.05);
}

.debate-view-compact.debate-bear {
  border-left-color: #f56c6c;
  background: rgba(245, 108, 108, 0.05);
}

.debate-view-compact.debate-risky {
  border-left-color: #e6a23c;
  background: rgba(230, 162, 60, 0.05);
}

.debate-view-compact.debate-safe {
  border-left-color: #409eff;
  background: rgba(64, 158, 255, 0.05);
}

.debate-view-compact.debate-neutral {
  border-left-color: #909399;
  background: rgba(144, 147, 153, 0.05);
}

.debate-view-header-compact {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
  font-size: 1rem;
  color: #2c3e50;
  font-weight: 600;
}

.debate-view-header-compact i {
  font-size: 1.1rem;
}

.debate-view-content-compact {
  line-height: 1.6;
  color: #606266;
  font-size: 0.95rem;
}

.debate-judge-compact {
  margin-top: 1.5rem;
  padding: 1.5rem;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.08));
  border-left: 4px solid #667eea;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.15);
}

/* 市场概览网格布局 */
.market-summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  margin-top: 1rem;
}

.summary-card {
  padding: 2rem 1.5rem;
  background: #fff;
  border-radius: 16px;
  border: 2px solid #e4e7ed;
  text-align: center;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}

.summary-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #667eea, #764ba2);
  transform: scaleX(0);
  transition: transform 0.4s ease;
}

.summary-card:hover::before {
  transform: scaleX(1);
}

.summary-card:hover {
  transform: translateY(-5px) scale(1.02);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.12);
  border-color: rgba(102, 126, 234, 0.3);
}

.summary-card-label {
  font-size: 0.9rem;
  color: #909399;
  margin-bottom: 0.5rem;
}

.summary-card-value {
  font-size: 1.8rem;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 0.5rem;
  font-family: 'Inter', sans-serif;
  transition: all 0.3s ease;
}

.summary-card:hover .summary-card-value {
  transform: scale(1.1);
}

.summary-card-ratio {
  font-size: 0.85rem;
  color: #909399;
  margin-top: 0.25rem;
}

.summary-card-up {
  border-color: #67c23a;
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.1) 0%, rgba(103, 194, 58, 0.04) 100%);
  box-shadow: 0 4px 15px rgba(103, 194, 58, 0.15);
}

.summary-card-up:hover {
  box-shadow: 0 8px 25px rgba(103, 194, 58, 0.25);
  border-color: #5daf34;
}

.summary-card-down {
  border-color: #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.1) 0%, rgba(245, 108, 108, 0.04) 100%);
  box-shadow: 0 4px 15px rgba(245, 108, 108, 0.15);
}

.summary-card-down:hover {
  box-shadow: 0 8px 25px rgba(245, 108, 108, 0.25);
  border-color: #f45151;
}

.summary-card.change-up {
  border-color: #67c23a;
  background: linear-gradient(135deg, rgba(103, 194, 58, 0.12) 0%, rgba(103, 194, 58, 0.06) 100%);
  box-shadow: 0 4px 15px rgba(103, 194, 58, 0.2);
}

.summary-card.change-up:hover {
  box-shadow: 0 8px 25px rgba(103, 194, 58, 0.3);
  border-color: #5daf34;
}

.summary-card.change-down {
  border-color: #f56c6c;
  background: linear-gradient(135deg, rgba(245, 108, 108, 0.12) 0%, rgba(245, 108, 108, 0.06) 100%);
  box-shadow: 0 4px 15px rgba(245, 108, 108, 0.2);
}

.summary-card.change-down:hover {
  box-shadow: 0 8px 25px rgba(245, 108, 108, 0.3);
  border-color: #f45151;
}

.summary-card.change-up .summary-card-value {
  color: #67c23a;
}

.summary-card.change-down .summary-card-value {
  color: #f56c6c;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .market-trend-analysis-view {
    padding: 16px;
  }

  .banner-title {
    font-size: 1.6rem;
    flex-direction: column;
    gap: 0.5rem;
  }

  .banner-icon {
    font-size: 1.6rem;
  }

  .banner-subtitle {
    font-size: 0.9rem;
  }

  .action-buttons-wrapper {
    flex-direction: column;
  }

  .action-button,
  .secondary-action {
    width: 100%;
    min-width: 100%;
  }

  .query-form :deep(.el-form-item) {
    margin-bottom: 1.25rem;
  }
}

/* 选择器样式优化 */
.query-form :deep(.el-form-item) {
  margin-bottom: 1.5rem;
}

.query-form :deep(.el-input__wrapper) {
  min-height: 44px;
  padding: 0 12px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.query-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px rgba(102, 126, 234, 0.3) inset;
}

.query-form :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.2) inset;
}

.query-form :deep(.el-select) {
  min-height: 44px;
}

.query-form :deep(.el-select .el-input__wrapper) {
  cursor: pointer;
}

.query-form :deep(.el-date-editor) {
  min-height: 44px;
  width: 100%;
}

.query-form :deep(.el-date-editor .el-input__wrapper) {
  cursor: pointer;
}

/* 下拉选项样式 */
.option-content {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.5rem 0;
}

.option-icon {
  color: #667eea;
  font-size: 1.1rem;
  width: 20px;
  text-align: center;
  flex-shrink: 0;
}

.option-desc {
  margin-left: auto;
  font-size: 0.85rem;
  color: #909399;
  font-weight: normal;
}

.query-form :deep(.el-select-dropdown__item) {
  padding: 12px 20px;
  min-height: 48px;
  transition: all 0.2s ease;
}

.query-form :deep(.el-select-dropdown__item:hover) {
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
}

.query-form :deep(.el-select-dropdown__item.is-selected) {
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%);
  color: #667eea;
  font-weight: 600;
}

.query-form :deep(.el-select-dropdown__item.is-selected::after) {
  content: '✓';
  position: absolute;
  right: 20px;
  color: #667eea;
  font-weight: bold;
  font-size: 1.2rem;
}

.query-form :deep(.el-select-dropdown__item) {
  position: relative;
}

/* 选择器下拉箭头样式 */
.query-form :deep(.el-select .el-input__suffix) {
  color: #667eea;
  transition: transform 0.3s ease;
}

.query-form :deep(.el-select.is-focus .el-input__suffix) {
  transform: rotate(180deg);
}

/* 研究深度选择器图标 */
.depth-select :deep(.el-input__wrapper) {
  position: relative;
}

.depth-select :deep(.el-input__wrapper::before) {
  content: '';
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-family: 'Font Awesome 5 Free';
  font-weight: 900;
  font-size: 14px;
  color: #667eea;
  z-index: 1;
  pointer-events: none;
  display: block;
}

.depth-select :deep(.el-input__inner) {
  padding-left: 2.5rem !important;
}

/* 根据选中的深度值显示不同图标 */
.depth-select.depth-1 :deep(.el-input__wrapper::before) {
  content: '\f0e7'; /* fa-bolt */
}

.depth-select.depth-2 :deep(.el-input__wrapper::before) {
  content: '\f201'; /* fa-chart-line */
}

.depth-select.depth-3 :deep(.el-input__wrapper::before) {
  content: '\f080'; /* fa-chart-bar */
}
</style>

