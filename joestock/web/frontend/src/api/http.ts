import axios from 'axios';
import { ElMessage } from 'element-plus';
import router from '@/router';

const http = axios.create({
  baseURL: '/joestock',
  timeout: 60000 // 增加到 60 秒，因为指标计算可能需要较长时间
});

// 为 AI 分析创建专用的 HTTP 客户端，使用更长的超时时间（30 分钟）
export const aiAnalysisHttp = axios.create({
  baseURL: '/joestock',
  timeout: 1800000 // 30 分钟（1800 秒），AI 分析可能需要较长时间
});

// 为 Chatbot 创建专用的 HTTP 客户端，使用较长的超时时间（5 分钟）
// 因为网络搜索和 LLM 响应可能需要较长时间
export const chatbotHttp = axios.create({
  baseURL: '/joestock',
  timeout: 300000 // 5 分钟（300 秒），网络搜索 + LLM 响应可能需要较长时间
});

// 请求拦截器 - 添加token和缓存控制
const requestInterceptor = (config: any) => {
  // 从cookie获取token
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [name, value] = cookie.trim().split('=');
    if (name === 'session_token') {
      const token = decodeURIComponent(value);
      // 将token添加到请求头（如果需要）
      // config.headers.Authorization = `Bearer ${token}`;
      // 或者通过cookie自动发送（默认行为）
      break;
    }
  }
  
  // 为 API 请求添加缓存控制头，防止浏览器缓存
  if (config.url && (config.url.includes('/api/') || config.url.includes('/joestock/api/'))) {
    config.headers = config.headers || {};
    config.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate';
    config.headers['Pragma'] = 'no-cache';
    config.headers['Expires'] = '0';
    // 添加时间戳防止缓存
    if (config.params) {
      config.params._t = Date.now();
    } else {
      config.params = { _t: Date.now() };
    }
  }
  
  return config;
};

// 通用响应拦截器：直接返回请求得到的 response.data，不做额外处理
const responseInterceptor = (response: any) => response.data;

// 通用错误拦截器
const errorInterceptor = async (error: any) => {
  console.error('API Error:', error);
  
  // 处理401未授权错误（token失效）
  // 注意：只有在明确是 401 错误时才处理，避免误判
  if (error.response?.status === 401) {
    // 检查是否是获取当前用户信息的请求
    // 如果是其他请求返回 401，可能是权限问题，不应该清除登录状态
    const isGetCurrentUserRequest = error.config?.url?.includes('/api/account') && 
                                     error.config?.method === 'get';
    
    if (isGetCurrentUserRequest) {
      // 清除用户状态
      const { useUserStore } = await import('@/stores/user');
      const userStore = useUserStore();
      
      // 先清除用户状态
      await userStore.logout();
      
      // 如果不在登录页面，强制跳转到登录页
      if (router.currentRoute.value.path !== '/login') {
        ElMessage.warning('登录已过期，请重新登录');
        // 使用 replace 避免在历史记录中留下记录
        router.replace({
          path: '/login',
          query: { redirect: router.currentRoute.value.fullPath }
        });
      }
    } else {
      // 其他请求的 401 错误，可能是权限问题，只显示提示
      ElMessage.warning('您没有权限执行此操作');
    }
  }
  
  // 如果响应中有数据，尝试提取错误信息
  if (error.response && error.response.data) {
    const errorData = error.response.data;
    // 如果后端返回了格式化的错误信息，使用它
    if (typeof errorData === 'object' && errorData.message) {
      error.message = errorData.message;
      error.response.data = errorData; // 确保前端可以访问完整的错误数据
    } else if (typeof errorData === 'string') {
      error.message = errorData;
    }
  }
  throw error;
};

// 添加请求拦截器
http.interceptors.request.use(requestInterceptor, (error) => Promise.reject(error));
aiAnalysisHttp.interceptors.request.use(requestInterceptor, (error) => Promise.reject(error));
chatbotHttp.interceptors.request.use(requestInterceptor, (error) => Promise.reject(error));

// 添加响应拦截器
http.interceptors.response.use(responseInterceptor, errorInterceptor);
aiAnalysisHttp.interceptors.response.use(responseInterceptor, errorInterceptor);
chatbotHttp.interceptors.response.use(responseInterceptor, errorInterceptor);

export default http;

