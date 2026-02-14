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

/**
 * 热点概览查询参数接口
 *
 * @interface HotspotOverviewParams
 *
 * @property {string} [date] - 查询日期，格式YYYY-MM-DD，默认最新日期
 * @property {string} [platforms] - 平台筛选，如'sina,weibo,zhihu'
 * @property {number} [limit] - 返回数量限制
 * @property {string} [mode] - 查询模式：'all'、'trending'、'latest'
 *
 * @example
 * ```typescript
 * const params: HotspotOverviewParams = {
 *   date: '2024-01-15',
 *   platforms: 'sina,weibo',
 *   limit: 20,
 *   mode: 'trending'
 * };
 * ```
 */
export interface HotspotOverviewParams {
  date?: string;
  platforms?: string;
  limit?: number;
  mode?: string;
}

/**
 * 热点项接口
 *
 * @interface HotspotItem
 *
 * @property {string} title - 热点标题
 * @property {string} platform - 平台代码
 * @property {string} platform_name - 平台显示名称
 * @property {number} rank - 排名
 * @property {string} [timestamp] - 时间戳
 * @property {string} [date] - 日期
 * @property {string} [url] - 链接URL
 * @property {string} [mobileUrl] - 移动端链接
 *
 * @example
 * ```typescript
 * const hotspot: HotspotItem = {
 *   title: '股市大涨',
 *   platform: 'sina',
 *   platform_name: '新浪财经',
 *   rank: 1,
 *   date: '2024-01-15',
 *   url: 'https://finance.sina.com.cn/...'
 * };
 * ```
 */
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

/**
 * 热点概览响应接口
 *
 * @interface HotspotOverviewResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 错误信息
 * @property {HotspotItem[]} data - 热点列表
 * @property {number} total - 总数量
 * @property {string} timestamp - 响应时间戳
 */
export interface HotspotOverviewResponse {
  status: string;
  message?: string;
  data: HotspotItem[];
  total: number;
  timestamp: string;
}

/**
 * 获取热点概览
 *
 * 获取指定日期的热点数据概览，支持按平台筛选和数量限制。
 *
 * @async
 * @function getHotspotOverview
 * @param {HotspotOverviewParams} params - 查询参数
 * @returns {Promise<HotspotOverviewResponse>} 返回热点概览数据
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const HotspotList = () => {
 *   const [hotspots, setHotspots] = useState<HotspotItem[]>([]);
 *
 *   useEffect(() => {
 *     getHotspotOverview({ date: '2024-01-15', limit: 20 })
 *       .then(result => setHotspots(result.data));
 *   }, []);
 *
 *   return (
 *     <List
 *       dataSource={hotspots}
 *       renderItem={item => (
 *         <List.Item>
 *           <a href={item.url} target="_blank">{item.title}</a>
 *         </List.Item>
 *       )}
 *     />
 *   );
 * };
 * ```
 */
export const getHotspotOverview = async (
  params: HotspotOverviewParams
): Promise<HotspotOverviewResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/overview', { params });
  return response;
};

/**
 * 热点搜索参数接口
 *
 * @interface HotspotSearchParams
 *
 * @property {string} keyword - 搜索关键词，必填
 * @property {number} [days] - 搜索天数范围，默认7天
 * @property {string} [platforms] - 平台筛选
 * @property {number} [limit] - 返回数量限制
 *
 * @example
 * ```typescript
 * const params: HotspotSearchParams = {
 *   keyword: '人工智能',
 *   days: 7,
 *   platforms: 'sina,weibo',
 *   limit: 50
 * };
 * ```
 */
export interface HotspotSearchParams {
  keyword: string;
  days?: number;
  platforms?: string;
  limit?: number;
}

/**
 * 热点搜索结果统计接口
 *
 * @interface HotspotSearchStats
 *
 * @property {Record<string, number>} platform_distribution - 平台分布统计
 * @property {number} avg_rank - 平均排名
 * @property {string} keyword - 搜索关键词
 */
interface HotspotSearchStats {
  platform_distribution: Record<string, number>;
  avg_rank: number;
  keyword: string;
}

/**
 * 热点搜索响应接口
 *
 * @interface HotspotSearchResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 错误信息
 * @property {Object} data - 响应数据
 * @property {HotspotItem[]} data.results - 搜索结果列表
 * @property {number} data.total - 返回数量
 * @property {number} data.total_found - 找到的总数量
 * @property {HotspotSearchStats} data.statistics - 统计信息
 * @property {string} timestamp - 响应时间戳
 */
export interface HotspotSearchResponse {
  status: string;
  message?: string;
  data: {
    results: HotspotItem[];
    total: number;
    total_found: number;
    statistics: HotspotSearchStats;
  };
  timestamp: string;
}

/**
 * 搜索热点
 *
 * 根据关键词搜索热点数据，支持时间范围、平台筛选。
 *
 * @async
 * @function searchHotspots
 * @param {HotspotSearchParams} params - 搜索参数
 * @returns {Promise<HotspotSearchResponse>} 返回搜索结果
 *
 * @throws {Error} 400 - 请求参数错误，如关键词为空
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const SearchComponent = () => {
 *   const [results, setResults] = useState<HotspotItem[]>([]);
 *   const [stats, setStats] = useState<HotspotSearchStats | null>(null);
 *
 *   const handleSearch = async (keyword: string) => {
 *     const result = await searchHotspots({
 *       keyword,
 *       days: 7,
 *       limit: 50
 *     });
 *     setResults(result.data.results);
 *     setStats(result.data.statistics);
 *   };
 *
 *   return (
 *     <div>
 *       <Search onSearch={handleSearch} />
 *       <div>找到 {stats?.total_found} 条结果</div>
 *       <List dataSource={results} />
 *     </div>
 *   );
 * };
 * ```
 */
export const searchHotspots = async (
  params: HotspotSearchParams
): Promise<HotspotSearchResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/search', { params });
  return response;
};

/**
 * 热门话题查询参数接口
 *
 * @interface TrendingTopicsParams
 *
 * @property {number} [top_n] - 返回话题数量，默认10
 * @property {string} [mode] - 查询模式：'frequency'、'weight'、'trend'
 *
 * @example
 * ```typescript
 * const params: TrendingTopicsParams = {
 *   top_n: 10,
 *   mode: 'weight'
 * };
 * ```
 */
export interface TrendingTopicsParams {
  top_n?: number;
  mode?: string;
}

/**
 * 热门话题项接口
 *
 * @interface TrendingTopic
 *
 * @property {string} keyword - 话题关键词
 * @property {number} frequency - 出现频率
 * @property {number} matched_news - 匹配的新闻数量
 * @property {string} trend - 趋势：'up'、'down'、'stable'
 * @property {number} weight_score - 权重分数
 *
 * @example
 * ```typescript
 * const topic: TrendingTopic = {
 *   keyword: '人工智能',
 *   frequency: 156,
 *   matched_news: 45,
 *   trend: 'up',
 *   weight_score: 0.85
 * };
 * ```
 */
export interface TrendingTopic {
  keyword: string;
  frequency: number;
  matched_news: number;
  trend: string;
  weight_score: number;
}

/**
 * 热门话题响应接口
 *
 * @interface TrendingTopicsResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 错误信息
 * @property {Object} data - 响应数据
 * @property {TrendingTopic[]} data.topics - 话题列表
 * @property {string} data.generated_at - 生成时间
 * @property {string} data.mode - 查询模式
 * @property {number} data.total_keywords - 关键词总数
 * @property {string} data.description - 描述信息
 * @property {string} timestamp - 响应时间戳
 */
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

/**
 * 获取热门话题
 *
 * 获取当前热门话题列表，基于热点数据分析生成。
 *
 * @async
 * @function getTrendingTopics
 * @param {TrendingTopicsParams} params - 查询参数
 * @returns {Promise<TrendingTopicsResponse>} 返回热门话题列表
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const TrendingTopicsComponent = () => {
 *   const [topics, setTopics] = useState<TrendingTopic[]>([]);
 *
 *   useEffect(() => {
 *     getTrendingTopics({ top_n: 10 }).then(result => {
 *       setTopics(result.data.topics);
 *     });
 *   }, []);
 *
 *   return (
 *     <TagCloud>
 *       {topics.map(topic => (
 *         <Tag key={topic.keyword} size={topic.weight_score}>
 *           {topic.keyword}
 *         </Tag>
 *       ))}
 *     </TagCloud>
 *   );
 * };
 * ```
 */
export const getTrendingTopics = async (
  params: TrendingTopicsParams
): Promise<TrendingTopicsResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/trending', { params });
  return response;
};

/**
 * 日期范围响应接口
 *
 * @interface DateRangeResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 错误信息
 * @property {Object} data - 响应数据
 * @property {string | null} data.earliest_date - 最早日期
 * @property {string | null} data.latest_date - 最新日期
 */
export interface DateRangeResponse {
  status: string;
  message?: string;
  data: {
    earliest_date: string | null;
    latest_date: string | null;
  };
}

/**
 * 获取数据日期范围
 *
 * 获取热点数据的可用日期范围，用于日期选择器限制。
 *
 * @async
 * @function getDateRange
 * @returns {Promise<DateRangeResponse>} 返回日期范围
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const DatePickerComponent = () => {
 *   const [dateRange, setDateRange] = useState<{ min: string; max: string } | null>(null);
 *
 *   useEffect(() => {
 *     getDateRange().then(result => {
 *       setDateRange({
 *         min: result.data.earliest_date || '',
 *         max: result.data.latest_date || ''
 *       });
 *     });
 *   }, []);
 *
 *   return (
 *     <DatePicker
 *       minDate={dateRange?.min}
 *       maxDate={dateRange?.max}
 *     />
 *   );
 * };
 * ```
 */
export const getDateRange = async (): Promise<DateRangeResponse> => {
  const response = await aiAnalysisHttp.get('/api/hotspot/date-range');
  return response;
};
