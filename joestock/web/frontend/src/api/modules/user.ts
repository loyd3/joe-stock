import http from '../http';

/**
 * 用户模块 API
 *
 * 本模块提供用户相关的API接口，包括：
 * - 用户资料管理（获取、更新）
 * - 用户收藏管理（获取、添加、删除）
 *
 * 所有接口均需要用户登录后才能访问
 */

/**
 * 用户资料
 *
 * 定义用户的基本信息结构
 */
export interface UserProfile {
  /** 用户ID */
  id: string;
  /** 用户名 */
  username: string;
  /** 邮箱地址 */
  email?: string;
  /** 头像URL */
  avatar?: string;
  /** 创建时间 */
  createdAt?: string;
  /** 更新时间 */
  updatedAt?: string;
}

/**
 * 用户收藏项
 *
 * 表示用户收藏的股票、数据或分析结果
 */
export interface UserFavorite {
  /** 收藏ID */
  id: string;
  /** 收藏类型：stock=股票，data=数据，analysis=分析 */
  type: 'stock' | 'data' | 'analysis';
  /** 收藏项名称 */
  name: string;
  /** 股票代码（仅股票类型） */
  code?: string;
  /** 访问URL */
  url: string;
  /** 创建时间 */
  createdAt: string;
}

/**
 * 获取用户资料
 *
 * 获取当前登录用户的详细资料信息。
 *
 * @async
 * @function fetchUserProfile
 * @returns {Promise<UserProfile>} 返回用户资料
 *
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * const profile = await fetchUserProfile();
 * console.log(profile.username);
 */
export const fetchUserProfile = async (): Promise<UserProfile> => {
  const response = await http.get('/api/user/profile');
  return response;
};

/**
 * 更新用户资料
 *
 * 更新当前用户的资料信息，支持部分更新。
 *
 * @async
 * @function updateUserProfile
 * @param {Partial<UserProfile>} data - 要更新的资料字段
 * @returns {Promise<UserProfile>} 返回更新后的用户资料
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * const updated = await updateUserProfile({
 *   email: 'newemail@example.com',
 *   avatar: 'https://example.com/avatar.png'
 * });
 */
export const updateUserProfile = async (data: Partial<UserProfile>): Promise<UserProfile> => {
  const response = await http.put('/api/user/profile', data);
  return response;
};

/**
 * 获取用户收藏列表
 *
 * 获取当前用户的所有收藏项列表。
 *
 * @async
 * @function fetchUserFavorites
 * @returns {Promise<UserFavorite[]>} 返回收藏列表
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * const favorites = await fetchUserFavorites();
 * favorites.forEach(item => console.log(item.name));
 */
export const fetchUserFavorites = async (): Promise<UserFavorite[]> => {
  const response = await http.get('/api/user/favorites');
  return response.data || [];
};

/**
 * 添加收藏
 *
 * 添加一个新的收藏项到用户的收藏列表。
 *
 * @async
 * @function addFavorite
 * @param {Omit<UserFavorite, 'id' | 'createdAt'>} data - 收藏项数据（不包含id和createdAt）
 * @returns {Promise<UserFavorite>} 返回创建的收藏项
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 未授权
 * @throws {Error} 409 - 收藏项已存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * const favorite = await addFavorite({
 *   type: 'stock',
 *   name: '平安银行',
 *   code: '000001',
 *   url: '/stock/000001'
 * });
 */
export const addFavorite = async (data: Omit<UserFavorite, 'id' | 'createdAt'>): Promise<UserFavorite> => {
  const response = await http.post('/api/user/favorites', data);
  return response;
};

/**
 * 删除收藏
 *
 * 根据收藏ID删除指定的收藏项。
 *
 * @async
 * @function removeFavorite
 * @param {string} id - 收藏项ID
 * @returns {Promise<void>} 无返回值
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 404 - 收藏项不存在
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * await removeFavorite('123');
 */
export const removeFavorite = async (id: string): Promise<void> => {
  await http.delete(`/api/user/favorites/${id}`);
};
