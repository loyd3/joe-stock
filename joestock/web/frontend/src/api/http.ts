import axios from 'axios';

const http = axios.create({
  baseURL: '/joestock',
  timeout: 60000 // 增加到 60 秒，因为指标计算可能需要较长时间
});

// 为 AI 分析创建专用的 HTTP 客户端，使用更长的超时时间（10 分钟）
export const aiAnalysisHttp = axios.create({
  baseURL: '/joestock',
  timeout: 600000 // 10 分钟（600 秒），AI 分析可能需要较长时间
});

// 通用响应拦截器
const responseInterceptor = (response: any) => response.data;

// 通用错误拦截器
const errorInterceptor = (error: any) => {
  console.error('API Error:', error);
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

http.interceptors.response.use(responseInterceptor, errorInterceptor);
aiAnalysisHttp.interceptors.response.use(responseInterceptor, errorInterceptor);

export default http;

