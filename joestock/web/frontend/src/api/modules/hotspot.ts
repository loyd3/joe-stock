import { aiAnalysisHttp } from '../http';

/**
 * 热点模块 API
 *
 * 本模块提供热点数据相关的所有API接口，包括：
 * - 热点概览数据获取
 * - 热点搜索
 * - 热门话题趋势
 * - 数据日期范围查询
 *
 * 使用示例：
 * ```typescript
 * import { getHotspotOverview, searchHotspots, getTrendingTopics } from '@/api/modules/hotspot';
 *
 * // 获取热点概览
 * const hotspots = await getHotspotOverview({ date: '2024-01-15', limit: 20 });
 *
 * // 搜索热点
 * const results = await searchHotspots({ keyword: '人工智能', days: 7 });
 *
 * // 获取热门话题
 * const topics = await getTrendingTopics({ top_n: 10 });
 * ```
 */

export interface HotspotOverviewParams {
  date?: string;
  platforms?: string;
  limit?: number;
  mode?: string;
}

export interface HotspotItem {
  title: string;
  platform: string;
  platform_name: string;
  rank: number;
  timestamp?: string;
  date?: string;
  url?: string;
  mobileUrl?: string;
}

export interface HotspotOverviewResponse {
  status: string;
  message?: string;
  data: HotspotItem[];
  total: number;
  timestamp: string;
}

export const getHotspotOverview = async (
  params: HotspotOverviewParams
): Promise<HotspotOverviewResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/overview', { params });
  return response;
};

export interface HotspotSearchParams {
  keyword: string;
  days?: number;
  platforms?: string;
  limit?: number;
}

export interface HotspotSearchResponse {
  status: string;
  message?: string;
  data: {
    results: HotspotItem[];
    total: number;
    total_found: number;
    statistics: {
      platform_distribution: Record<string, number>;
      avg_rank: number;
      keyword: string;
    };
  };
  timestamp: string;
}

export const searchHotspots = async (
  params: HotspotSearchParams
): Promise<HotspotSearchResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/search', { params });
  return response;
};

export interface TrendingTopicsParams {
  top_n?: number;
  mode?: string;
}

export interface TrendingTopic {
  keyword: string;
  frequency: number;
  matched_news: number;
  trend: string;
  weight_score: number;
}

export interface TrendingTopicsResponse {
  status: string;
  message?: string;
  data: {
    topics: TrendingTopic[];
    generated_at: string;
    mode: string;
    total_keywords: number;
    description: string;
  };
  timestamp: string;
}

export const getTrendingTopics = async (
  params: TrendingTopicsParams
): Promise<TrendingTopicsResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/trending', { params });
  return response;
};

export interface DateRangeResponse {
  status: string;
  message?: string;
  data: {
    earliest_date: string | null;
    latest_date: string | null;
  };
}

export const getDateRange = async (): Promise<DateRangeResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/date-range');
  return response;
};

