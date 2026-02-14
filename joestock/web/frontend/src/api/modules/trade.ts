/**
 * 自动交易模块 API
 *
 * 本模块提供自动交易相关的所有API接口，包括：
 * - 交易配置管理（创建、更新、删除、查询）
 * - 交易订单管理
 * - 持仓管理
 * - 交易统计
 * - 交易日志
 *
 * 支持多种交易策略类型：策略交易、AI交易、手动交易
 */

import http from '../http';

/**
 * 交易配置
 *
 * 定义自动交易的配置参数，包括券商信息、策略设置、风险控制等
 */
export interface TradeConfig {
  /** 配置ID */
  id?: number;
  /** 用户ID */
  user_id?: number;
  /** 券商名称 */
  broker?: string;
  /** 客户端配置 */
  client_config?: {
    /** 用户名 */
    user?: string;
    /** 密码 */
    password?: string;
    /** 通讯密码 */
    comm_password?: string;
    /** 客户端路径 */
    exe_path?: string;
    /** Cookie */
    cookies?: string;
    /** 组合代码 */
    portfolio_code?: string;
    /** 组合市场 */
    portfolio_market?: string;
  };
  /** 策略名称 */
  strategy_name: string;
  /** 策略类型：strategy=策略交易，ai=AI交易，manual=手动交易 */
  strategy_type: 'strategy' | 'ai' | 'manual';
  /** 是否启用：0=禁用，1=启用 */
  is_enabled: number;
  /** 最大持仓数量 */
  max_position_count: number;
  /** 单只股票最大仓位比例（0-1） */
  max_single_position_ratio: number;
  /** 总仓位最大比例（0-1） */
  max_total_position_ratio: number;
  /** 最小交易金额 */
  min_trade_amount: number;
  /** 最大交易金额 */
  max_trade_amount: number;
  /** 止损比例（0-1） */
  stop_loss_ratio: number;
  /** 止盈比例（0-1） */
  take_profit_ratio: number;
  /** 交易开始时间 */
  trade_time_start: string;
  /** 交易结束时间 */
  trade_time_end: string;
  /** 额外配置JSON */
  config_json?: any;
}

/**
 * 交易订单
 *
 * 表示一笔交易订单的完整信息
 */
export interface TradeOrder {
  /** 订单ID */
  id: number;
  /** 用户ID */
  user_id: number;
  /** 配置ID */
  config_id: number;
  /** 订单编号 */
  order_no?: string;
  /** 股票代码 */
  code: string;
  /** 股票名称 */
  name: string;
  /** 交易类型：buy=买入，sell=卖出 */
  trade_type: 'buy' | 'sell';
  /** 订单类型：limit=限价，market=市价 */
  order_type: 'limit' | 'market';
  /** 委托价格 */
  price: number;
  /** 委托数量 */
  amount: number;
  /** 成交数量 */
  amount_filled: number;
  /** 成交价格 */
  price_filled?: number;
  /** 订单状态：pending=待成交，filled=已成交，partial=部分成交，cancelled=已取消，failed=失败 */
  status: 'pending' | 'filled' | 'partial' | 'cancelled' | 'failed';
  /** 策略名称 */
  strategy_name?: string;
  /** 交易原因 */
  reason?: string;
  /** 错误信息 */
  error_message?: string;
  /** 创建时间 */
  created_at: string;
  /** 更新时间 */
  updated_at: string;
  /** 成交时间 */
  filled_at?: string;
}

/**
 * 交易持仓
 *
 * 表示当前持有的股票仓位信息
 */
export interface TradePosition {
  /** 持仓ID */
  id: number;
  /** 用户ID */
  user_id: number;
  /** 股票代码 */
  code: string;
  /** 股票名称 */
  name: string;
  /** 持仓数量 */
  amount: number;
  /** 成本价 */
  cost_price: number;
  /** 当前价格 */
  current_price?: number;
  /** 盈亏金额 */
  profit_loss: number;
  /** 盈亏比例 */
  profit_loss_ratio: number;
  /** 首次买入日期 */
  first_buy_date: string;
  /** 最后交易日期 */
  last_trade_date: string;
  /** 策略名称 */
  strategy_name?: string;
  /** 止损价格 */
  stop_loss_price?: number;
  /** 止盈价格 */
  take_profit_price?: number;
}

/**
 * 交易统计
 *
 * 按日期统计的交易数据
 */
export interface TradeStatistics {
  /** 统计ID */
  id: number;
  /** 用户ID */
  user_id: number;
  /** 日期 */
  date: string;
  /** 总交易次数 */
  total_trades: number;
  /** 买入次数 */
  buy_trades: number;
  /** 卖出次数 */
  sell_trades: number;
  /** 总交易金额 */
  total_amount: number;
  /** 买入金额 */
  buy_amount: number;
  /** 卖出金额 */
  sell_amount: number;
  /** 盈亏金额 */
  profit_loss: number;
  /** 盈亏比例 */
  profit_loss_ratio: number;
  /** 持仓数量 */
  position_count: number;
  /** 持仓市值 */
  position_value: number;
  /** 可用现金 */
  available_cash: number;
  /** 总资产 */
  total_assets: number;
}

/**
 * 交易日志
 *
 * 记录交易系统的运行日志
 */
export interface TradeLog {
  /** 日志ID */
  id: number;
  /** 用户ID */
  user_id: number;
  /** 日志类型：trade=交易，error=错误，warning=警告，info=信息 */
  log_type: 'trade' | 'error' | 'warning' | 'info';
  /** 关联订单ID */
  order_id?: number;
  /** 股票代码 */
  code?: string;
  /** 日志消息 */
  message: string;
  /** 详细内容 */
  details?: string;
  /** 创建时间 */
  created_at: string;
}

/**
 * 获取交易配置列表
 *
 * 获取当前用户的所有自动交易配置列表。
 *
 * @async
 * @function getTradeConfigs
 * @returns {Promise<TradeConfig[]>} 返回交易配置列表
 *
 * @throws {Error} 获取失败时抛出错误
 */
export const getTradeConfigs = async (): Promise<TradeConfig[]> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/config') as any;
  if (response && response.status === 'success') {
    return response.data || [];
  }
  throw new Error(response?.message || '获取交易配置失败');
};

/**
 * 获取单个交易配置
 *
 * 根据配置ID获取指定的交易配置详情。
 *
 * @async
 * @function getTradeConfig
 * @param {number} configId - 配置ID
 * @returns {Promise<TradeConfig>} 返回交易配置详情
 *
 * @throws {Error} 配置不存在或获取失败时抛出错误
 */
export const getTradeConfig = async (configId: number): Promise<TradeConfig> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/config', {
    params: { config_id: configId }
  }) as any;
  if (response && response.status === 'success') {
    return response.data;
  }
  throw new Error(response?.message || '获取交易配置失败');
};

/**
 * 创建或更新交易配置
 *
 * 创建新的交易配置或更新现有配置。如果传入id则更新，否则创建新配置。
 *
 * @async
 * @function saveTradeConfig
 * @param {TradeConfig} config - 交易配置数据
 * @returns {Promise<any>} 返回保存结果
 *
 * @throws {Error} 参数错误或保存失败时抛出错误
 */
export const saveTradeConfig = async (config: TradeConfig): Promise<any> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.post('/api/trade/config', config) as any;
  if (response && response.status === 'success') {
    return response.data;
  }
  throw new Error(response?.message || '保存交易配置失败');
};

/**
 * 删除交易配置
 *
 * 根据配置ID删除指定的交易配置。
 *
 * @async
 * @function deleteTradeConfig
 * @param {number} configId - 配置ID
 * @returns {Promise<void>} 无返回值
 *
 * @throws {Error} 删除失败时抛出错误
 */
export const deleteTradeConfig = async (configId: number): Promise<void> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.delete('/api/trade/config', {
    params: { config_id: configId }
  }) as any;
  if (response && response.status !== 'success') {
    throw new Error(response?.message || '删除交易配置失败');
  }
};

/**
 * 获取订单列表
 *
 * 获取交易订单列表，支持按状态筛选和分页。
 *
 * @async
 * @function getTradeOrders
 * @param {Object} [params] - 查询参数
 * @param {string} [params.status] - 订单状态筛选
 * @param {number} [params.page] - 页码
 * @param {number} [params.page_size] - 每页数量
 * @returns {Promise<{ orders: TradeOrder[]; total: number; page: number; page_size: number }>} 返回订单列表和分页信息
 *
 * @throws {Error} 获取失败时抛出错误
 */
export const getTradeOrders = async (params?: {
  status?: string;
  page?: number;
  page_size?: number;
}): Promise<{
  orders: TradeOrder[];
  total: number;
  page: number;
  page_size: number;
}> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/orders', { params }) as any;
  if (response && response.status === 'success') {
    return response.data;
  }
  throw new Error(response?.message || '获取订单列表失败');
};

/**
 * 获取持仓列表
 *
 * 获取当前用户的所有持仓信息。
 *
 * @async
 * @function getTradePositions
 * @returns {Promise<TradePosition[]>} 返回持仓列表
 *
 * @throws {Error} 获取失败时抛出错误
 */
export const getTradePositions = async (): Promise<TradePosition[]> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/positions') as any;
  if (response && response.status === 'success') {
    return response.data || [];
  }
  throw new Error(response?.message || '获取持仓列表失败');
};

/**
 * 获取交易统计
 *
 * 获取交易统计数据，包括今日统计和历史统计。
 *
 * @async
 * @function getTradeStatistics
 * @param {Object} [params] - 查询参数
 * @param {string} [params.start_date] - 开始日期
 * @param {string} [params.end_date] - 结束日期
 * @returns {Promise<{ today?: TradeStatistics; history: TradeStatistics[] }>} 返回统计数据
 *
 * @throws {Error} 获取失败时抛出错误
 */
export const getTradeStatistics = async (params?: {
  start_date?: string;
  end_date?: string;
}): Promise<{
  today?: TradeStatistics;
  history: TradeStatistics[];
}> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/statistics', { params }) as any;
  if (response && response.status === 'success') {
    return response.data;
  }
  throw new Error(response?.message || '获取交易统计失败');
};

/**
 * 获取交易日志
 *
 * 获取交易系统的运行日志，支持按类型筛选和分页。
 *
 * @async
 * @function getTradeLogs
 * @param {Object} [params] - 查询参数
 * @param {string} [params.log_type] - 日志类型筛选
 * @param {number} [params.page] - 页码
 * @param {number} [params.page_size] - 每页数量
 * @returns {Promise<{ logs: TradeLog[]; total: number; page: number; page_size: number }>} 返回日志列表和分页信息
 *
 * @throws {Error} 获取失败时抛出错误
 */
export const getTradeLogs = async (params?: {
  log_type?: string;
  page?: number;
  page_size?: number;
}): Promise<{
  logs: TradeLog[];
  total: number;
  page: number;
  page_size: number;
}> => {
  // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据对象
  const response = await http.get('/api/trade/logs', { params }) as any;
  if (response && response.status === 'success') {
    return response.data;
  }
  throw new Error(response?.message || '获取交易日志失败');
};
