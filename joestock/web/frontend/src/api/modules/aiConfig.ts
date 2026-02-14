import http from '../http';

/**
 * AI配置模块 API
 *
 * 本模块提供AI系统配置管理相关的所有API接口，包括：
 * - AI配置项的增删改查
 * - 按分类获取配置
 * - 配置分类管理
 *
 * 使用示例：
 * ```typescript
 * import { fetchAIConfigList, saveAIConfig, fetchAIConfigByCategory } from '@/api/modules/aiConfig';
 *
 * // 获取配置列表
 * const configs = await fetchAIConfigList({ category: 'llm', page: 1 });
 *
 * // 保存配置
 * await saveAIConfig({
 *   config_key: 'deepseek_api_key',
 *   config_value: 'sk-xxx',
 *   config_type: 'string',
 *   category: 'llm'
 * });
 *
 * // 按分类获取配置
 * const llmConfigs = await fetchAIConfigByCategory('llm');
 * ```
 */

/**
 * AI配置项接口
 *
 * @interface AIConfig
 *
 * @property {number} [id] - 配置项ID，新建时不需要
 * @property {string} config_key - 配置键名，唯一标识
 * @property {string} config_value - 配置值
 * @property {string} config_type - 值类型：'string'、'number'、'boolean'、'json'
 * @property {string} [description] - 配置描述
 * @property {string} category - 配置分类，如'llm'、'analysis'、'trading'
 * @property {boolean} is_active - 是否启用
 * @property {string} [created_at] - 创建时间
 * @property {string} [updated_at] - 更新时间
 *
 * @example
 * ```typescript
 * const config: AIConfig = {
 *   config_key: 'deepseek_api_key',
 *   config_value: 'sk-xxx',
 *   config_type: 'string',
 *   description: 'DeepSeek API密钥',
 *   category: 'llm',
 *   is_active: true
 * };
 * ```
 */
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

/**
 * AI配置列表查询参数接口
 *
 * @interface AIConfigListParams
 *
 * @property {string} [category] - 按分类筛选
 * @property {boolean} [is_active] - 按启用状态筛选
 * @property {number} [page] - 页码
 * @property {number} [page_size] - 每页数量
 */
export interface AIConfigListParams {
  category?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
}

/**
 * AI配置列表响应接口
 *
 * @interface AIConfigListResponse
 *
 * @property {string} status - 响应状态
 * @property {AIConfig[]} data - 配置列表
 * @property {number} total - 总记录数
 * @property {number} page - 当前页码
 * @property {number} page_size - 每页数量
 */
export interface AIConfigListResponse {
  status: string;
  data: AIConfig[];
  total: number;
  page: number;
  page_size: number;
}

/**
 * 获取AI配置列表
 *
 * 获取AI系统的配置项列表，支持按分类、启用状态筛选和分页。
 *
 * @function fetchAIConfigList
 * @param {AIConfigListParams} [params] - 查询参数
 * @returns {Promise<AIConfigListResponse>} 返回配置列表
 *
 * @example
 * ```typescript
 * // 获取所有配置
 * const allConfigs = await fetchAIConfigList();
 *
 * // 获取LLM相关配置
 * const llmConfigs = await fetchAIConfigList({ category: 'llm' });
 *
 * // 分页获取启用的配置
 * const activeConfigs = await fetchAIConfigList({
 *   is_active: true,
 *   page: 1,
 *   page_size: 20
 * });
 * ```
 */
export const fetchAIConfigList = (params?: AIConfigListParams) =>
  http.get<AIConfigListResponse>('/api/ai/config/list', { params });

/**
 * 获取单个AI配置
 *
 * 根据ID或配置键名获取单个配置项的详细信息。
 *
 * @function fetchAIConfig
 * @param {number} [id] - 配置项ID
 * @param {string} [configKey] - 配置键名（与id二选一）
 * @returns {Promise<{ status: string; data: AIConfig }>} 返回配置项
 *
 * @example
 * ```typescript
 * // 通过ID获取
 * const config = await fetchAIConfig(1);
 *
 * // 通过键名获取
 * const config = await fetchAIConfig(undefined, 'deepseek_api_key');
 * ```
 */
export const fetchAIConfig = (id?: number, configKey?: string) =>
  http.get<{ status: string; data: AIConfig }>('/api/ai/config', {
    params: id ? { id } : { config_key: configKey }
  });

/**
 * 保存AI配置
 *
 * 创建新配置或更新现有配置。如果传入id则更新，否则创建新配置。
 *
 * @function saveAIConfig
 * @param {AIConfig} config - 配置项数据
 * @returns {Promise<{ status: string; message: string; data: { id: number } }>} 返回保存结果
 *
 * @example
 * ```typescript
 * // 创建新配置
 * const result = await saveAIConfig({
 *   config_key: 'openai_api_key',
 *   config_value: 'sk-xxx',
 *   config_type: 'string',
 *   category: 'llm',
 *   is_active: true
 * });
 * console.log('创建的配置ID:', result.data.id);
 *
 * // 更新配置
 * await saveAIConfig({
 *   id: 1,
 *   config_key: 'openai_api_key',
 *   config_value: 'sk-new',
 *   config_type: 'string',
 *   category: 'llm',
 *   is_active: true
 * });
 * ```
 */
export const saveAIConfig = (config: AIConfig) =>
  http.post<{ status: string; message: string; data: { id: number } }>('/api/ai/config/save', config);

/**
 * 删除AI配置
 *
 * 删除指定ID的AI配置项。
 *
 * @function deleteAIConfig
 * @param {number} id - 配置项ID
 * @returns {Promise<{ status: string; message: string }>} 返回删除结果
 *
 * @example
 * ```typescript
 * const result = await deleteAIConfig(1);
 * if (result.status === 'success') {
 *   message.success('配置已删除');
 * }
 * ```
 */
export const deleteAIConfig = (id: number) =>
  http.post<{ status: string; message: string }>('/api/ai/config/delete', { id });

/**
 * 获取AI配置分类列表
 *
 * 获取系统中所有可用的配置分类。
 *
 * @function fetchAIConfigCategories
 * @returns {Promise<{ status: string; data: string[] }>} 返回分类列表
 *
 * @example
 * ```typescript
 * const result = await fetchAIConfigCategories();
 * console.log('可用分类:', result.data);
 * // 输出: ['llm', 'analysis', 'trading', 'notification']
 * ```
 */
export const fetchAIConfigCategories = () =>
  http.get<{ status: string; data: string[] }>('/api/ai/config/categories');

/**
 * 按分类获取AI配置
 *
 * 获取指定分类下的所有配置项，以键值对形式返回，便于直接使用。
 *
 * @function fetchAIConfigByCategory
 * @param {string} category - 配置分类
 * @param {boolean} [onlyActive=true] - 是否只返回启用的配置
 * @returns {Promise<{ status: string; data: Record<string, { value: string; type: string; description: string }> }>} 返回配置键值对
 *
 * @example
 * ```typescript
 * const result = await fetchAIConfigByCategory('llm');
 * const configs = result.data;
 *
 * // 直接使用配置
 * const apiKey = configs.deepseek_api_key?.value;
 * const model = configs.deepseek_model?.value;
 * ```
 */
export const fetchAIConfigByCategory = (category: string, onlyActive = true) =>
  http.get<{ status: string; data: Record<string, { value: string; type: string; description: string }> }>(
    '/api/ai/config/by-category',
    {
      params: { category, only_active: onlyActive }
    }
  );
