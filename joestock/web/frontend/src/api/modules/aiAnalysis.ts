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
  enable_debate?: boolean;
}

export interface StrategyScreeningParams {
  data: any; // 整合后的数据
  strategies: string[]; // 选中的策略名称列表
  date?: string; // 分析日期
  enableAIAnalysis?: boolean; // 是否对筛选结果进行AI分析
  llmProvider?: string; // LLM提供商
  researchDepth?: number; // 研究深度
}

export interface StrategyScreeningResult {
  status: string;
  message?: string;
  data: {
    totalStocks: number;
    matchedStocks?: number;
    analysisDate: string;
    selectedStrategies: string[];
    strategyContext?: string;
    stockSummary?: {
      totalStocks: number;
      analysisDate: string;
      sampleStocks: Array<{
        code: string;
        name: string;
        close?: number;
        changeRate?: number;
        volume?: number;
        indicators?: any;
      }>;
    };
    aiPrompt?: string;
    integratedData?: any;
    llmProvider?: string;
    llmModel?: string;
    researchDepth?: number;
    results?: Array<{
      code: string;
      name: string;
      date: string;
      matchedStrategies: Array<{
        name: string;
        cn: string;
      }>;
      strategyCount: number;
      basicInfo: any;
    }>;
    aiAnalysisEnabled?: boolean;
    aiAnalysisNote?: string;
  };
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
 * 策略筛选
 */
export const strategyScreening = async (
  params: StrategyScreeningParams
): Promise<StrategyScreeningResult> => {
  const response = await http.post('/api/ai/strategy-screening', params);
  return response;
};

/**
 * 获取所有可用策略列表
 */
export const getAllStrategies = (): Array<{ name: string; cn: string }> => {
  return [
    { name: 'cn_stock_strategy_enter', cn: '放量上涨' },
    { name: 'cn_stock_strategy_keep_increasing', cn: '均线多头' },
    { name: 'cn_stock_strategy_parking_apron', cn: '停机坪' },
    { name: 'cn_stock_strategy_backtrace_ma250', cn: '回踩年线' },
    { name: 'cn_stock_strategy_breakthrough_platform', cn: '突破平台' },
    { name: 'cn_stock_strategy_low_backtrace_increase', cn: '无大幅回撤' },
    { name: 'cn_stock_strategy_turtle_trade', cn: '海龟交易法则' },
    { name: 'cn_stock_strategy_high_tight_flag', cn: '高而窄的旗形' },
    { name: 'cn_stock_strategy_climax_limitdown', cn: '放量跌停' },
    { name: 'cn_stock_strategy_low_atr', cn: '低ATR成长' },
    { name: 'cn_stock_strategy_n_shape_low_buy', cn: 'N型低吸模式' }
  ];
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
