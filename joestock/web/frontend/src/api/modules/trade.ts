/**
 * 自动交易 API
 */

import http from '../http';

export interface TradeConfig {
  id?: number;
  user_id?: number;
  broker?: string;
  client_config?: {
    user?: string;
    password?: string;
    comm_password?: string;
    exe_path?: string;
    cookies?: string;
    portfolio_code?: string;
    portfolio_market?: string;
  };
  strategy_name: string;
  strategy_type: 'strategy' | 'ai' | 'manual';
  is_enabled: number;
  max_position_count: number;
  max_single_position_ratio: number;
  max_total_position_ratio: number;
  min_trade_amount: number;
  max_trade_amount: number;
  stop_loss_ratio: number;
  take_profit_ratio: number;
  trade_time_start: string;
  trade_time_end: string;
  config_json?: any;
}

export interface TradeOrder {
  id: number;
  user_id: number;
  config_id: number;
  order_no?: string;
  code: string;
  name: string;
  trade_type: 'buy' | 'sell';
  order_type: 'limit' | 'market';
  price: number;
  amount: number;
  amount_filled: number;
  price_filled?: number;
  status: 'pending' | 'filled' | 'partial' | 'cancelled' | 'failed';
  strategy_name?: string;
  reason?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
  filled_at?: string;
}

export interface TradePosition {
  id: number;
  user_id: number;
  code: string;
  name: string;
  amount: number;
  cost_price: number;
  current_price?: number;
  profit_loss: number;
  profit_loss_ratio: number;
  first_buy_date: string;
  last_trade_date: string;
  strategy_name?: string;
  stop_loss_price?: number;
  take_profit_price?: number;
}

export interface TradeStatistics {
  id: number;
  user_id: number;
  date: string;
  total_trades: number;
  buy_trades: number;
  sell_trades: number;
  total_amount: number;
  buy_amount: number;
  sell_amount: number;
  profit_loss: number;
  profit_loss_ratio: number;
  position_count: number;
  position_value: number;
  available_cash: number;
  total_assets: number;
}

export interface TradeLog {
  id: number;
  user_id: number;
  log_type: 'trade' | 'error' | 'warning' | 'info';
  order_id?: number;
  code?: string;
  message: string;
  details?: string;
  created_at: string;
}

/**
 * 获取交易配置列表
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

