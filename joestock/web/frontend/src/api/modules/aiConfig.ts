import http from '../http';

export interface AIConfig {
  id?: number;
  config_key: string;
  config_value: string;
  config_type: string;
  description?: string;
  category: string;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface AIConfigListParams {
  category?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
}

export interface AIConfigListResponse {
  status: string;
  data: AIConfig[];
  total: number;
  page: number;
  page_size: number;
}

export const fetchAIConfigList = (params?: AIConfigListParams) =>
  http.get<AIConfigListResponse>('/api/ai/config/list', { params });

export const fetchAIConfig = (id?: number, configKey?: string) =>
  http.get<{ status: string; data: AIConfig }>('/api/ai/config', {
    params: id ? { id } : { config_key: configKey }
  });

export const saveAIConfig = (config: AIConfig) =>
  http.post<{ status: string; message: string; data: { id: number } }>('/api/ai/config/save', config);

export const deleteAIConfig = (id: number) =>
  http.post<{ status: string; message: string }>('/api/ai/config/delete', { id });

export const fetchAIConfigCategories = () =>
  http.get<{ status: string; data: string[] }>('/api/ai/config/categories');

export const fetchAIConfigByCategory = (category: string, onlyActive = true) =>
  http.get<{ status: string; data: Record<string, { value: string; type: string; description: string }> }>(
    '/api/ai/config/by-category',
    {
      params: { category, only_active: onlyActive }
    }
  );

