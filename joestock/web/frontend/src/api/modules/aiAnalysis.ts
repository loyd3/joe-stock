import http from '../http';
import { aiAnalysisHttp } from '../http';

/**
 * AI分析模块 API
 *
 * 本模块提供AI股票分析相关的所有API接口，包括：
 * - 单个股票AI分析
 * - AI分析股票列表管理
 * - 分析记录保存和删除
 * - 市场趋势分析记录管理
 *
 * 使用示例：
 * ```typescript
 * import { analyzeSingleStock, getAIAnalysisStockList, saveAIAnalysis } from '@/api/modules/aiAnalysis';
 *
 * // 分析单个股票
 * const analysis = await analyzeSingleStock({
 *   code: '600519',
 *   name: '贵州茅台',
 *   llm_provider: 'deepseek'
 * });
 *
 * // 获取分析过的股票列表
 * const stockList = await getAIAnalysisStockList({ page: 1, page_size: 20 });
 *
 * // 保存分析结果
 * await saveAIAnalysis({
 *   code: '600519',
 *   result: analysisResult
 * });
 * ```
 */

/**
 * 单个股票分析请求参数接口
 *
 * @interface SingleStockAnalysisParams
 *
 * @property {string} code - 股票代码，必填
 * @property {string} [name] - 股票名称，可选
 * @property {string} [date] - 分析日期，格式YYYY-MM-DD，默认今天
 * @property {string} [market_type] - 市场类型，如'sh'、'sz'
 * @property {string} [llm_provider] - LLM提供商，如'deepseek'、'openai'
 * @property {string} [llm_model] - 具体模型名称
 * @property {boolean} [use_cache] - 是否使用缓存
 * @property {string} [research_depth] - 研究深度：'basic'、'standard'、'deep'
 * @property {string[]} [analysts] - 启用的分析师列表
 *
 * @example
 * ```typescript
 * const params: SingleStockAnalysisParams = {
 *   code: '600519',
 *   name: '贵州茅台',
 *   date: '2024-01-15',
 *   llm_provider: 'deepseek',
 *   research_depth: 'deep',
 *   analysts: ['fundamentals', 'technical', 'sentiment']
 * };
 * ```
 */
export interface SingleStockAnalysisParams {
  code: string;
  name?: string;
  date?: string;
  market_type?: string;
  llm_provider?: string;
  llm_model?: string;
  use_cache?: boolean;
  research_depth?: string;
  analysts?: string[];
}

/**
 * 单个股票AI分析
 *
 * 对指定股票进行全面的AI分析，包括基本面、技术面、市场情绪等多维度分析。
 * 分析结果包含投资建议、风险提示、目标价位等信息。
 *
 * @async
 * @function analyzeSingleStock
 * @param {SingleStockAnalysisParams} params - 分析请求参数
 * @returns {Promise<any>} 返回AI分析结果
 *
 * @throws {Error} 400 - 请求参数错误，如股票代码不存在
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 429 - 请求过于频繁，触发限流
 * @throws {Error} 500 - AI服务错误或服务器内部错误
 *
 * @example
 * ```typescript
 * try {
 *   const result = await analyzeSingleStock({
 *     code: '600519',
 *     name: '贵州茅台',
 *     llm_provider: 'deepseek',
 *     research_depth: 'deep'
 *   });
 *   console.log('AI建议:', result.recommendation);
 *   console.log('置信度:', result.confidence);
 * } catch (error) {
 *   if (error.response?.status === 429) {
 *     message.error('请求过于频繁，请稍后再试');
 *   }
 * }
 * ```
 */
export const analyzeSingleStock = async (
  params: SingleStockAnalysisParams
): Promise<any> => {
  const response = await aiAnalysisHttp.get('/api/ai/analysis', { params });
  return response;
};

/**
 * AI分析股票列表查询参数接口
 *
 * @interface AIAnalysisStockListParams
 *
 * @property {number} [page] - 页码，从1开始
 * @property {number} [page_size] - 每页数量
 * @property {string} [search] - 搜索关键词（股票代码或名称）
 *
 * @example
 * ```typescript
 * const params: AIAnalysisStockListParams = {
 *   page: 1,
 *   page_size: 20,
 *   search: '茅台'
 * };
 * ```
 */
export interface AIAnalysisStockListParams {
  page?: number;
  page_size?: number;
  search?: string;
}

/**
 * AI分析股票列表项接口
 *
 * @interface AIAnalysisStockItem
 *
 * @property {string} code - 股票代码
 * @property {string} name - 股票名称
 * @property {string} latest_date - 最新分析日期
 * @property {string} latest_updated_at - 最新分析更新时间
 * @property {number} analysis_count - 分析次数
 * @property {string} latest_action - 最新建议操作：'buy'、'sell'、'hold'
 * @property {number} latest_confidence - 最新置信度(0-1)
 * @property {string} [latest_reasoning] - 最新分析推理
 *
 * @example
 * ```typescript
 * const stock: AIAnalysisStockItem = {
 *   code: '600519',
 *   name: '贵州茅台',
 *   latest_date: '2024-01-15',
 *   latest_updated_at: '2024-01-15T10:30:00Z',
 *   analysis_count: 5,
 *   latest_action: 'buy',
 *   latest_confidence: 0.85,
 *   latest_reasoning: '基本面稳健，估值合理...'
 * };
 * ```
 */
export interface AIAnalysisStockItem {
  code: string;
  name: string;
  latest_date: string;
  latest_updated_at: string;
  analysis_count: number;
  latest_action: string;
  latest_confidence: number;
  latest_reasoning?: string;
}

/**
 * AI分析股票列表响应接口
 *
 * @interface AIAnalysisStockListResponse
 *
 * @property {string} status - 响应状态：'success'、'error'
 * @property {string} [message] - 错误信息
 * @property {Object} data - 响应数据
 * @property {AIAnalysisStockItem[]} data.list - 股票列表
 * @property {number} data.total - 总记录数
 * @property {number} data.page - 当前页码
 * @property {number} data.page_size - 每页数量
 * @property {number} data.total_pages - 总页数
 */
export interface AIAnalysisStockListResponse {
  status: string;
  message?: string;
  data: {
    list: AIAnalysisStockItem[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
  };
}

/**
 * 获取有AI分析记录的股票列表
 *
 * 获取系统中已有AI分析记录的所有股票列表，支持分页和搜索。
 *
 * @async
 * @function getAIAnalysisStockList
 * @param {AIAnalysisStockListParams} params - 查询参数
 * @returns {Promise<AIAnalysisStockListResponse>} 返回股票列表和分页信息
 *
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const StockListComponent = () => {
 *   const [stocks, setStocks] = useState<AIAnalysisStockItem[]>([]);
 *   const [pagination, setPagination] = useState({ page: 1, total: 0 });
 *
 *   const fetchStocks = async (page = 1) => {
 *     const result = await getAIAnalysisStockList({
 *       page,
 *       page_size: 20,
 *       search: searchKeyword
 *     });
 *     setStocks(result.data.list);
 *     setPagination({ page: result.data.page, total: result.data.total });
 *   };
 *
 *   return (
 *     <Table
 *       dataSource={stocks}
 *       pagination={{ current: pagination.page, total: pagination.total }}
 *     />
 *   );
 * };
 * ```
 */
export const getAIAnalysisStockList = async (
  params: AIAnalysisStockListParams
): Promise<AIAnalysisStockListResponse> => {
  const response = await aiAnalysisHttp.get('/api/ai/analysis/stock-list', { params });
  return response;
};

/**
 * 保存AI分析请求参数接口
 *
 * @interface SaveAIAnalysisParams
 *
 * @property {string} code - 股票代码，必填
 * @property {string} [name] - 股票名称
 * @property {string} [date] - 分析日期
 * @property {string} [market_type] - 市场类型
 * @property {string} [llm_provider] - LLM提供商
 * @property {string} [llm_model] - LLM模型
 * @property {number} [research_depth] - 研究深度
 * @property {string[]} [analysts] - 分析师列表
 * @property {any} result - 分析结果数据，必填
 */
export interface SaveAIAnalysisParams {
  code: string;
  name?: string;
  date?: string;
  market_type?: string;
  llm_provider?: string;
  llm_model?: string;
  research_depth?: number;
  analysts?: string[];
  result: any;
}

/**
 * 保存AI分析响应接口
 *
 * @interface SaveAIAnalysisResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 响应消息
 */
export interface SaveAIAnalysisResponse {
  status: string;
  message?: string;
}

/**
 * 保存AI分析结果
 *
 * 将AI分析结果保存到数据库，便于后续查看历史记录和对比分析。
 *
 * @async
 * @function saveAIAnalysis
 * @param {SaveAIAnalysisParams} body - 保存参数
 * @returns {Promise<SaveAIAnalysisResponse>} 返回保存结果
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleSaveAnalysis = async (analysisResult: any) => {
 *   try {
 *     await saveAIAnalysis({
 *       code: '600519',
 *       name: '贵州茅台',
 *       date: '2024-01-15',
 *       llm_provider: 'deepseek',
 *       result: analysisResult
 *     });
 *     message.success('分析结果已保存');
 *   } catch (error) {
 *     message.error('保存失败');
 *   }
 * };
 * ```
 */
export const saveAIAnalysis = async (
  body: SaveAIAnalysisParams
): Promise<SaveAIAnalysisResponse> => {
  const response = await aiAnalysisHttp.post('/api/ai/save', body);
  return response;
};

/**
 * 删除AI分析记录请求参数接口
 *
 * @interface DeleteAIAnalysisParams
 *
 * @property {string} code - 股票代码，必填
 * @property {string} [date] - 指定日期删除，不指定则删除所有记录
 * @property {boolean} [delete_all] - 是否删除该股票所有历史记录
 */
export interface DeleteAIAnalysisParams {
  code: string;
  date?: string;
  delete_all?: boolean;
}

/**
 * 删除AI分析记录响应接口
 *
 * @interface DeleteAIAnalysisResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 响应消息
 * @property {number} [deleted_count] - 删除的记录数量
 */
export interface DeleteAIAnalysisResponse {
  status: string;
  message?: string;
  deleted_count?: number;
}

/**
 * 删除AI分析记录
 *
 * 删除指定股票的AI分析记录。可以删除特定日期的记录，或删除该股票的所有历史记录。
 *
 * @async
 * @function deleteAIAnalysis
 * @param {DeleteAIAnalysisParams} params - 删除参数
 * @returns {Promise<DeleteAIAnalysisResponse>} 返回删除结果
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 记录不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * // 删除特定日期的记录
 * await deleteAIAnalysis({
 *   code: '600519',
 *   date: '2024-01-15'
 * });
 *
 * // 删除该股票所有记录
 * await deleteAIAnalysis({
 *   code: '600519',
 *   delete_all: true
 * });
 * ```
 */
export const deleteAIAnalysis = async (
  params: DeleteAIAnalysisParams
): Promise<DeleteAIAnalysisResponse> => {
  // 将参数转换为URLSearchParams格式，因为后端使用get_argument获取参数
  const formData = new URLSearchParams();
  formData.append('code', params.code);
  if (params.date) {
    formData.append('date', params.date);
  }
  if (params.delete_all !== undefined) {
    formData.append('delete_all', params.delete_all ? 'true' : 'false');
  }

  const response = await aiAnalysisHttp.post('/api/ai/analysis/delete', formData, {
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded'
    }
  });
  return response;
};

/**
 * 市场分析记录查询参数接口
 *
 * @interface MarketAnalysisListParams
 *
 * @property {number} [page] - 页码
 * @property {number} [page_size] - 每页数量
 * @property {string} [search] - 搜索关键词
 * @property {string} [market_type] - 市场类型筛选
 */
export interface MarketAnalysisListParams {
  page?: number;
  page_size?: number;
  search?: string;
  market_type?: string;
}

/**
 * 市场分析记录项接口
 *
 * @interface MarketAnalysisItem
 *
 * @property {number} id - 记录ID
 * @property {string} market_type - 市场类型
 * @property {string} date - 分析日期
 * @property {string} llm_provider - LLM提供商
 * @property {string} llm_model - LLM模型
 * @property {number} research_depth - 研究深度
 * @property {number} [market_summary_id] - 市场摘要ID
 * @property {string} created_at - 创建时间
 * @property {string} updated_at - 更新时间
 */
export interface MarketAnalysisItem {
  id: number;
  market_type: string;
  date: string;
  llm_provider: string;
  llm_model: string;
  research_depth: number;
  market_summary_id?: number;
  created_at: string;
  updated_at: string;
}

/**
 * 市场分析列表响应接口
 *
 * @interface MarketAnalysisListResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 错误信息
 * @property {Object} data - 响应数据
 * @property {MarketAnalysisItem[]} data.list - 分析记录列表
 * @property {number} data.total - 总记录数
 * @property {number} data.page - 当前页码
 * @property {number} data.page_size - 每页数量
 * @property {number} data.total_pages - 总页数
 */
export interface MarketAnalysisListResponse {
  status: string;
  message?: string;
  data: {
    list: MarketAnalysisItem[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
  };
}

/**
 * 获取市场趋势分析记录列表
 *
 * 获取市场级别的AI分析记录列表，包括大盘分析、行业分析等。
 *
 * @async
 * @function getMarketAnalysisList
 * @param {MarketAnalysisListParams} params - 查询参数
 * @returns {Promise<MarketAnalysisListResponse>} 返回分析记录列表
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const MarketAnalysisList = () => {
 *   const [records, setRecords] = useState<MarketAnalysisItem[]>([]);
 *
 *   useEffect(() => {
 *     getMarketAnalysisList({ page: 1, page_size: 10 })
 *       .then(result => setRecords(result.data.list));
 *   }, []);
 *
 *   return <Table dataSource={records} />;
 * };
 * ```
 */
export const getMarketAnalysisList = async (
  params: MarketAnalysisListParams
): Promise<MarketAnalysisListResponse> => {
  const response = await aiAnalysisHttp.get('/api/ai/market-trend/list', { params });
  return response;
};

/**
 * 删除市场分析记录请求参数接口
 *
 * @interface DeleteMarketAnalysisParams
 *
 * @property {number} [id] - 记录ID
 * @property {string} [market_type] - 市场类型
 * @property {string} [date] - 分析日期
 * @property {boolean} [delete_all] - 是否删除所有记录
 */
export interface DeleteMarketAnalysisParams {
  id?: number;
  market_type?: string;
  date?: string;
  delete_all?: boolean;
}

/**
 * 删除市场分析记录响应接口
 *
 * @interface DeleteMarketAnalysisResponse
 *
 * @property {string} status - 响应状态
 * @property {string} [message] - 响应消息
 * @property {number} [deleted_count] - 删除的记录数量
 */
export interface DeleteMarketAnalysisResponse {
  status: string;
  message?: string;
  deleted_count?: number;
}

/**
 * 删除市场趋势分析记录
 *
 * 删除市场级别的AI分析记录。可以通过ID、市场类型、日期等条件删除。
 *
 * @async
 * @function deleteMarketAnalysis
 * @param {DeleteMarketAnalysisParams} params - 删除参数
 * @returns {Promise<DeleteMarketAnalysisResponse>} 返回删除结果
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 记录不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * // 删除特定记录
 * await deleteMarketAnalysis({ id: 123 });
 *
 * // 删除特定市场某天的记录
 * await deleteMarketAnalysis({
 *   market_type: 'a_share',
 *   date: '2024-01-15'
 * });
 *
 * // 删除所有记录
 * await deleteMarketAnalysis({ delete_all: true });
 * ```
 */
export const deleteMarketAnalysis = async (
  params: DeleteMarketAnalysisParams
): Promise<DeleteMarketAnalysisResponse> => {
  const formData = new URLSearchParams();
  if (params.id) {
    formData.append('id', String(params.id));
  }
  if (params.market_type) {
    formData.append('market_type', params.market_type);
  }
  if (params.date) {
    formData.append('date', params.date);
  }
  if (params.delete_all !== undefined) {
    formData.append('delete_all', params.delete_all ? 'true' : 'false');
  }

  const response = await aiAnalysisHttp.post('/api/ai/market-trend/delete', formData, {
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded'
    }
  });
  return response;
};
