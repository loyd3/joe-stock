/**
 * 用户账户管理模块
 *
 * 本模块提供用户账户相关的所有API接口，包括：
 * - 用户认证（登录、注册、登出）
 * - 用户信息管理（获取、更新用户资料）
 * - 密码管理（修改密码）
 * - 账户统计信息
 *
 * 使用示例：
 * ```typescript
 * import { login, getCurrentUser, updateProfile } from '@/api/modules/account';
 *
 * // 用户登录
 * const user = await login({ username: 'admin', password: '123456' });
 *
 * // 获取当前用户信息
 * const currentUser = await getCurrentUser();
 *
 * // 更新用户资料
 * await updateProfile({ nickname: '新昵称', email: 'user@example.com' });
 * ```
 */

import http from '../http';

/**
 * 用户账户信息接口
 *
 * 定义了系统中用户账户的完整数据结构，包含用户的基本信息、状态和管理属性。
 * 该接口用于前后端数据交互时的类型定义。
 *
 * @interface UserAccount
 *
 * @property {number} id - 用户唯一标识符，数据库自增主键
 * @property {string} username - 用户登录名，系统中唯一
 * @property {string} [email] - 用户邮箱地址，可选，用于找回密码和接收通知
 * @property {string} [nickname] - 用户昵称，可选，用于界面显示
 * @property {string} [avatar] - 用户头像URL，可选
 * @property {number} status - 账户状态：0-禁用，1-正常，2-待验证
 * @property {boolean} is_admin - 是否为管理员账户，拥有更高权限
 * @property {string} [last_login_at] - 最后登录时间，ISO 8601格式
 * @property {string} [created_at] - 账户创建时间，ISO 8601格式
 *
 * @example
 * ```typescript
 * const user: UserAccount = {
 *   id: 1,
 *   username: 'admin',
 *   email: 'admin@example.com',
 *   nickname: '管理员',
 *   status: 1,
 *   is_admin: true,
 *   last_login_at: '2024-01-15T10:30:00Z',
 *   created_at: '2024-01-01T00:00:00Z'
 * };
 * ```
 */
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

/**
 * 登录请求参数接口
 *
 * 定义用户登录时所需的参数结构。
 *
 * @interface LoginRequest
 *
 * @property {string} username - 用户名，必填
 * @property {string} password - 密码，必填，前端应进行初步加密或哈希处理
 *
 * @example
 * ```typescript
 * const loginData: LoginRequest = {
 *   username: 'admin',
 *   password: 'hashed_password'
 * };
 * ```
 */
export interface LoginRequest {
  username: string;
  password: string;
}

/**
 * 注册请求参数接口
 *
 * 定义用户注册时所需的参数结构。
 *
 * @interface RegisterRequest
 *
 * @property {string} username - 用户名，必填，3-20个字符，只能包含字母、数字和下划线
 * @property {string} password - 密码，必填，至少6个字符
 * @property {string} [email] - 邮箱，可选，用于账户验证和密码找回
 * @property {string} [nickname] - 昵称，可选，2-20个字符
 *
 * @example
 * ```typescript
 * const registerData: RegisterRequest = {
 *   username: 'newuser',
 *   password: 'secure_password',
 *   email: 'user@example.com',
 *   nickname: '新用户'
 * };
 * ```
 */
export interface RegisterRequest {
  username: string;
  password: string;
  email?: string;
  nickname?: string;
}

/**
 * 更新用户资料请求参数接口
 *
 * 定义更新用户资料时可修改的字段。所有字段都是可选的，
 * 只更新提供的字段，未提供的字段保持不变。
 *
 * @interface UpdateProfileRequest
 *
 * @property {string} [email] - 新邮箱地址
 * @property {string} [nickname] - 新昵称
 * @property {string} [avatar] - 新头像URL，通常由文件上传接口返回
 *
 * @example
 * ```typescript
 * const updateData: UpdateProfileRequest = {
 *   nickname: '新昵称',
 *   email: 'newemail@example.com'
 * };
 * ```
 */
export interface UpdateProfileRequest {
  email?: string;
  nickname?: string;
  avatar?: string;
}

/**
 * 修改密码请求参数接口
 *
 * 定义修改密码时所需的参数结构。需要验证旧密码以确保安全性。
 *
 * @interface ChangePasswordRequest
 *
 * @property {string} old_password - 当前密码，用于身份验证
 * @property {string} new_password - 新密码，至少6个字符，不能与旧密码相同
 *
 * @example
 * ```typescript
 * const passwordData: ChangePasswordRequest = {
 *   old_password: 'current_password',
 *   new_password: 'new_secure_password'
 * };
 * ```
 */
export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}

/**
 * 账户统计信息接口
 *
 * 定义用户账户的统计数据，用于个人中心展示。
 *
 * @interface AccountStats
 *
 * @property {number} favorites_count - 用户收藏的股票数量
 * @property {number} ai_analysis_count - 用户使用AI分析的次数
 * @property {string} [last_login_at] - 最后登录时间
 * @property {string} [created_at] - 账户创建时间
 *
 * @example
 * ```typescript
 * const stats: AccountStats = {
 *   favorites_count: 15,
 *   ai_analysis_count: 42,
 *   last_login_at: '2024-01-15T10:30:00Z',
 *   created_at: '2024-01-01T00:00:00Z'
 * };
 * ```
 */
export interface AccountStats {
  favorites_count: number;
  ai_analysis_count: number;
  last_login_at?: string;
  created_at?: string;
}

/**
 * 获取当前登录用户信息
 *
 * 获取当前已登录用户的详细信息。此接口需要有效的认证令牌（Token），
 * 通常从HTTP请求头中自动携带。
 *
 * @async
 * @function getCurrentUser
 * @returns {Promise<UserAccount>} 返回当前用户的详细信息
 *
 * @throws {Error} 401 - 未授权，用户未登录或Token已过期
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * try {
 *   const user = await getCurrentUser();
 *   console.log(`欢迎回来，${user.nickname || user.username}!`);
 * } catch (error) {
 *   if (error.response?.status === 401) {
 *     // 跳转登录页面
 *     router.push('/login');
 *   }
 * }
 * ```
 */
export const getCurrentUser = async (): Promise<UserAccount> => {
  const response = await http.get('/api/account');
  return response.data;
};

/**
 * 用户注册
 *
 * 创建新用户账户。注册成功后，用户可以使用用户名和密码登录。
 *
 * @async
 * @function register
 * @param {RegisterRequest} data - 注册请求参数
 * @returns {Promise<any>} 返回注册结果，通常包含用户ID或成功消息
 *
 * @throws {Error} 400 - 请求参数错误，如用户名已存在、密码太短等
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * try {
 *   await register({
 *     username: 'newuser',
 *     password: 'secure_password',
 *     email: 'user@example.com',
 *     nickname: '新用户'
 *   });
 *   message.success('注册成功，请登录');
 *   router.push('/login');
 * } catch (error) {
 *   if (error.response?.data?.message?.includes('exists')) {
 *     message.error('用户名已存在');
 *   }
 * }
 * ```
 */
export const register = async (data: RegisterRequest) => {
  const response = await http.post('/api/account', data);
  return response;
};

/**
 * 用户登录
 *
 * 验证用户凭据并返回用户信息。登录成功后，服务器会设置认证Cookie或返回Token，
 * 后续请求会自动携带认证信息。
 *
 * @async
 * @function login
 * @param {LoginRequest} data - 登录请求参数
 * @returns {Promise<UserAccount>} 返回用户账户信息
 *
 * @throws {Error} 400 - 请求参数错误
 * @throws {Error} 401 - 认证失败，用户名或密码错误
 * @throws {Error} 403 - 账户被禁用
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * try {
 *   const user = await login({
 *     username: 'admin',
 *     password: 'password123'
 *   });
 *   message.success(`欢迎回来，${user.nickname || user.username}!`);
 *   router.push('/dashboard');
 * } catch (error) {
 *   if (error.response?.status === 401) {
 *     message.error('用户名或密码错误');
 *   }
 * }
 * ```
 */
export const login = async (data: LoginRequest): Promise<UserAccount> => {
  const response = await http.post('/api/account/login', data);
  return response.data;
};

/**
 * 用户登出
 *
 * 注销当前用户的登录状态，清除服务器端的会话和客户端的认证信息。
 *
 * @async
 * @function logout
 * @returns {Promise<any>} 返回登出结果
 *
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleLogout = async () => {
 *   try {
 *     await logout();
 *     // 清除本地存储的用户信息
 *     localStorage.removeItem('user');
 *     message.success('已安全退出');
 *     router.push('/login');
 *   } catch (error) {
 *     message.error('退出失败，请重试');
 *   }
 * };
 * ```
 */
export const logout = async () => {
  const response = await http.post('/api/account/logout');
  return response;
};

/**
 * 更新用户资料
 *
 * 更新当前登录用户的个人资料信息。只能修改自己的资料，
 * 且某些字段（如用户名）可能不允许修改。
 *
 * @async
 * @function updateProfile
 * @param {UpdateProfileRequest} data - 要更新的资料字段
 * @returns {Promise<any>} 返回更新结果
 *
 * @throws {Error} 400 - 请求参数错误，如邮箱格式不正确
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleUpdateProfile = async (values: UpdateProfileRequest) => {
 *   try {
 *     await updateProfile(values);
 *     message.success('资料更新成功');
 *     // 刷新用户信息
 *     const user = await getCurrentUser();
 *     userStore.setUser(user);
 *   } catch (error) {
 *     message.error('更新失败，请重试');
 *   }
 * };
 * ```
 */
export const updateProfile = async (data: UpdateProfileRequest) => {
  const response = await http.put('/api/account', data);
  return response;
};

/**
 * 修改密码
 *
 * 修改当前登录用户的密码。需要提供旧密码进行身份验证，
 * 新密码不能与旧密码相同。
 *
 * @async
 * @function changePassword
 * @param {ChangePasswordRequest} data - 密码修改参数
 * @returns {Promise<any>} 返回修改结果
 *
 * @throws {Error} 400 - 请求参数错误，如旧密码不正确、新密码太简单
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleChangePassword = async (values: ChangePasswordRequest) => {
 *   try {
 *     await changePassword(values);
 *     message.success('密码修改成功，请重新登录');
 *     // 修改密码后通常需要重新登录
 *     await logout();
 *     router.push('/login');
 *   } catch (error) {
 *     if (error.response?.data?.message?.includes('old password')) {
 *       message.error('旧密码不正确');
 *     } else {
 *       message.error('密码修改失败');
 *     }
 *   }
 * };
 * ```
 */
export const changePassword = async (data: ChangePasswordRequest) => {
  const response = await http.post('/api/account/change-password', data);
  return response;
};

/**
 * 获取账户统计信息
 *
 * 获取当前用户的统计数据，包括收藏数量、AI分析使用次数等。
 * 用于个人中心的数据展示。
 *
 * @async
 * @function getAccountStats
 * @returns {Promise<AccountStats>} 返回账户统计信息
 *
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const UserDashboard = () => {
 *   const [stats, setStats] = useState<AccountStats | null>(null);
 *
 *   useEffect(() => {
 *     const fetchStats = async () => {
 *       try {
 *         const data = await getAccountStats();
 *         setStats(data);
 *       } catch (error) {
 *         console.error('获取统计数据失败:', error);
 *       }
 *     };
 *     fetchStats();
 *   }, []);
 *
 *   return (
 *     <div>
 *       <p>收藏股票: {stats?.favorites_count || 0}</p>
 *       <p>AI分析次数: {stats?.ai_analysis_count || 0}</p>
 *     </div>
 *   );
 * };
 * ```
 */
export const getAccountStats = async (): Promise<AccountStats> => {
  const response = await http.get('/api/account/stats');
  return response.data;
};
