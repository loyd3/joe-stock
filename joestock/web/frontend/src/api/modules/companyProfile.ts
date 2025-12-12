/**
 * 公司档案 API 模块
 */

import http from '@/api/http';

/**
 * 获取档案列表
 */
export function getProfileList(params: {
  page?: number;
  page_size?: number;
  search?: string;
  market_type?: string;
  status?: string;
}) {
  return http.get('/joestock/api/company-profile/list', { params });
}

/**
 * 获取单个档案
 */
export function getProfile(params: { code?: string; id?: string }) {
  return http.get('/joestock/api/company-profile', { params });
}

/**
 * 创建或更新档案
 */
export function saveProfile(data: {
  code: string;
  name: string;
  market_type?: string;
  industry?: string;
  listing_date?: string;
  description?: string;
  tags?: string;
  profile_status?: string;
}) {
  return http.post('/joestock/api/company-profile', data);
}

/**
 * 获取档案数据
 */
export function getProfileData(params: {
  code?: string;
  profile_id?: string;
  start_date?: string;
  end_date?: string;
  data_type?: string;
  page?: number;
  page_size?: number;
}) {
  return http.get('/joestock/api/company-profile/data', { params });
}

/**
 * 添加档案数据
 */
export function addProfileData(data: {
  code: string;
  profile_id?: string;
  date: string;
  data_type: string;
  data_category?: string;
  data_key?: string;
  data_value: any;
  data_source?: string;
  data_quality?: string;
  notes?: string;
}) {
  return http.post('/joestock/api/company-profile/data', data);
}

/**
 * 获取档案新闻
 */
export function getProfileNews(params: {
  code?: string;
  profile_id?: string;
  start_date?: string;
  end_date?: string;
  page?: number;
  page_size?: number;
}) {
  return http.get('/joestock/api/company-profile/news', { params });
}

/**
 * 添加档案新闻
 */
export function addProfileNews(data: {
  code: string;
  profile_id?: string;
  news_date: string;
  news_time?: string;
  title: string;
  content?: string;
  summary?: string;
  source?: string;
  url?: string;
  news_type?: string;
  sentiment?: string;
  importance?: number;
  relevance_score?: number;
  tags?: string;
}) {
  return http.post('/joestock/api/company-profile/news', data);
}

/**
 * 获取分析结果
 */
export function getProfileAnalysis(params: {
  code?: string;
  profile_id?: string;
  id?: string;
  start_date?: string;
  end_date?: string;
  analysis_type?: string;
  page?: number;
  page_size?: number;
}) {
  return http.get('/joestock/api/company-profile/analysis', { params });
}

/**
 * 创建AI分析
 */
export function createProfileAnalysis(data: {
  code: string;
  profile_id?: string;
  analysis_type?: string;
  analysis_scope?: string;
  analysis_prompt?: string;
}) {
  return http.post('/joestock/api/company-profile/analysis', data);
}

/**
 * 获取快照
 */
export function getProfileSnapshot(params: {
  code?: string;
  profile_id?: string;
  snapshot_date?: string;
  snapshot_type?: string;
}) {
  return http.get('/joestock/api/company-profile/snapshot', { params });
}

/**
 * 创建快照
 */
export function createProfileSnapshot(data: {
  code: string;
  profile_id?: string;
  snapshot_date?: string;
  snapshot_type?: string;
  data_summary?: string;
}) {
  return http.post('/joestock/api/company-profile/snapshot', data);
}
