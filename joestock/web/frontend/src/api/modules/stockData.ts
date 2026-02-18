import http from '../http';
import axios from 'axios';

/**
 * 股票数据模块 API
 *
 * 本模块提供股票相关的数据获取、整合、分析和回测功能，包括：
 * - 多源股票数据整合
 * - 数据导出（JSON格式）
 * - AI股票推荐
 * - 历史推荐记录管理
 * - K线数据获取
 * - 信号组合回测
 * - 买卖信号点获取
 *
 * 所有接口均支持错误处理和超时配置
 */

/**
 * 整合股票数据请求参数
 *
 * 用于从多个数据源整合股票数据，支持按股票代码、名称、日期等条件筛选
 */
export interface IntegrateStockDataParams {
  /** 数据源列表，如 ['database', 'api', 'file'] */
  dataSources: string[];
  /** 筛选条件 */
  filters: {
    /** 股票代码 */
    code?: string;
    /** 股票名称 */
    name?: string;
    /** 特定日期 */
    date?: string;
    /** 开始日期 */
    dateStart?: string;
    /** 结束日期 */
    dateEnd?: string;
    /** 市场类型，如 'sh'、'sz'、'bj' */
    marketType?: string;
  };
}

/**
 * 整合后的股票数据结构
 *
 * 包含基础股票数据和技术指标数据
 */
export interface IntegratedStockData {
  /** 股票数量 */
  stockCount: number;
  /** 指标数量 */
  indicatorCount: number;
  /** 基础股票数据数组 */
  basicData: any[];
  /** 技术指标数据数组 */
  indicators: any[];
}

/**
 * 整合股票数据
 *
 * 从多个数据源整合股票数据，支持按条件筛选。整合过程会合并来自数据库、
 * API等不同来源的数据，去除重复项并统一数据格式。
 *
 * @async
 * @function integrateStockData
 * @param {IntegrateStockDataParams} params - 整合请求参数
 * @returns {Promise<{ data: IntegratedStockData }>} 返回整合后的股票数据
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 数据源连接失败或整合错误
 *
 * @example
 * const result = await integrateStockData({
 *   dataSources: ['database', 'api'],
 *   filters: { marketType: 'sh', dateStart: '2024-01-01' }
 * });
 */
export const integrateStockData = async (
  params: IntegrateStockDataParams
): Promise<{ data: IntegratedStockData }> => {
  const response = await http.post('/api/stock-data/integrate', params);
  return response;
};

/**
 * 导出整合后的数据为JSON文件
 *
 * 将整合后的股票数据导出为JSON文件并触发浏览器下载。
 * 使用axios直接请求以避免响应拦截器处理blob数据。
 *
 * @async
 * @function exportIntegratedData
 * @param {any} data - 要导出的数据对象
 * @returns {Promise<void>} 无返回值，直接触发文件下载
 *
 * @throws {Error} 导出失败时抛出错误
 *
 * @example
 * await exportIntegratedData({ stocks: [...], indicators: [...] });
 */
export const exportIntegratedData = async (data: any): Promise<void> => {
  // 直接使用 axios 而不是 http，避免响应拦截器处理 blob 响应
  const response = await axios.post(
    '/api/stock-data/export-integrated',
    { data },
    {
      responseType: 'blob', // 指定响应类型为blob，以便处理文件下载
      timeout: 60000
    }
  );

  // 创建下载链接
  const blob = new Blob([response.data], { type: 'application/json;charset=utf-8' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;

  // 从响应头获取文件名
  const contentDisposition = response.headers['content-disposition'];
  let filename = 'stock_data_integrated.json';
  if (contentDisposition) {
    const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
    if (filenameMatch && filenameMatch[1]) {
      filename = filenameMatch[1].replace(/['"]/g, '');
      // 处理URL编码的文件名
      try {
        filename = decodeURIComponent(filename);
      } catch (e) {
        // 如果解码失败，使用原始文件名
      }
    }
  }

  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
};

/**
 * 股票推荐参数
 *
 * 用于获取AI股票推荐，支持多种筛选条件和AI分析配置
 */
export interface StockRecommendationParams {
  /** 筛选条件 */
  filters: {
    /** 日期 */
    date?: string;
    /** 市场类型 */
    marketType?: string;
    /** 股票代码 */
    code?: string;
  };
  /** 最低评分 */
  minScore?: number;
  /** 最大推荐数量 */
  maxRecommendations?: number;
  /** 推荐类型列表 */
  recommendationTypes?: string[];
  /** 是否启用AI分析 */
  enableAIAnalysis?: boolean;
  /** LLM提供商，如 'deepseek'、'openai' */
  llmProvider?: string;
  /** 研究深度，1-5 */
  researchDepth?: number;
  /** AI分析范围 */
  aiAnalysisScope?: string;
  /** AI分析数量 */
  aiAnalysisCount?: number;
  /** AI最低评分 */
  aiMinScore?: number;
  /** 超时时间（秒） */
  timeoutSec?: number;
  /** 是否保存到数据库 */
  saveToDatabase?: boolean;
}

/**
 * 获取股票推荐
 *
 * 基于多维度分析（基本面、技术面、市场情绪等）获取AI股票推荐。
 * 支持自定义筛选条件和AI分析配置，可保存推荐结果到数据库。
 *
 * @async
 * @function getStockRecommendations
 * @param {StockRecommendationParams} params - 推荐请求参数
 * @returns {Promise<{ data: any }>} 返回股票推荐列表
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 429 - 请求过于频繁
 * @throws {Error} 500 - AI服务错误或服务器错误
 *
 * @example
 * const recommendations = await getStockRecommendations({
 *   filters: { marketType: 'sh' },
 *   maxRecommendations: 10,
 *   enableAIAnalysis: true
 * });
 */
export const getStockRecommendations = async (
  params: StockRecommendationParams
): Promise<{ data: any }> => {
  const response = await http.post('/api/stock/recommendation', params, { timeout: 0 });
  return response;
};

/**
 * 获取历史推荐记录
 *
 * 查询历史股票推荐记录，支持按日期、风险等级、股票代码等条件筛选。
 *
 * @async
 * @function getStockRecommendationHistory
 * @param {Object} params - 查询参数
 * @param {string} [params.date] - 日期
 * @param {number} [params.limit] - 返回数量限制
 * @param {string} [params.recommendation] - 推荐类型
 * @param {string} [params.riskLevel] - 风险等级
 * @param {string} [params.code] - 股票代码
 * @param {number} [params.minScore] - 最低评分
 * @returns {Promise<any>} 返回历史推荐记录列表
 *
 * @throws {Error} 查询失败时抛出错误
 */
export const getStockRecommendationHistory = async (
  params: {
    date?: string;
    limit?: number;
    recommendation?: string;
    riskLevel?: string;
    code?: string;
    minScore?: number;
  }
): Promise<any> => {
  const response = await http.get('/api/stock/recommendation/history', { params });
  return response;
};

/**
 * 删除推荐记录
 *
 * 删除指定日期或股票代码的推荐记录。
 *
 * @async
 * @function deleteStockRecommendation
 * @param {Object} params - 删除参数
 * @param {string} [params.date] - 日期
 * @param {string} [params.code] - 股票代码
 * @returns {Promise<any>} 返回删除结果
 *
 * @throws {Error} 删除失败时抛出错误
 */
export const deleteStockRecommendation = async (
  params: {
    date?: string;
    code?: string;
  }
): Promise<any> => {
  const response = await http.delete('/api/stock/recommendation/history', { data: params });
  return response;
};

/**
 * K线单条数据结构
 *
 * 表示单日的K线数据，包含开盘价、收盘价、最高价、最低价等
 */
export interface KlineItem {
  /** 日期 */
  date: string;
  /** 开盘价 */
  open: number | null;
  /** 最高价 */
  high: number | null;
  /** 最低价 */
  low: number | null;
  /** 收盘价 */
  close: number | null;
  /** 成交量 */
  volume?: number | null;
  /** 成交额 */
  amount?: number | null;
  /** 涨跌幅 */
  change_rate?: number | null;
  /** 涨跌额 */
  ups_downs?: number | null;
}

/**
 * K线默认拉取近一年（365 天）
 */
export const KLINE_DAYS_ONE_YEAR = 365;

/**
 * 获取股票近一年K线数据
 *
 * 获取指定股票近一年的K线数据。优先从数据库读取；若数据库无数据，
 * 后端会从网络拉取并保存到数据库。返回数据包含K线信息和股票名称。
 *
 * @async
 * @function getStockKlineRecentYear
 * @param {string} code - 股票代码
 * @param {boolean} [forceRefresh=false] - 是否强制从网络刷新
 * @param {string} [stockName] - 股票名称，刷新时传入会一并保存
 * @returns {Promise<{ data: { klineInfo?: KlineItem[]; stockName?: string } }>} 返回K线数据
 *
 * @throws {Error} 400 - 股票代码不存在
 * @throws {Error} 500 - 数据获取失败
 *
 * @example
 * const klineData = await getStockKlineRecentYear('000001', false, '平安银行');
 */
export const getStockKlineRecentYear = async (
  code: string,
  forceRefresh = false,
  stockName?: string
): Promise<{ data: { klineInfo?: KlineItem[]; stockName?: string } }> => {
  const params: Record<string, string> = {
    code,
    type: 'kline',
    days: String(KLINE_DAYS_ONE_YEAR),
    refresh: forceRefresh ? 'true' : 'false'
  };
  if (stockName != null && stockName !== '') {
    params.stock_name = stockName;
  }
  const response = await http.get('/api/stock-detail/save', {
    params,
    timeout: 60000
  });
  return response as { data: { klineInfo?: KlineItem[]; stockName?: string } };
};

/**
 * 信号组合回测请求参数
 *
 * 用于执行股票交易策略回测
 */
export interface BacktestParams {
  /** 股票代码 */
  code: string;
  /** 开始日期 */
  start_date?: string;
  /** 结束日期 */
  end_date?: string;
  /** 初始资金，默认100000 */
  initial_capital?: number;
  /** 信号阈值，默认1 */
  signal_threshold?: number;
  /** 策略模式：basic | momentum_three_line | chen_xiaoqun */
  strategy_mode?: string;
  /** 是否启用顺势/RSI 胜率过滤 */
  use_win_rate_filter?: boolean;
  /** 是否按 ATR+信号强度动态仓位 */
  use_position_size?: boolean;
  /** 是否启用 AI 建议（权重 10%-20%） */
  use_ai_signal?: boolean;
  /** AI 建议权重，限制在 0.1～0.2 */
  ai_signal_weight?: number;
  /** 单边手续费率，如 0.0003 表示万三 */
  commission_pct?: number;
  /** 单边滑点率，如 0.001 表示 0.1% */
  slippage_pct?: number;
}

/**
 * 信号构成统计
 *
 * 反映 VIP 分批买 + 动量三线卖出 的占比统计
 */
export interface SignalBreakdown {
  /** VIP买入信号次数 */
  vip_buy_count: number;
  /** VIP买点2信号次数 */
  vip_buy2_count: number;
  /** 动量卖出信号次数 */
  momentum_sell_count: number;
  /** 动量清仓信号次数 */
  momentum_sell_step3_count: number;
}

/**
 * 按信号类型统计：次数、胜率、收益贡献
 */
export interface SignalTypeStat {
  count: number;
  win_rate_pct: number;
  return_contribution_pct: number;
}

/**
 * 各信号类型胜率与盈利（普通=basic+medium_term，主要=动量三线+陈小群）
 */
export interface SignalTypeStats {
  basic?: SignalTypeStat;
  medium_term?: SignalTypeStat;
  momentum?: SignalTypeStat;
  chen_xiaoqun?: SignalTypeStat;
  basic_combined?: SignalTypeStat;
}

/**
 * 卖飞率统计：卖出后 N 日内涨幅超过阈值则计为卖飞
 */
export interface SellFlyStats {
  sell_count: number;
  sell_fly_count: number;
  sell_fly_rate_pct: number;
}

/**
 * 买入危险度统计：买入后 N 日内最大回撤
 */
export interface BuyDangerStats {
  buy_count: number;
  buy_danger_count: number;
  buy_danger_rate_pct: number;
  avg_max_drawdown_pct: number;
}

/**
 * 信号组合回测结果
 *
 * 包含回测期间的各项统计数据和信号构成
 */
export interface BacktestResult {
  /** 股票代码 */
  code?: string;
  /** 总交易次数（按持仓日统计） */
  total_trades: number;
  /** 胜率（百分比，按持仓日） */
  win_rate_pct: number;
  /** 风险收益比 */
  risk_reward_ratio: number;
  /** 总收益率（百分比） */
  total_return_pct: number;
  /** 最大回撤（百分比） */
  max_drawdown_pct: number;
  /** 最终资金 */
  final_capital: number;
  /** 完整回合数（买→卖） */
  round_trades?: number;
  /** 回合胜率（百分比） */
  round_win_rate_pct?: number;
  /** 平均持仓天数 */
  avg_holding_days?: number;
  /** 年化夏普比率 */
  sharpe_ratio?: number;
  /** 年化收益率（百分比） */
  annualized_return_pct?: number;
  /** 开始日期 */
  start_date?: string;
  /** 结束日期 */
  end_date?: string;
  /** 错误信息 */
  error?: string;
  /** 信号构成统计 */
  signal_breakdown?: SignalBreakdown;
  /** 按信号类型统计胜率与盈利（普通/动量三线/陈小群） */
  signal_type_stats?: SignalTypeStats;
  /** 卖飞率：卖出后 N 日内涨幅超过阈值的比例 */
  sell_fly_stats?: SellFlyStats;
  /** 买入危险度：买入后 N 日内回撤超过阈值的比例与平均最大回撤 */
  buy_danger_stats?: BuyDangerStats;
}

/**
 * 获取股票信号组合回测结果
 *
 * 执行股票交易策略回测，使用双信号共振 + 胜率过滤算法。
 * 支持VIP分批买入和动量三线卖出策略。
 *
 * @async
 * @function getStockBacktest
 * @param {BacktestParams} params - 回测参数
 * @returns {Promise<{ data: BacktestResult }>} 返回回测结果
 *
 * @throws {Error} 400 - 参数错误或数据不足
 * @throws {Error} 500 - 回测执行失败
 *
 * @example
 * const result = await getStockBacktest({
 *   code: '000001',
 *   start_date: '2024-01-01',
 *   initial_capital: 100000,
 *   use_ai_signal: true
 * });
 */
export const getStockBacktest = async (
  params: BacktestParams
): Promise<{ data: BacktestResult }> => {
  const response = await http.get('/api/stock-data/backtest', {
    params: {
      code: params.code,
      start_date: params.start_date,
      end_date: params.end_date,
      initial_capital: params.initial_capital ?? 100000,
      signal_threshold: params.signal_threshold ?? 1,
      strategy_mode: params.strategy_mode ?? 'momentum_three_line',
      use_win_rate_filter: params.use_win_rate_filter ?? true,
      use_position_size: params.use_position_size ?? true,
      use_ai_signal: params.use_ai_signal ?? false,
      ai_signal_weight: params.ai_signal_weight ?? 0.15,
      commission_pct: params.commission_pct ?? 0,
      slippage_pct: params.slippage_pct ?? 0
    },
    timeout: 60000
  });
  return response as { data: BacktestResult };
};

/**
 * 统一信号点数据结构
 *
 * 与回测同一套算法，供图表买卖点使用
 */
export interface SignalPointItem {
  /** 日期 */
  date: string;
  /** 信号值 */
  value: number;
  /** 信号名称 */
  name: string;
  /** 建议仓位权重 0~1，如 0.2 表示建议用 20% 资金 */
  suggested_weight?: number | null;
  /** 信号类型：momentum=动量三线，basic=基本信号，medium_term=中期信号 */
  signal_type?: 'momentum' | 'basic' | 'medium_term';
  /** 动量三线买点1/2/3 */
  buy_point?: number | null;
  /** 动量三线卖点1/2/3 */
  sell_step?: number | null;
}

/**
 * 股票信号参数
 *
 * 用于获取股票买卖信号点
 */
export interface StockSignalsParams {
  /** 股票代码 */
  code: string;
  /** 开始日期 */
  start_date?: string;
  /** 结束日期 */
  end_date?: string;
  /** 信号阈值，默认1 */
  signal_threshold?: number;
  /** 策略模式：basic=基本信号，momentum_three_line=动量三线买卖（默认） */
  strategy_mode?: 'basic' | 'momentum_three_line';
  /** 是否使用AI信号 */
  use_ai_signal?: boolean;
  /** AI信号权重 */
  ai_signal_weight?: number;
}

/**
 * 获取统一信号买卖点
 *
 * 获取股票的买卖信号点，与回测使用一致的算法（双信号共振 + 胜率过滤）。
 * 支持基本信号和动量三线两种策略模式。
 *
 * @async
 * @function getStockSignals
 * @param {StockSignalsParams} params - 信号参数
 * @returns {Promise<{ data: { buyPoints: SignalPointItem[]; sellPoints: SignalPointItem[] } }>} 返回买卖信号点
 *
 * @throws {Error} 400 - 参数错误或数据不足
 * @throws {Error} 500 - 信号计算失败
 *
 * @example
 * const signals = await getStockSignals({
 *   code: '000001',
 *   strategy_mode: 'momentum_three_line',
 *   use_ai_signal: true
 * });
 */
export const getStockSignals = async (
  params: StockSignalsParams
): Promise<{ data: { buyPoints: SignalPointItem[]; sellPoints: SignalPointItem[] } }> => {
  const response = await http.get('/api/stock-data/signals', {
    params: {
      code: params.code,
      start_date: params.start_date,
      end_date: params.end_date,
      signal_threshold: params.signal_threshold ?? 1,
      strategy_mode: params.strategy_mode ?? 'momentum_three_line',
      use_ai_signal: params.use_ai_signal ?? false,
      ai_signal_weight: params.ai_signal_weight ?? 0.15
    },
    timeout: 30000
  });
  return response as { data: { buyPoints: SignalPointItem[]; sellPoints: SignalPointItem[] } };
};
