import http from '../http';

export interface UserAccount {
  id: number;
  username: string;
  email?: string;
  nickname?: string;
  avatar?: string;
  status: number;
  is_admin: boolean;
  last_login_at?: string;
  created_at?: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  password: string;
  email?: string;
  nickname?: string;
}

export interface UpdateProfileRequest {
  email?: string;
  nickname?: string;
  avatar?: string;
}

export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}

export interface AccountStats {
  favorites_count: number;
  ai_analysis_count: number;
  last_login_at?: string;
  created_at?: string;
}

/**
 * 获取当前登录用户信息
 */
export const getCurrentUser = async (): Promise<UserAccount> => {
  const response = await http.get('/api/account');
  return response.data;
};

/**
 * 用户注册
 */
export const register = async (data: RegisterRequest) => {
  const response = await http.post('/api/account', data);
  return response;
};

/**
 * 用户登录
 */
export const login = async (data: LoginRequest): Promise<UserAccount> => {
  const response = await http.post('/api/account/login', data);
  return response.data;
};

/**
 * 用户登出
 */
export const logout = async () => {
  const response = await http.post('/api/account/logout');
  return response;
};

/**
 * 更新用户资料
 */
export const updateProfile = async (data: UpdateProfileRequest) => {
  const response = await http.put('/api/account', data);
  return response;
};

/**
 * 修改密码
 */
export const changePassword = async (data: ChangePasswordRequest) => {
  const response = await http.post('/api/account/change-password', data);
  return response;
};

/**
 * 获取账户统计信息
 */
export const getAccountStats = async (): Promise<AccountStats> => {
  const response = await http.get('/api/account/stats');
  return response.data;
};

