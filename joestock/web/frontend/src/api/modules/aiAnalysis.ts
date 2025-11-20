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
