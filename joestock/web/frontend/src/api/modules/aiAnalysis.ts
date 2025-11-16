import http from '../http';

export interface AIAnalysisParams {
  code: string;
  name?: string;
  date?: string;
  marketType: string;
  llmProvider: string;
  llmModel?: string;
  researchDepth: number;
  analysts: string[];
}

export interface AIAnalysisResult {
  status: 'success' | 'error';
  code: string;
  name?: string;
  date: string;
  market_type: string;
  decision: {
    action: string;
    confidence: number;
    risk_score: number;
    target_price?: number | string;
    reasoning: string;
  };
  state: {
    market_report?: string;
    fundamentals_report?: string;
    sentiment_report?: string;
    news_report?: string;
    risk_assessment?: string;
    investment_plan?: string;
    investment_debate_state?: any;
    trader_investment_plan?: string;
    risk_debate_state?: any;
    final_trade_decision?: string;
  };
  analysts: string[];
  research_depth: number;
  llm_provider: string;
  llm_model: string;
  message?: string;
}

export const checkAIAnalysisStatus = async (): Promise<{ available: boolean; message: string }> => {
  try {
    const response = await http.get('/api/ai/status');
    return {
      available: response.available === true,
      message: response.message || ''
    };
  } catch (error) {
    return {
      available: false,
      message: '无法检查 AI 分析功能状态'
    };
  }
};

export const runAIAnalysis = async (params: AIAnalysisParams): Promise<AIAnalysisResult> => {
  const requestParams: any = {
    code: params.code,
    market_type: params.marketType,
    llm_provider: params.llmProvider,
    research_depth: params.researchDepth,
    analysts: params.analysts.join(','),
    format: 'json'
  };
  
  if (params.name) requestParams.name = params.name;
  if (params.date) requestParams.date = params.date;
  if (params.llmModel) requestParams.llm_model = params.llmModel;
  
  const response = await http.get('/api/ai/analysis', { params: requestParams });
  return response as AIAnalysisResult;
};

