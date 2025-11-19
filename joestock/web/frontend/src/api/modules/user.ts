import http from '../http';

/**
 * 用户模块 API
 */

export interface UserProfile {
  id: string;
  username: string;
  email?: string;
  avatar?: string;
  createdAt?: string;
  updatedAt?: string;
}

export interface UserFavorite {
  id: string;
  type: 'stock' | 'data' | 'analysis';
  name: string;
  code?: string;
  url: string;
  createdAt: string;
}

/**
 * 获取用户资料
 */
export const fetchUserProfile = async (): Promise<UserProfile> => {
  const response = await http.get('/api/user/profile');
  return response;
};

/**
 * 更新用户资料
 */
export const updateUserProfile = async (data: Partial<UserProfile>): Promise<UserProfile> => {
  const response = await http.put('/api/user/profile', data);
  return response;
};

/**
 * 获取用户收藏列表
 */
export const fetchUserFavorites = async (): Promise<UserFavorite[]> => {
  const response = await http.get('/api/user/favorites');
  return response.data || [];
};

/**
 * 添加收藏
 */
export const addFavorite = async (data: Omit<UserFavorite, 'id' | 'createdAt'>): Promise<UserFavorite> => {
  const response = await http.post('/api/user/favorites', data);
  return response;
};

/**
 * 删除收藏
 */
export const removeFavorite = async (id: string): Promise<void> => {
  await http.delete(`/api/user/favorites/${id}`);
};

