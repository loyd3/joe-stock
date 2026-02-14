<template>
  <!--
    AutoTradeView - 自动交易管理视图

    用途：基于策略选股的自动交易系统，支持风险控制和实时监控
    功能：交易配置管理、订单管理、持仓管理、交易统计、交易日志
  -->
  <div class="auto-trade-view">
    <!-- 顶部横幅：页面标题和说明 -->
    <el-card shadow="always" class="hero-banner">
      <div class="hero-content">
        <h1 class="banner-title">
          <i class="fa fa-line-chart banner-icon"></i>
          自动交易管理
        </h1>
        <p class="banner-subtitle">
          基于策略选股的自动交易系统，支持风险控制和实时监控
        </p>
      </div>
    </el-card>

    <!-- 操作指南提示 -->
    <el-card v-if="showHelp" shadow="hover" class="help-card">
      <template #header>
        <div class="help-header">
          <span><i class="fa fa-question-circle"></i> 自动交易操作指南</span>
          <el-button text @click="showHelp = false">
            <i class="fa fa-times"></i>
          </el-button>
        </div>
      </template>
      <div class="help-content">
        <el-steps :active="currentStep" direction="vertical" finish-status="success">
          <el-step title="第一步：配置交易客户端">
            <template #description>
              <div class="step-content">
                <p><strong>1.1 选择券商类型</strong></p>
                <p>根据您使用的券商，选择对应的客户端类型：</p>
                <ul>
                  <li><strong>东方财富</strong>：选择 <code>eastmoney</code> 或 <code>dfcf</code></li>
                  <li><strong>同花顺客户端</strong>：选择 <code>ths</code>（需要手动登录）</li>
                  <li><strong>华泰证券</strong>：选择 <code>ht_client</code></li>
                  <li><strong>国金证券</strong>：选择 <code>gj_client</code></li>
                  <li><strong>海通证券</strong>：选择 <code>htzq_client</code></li>
                  <li><strong>雪球</strong>：选择 <code>xq</code></li>
                </ul>
                <p><strong>1.2 填写客户端配置</strong></p>
                <ul>
                  <li><strong>同花顺方式</strong>：填写 <code>exe_path</code>（客户端路径），需要先手动登录客户端</li>
                  <li><strong>自动登录方式</strong>：填写 <code>user</code>（用户名）和 <code>password</code>（密码）</li>
                  <li><strong>华泰证券</strong>：还需要填写 <code>comm_password</code>（通讯密码）</li>
                </ul>
              </div>
            </template>
          </el-step>
          <el-step title="第二步：设置风险控制参数">
            <template #description>
              <div class="step-content">
                <p>根据您的风险承受能力，设置以下参数：</p>
                <ul>
                  <li><strong>最大持仓数量</strong>：限制同时持有的股票数量（建议：5-10只）</li>
                  <li><strong>单股最大仓位%</strong>：单只股票的最大仓位比例（建议：10-20%）</li>
                  <li><strong>总仓位最大比例%</strong>：总仓位占资金的比例（建议：60-80%）</li>
                  <li><strong>最小/最大交易金额</strong>：限制单次交易金额范围</li>
                  <li><strong>止损比例%</strong>：亏损达到此比例时自动卖出（建议：3-5%）</li>
                  <li><strong>止盈比例%</strong>：盈利达到此比例时自动卖出（建议：8-15%）</li>
                  <li><strong>交易时间</strong>：设置允许交易的时间段（默认：09:30-15:00）</li>
                </ul>
              </div>
            </template>
          </el-step>
          <el-step title="第三步：启用配置并启动交易服务">
            <template #description>
              <div class="step-content">
                <p><strong>3.1 启用配置</strong></p>
                <p>在配置列表中，将"状态"开关打开，启用该配置。</p>
                <p><strong>3.2 启动交易服务</strong></p>
                <p>在服务器上启动交易服务：</p>
                <pre><code># Windows
python joestock/bin/run_trade.bat

# Linux/Mac
bash joestock/bin/run_trade.sh</code></pre>
                <p><strong>3.3 注意事项</strong></p>
                <ul>
                  <li>如果使用同花顺方式，需要先手动打开并登录客户端</li>
                  <li>确保交易服务正常运行，可以查看日志文件：<code>joestock/log/stock_trade.log</code></li>
                  <li>建议先在测试环境或小额账户中测试</li>
                </ul>
              </div>
            </template>
          </el-step>
          <el-step title="第四步：监控交易情况">
            <template #description>
              <div class="step-content">
                <p><strong>4.1 查看订单</strong></p>
                <p>在"订单管理"标签页中，可以查看所有交易订单的状态：</p>
                <ul>
                  <li><strong>待成交</strong>：订单已提交，等待成交</li>
                  <li><strong>已成交</strong>：订单已全部成交</li>
                  <li><strong>部分成交</strong>：订单部分成交</li>
                  <li><strong>已取消</strong>：订单已取消</li>
                  <li><strong>失败</strong>：订单提交失败</li>
                </ul>
                <p><strong>4.2 查看持仓</strong></p>
                <p>在"持仓管理"标签页中，可以查看当前持仓情况，包括盈亏信息。</p>
                <p><strong>4.3 查看统计</strong></p>
                <p>在"交易统计"标签页中，可以查看每日交易统计和盈亏情况。</p>
                <p><strong>4.4 查看日志</strong></p>
                <p>在"交易日志"标签页中，可以查看详细的交易日志和错误信息。</p>
              </div>
            </template>
          </el-step>
        </el-steps>
        <el-divider />
        <div class="help-footer">
          <el-alert
            type="warning"
            show-icon
            :closable="false"
            title="风险提示"
          >
            <template #default>
              <ul class="warning-list">
                <li>自动交易涉及真实资金，请谨慎使用</li>
                <li>建议先在测试环境或小额账户中测试</li>
                <li>定期检查交易订单和持仓情况</li>
                <li>设置合理的止损比例，控制风险</li>
                <li>股市有风险，投资需谨慎</li>
              </ul>
            </template>
          </el-alert>
          <div class="help-links">
            <el-button type="primary" text @click="openHelpDialog">
              <i class="fa fa-book"></i> 查看详细文档
            </el-button>
            <el-button type="info" text @click="showHelp = false">
              我知道了
            </el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 标签页 -->
    <el-card shadow="hover" class="trade-card">
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <!-- 交易配置 -->
        <el-tab-pane label="交易配置" name="config">
          <div class="config-section">
            <div class="section-header">
              <h3>交易配置管理</h3>
              <div class="header-actions">
                <el-button @click="showHelp = !showHelp">
                  <i class="fa fa-question-circle"></i> {{ showHelp ? '隐藏' : '显示' }}操作指南
                </el-button>
                <el-button type="primary" @click="handleAddConfig">
                  <i class="fa fa-plus"></i> 添加配置
                </el-button>
              </div>
            </div>
            
            <el-table
              v-loading="configLoading"
              :data="tradeConfigs"
              stripe
              border
              style="width: 100%"
            >
              <el-table-column prop="strategy_name" label="策略名称" width="150" />
              <el-table-column prop="strategy_type" label="策略类型" width="100">
                <template #default="{ row }">
                  <el-tag :type="getStrategyTypeTag(row.strategy_type)">
                    {{ getStrategyTypeName(row.strategy_type) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="is_enabled" label="状态" width="80" align="center">
                <template #default="{ row }">
                  <el-switch
                    v-model="row.is_enabled"
                    :active-value="1"
                    :inactive-value="0"
                    @change="handleToggleConfig(row)"
                  />
                </template>
              </el-table-column>
              <el-table-column prop="max_position_count" label="最大持仓" width="100" />
              <el-table-column prop="max_single_position_ratio" label="单股仓位%" width="120" />
              <el-table-column prop="stop_loss_ratio" label="止损%" width="100" />
              <el-table-column prop="take_profit_ratio" label="止盈%" width="100" />
              <el-table-column label="操作" width="150" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" size="small" text @click="handleEditConfig(row)">
                    编辑
                  </el-button>
                  <el-button type="danger" size="small" text @click="handleDeleteConfig(row)">
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- 订单管理 -->
        <el-tab-pane label="订单管理" name="orders">
          <div class="orders-section">
            <div class="section-header">
              <h3>交易订单</h3>
              <div class="header-actions">
                <el-select v-model="orderStatusFilter" placeholder="筛选状态" clearable style="width: 150px; margin-right: 10px;">
                  <el-option label="全部" value="" />
                  <el-option label="待成交" value="pending" />
                  <el-option label="已成交" value="filled" />
                  <el-option label="部分成交" value="partial" />
                  <el-option label="已取消" value="cancelled" />
                  <el-option label="失败" value="failed" />
                </el-select>
                <el-button @click="fetchOrders">
                  <i class="fa fa-refresh"></i> 刷新
                </el-button>
              </div>
            </div>
            
            <el-table
              v-loading="ordersLoading"
              :data="orders"
              stripe
              border
              style="width: 100%"
            >
              <el-table-column prop="code" label="代码" width="100" />
              <el-table-column prop="name" label="名称" width="120" />
              <el-table-column prop="trade_type" label="类型" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.trade_type === 'buy' ? 'success' : 'danger'">
                    {{ row.trade_type === 'buy' ? '买入' : '卖出' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="price" label="委托价" width="100" />
              <el-table-column prop="amount" label="委托量" width="100" />
              <el-table-column prop="amount_filled" label="成交量" width="100" />
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="getOrderStatusTag(row.status)">
                    {{ getOrderStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="strategy_name" label="策略" width="150" />
              <el-table-column prop="created_at" label="创建时间" width="160" />
            </el-table>
            
            <div class="pagination-container">
              <el-pagination
                :current-page="orderPage"
                :page-sizes="[10, 20, 50, 100]"
                :page-size="orderPageSize"
                layout="total, sizes, prev, pager, next, jumper"
                :total="orderTotal"
                background
                @size-change="handleOrderSizeChange"
                @current-change="handleOrderPageChange"
              />
            </div>
          </div>
        </el-tab-pane>

        <!-- 持仓管理 -->
        <el-tab-pane label="持仓管理" name="positions">
          <div class="positions-section">
            <div class="section-header">
              <h3>当前持仓</h3>
              <el-button @click="fetchPositions">
                <i class="fa fa-refresh"></i> 刷新
              </el-button>
            </div>
            
            <el-table
              v-loading="positionsLoading"
              :data="positions"
              stripe
              border
              style="width: 100%"
            >
              <el-table-column prop="code" label="代码" width="100" />
              <el-table-column prop="name" label="名称" width="120" />
              <el-table-column prop="amount" label="持仓数量" width="120" />
              <el-table-column prop="cost_price" label="成本价" width="100" />
              <el-table-column prop="current_price" label="当前价" width="100" />
              <el-table-column prop="profit_loss" label="盈亏金额" width="120">
                <template #default="{ row }">
                  <span :class="row.profit_loss >= 0 ? 'profit' : 'loss'">
                    {{ row.profit_loss >= 0 ? '+' : '' }}{{ row.profit_loss.toFixed(2) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="profit_loss_ratio" label="盈亏比例" width="120">
                <template #default="{ row }">
                  <span :class="row.profit_loss_ratio >= 0 ? 'profit' : 'loss'">
                    {{ row.profit_loss_ratio >= 0 ? '+' : '' }}{{ row.profit_loss_ratio.toFixed(2) }}%
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="strategy_name" label="策略" width="150" />
              <el-table-column prop="first_buy_date" label="首次买入" width="120" />
            </el-table>
          </div>
        </el-tab-pane>

        <!-- 交易统计 -->
        <el-tab-pane label="交易统计" name="statistics">
          <div class="statistics-section">
            <div class="section-header">
              <h3>交易统计</h3>
            </div>
            
            <el-row v-if="statistics.today" :gutter="20">
              <el-col :span="6">
                <el-card shadow="hover">
                  <div class="stat-item">
                    <div class="stat-label">今日交易次数</div>
                    <div class="stat-value">{{ statistics.today.total_trades }}</div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card shadow="hover">
                  <div class="stat-item">
                    <div class="stat-label">今日盈亏</div>
                    <div class="stat-value" :class="statistics.today.profit_loss >= 0 ? 'profit' : 'loss'">
                      {{ statistics.today.profit_loss >= 0 ? '+' : '' }}{{ statistics.today.profit_loss.toFixed(2) }}
                    </div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card shadow="hover">
                  <div class="stat-item">
                    <div class="stat-label">持仓数量</div>
                    <div class="stat-value">{{ statistics.today.position_count }}</div>
                  </div>
                </el-card>
              </el-col>
              <el-col :span="6">
                <el-card shadow="hover">
                  <div class="stat-item">
                    <div class="stat-label">总资产</div>
                    <div class="stat-value">{{ statistics.today.total_assets.toFixed(2) }}</div>
                  </div>
                </el-card>
              </el-col>
            </el-row>
          </div>
        </el-tab-pane>

        <!-- 交易日志 -->
        <el-tab-pane label="交易日志" name="logs">
          <div class="logs-section">
            <div class="section-header">
              <h3>交易日志</h3>
              <div class="header-actions">
                <el-select v-model="logTypeFilter" placeholder="筛选类型" clearable style="width: 150px; margin-right: 10px;">
                  <el-option label="全部" value="" />
                  <el-option label="交易" value="trade" />
                  <el-option label="错误" value="error" />
                  <el-option label="警告" value="warning" />
                  <el-option label="信息" value="info" />
                </el-select>
                <el-button @click="fetchLogs">
                  <i class="fa fa-refresh"></i> 刷新
                </el-button>
              </div>
            </div>
            
            <el-table
              v-loading="logsLoading"
              :data="logs"
              stripe
              border
              style="width: 100%"
            >
              <el-table-column prop="log_type" label="类型" width="100">
                <template #default="{ row }">
                  <el-tag :type="getLogTypeTag(row.log_type)">
                    {{ getLogTypeName(row.log_type) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="code" label="股票代码" width="100" />
              <el-table-column prop="message" label="消息" />
              <el-table-column prop="created_at" label="时间" width="160" />
            </el-table>
            
            <div class="pagination-container">
              <el-pagination
                :current-page="logPage"
                :page-sizes="[20, 50, 100, 200]"
                :page-size="logPageSize"
                layout="total, sizes, prev, pager, next, jumper"
                :total="logTotal"
                background
                @size-change="handleLogSizeChange"
                @current-change="handleLogPageChange"
              />
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 配置编辑对话框 -->
    <el-dialog
      v-model="configDialogVisible"
      :title="editingConfig?.id ? '编辑配置' : '添加配置'"
      width="800px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <el-form :model="editingConfig" label-width="150px">
        <el-form-item label="策略名称" required>
          <el-input v-model="editingConfig.strategy_name" placeholder="请输入策略名称" />
        </el-form-item>
        <el-form-item label="策略类型" required>
          <el-select v-model="editingConfig.strategy_type" style="width: 100%">
            <el-option label="策略选股" value="strategy" />
            <el-option label="AI分析" value="ai" />
            <el-option label="手动交易" value="manual" />
          </el-select>
        </el-form-item>
        <el-form-item label="券商类型" required>
          <el-select v-model="editingConfig.broker" placeholder="请选择券商类型" style="width: 100%">
            <el-option label="东方财富" value="eastmoney" />
            <el-option label="东方财富（别名）" value="dfcf" />
            <el-option label="同花顺客户端" value="ths" />
            <el-option label="华泰证券" value="ht_client" />
            <el-option label="国金证券" value="gj_client" />
            <el-option label="海通证券" value="htzq_client" />
            <el-option label="通用同花顺" value="universal_client" />
            <el-option label="广发证券" value="gf_client" />
            <el-option label="雪球" value="xq" />
          </el-select>
          <div class="form-item-tip">
            <i class="fa fa-info-circle"></i>
            <span v-if="editingConfig.broker === 'ths' || editingConfig.broker === 'gf_client'">
              需要先手动登录客户端，然后填写客户端路径（exe_path）
            </span>
            <span v-else-if="editingConfig.broker === 'eastmoney' || editingConfig.broker === 'dfcf'">
              支持两种方式：1) 同花顺方式（填写exe_path） 2) 自动登录（填写user和password）
            </span>
            <span v-else-if="editingConfig.broker === 'ht_client'">
              需要填写用户名、密码和通讯密码
            </span>
            <span v-else-if="editingConfig.broker === 'xq'">
              需要填写cookies、portfolio_code和portfolio_market
            </span>
            <span v-else>
              需要填写用户名和密码
            </span>
          </div>
        </el-form-item>
        <el-form-item label="客户端配置" required>
          <el-tabs v-model="clientConfigTab" type="border-card">
            <el-tab-pane label="同花顺方式" name="exe_path">
              <el-form-item label="客户端路径">
                <el-input 
                  v-model="editingConfig.client_config.exe_path" 
                  placeholder="例如：C:/Program Files/东方财富/xiadan.exe"
                >
                  <template #append>
                    <el-button @click="selectExePath">浏览</el-button>
                  </template>
                </el-input>
                <div class="form-item-tip">
                  <i class="fa fa-info-circle"></i>
                  适用于同花顺客户端（ths/gf_client）或东方财富同花顺方式
                </div>
              </el-form-item>
            </el-tab-pane>
            <el-tab-pane label="自动登录" name="login">
              <el-form-item label="用户名">
                <el-input v-model="editingConfig.client_config.user" placeholder="请输入交易账号" />
              </el-form-item>
              <el-form-item label="密码">
                <el-input 
                  v-model="editingConfig.client_config.password" 
                  type="password" 
                  placeholder="请输入交易密码"
                  show-password
                />
              </el-form-item>
              <el-form-item 
                v-if="editingConfig.broker === 'ht_client'" 
                label="通讯密码"
              >
                <el-input 
                  v-model="editingConfig.client_config.comm_password" 
                  type="password" 
                  placeholder="请输入通讯密码（仅华泰证券需要）"
                  show-password
                />
              </el-form-item>
              <div v-if="editingConfig.broker === 'eastmoney' || editingConfig.broker === 'dfcf'" class="form-item-tip">
                <i class="fa fa-info-circle"></i>
                如果 easytrader 支持东方财富自动登录，可以使用此方式；否则请使用同花顺方式
              </div>
            </el-tab-pane>
            <el-tab-pane v-if="editingConfig.broker === 'xq'" label="雪球配置" name="xq">
              <el-form-item label="Cookies">
                <el-input 
                  v-model="editingConfig.client_config.cookies" 
                  type="textarea" 
                  :rows="3"
                  placeholder="请输入雪球 cookies"
                />
              </el-form-item>
              <el-form-item label="组合代码">
                <el-input 
                  v-model="editingConfig.client_config.portfolio_code" 
                  placeholder="例如：ZH818559"
                />
              </el-form-item>
              <el-form-item label="交易市场">
                <el-select v-model="editingConfig.client_config.portfolio_market" placeholder="请选择交易市场">
                  <el-option label="A股" value="cn" />
                  <el-option label="美股" value="us" />
                  <el-option label="港股" value="hk" />
                </el-select>
              </el-form-item>
            </el-tab-pane>
          </el-tabs>
        </el-form-item>
        <el-form-item label="启用状态">
          <el-switch
            v-model="editingConfig.is_enabled"
            :active-value="1"
            :inactive-value="0"
          />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="最大持仓数">
              <el-input-number v-model="editingConfig.max_position_count" :min="1" :max="50" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单股最大仓位%">
              <el-input-number v-model="editingConfig.max_single_position_ratio" :min="1" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="总仓位最大比例%">
              <el-input-number v-model="editingConfig.max_total_position_ratio" :min="1" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最小交易金额">
              <el-input-number v-model="editingConfig.min_trade_amount" :min="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="最大单次交易金额">
              <el-input-number v-model="editingConfig.max_trade_amount" :min="1000" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="止损比例%">
              <el-input-number v-model="editingConfig.stop_loss_ratio" :min="0" :max="50" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="止盈比例%">
              <el-input-number v-model="editingConfig.take_profit_ratio" :min="0" :max="100" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="交易开始时间">
              <el-time-picker v-model="editingConfig.trade_time_start" format="HH:mm:ss" value-format="HH:mm:ss" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="交易结束时间">
          <el-time-picker v-model="editingConfig.trade_time_end" format="HH:mm:ss" value-format="HH:mm:ss" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="configDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="configSaving" @click="handleSaveConfig">
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 帮助文档对话框 -->
    <el-dialog
      v-model="helpDialogVisible"
      title="自动交易详细操作指南"
      width="900px"
      :modal-append-to-body="true"
      :append-to-body="true"
    >
      <div class="help-dialog-content">
        <el-tabs>
          <el-tab-pane label="快速开始">
            <h3>一、配置交易客户端</h3>
            <ol>
              <li>点击"添加配置"按钮</li>
              <li>选择券商类型（如：东方财富、同花顺等）</li>
              <li>根据券商类型填写客户端配置：
                <ul>
                  <li><strong>同花顺方式</strong>：填写客户端路径（exe_path），需要先手动登录</li>
                  <li><strong>自动登录</strong>：填写用户名和密码</li>
                </ul>
              </li>
            </ol>
            
            <h3>二、设置风险参数</h3>
            <p>根据您的风险承受能力设置：</p>
            <ul>
              <li>最大持仓数量：建议 5-10 只</li>
              <li>单股最大仓位：建议 10-20%</li>
              <li>总仓位比例：建议 60-80%</li>
              <li>止损比例：建议 3-5%</li>
              <li>止盈比例：建议 8-15%</li>
            </ul>
            
            <h3>三、启用并启动</h3>
            <ol>
              <li>保存配置后，将"状态"开关打开</li>
              <li>启动交易服务（在服务器上运行）</li>
              <li>如果使用同花顺方式，先手动登录客户端</li>
            </ol>
          </el-tab-pane>
          
          <el-tab-pane label="券商配置">
            <h3>支持的券商类型</h3>
            <el-table :data="brokerConfigs" border>
              <el-table-column prop="name" label="券商名称" width="150" />
              <el-table-column prop="broker" label="Broker类型" width="150" />
              <el-table-column prop="config" label="配置要求" />
            </el-table>
          </el-tab-pane>
          
          <el-tab-pane label="常见问题">
            <el-collapse>
              <el-collapse-item title="如何选择券商类型？">
                <p>根据您使用的券商客户端选择对应的类型。如果不确定，可以查看券商官网是否有提供同花顺版本的客户端。</p>
              </el-collapse-item>
              <el-collapse-item title="同花顺方式和自动登录方式有什么区别？">
                <p><strong>同花顺方式</strong>：需要先手动打开并登录客户端，程序会自动连接。适用于支持同花顺接口的券商。</p>
                <p><strong>自动登录方式</strong>：程序自动登录，无需手动操作。需要 easytrader 支持该券商的自动登录。</p>
              </el-collapse-item>
              <el-collapse-item title="配置保存后不生效怎么办？">
                <ol>
                  <li>检查配置是否已启用（状态开关是否打开）</li>
                  <li>检查 broker 类型是否正确</li>
                  <li>检查客户端配置格式是否正确</li>
                  <li>查看交易日志了解详细错误信息</li>
                  <li>重启交易服务</li>
                </ol>
              </el-collapse-item>
              <el-collapse-item title="如何查看交易日志？">
                <p>在"交易日志"标签页中可以查看所有交易相关的日志，包括交易记录、错误信息和警告。</p>
              </el-collapse-item>
              <el-collapse-item title="如何停止自动交易？">
                <p>在配置列表中，将"状态"开关关闭，或停止交易服务。</p>
              </el-collapse-item>
            </el-collapse>
          </el-tab-pane>
          
          <el-tab-pane label="风险提示">
            <el-alert
              type="warning"
              show-icon
              :closable="false"
              title="重要风险提示"
            >
              <template #default>
                <ul class="warning-list">
                  <li><strong>实盘交易风险</strong>：自动交易涉及真实资金，请谨慎使用</li>
                  <li><strong>策略风险</strong>：策略选股结果仅供参考，不保证盈利</li>
                  <li><strong>系统风险</strong>：系统故障可能导致交易失败或重复交易</li>
                  <li><strong>市场风险</strong>：股市有风险，投资需谨慎</li>
                </ul>
                <p style="margin-top: 10px;"><strong>使用建议：</strong></p>
                <ul>
                  <li>建议先在测试环境或模拟账户中测试</li>
                  <li>首次使用建议设置较小的交易金额</li>
                  <li>定期检查交易订单和持仓情况</li>
                  <li>设置合理的止损比例，控制风险</li>
                  <li>根据实际情况调整策略参数</li>
                </ul>
              </template>
            </el-alert>
          </el-tab-pane>
        </el-tabs>
      </div>
      <template #footer>
        <el-button type="primary" @click="helpDialogVisible = false">我知道了</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
/**
 * AutoTradeView 自动交易管理视图组件
 *
 * 功能说明：
 * 本组件是自动交易系统的管理界面，支持策略配置、订单管理、持仓监控、交易统计和日志查看。
 *
 * 核心功能：
 * 1. 交易配置管理：
 *    - 支持多种券商类型（东方财富、同花顺、华泰证券等）
 *    - 配置客户端连接方式（exe_path或账号密码）
 *    - 设置风险控制参数（最大持仓、仓位比例、止损止盈等）
 *    - 启用/禁用交易配置
 *
 * 2. 订单管理：
 *    - 查看所有交易订单
 *    - 按状态筛选订单（待成交、已成交、部分成交、已取消、失败）
 *    - 分页展示订单列表
 *
 * 3. 持仓管理：
 *    - 查看当前持仓情况
 *    - 显示成本价、当前价、盈亏金额和比例
 *
 * 4. 交易统计：
 *    - 展示今日交易次数、盈亏、持仓数量、总资产
 *    - 历史交易统计
 *
 * 5. 交易日志：
 *    - 查看交易、错误、警告、信息日志
 *    - 按类型筛选日志
 *    - 分页展示日志列表
 *
 * 6. 操作指南：
 *    - 提供详细的自动交易操作步骤
 *    - 券商配置说明
 *    - 风险提示
 *
 * 数据流向：
 * 1. 组件挂载时获取交易配置列表
 * 2. 切换标签页时加载对应数据（订单、持仓、统计、日志）
 * 3. 用户修改配置后保存到后端
 * 4. 实时更新交易状态和统计数据
 *
 * 依赖API：
 * - getTradeConfigs: 获取交易配置列表
 * - saveTradeConfig: 保存交易配置
 * - deleteTradeConfig: 删除交易配置
 * - getTradeOrders: 获取交易订单
 * - getTradePositions: 获取持仓列表
 * - getTradeStatistics: 获取交易统计
 * - getTradeLogs: 获取交易日志
 */

import { ref, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  getTradeConfigs,
  saveTradeConfig,
  deleteTradeConfig,
  getTradeOrders,
  getTradePositions,
  getTradeStatistics,
  getTradeLogs,
  type TradeConfig,
  type TradeOrder,
  type TradePosition,
  type TradeStatistics,
  type TradeLog
} from '@/api/modules/trade';

const activeTab = ref('config');
const showHelp = ref(true); // 默认显示操作指南
const currentStep = ref(0); // 当前步骤
const clientConfigTab = ref('exe_path'); // 客户端配置标签页
const helpDialogVisible = ref(false); // 帮助文档对话框

// 交易配置
const tradeConfigs = ref<TradeConfig[]>([]);
const configLoading = ref(false);
const configDialogVisible = ref(false);
const configSaving = ref(false);
const editingConfig = ref<Partial<TradeConfig>>({
  strategy_name: '',
  strategy_type: 'strategy',
  broker: '',
  client_config: {
    exe_path: '',
    user: '',
    password: '',
    comm_password: '',
    cookies: '',
    portfolio_code: '',
    portfolio_market: ''
  },
  is_enabled: 1,
  max_position_count: 10,
  max_single_position_ratio: 20.0,
  max_total_position_ratio: 80.0,
  min_trade_amount: 1000.0,
  max_trade_amount: 100000.0,
  stop_loss_ratio: 5.0,
  take_profit_ratio: 10.0,
  trade_time_start: '09:30:00',
  trade_time_end: '15:00:00'
});

// 订单管理
const orders = ref<TradeOrder[]>([]);
const ordersLoading = ref(false);
const orderStatusFilter = ref('');
const orderPage = ref(1);
const orderPageSize = ref(20);
const orderTotal = ref(0);

// 持仓管理
const positions = ref<TradePosition[]>([]);
const positionsLoading = ref(false);

// 交易统计
const statistics = ref<{ today?: TradeStatistics; history: TradeStatistics[] }>({
  history: []
});

// 交易日志
const logs = ref<TradeLog[]>([]);
const logsLoading = ref(false);
const logTypeFilter = ref('');
const logPage = ref(1);
const logPageSize = ref(50);
const logTotal = ref(0);

// 获取交易配置
const fetchConfigs = async () => {
  configLoading.value = true;
  try {
    tradeConfigs.value = await getTradeConfigs();
  } catch (error: any) {
    ElMessage.error(error.message || '获取交易配置失败');
  } finally {
    configLoading.value = false;
  }
};

// 获取订单列表
const fetchOrders = async () => {
  ordersLoading.value = true;
  try {
    const result = await getTradeOrders({
      status: orderStatusFilter.value || undefined,
      page: orderPage.value,
      page_size: orderPageSize.value
    });
    orders.value = result.orders;
    orderTotal.value = result.total;
  } catch (error: any) {
    ElMessage.error(error.message || '获取订单列表失败');
  } finally {
    ordersLoading.value = false;
  }
};

// 获取持仓列表
const fetchPositions = async () => {
  positionsLoading.value = true;
  try {
    positions.value = await getTradePositions();
  } catch (error: any) {
    ElMessage.error(error.message || '获取持仓列表失败');
  } finally {
    positionsLoading.value = false;
  }
};

// 获取交易统计
const fetchStatistics = async () => {
  try {
    statistics.value = await getTradeStatistics();
  } catch (error: any) {
    ElMessage.error(error.message || '获取交易统计失败');
  }
};

// 获取交易日志
const fetchLogs = async () => {
  logsLoading.value = true;
  try {
    const result = await getTradeLogs({
      log_type: logTypeFilter.value || undefined,
      page: logPage.value,
      page_size: logPageSize.value
    });
    logs.value = result.logs;
    logTotal.value = result.total;
  } catch (error: any) {
    ElMessage.error(error.message || '获取交易日志失败');
  } finally {
    logsLoading.value = false;
  }
};

// 添加配置
const handleAddConfig = () => {
  editingConfig.value = {
    strategy_name: '',
    strategy_type: 'strategy',
    broker: '',
    client_config: {
      exe_path: '',
      user: '',
      password: '',
      comm_password: '',
      cookies: '',
      portfolio_code: '',
      portfolio_market: ''
    },
    is_enabled: 1,
    max_position_count: 10,
    max_single_position_ratio: 20.0,
    max_total_position_ratio: 80.0,
    min_trade_amount: 1000.0,
    max_trade_amount: 100000.0,
    stop_loss_ratio: 5.0,
    take_profit_ratio: 10.0,
    trade_time_start: '09:30:00',
    trade_time_end: '15:00:00'
  };
  clientConfigTab.value = 'exe_path';
  configDialogVisible.value = true;
};

// 选择文件路径（仅提示，实际需要用户手动输入）
const selectExePath = () => {
  ElMessage.info('请手动输入客户端路径，例如：C:/Program Files/东方财富/xiadan.exe');
};

// 打开帮助文档对话框
const openHelpDialog = () => {
  helpDialogVisible.value = true;
};

// 编辑配置
const handleEditConfig = (config: TradeConfig) => {
  editingConfig.value = { 
    ...config,
    client_config: config.client_config || {
      exe_path: '',
      user: '',
      password: '',
      comm_password: '',
      cookies: '',
      portfolio_code: '',
      portfolio_market: ''
    }
  };
  // 根据配置自动选择标签页
  if (config.client_config?.exe_path) {
    clientConfigTab.value = 'exe_path';
  } else if (config.client_config?.user) {
    clientConfigTab.value = 'login';
  } else if (config.client_config?.cookies) {
    clientConfigTab.value = 'xq';
  }
  configDialogVisible.value = true;
};

// 保存配置
const handleSaveConfig = async () => {
  if (!editingConfig.value.strategy_name) {
    ElMessage.warning('请输入策略名称');
    return;
  }
  
  if (!editingConfig.value.broker) {
    ElMessage.warning('请选择券商类型');
    return;
  }
  
  // 验证客户端配置
  const clientConfig = editingConfig.value.client_config || {};
  if (editingConfig.value.broker === 'ths' || editingConfig.value.broker === 'gf_client') {
    if (!clientConfig.exe_path) {
      ElMessage.warning('同花顺客户端需要填写客户端路径（exe_path）');
      return;
    }
  } else if (editingConfig.value.broker === 'eastmoney' || editingConfig.value.broker === 'dfcf') {
    if (!clientConfig.exe_path && (!clientConfig.user || !clientConfig.password)) {
      ElMessage.warning('东方财富需要填写客户端路径（exe_path）或用户名和密码');
      return;
    }
  } else if (editingConfig.value.broker === 'ht_client') {
    if (!clientConfig.user || !clientConfig.password || !clientConfig.comm_password) {
      ElMessage.warning('华泰证券需要填写用户名、密码和通讯密码');
      return;
    }
  } else if (editingConfig.value.broker === 'xq') {
    if (!clientConfig.cookies || !clientConfig.portfolio_code || !clientConfig.portfolio_market) {
      ElMessage.warning('雪球需要填写 cookies、组合代码和交易市场');
      return;
    }
  } else {
    if (!clientConfig.user || !clientConfig.password) {
      ElMessage.warning('需要填写用户名和密码');
      return;
    }
  }
  
  configSaving.value = true;
  try {
    // 清理空的配置字段
    const configToSave: any = { ...editingConfig.value };
    if (configToSave.client_config) {
      // 移除空值
      Object.keys(configToSave.client_config).forEach(key => {
        if (!configToSave.client_config[key]) {
          delete configToSave.client_config[key];
        }
      });
    }
    
    await saveTradeConfig(configToSave as TradeConfig);
    ElMessage.success('保存成功');
    configDialogVisible.value = false;
    await fetchConfigs();
  } catch (error: any) {
    ElMessage.error(error.message || '保存失败');
  } finally {
    configSaving.value = false;
  }
};

// 删除配置
const handleDeleteConfig = async (config: TradeConfig) => {
  try {
    await ElMessageBox.confirm('确定要删除这个配置吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    });
    
    await deleteTradeConfig(config.id!);
    ElMessage.success('删除成功');
    await fetchConfigs();
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败');
    }
  }
};

// 切换配置状态
const handleToggleConfig = async (config: TradeConfig) => {
  try {
    await saveTradeConfig(config);
    ElMessage.success('状态更新成功');
  } catch (error: any) {
    ElMessage.error(error.message || '更新失败');
    // 恢复原状态
    config.is_enabled = config.is_enabled === 1 ? 0 : 1;
  }
};

// 标签页切换
const handleTabChange = (tabName: string) => {
  if (tabName === 'config') {
    fetchConfigs();
  } else if (tabName === 'orders') {
    fetchOrders();
  } else if (tabName === 'positions') {
    fetchPositions();
  } else if (tabName === 'statistics') {
    fetchStatistics();
  } else if (tabName === 'logs') {
    fetchLogs();
  }
};

// 订单分页
const handleOrderPageChange = (page: number) => {
  orderPage.value = page;
  fetchOrders();
};

const handleOrderSizeChange = (size: number) => {
  orderPageSize.value = size;
  orderPage.value = 1;
  fetchOrders();
};

// 日志分页
const handleLogPageChange = (page: number) => {
  logPage.value = page;
  fetchLogs();
};

const handleLogSizeChange = (size: number) => {
  logPageSize.value = size;
  logPage.value = 1;
  fetchLogs();
};

// 工具函数
const getStrategyTypeName = (type: string) => {
  const map: Record<string, string> = {
    'strategy': '策略选股',
    'ai': 'AI分析',
    'manual': '手动交易'
  };
  return map[type] || type;
};

const getStrategyTypeTag = (type: string): 'success' | 'warning' | 'info' => {
  const map: Record<string, 'success' | 'warning' | 'info'> = {
    'strategy': 'success',
    'ai': 'warning',
    'manual': 'info'
  };
  return map[type] || 'info';
};

const getOrderStatusName = (status: string) => {
  const map: Record<string, string> = {
    'pending': '待成交',
    'filled': '已成交',
    'partial': '部分成交',
    'cancelled': '已取消',
    'failed': '失败'
  };
  return map[status] || status;
};

const getOrderStatusTag = (status: string): 'success' | 'warning' | 'danger' | 'info' => {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    'pending': 'info',
    'filled': 'success',
    'partial': 'warning',
    'cancelled': 'info',
    'failed': 'danger'
  };
  return map[status] || 'info';
};

const getLogTypeName = (type: string) => {
  const map: Record<string, string> = {
    'trade': '交易',
    'error': '错误',
    'warning': '警告',
    'info': '信息'
  };
  return map[type] || type;
};

const getLogTypeTag = (type: string): 'success' | 'warning' | 'danger' | 'info' => {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    'trade': 'success',
    'error': 'danger',
    'warning': 'warning',
    'info': 'info'
  };
  return map[type] || 'info';
};

// 券商配置说明数据
const brokerConfigs = [
  { name: '东方财富', broker: 'eastmoney / dfcf', config: '方式1：exe_path（同花顺方式，需手动登录）\n方式2：user + password（自动登录，需easytrader支持）' },
  { name: '同花顺客户端', broker: 'ths', config: 'exe_path（需先手动登录客户端）' },
  { name: '华泰证券', broker: 'ht_client', config: 'user + password + comm_password' },
  { name: '国金证券', broker: 'gj_client', config: 'user + password' },
  { name: '海通证券', broker: 'htzq_client', config: 'user + password' },
  { name: '通用同花顺', broker: 'universal_client', config: 'user + password（需先手动登录一次）' },
  { name: '广发证券', broker: 'gf_client', config: 'exe_path（需先手动登录客户端）' },
  { name: '雪球', broker: 'xq', config: 'cookies + portfolio_code + portfolio_market' }
];

onMounted(() => {
  fetchConfigs();
});
</script>

<style scoped>
/**
 * AutoTradeView 样式
 *
 * 布局特点：
 * - 整体采用卡片式布局
 * - 顶部为标题横幅（hero-banner）
 * - 操作指南卡片（help-card）可折叠显示
 * - 交易功能标签页（trade-card）包含多个功能模块
 * - 支持响应式设计，适配移动端
 *
 * 样式分类：
 * 1. 布局样式：页面整体结构和间距
 * 2. 横幅样式：标题区域的背景和文字样式
 * 3. 操作指南样式：步骤条、提示信息、警告列表
 * 4. 标签页样式：功能模块的分区展示
 * 5. 表格样式：配置、订单、持仓、日志的列表展示
 * 6. 统计卡片样式：今日交易统计的展示
 * 7. 分页样式：订单和日志的分页组件
 * 8. 表单样式：配置编辑对话框的表单布局
 * 9. 响应式样式：移动端适配
 */

.auto-trade-view {
  padding: 20px;
  background-color: var(--el-bg-color-page);
}

.trade-card {
  margin-top: 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 600;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.stat-item {
  text-align: center;
}

.stat-label {
  font-size: 0.9rem;
  color: var(--el-text-color-secondary);
  margin-bottom: 10px;
}

.stat-value {
  font-size: 1.8rem;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.stat-value.profit {
  color: #67c23a;
}

.stat-value.loss {
  color: #f56c6c;
}

.profit {
  color: #67c23a;
  font-weight: 600;
}

.loss {
  color: #f56c6c;
  font-weight: 600;
}

.help-card {
  margin-top: 24px;
  margin-bottom: 24px;
}

.help-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.help-content {
  padding: 10px 0;
}

.step-content {
  padding: 10px 0;
  line-height: 1.8;
}

.step-content ul {
  margin: 10px 0;
  padding-left: 20px;
}

.step-content code {
  background-color: var(--el-fill-color-light);
  padding: 2px 6px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
}

.step-content pre {
  background-color: var(--el-fill-color-light);
  padding: 10px;
  border-radius: 4px;
  overflow-x: auto;
  margin: 10px 0;
}

.step-content pre code {
  background: none;
  padding: 0;
}

.help-footer {
  margin-top: 20px;
}

.warning-list {
  margin: 10px 0;
  padding-left: 20px;
  line-height: 1.8;
}

.help-links {
  margin-top: 15px;
  text-align: center;
}

.help-dialog-content {
  max-height: 600px;
  overflow-y: auto;
}

.help-dialog-content h3 {
  margin-top: 20px;
  margin-bottom: 10px;
  color: var(--el-text-color-primary);
}

.help-dialog-content ol,
.help-dialog-content ul {
  margin: 10px 0;
  padding-left: 25px;
  line-height: 1.8;
}

.form-item-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 5px;
  display: flex;
  align-items: center;
  gap: 5px;
}

.form-item-tip i {
  color: var(--el-color-info);
}

@media (max-width: 768px) {
  .auto-trade-view {
    padding: 12px;
  }
  
  .section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .header-actions {
    width: 100%;
    flex-wrap: wrap;
  }
  
  .help-card {
    margin-top: 12px;
    margin-bottom: 12px;
  }
}
</style>

