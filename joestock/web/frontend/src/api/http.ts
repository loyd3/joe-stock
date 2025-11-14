import axios from 'axios';

const http = axios.create({
  baseURL: '/joestock',
  timeout: 15000
});

http.interceptors.response.use(
  response => response.data,
  error => {
    console.error('API Error:', error);
    throw error;
  }
);

export default http;

