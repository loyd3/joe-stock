import { defineStore } from 'pinia';
import { getCurrentUser, logout, type UserAccount } from '@/api/modules/account';
import { getUserPermissions } from '@/api/modules/permission';
import router from '@/router';

export interface UserState {
  user: UserAccount | null;
  isAuthenticated: boolean;
  token: string | null;
  permissions: string[];
  loading: boolean;
  initialized: boolean; // 是否已初始化（完成首次 token 校验）
}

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
    isAdmin: (state): boolean => {
      return state.user?.is_admin || false;
    },
    
    hasPermission: (state) => {
      return (permission: string): boolean => {
        if (state.user?.is_admin) return true;
        return state.permissions.includes(permission);
      };
    },
    
    canViewConfig: (state): boolean => {
      if (state.user?.is_admin) return true;
      return state.permissions.includes('config:view');
    },
    
    canTrade: (state): boolean => {
      if (state.user?.is_admin) return true;
      return state.permissions.includes('trade:execute');
    }
  },

  actions: {
    async loadUser() {
      // 如果正在加载，避免重复请求
      if (this.loading) {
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
        if (error.response?.status === 401) {
          // Token 无效，清除状态并跳转到登录页
          await this.logout();
          // 如果不在登录页面，跳转到登录页
          if (router.currentRoute.value.path !== '/login') {
            router.replace('/login');
          }
        } else {
          // 其他错误，也清除状态
          this.user = null;
          this.isAuthenticated = false;
          this.permissions = [];
        }
      } finally {
        this.loading = false;
        this.initialized = true;
      }
    },

    async setUser(user: UserAccount, token: string) {
      this.user = user;
      this.token = token;
      this.isAuthenticated = true;
      this.setTokenToCookie(token);
      await this.loadPermissions();
    },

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

    getTokenFromCookie(): string | null {
      const cookies = document.cookie.split(';');
      for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'session_token') {
          return decodeURIComponent(value);
        }
      }
      return null;
    },

    setTokenToCookie(token: string) {
      const expires = new Date();
      expires.setTime(expires.getTime() + 7 * 24 * 60 * 60 * 1000); // 7天
      document.cookie = `session_token=${encodeURIComponent(token)}; expires=${expires.toUTCString()}; path=/; SameSite=Lax`;
    },

    clearTokenFromCookie() {
      document.cookie = 'session_token=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;';
    },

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

