import http from '../http';

/**
 * 每日数据概况模块 API
 *
 * 本模块提供每日市场数据概况相关的所有API接口，包括：
 * - 获取每日数据概况
 * - 刷新缓存
 * - 获取历史概况列表
 *
 * 使用示例：
 * ```typescript
 * import { getDailyOverview, refreshCache, getHistory } from '@/api/modules/dailyOverview';
 *
 * // 获取今日数据概况
 * const overview = await getDailyOverview({ date: '2024-01-15' });
 *
 * // 刷新缓存
 * await refreshCache({ date: '2024-01-15' });
 *
 * // 获取历史概况列表
 * const history = await getHistory({ limit: 30 });
 * ```
 */

// ==================== 市场概览相关类型 ====================

export interface MarketSummary {
  total_count: number;
  up_count: number;
  down_count: number;
  flat_count: number;
  limit_up_count: number;
  limit_down_count: number;
  avg_change_rate: number;
  total_volume: number;
  total_amount: number;
}

// ==================== 资金流向相关类型 ====================

export interface FundFlowSummary {
  total_main_inflow: number;
  total_retail_inflow: number;
  total_super_large_inflow: number;
  total_large_inflow: number;
  total_medium_inflow: number;
  total_small_inflow: number;
}

export interface FundFlowStock {
  stock_code: string;
  stock_name: string;
  main_inflow: number;
  main_inflow_rate: number;
  change_rate: number;
}

export interface FundFlowData {
  summary: FundFlowSummary;
  top_inflow: FundFlowStock[];
  top_outflow: FundFlowStock[];
}

// ==================== 龙头股票相关类型 ====================

export interface LeadingStock {
  stock_code: string;
  stock_name: string;
  date: string;
}

export interface LeadingStocksData {
  leading_stocks: LeadingStock[];
  potential_stocks: LeadingStock[];
  leading_count: number;
  potential_count: number;
}

// ==================== 热门题材相关类型 ====================

export interface HotTopic {
  name: string;
  net_inflow: number;
  net_inflow_rate: number;
  up_count: number;
  down_count: number;
}

export interface HotNews {
  title: string;
  content: string;
  date: string;
}

export interface HotTopicsData {
  hot_industries: HotTopic[];
  hot_concepts: HotTopic[];
  hot_news: HotNews[];
}

// ==================== 市场排行榜相关类型 ====================

export interface RankingStock {
  code: string;
  name: string;
  change_rate: number;
  price: number;
  amount: number;
  volume: number;
}

export interface MarketRankingsData {
  top_gainers: RankingStock[];
  top_losers: RankingStock[];
  top_volume: RankingStock[];
}

// ==================== ETF数据相关类型 ====================

export interface ETFSummary {
  total_count: number;
  up_count: number;
  down_count: number;
  flat_count: number;
  avg_change_rate: number;
  total_volume: number;
  total_amount: number;
}

export interface ETFData {
  summary: ETFSummary;
  top_gainers: RankingStock[];
  top_losers: RankingStock[];
  top_volume: RankingStock[];
}

// ==================== 龙虎榜相关类型 ====================

export interface DragonTigerStats {
  total_count: number;
  net_buy_count: number;
  net_sell_count: number;
  total_buy: number;
  total_sell: number;
  total_net: number;
}

export interface DragonTigerStock {
  code: string;
  name: string;
  ranking_times: number;
  sum_buy: number;
  sum_sell: number;
  net_amount: number;
  buy_seat: number;
  sell_seat: number;
}

export interface DragonTigerListData {
  stats: DragonTigerStats;
  top_list: DragonTigerStock[];
}

// ==================== 缓存信息相关类型 ====================

export interface CacheInfo {
  date: string;
  data_version: number;
  created_at: string;
  updated_at: string;
  is_valid: boolean;
}

// ==================== 每日概况数据类型 ====================

export interface DailyOverviewData {
  date: string;
  generated_at: string;
  is_trading_day: boolean;
  has_data: boolean;
  market_summary: MarketSummary;
  fund_flow: FundFlowData;
  leading_stocks: LeadingStocksData;
  hot_topics: HotTopicsData;
  market_rankings: MarketRankingsData;
  etf_data: ETFData;
  dragon_tiger_list: DragonTigerListData;
  cache_info?: CacheInfo;
}

// ==================== API 请求参数类型 ====================

export interface GetDailyOverviewParams {
  date?: string;
  use_cache?: boolean;
}

export interface RefreshCacheParams {
  date?: string;
}

export interface GetHistoryParams {
  start_date?: string;
  end_date?: string;
  limit?: number;
}

// ==================== API 响应类型 ====================

export interface DailyOverviewResponse {
  status: string;
  message?: string;
  data: DailyOverviewData;
}

export interface RefreshCacheResponse {
  status: string;
  message?: string;
  data: {
    message: string;
    date: string;
    cache_info: CacheInfo;
  };
}

export interface HistoryDateItem {
  date: string;
  data_version: number;
  updated_at: string;
}

export interface HistoryResponse {
  status: string;
  message?: string;
  data: {
    total: number;
    start_date?: string;
    end_date?: string;
    dates: HistoryDateItem[];
  };
}

// ==================== 历史趋势数据类型 ====================

export interface HistoryTrendItem {
  date: string;
  total_count: number;
  up_count: number;
  down_count: number;
  limit_up_count: number;
  limit_down_count: number;
  avg_change_rate: number;
  total_volume: number;
  total_amount: number;
  main_inflow: number;
  retail_inflow: number;
  super_large_inflow: number;
  large_inflow: number;
  etf_count: number;
  etf_avg_change_rate: number;
  etf_total_volume: number;
  etf_total_amount: number;
  dragon_total_count: number;
  dragon_net_buy_count: number;
  dragon_net_sell_count: number;
  dragon_total_buy: number;
  dragon_total_sell: number;
  dragon_total_net: number;
}

export interface FrequentStock {
  code: string;
  name: string;
  appearance_count: number;
  total_net_amount?: number;
  avg_net_amount?: number;
  avg_fund_amount?: number;
  max_fund_amount?: number;
}

export interface FrequentIndustry {
  name: string;
  appearance_count: number;
  avg_net_inflow: number;
  total_net_inflow: number;
}

export interface FrequentConcept {
  name: string;
  appearance_count: number;
  avg_net_inflow: number;
  total_net_inflow: number;
}

export interface FrequentETF {
  code: string;
  name: string;
  appearance_count: number;
  avg_change_rate: number;
  avg_deal_amount: number;
}

export interface FrequentItems {
  dragon_stocks: FrequentStock[];
  fund_flow_stocks: FrequentStock[];
  industries: FrequentIndustry[];
  concepts: FrequentConcept[];
  etfs: FrequentETF[];
}

export interface HistoryTrendResponse {
  status: string;
  message?: string;
  data: {
    days?: number;
    start_date?: string;
    end_date?: string;
    total: number;
    history: HistoryTrendItem[];
    frequent_items: FrequentItems;
  };
}

export interface GetHistoryTrendParams {
  days?: number;
  start_date?: string;
  end_date?: string;
}

// ==================== API 函数 ====================

/**
 * 获取每日数据概况
 * @param params 查询参数
 * @returns 每日数据概况
 */
export const getDailyOverview = async (
  params: GetDailyOverviewParams = {}
): Promise<DailyOverviewResponse> => {
  const response = await http.get('/api/daily-overview', { params });
  return response;
};

/**
 * 刷新缓存
 * @param params 刷新参数
 * @returns 刷新结果
 */
export const refreshCache = async (
  params: RefreshCacheParams = {}
): Promise<RefreshCacheResponse> => {
  const response = await http.post('/api/daily-overview/refresh', params);
  return response;
};

/**
 * 获取历史概况列表
 * @param params 查询参数
 * @returns 历史概况列表
 */
export const getHistory = async (
  params: GetHistoryParams = {}
): Promise<HistoryResponse> => {
  const response = await http.get('/api/daily-overview/history', { params });
  return response;
};

/**
 * 获取历史趋势数据（用于图表展示）
 * @param params 查询参数
 * @returns 历史趋势数据
 */
export const getHistoryTrend = async (
  params: GetHistoryTrendParams = {}
): Promise<HistoryTrendResponse> => {
  const response = await http.get('/api/daily-overview/trend', { params });
  return response;
};
