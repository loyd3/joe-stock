import { defineStore } from 'pinia';
import { getCurrentUser, logout, type UserAccount } from '@/api/modules/account';
import { getUserPermissions } from '@/api/modules/permission';
import router from '@/router';

/**
 * 用户状态接口
 * 定义用户模块的状态结构
 */
export interface UserState {
  /** 当前用户信息 */
  user: UserAccount | null;
  /** 是否已认证（登录状态） */
  isAuthenticated: boolean;
  /** 认证令牌 */
  token: string | null;
  /** 用户权限列表 */
  permissions: string[];
  /** 是否正在加载中 */
  loading: boolean;
  /** 是否已完成初始化（完成首次 token 校验） */
  initialized: boolean;
}

/**
 * 用户状态管理 Store
 *
 * 功能说明：
 * 本 Store 用于管理用户认证状态、用户信息和权限。
 * 使用 Pinia 实现全局状态管理，支持持久化存储（通过 Cookie）。
 *
 * 核心功能：
 * 1. 用户认证状态管理：登录、登出、Token 管理
 * 2. 用户信息管理：获取和存储当前用户信息
 * 3. 权限管理：加载和检查用户权限
 * 4. Cookie 操作：Token 的存储、读取和清除
 *
 * 状态说明：
 * - user: 当前登录用户的详细信息
 * - isAuthenticated: 用户是否已通过认证
 * - token: 用户的认证令牌（从 Cookie 同步）
 * - permissions: 用户的权限列表
 * - loading: 是否正在加载用户信息
 * - initialized: 是否已完成首次初始化（用于避免重复加载）
 *
 * Getters 说明：
 * - isAdmin: 判断当前用户是否为管理员
 * - hasPermission: 检查用户是否拥有指定权限
 * - canViewConfig: 检查用户是否有配置查看权限
 * - canTrade: 检查用户是否有交易执行权限
 *
 * Actions 说明：
 * - loadUser: 加载当前用户信息（从后端 API）
 * - setUser: 设置用户信息（登录成功后调用）
 * - logout: 用户登出
 * - loadPermissions: 加载用户权限列表
 * - getTokenFromCookie: 从 Cookie 读取 Token
 * - setTokenToCookie: 将 Token 写入 Cookie
 * - clearTokenFromCookie: 清除 Cookie 中的 Token
 * - checkAuth: 检查当前认证状态
 */
export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    user: null,
    isAuthenticated: false,
    token: null,
    permissions: [],
    loading: false,
    initialized: false
  }),

  getters: {
    /**
     * 是否为管理员
     * @param state - 当前状态
     * @returns 是否为管理员
     */
    isAdmin: (state): boolean => {
      return state.user?.is_admin || false;
    },

    /**
     * 检查权限
     * @param state - 当前状态
     * @returns 权限检查函数
     */
    hasPermission: (state) => {
      return (permission: string): boolean => {
        // 管理员拥有所有权限
        if (state.user?.is_admin) return true;
        return state.permissions.includes(permission);
      };
    },

    /**
     * 是否有配置查看权限
     * @param state - 当前状态
     * @returns 是否有权限
     */
    canViewConfig: (state): boolean => {
      if (state.user?.is_admin) return true;
      return state.permissions.includes('config:view');
    },

    /**
     * 是否有交易执行权限
     * @param state - 当前状态
     * @returns 是否有权限
     */
    canTrade: (state): boolean => {
      if (state.user?.is_admin) return true;
      return state.permissions.includes('trade:execute');
    }
  },

  actions: {
    /**
     * 加载当前用户信息
     *
     * 实现逻辑：
     * 1. 检查是否正在加载，避免重复请求
     * 2. 检查是否已初始化，避免重复加载
     * 3. 从 Cookie 获取 Token
     * 4. 调用后端 API 获取用户信息
     * 5. 加载用户权限
     * 6. 错误处理（401 错误时清除登录状态）
     *
     * @async
     */
    async loadUser() {
      // 如果正在加载，避免重复请求
      if (this.loading) {
        // 等待当前加载完成
        let waitCount = 0;
        while (this.loading && waitCount < 50) {
          await new Promise(resolve => setTimeout(resolve, 100));
          waitCount++;
        }
        return;
      }

      // 如果已经初始化且有用户信息，不需要重新加载
      if (this.initialized && this.user) {
        return;
      }

      this.loading = true;
      try {
        const token = this.getTokenFromCookie();
        if (!token) {
          this.user = null;
          this.isAuthenticated = false;
          this.permissions = [];
          this.initialized = true;
          return;
        }

        this.token = token;
        const user = await getCurrentUser();
        this.user = user;
        this.isAuthenticated = true;
        await this.loadPermissions();
      } catch (error: any) {
        // 只有在明确是 401 错误时才清除登录状态
        // 其他错误（如网络错误）不应该清除已存在的登录状态
        if (error.response?.status === 401) {
          // Token 无效，清除状态
          this.user = null;
          this.isAuthenticated = false;
          this.permissions = [];
          this.token = null;
          this.clearTokenFromCookie();
          // 只有在当前不在登录页面时才跳转
          if (router.currentRoute.value.path !== '/login') {
            router.replace('/login');
          }
        } else {
          // 其他错误（如网络错误），如果之前有用户信息，保留它
          // 如果没有用户信息，才清除状态
          if (!this.user) {
            this.user = null;
            this.isAuthenticated = false;
            this.permissions = [];
          }
        }
      } finally {
        this.loading = false;
        this.initialized = true;
      }
    },

    /**
     * 设置用户信息
     * 登录成功后调用，更新用户状态和 Token
     *
     * @param user - 用户信息
     * @param token - 认证令牌
     * @async
     */
    async setUser(user: UserAccount, token: string) {
      this.user = user;
      this.token = token;
      this.isAuthenticated = true;
      this.setTokenToCookie(token);
      await this.loadPermissions();
    },

    /**
     * 用户登出
     *
     * 实现逻辑：
     * 1. 调用后端登出 API
     * 2. 清除本地用户状态
     * 3. 清除 Cookie 中的 Token
     *
     * @async
     */
    async logout() {
      try {
        if (this.token) {
          await logout();
        }
      } catch (error) {
        console.error('登出失败:', error);
      } finally {
        this.user = null;
        this.token = null;
        this.isAuthenticated = false;
        this.permissions = [];
        this.initialized = true; // 登出后也标记为已初始化
        this.clearTokenFromCookie();
      }
    },

    /**
     * 加载用户权限
     *
     * 实现逻辑：
     * 1. 从后端 API 加载权限列表
     * 2. 如果 API 失败（401），执行登出
     * 3. 如果 API 失败（其他错误），使用默认权限
     *
     * @async
     */
    async loadPermissions() {
      try {
        if (!this.user) {
          this.permissions = [];
          return;
        }

        // 从后端API加载权限
        const response = await getUserPermissions();
        this.permissions = response.permissions || [];
      } catch (error: any) {
        console.error('加载权限失败:', error);

        // 如果权限加载返回 401，说明 token 失效，需要退出登录
        if (error.response?.status === 401) {
          await this.logout();
          if (router.currentRoute.value.path !== '/login') {
            router.replace('/login');
          }
          return;
        }

        // 如果API失败，使用默认权限
        if (this.user?.is_admin) {
          this.permissions = [
            'config:view',
            'config:edit',
            'trade:execute',
            'trade:view',
            'data:view',
            'data:edit',
            'user:manage'
          ];
        } else {
          this.permissions = [
            'config:view',
            'trade:view',
            'data:view'
          ];
        }
      }
    },

    /**
     * 从 Cookie 读取 Token
     * @returns Token 字符串或 null
     */
    getTokenFromCookie(): string | null {
      const cookies = document.cookie.split(';');
      for (const cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'session_token') {
          return decodeURIComponent(value);
        }
      }
      return null;
    },

    /**
     * 将 Token 写入 Cookie
     * 设置 7 天有效期
     * @param token - 认证令牌
     */
    setTokenToCookie(token: string) {
      const expires = new Date();
      expires.setTime(expires.getTime() + 7 * 24 * 60 * 60 * 1000); // 7天
      document.cookie = `session_token=${encodeURIComponent(token)}; expires=${expires.toUTCString()}; path=/; SameSite=Lax`;
    },

    /**
     * 清除 Cookie 中的 Token
     */
    clearTokenFromCookie() {
      document.cookie = 'session_token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;';
    },

    /**
     * 检查当前认证状态
     * @returns 是否已认证
     */
    checkAuth(): boolean {
      const token = this.getTokenFromCookie();
      if (token && this.user) {
        this.token = token;
        this.isAuthenticated = true;
        return true;
      }
      return false;
    }
  }
});
