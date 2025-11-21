import http from '../http';

export interface PermissionResponse {
  permissions: string[];
  is_admin: boolean;
}

export interface CheckPermissionRequest {
  permission?: string;
  require_admin?: boolean;
}

export interface CheckPermissionResponse {
  has_permission: boolean;
}

/**
 * 获取用户权限列表
 */
export const getUserPermissions = async (): Promise<PermissionResponse> => {
  const response = await http.get('/api/permission');
  return response.data;
};

/**
 * 检查用户是否有指定权限
 */
export const checkPermission = async (data: CheckPermissionRequest): Promise<CheckPermissionResponse> => {
  const response = await http.post('/api/permission/check', data);
  return response.data;
};

