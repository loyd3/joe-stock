import http from '../http';

/**
 * 权限管理模块 API
 *
 * 本模块提供用户权限相关的API接口，包括：
 * - 获取用户权限列表
 * - 检查特定权限
 *
 * 使用示例：
 * ```typescript
 * import { getUserPermissions, checkPermission } from '@/api/modules/permission';
 *
 * // 获取用户权限
 * const permissions = await getUserPermissions();
 *
 * // 检查权限
 * const hasPermission = await checkPermission({ permission: 'stock:analysis' });
 * ```
 */

/**
 * 权限响应接口
 *
 * @interface PermissionResponse
 *
 * @property {string[]} permissions - 用户权限列表
 * @property {boolean} is_admin - 是否为管理员
 *
 * @example
 * ```typescript
 * const response: PermissionResponse = {
 *   permissions: ['stock:view', 'stock:analysis', 'data:export'],
 *   is_admin: false
 * };
 * ```
 */
export interface PermissionResponse {
  permissions: string[];
  is_admin: boolean;
}

/**
 * 检查权限请求参数接口
 *
 * @interface CheckPermissionRequest
 *
 * @property {string} [permission] - 要检查的权限代码
 * @property {boolean} [require_admin] - 是否要求管理员权限
 *
 * @example
 * ```typescript
 * const request: CheckPermissionRequest = {
 *   permission: 'stock:analysis',
 *   require_admin: false
 * };
 * ```
 */
export interface CheckPermissionRequest {
  permission?: string;
  require_admin?: boolean;
}

/**
 * 检查权限响应接口
 *
 * @interface CheckPermissionResponse
 *
 * @property {boolean} has_permission - 是否拥有权限
 *
 * @example
 * ```typescript
 * const response: CheckPermissionResponse = {
 *   has_permission: true
 * };
 * ```
 */
export interface CheckPermissionResponse {
  has_permission: boolean;
}

/**
 * 获取用户权限列表
 *
 * 获取当前登录用户的所有权限列表和管理员状态。
 *
 * @async
 * @function getUserPermissions
 * @returns {Promise<PermissionResponse>} 返回权限列表和管理员状态
 *
 * @throws {Error} 401 - 未授权，用户未登录
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const PermissionGuard = ({ children, requiredPermission }: { children: ReactNode; requiredPermission: string }) => {
 *   const [hasPermission, setHasPermission] = useState(false);
 *
 *   useEffect(() => {
 *     getUserPermissions().then(result => {
 *       setHasPermission(
 *         result.is_admin || result.permissions.includes(requiredPermission)
 *       );
 *     });
 *   }, [requiredPermission]);
 *
 *   return hasPermission ? <>{children}</> : <AccessDenied />;
 * };
 * ```
 */
export const getUserPermissions = async (): Promise<PermissionResponse> => {
  const response = await http.get('/api/permission');
  return response.data;
};

/**
 * 检查用户是否有指定权限
 *
 * 检查当前用户是否拥有特定权限或管理员权限。
 *
 * @async
 * @function checkPermission
 * @param {CheckPermissionRequest} data - 检查参数
 * @returns {Promise<CheckPermissionResponse>} 返回检查结果
 *
 * @throws {Error} 401 - 未授权
 * @throws {Error} 500 - 服务器内部错误
 *
 * @example
 * ```typescript
 * const handleDelete = async () => {
 *   const check = await checkPermission({ permission: 'data:delete' });
 *   if (!check.has_permission) {
 *     message.error('您没有删除权限');
 *     return;
 *   }
 *   // 执行删除操作
 * };
 *
 * // 检查管理员权限
 * const checkAdmin = async () => {
 *   const check = await checkPermission({ require_admin: true });
 *   if (check.has_permission) {
 *     // 显示管理员功能
 *   }
 * };
 * ```
 */
export const checkPermission = async (data: CheckPermissionRequest): Promise<CheckPermissionResponse> => {
  const response = await http.post('/api/permission/check', data);
  return response.data;
};
