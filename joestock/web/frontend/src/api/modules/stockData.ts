import http from '../http';
import axios from 'axios';

/**
 * 股票数据模块 API
 */

export interface IntegrateStockDataParams {
  dataSources: string[];
  filters: {
    code?: string;
    name?: string;
    date?: string;
    dateStart?: string;
    dateEnd?: string;
    marketType?: string;
  };
}

export interface IntegratedStockData {
  stockCount: number;
  indicatorCount: number;
  basicData: any[];
  indicators: any[];
}

/**
 * 整合股票数据
 */
export const integrateStockData = async (
  params: IntegrateStockDataParams
): Promise<{ data: IntegratedStockData }> => {
  const response = await http.post('/api/stock-data/integrate', params);
  return response;
};

/**
 * 导出整合后的数据为JSON文件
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
 */
export interface StockRecommendationParams {
  filters: {
    date?: string;
    marketType?: string;
    code?: string;
  };
  minScore?: number;
  maxRecommendations?: number;
  recommendationTypes?: string[];
  enableAIAnalysis?: boolean;
  llmProvider?: string;
  researchDepth?: number;
  aiAnalysisScope?: string;
  aiAnalysisCount?: number;
  aiMinScore?: number;
  timeoutSec?: number;
  saveToDatabase?: boolean;
}

/**
 * 获取股票推荐
 */
export const getStockRecommendations = async (
  params: StockRecommendationParams
): Promise<{ data: any }> => {
  const response = await http.post('/api/stock/recommendation', params, { timeout: 0 });
  return response;
};

/**
 * 获取历史推荐记录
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

/** K线单条数据 */
export interface KlineItem {
  date: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume?: number | null;
  amount?: number | null;
  change_rate?: number | null;
  ups_downs?: number | null;
}

/** K 线默认拉取近一年（365 天） */
export const KLINE_DAYS_ONE_YEAR = 365;

/**
 * 获取股票近一年K线数据
 * - 优先从数据库读取；若该股票在库中已有K线数据则直接返回
 * - 若数据库无数据，后端会从网络拉取并保存到 cn_stock_detail，再返回
 * - 返回中附带 stockName，便于展示并随 K 线一起保存
 * @param code 股票代码
 * @param forceRefresh 是否强制从网络刷新（默认 false，优先用数据库）
 * @param stockName 刷新时传入的公司名，会一并保存到数据库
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

/** 信号组合回测请求参数 */
export interface BacktestParams {
  code: string;
  start_date?: string;
  end_date?: string;
  initial_capital?: number;
  signal_threshold?: number;
  /** 是否启用 AI 建议（权重 10%-20%） */
  use_ai_signal?: boolean;
  /** AI 建议权重，限制在 0.1～0.2 */
  ai_signal_weight?: number;
}

/** 信号构成（反映 VIP 分批买 + 动量三线卖出 的占比） */
export interface SignalBreakdown {
  vip_buy_count: number;
  vip_buy2_count: number;
  momentum_sell_count: number;
  momentum_sell_step3_count: number;
}

/** 信号组合回测结果 */
export interface BacktestResult {
  code?: string;
  total_trades: number;
  win_rate_pct: number;
  risk_reward_ratio: number;
  total_return_pct: number;
  max_drawdown_pct: number;
  final_capital: number;
  start_date?: string;
  end_date?: string;
  error?: string;
  /** 信号构成：VIP 买入、买点2、动量卖出、清仓信号 次数 */
  signal_breakdown?: SignalBreakdown;
}

/**
 * 获取股票信号组合回测结果（与统一信号同一套算法：双信号共振 + 胜率过滤）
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
      use_ai_signal: params.use_ai_signal ?? false,
      ai_signal_weight: params.ai_signal_weight ?? 0.15
    },
    timeout: 60000
  });
  return response as { data: BacktestResult };
};

/** 统一信号点（与回测同一套算法，供图表买卖点使用） */
export interface SignalPointItem {
  date: string;
  value: number;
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

export interface StockSignalsParams {
  code: string;
  start_date?: string;
  end_date?: string;
  signal_threshold?: number;
  /** basic=基本信号，momentum_three_line=动量三线买卖（默认） */
  strategy_mode?: 'basic' | 'momentum_three_line';
  use_ai_signal?: boolean;
  ai_signal_weight?: number;
}

/**
 * 获取统一信号买卖点（与回测一致：双信号共振 + 胜率过滤）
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

