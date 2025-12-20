import http from '../http';
import { aiAnalysisHttp } from '../http';

/**
 * AI分析模块 API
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
 */
export const analyzeSingleStock = async (
  params: SingleStockAnalysisParams
): Promise<any> => {
  const response = await aiAnalysisHttp.get('/api/ai/analysis', { params });
  return response;
};

/**
 * 获取有AI分析记录的股票列表
 */
export interface AIAnalysisStockListParams {
  page?: number;
  page_size?: number;
  search?: string;
}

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

export const getAIAnalysisStockList = async (
  params: AIAnalysisStockListParams
): Promise<AIAnalysisStockListResponse> => {
  const response = await aiAnalysisHttp.get('/api/ai/analysis/stock-list', { params });
  return response;
};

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

export interface SaveAIAnalysisResponse {
  status: string;
  message?: string;
}

export const saveAIAnalysis = async (
  body: SaveAIAnalysisParams
): Promise<SaveAIAnalysisResponse> => {
  const response = await aiAnalysisHttp.post('/api/ai/save', body);
  return response;
};

/**
 * 删除 AI 分析记录
 */
export interface DeleteAIAnalysisParams {
  code: string;
  date?: string;
  delete_all?: boolean;
}

export interface DeleteAIAnalysisResponse {
  status: string;
  message?: string;
  deleted_count?: number;
}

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
 * 市场分析记录相关 API
 */
export interface MarketAnalysisListParams {
  page?: number;
  page_size?: number;
  search?: string;
  market_type?: string;
}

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

export const getMarketAnalysisList = async (
  params: MarketAnalysisListParams
): Promise<MarketAnalysisListResponse> => {
  const response = await aiAnalysisHttp.get('/api/ai/market-trend/list', { params });
  return response;
};

export interface DeleteMarketAnalysisParams {
  id?: number;
  market_type?: string;
  date?: string;
  delete_all?: boolean;
}

export interface DeleteMarketAnalysisResponse {
  status: string;
  message?: string;
  deleted_count?: number;
}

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
