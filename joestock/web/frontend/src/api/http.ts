import axios from 'axios';

const http = axios.create({
  baseURL: '/joestock',
  timeout: 60000 // 增加到 60 秒，因为指标计算可能需要较长时间
});

http.interceptors.response.use(
  response => response.data,
  error => {
    console.error('API Error:', error);
    throw error;
  }
);

export default http;

