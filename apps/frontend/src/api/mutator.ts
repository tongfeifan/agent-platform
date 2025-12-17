import axios, { AxiosError, type AxiosRequestConfig } from 'axios';
import { tokenStorage } from '../utils/storage';

// 创建 axios 实例
// baseURL 设置为空字符串，因为生成的 API 代码已经包含了 /api 前缀
// 如果需要自定义，可以通过环境变量 VITE_API_BASE_URL 设置
const axiosInstance = axios.create({
  baseURL: (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || '',
});

// 请求拦截器：自动添加 Token
axiosInstance.interceptors.request.use(
  (config: AxiosRequestConfig) => {
    const token = tokenStorage.get();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器：处理 401 错误
axiosInstance.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      // 清除 Token
      tokenStorage.remove();
      // 跳转到登录页（如果不在登录页）
      if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const customInstance = <T>(
  config: AxiosRequestConfig,
  options?: AxiosRequestConfig,
): Promise<T> => {
  const source = axios.CancelToken.source();
  const promise = axiosInstance({
    ...config,
    ...options,
    cancelToken: source.token,
  }).then(({ data }) => data);

  // @ts-expect-error - Adding cancel method to promise for React Query cancellation
  promise.cancel = () => {
    source.cancel('Query was cancelled');
  };

  return promise;
};

export default customInstance;

// 错误处理类型
export type ErrorType<Error> = AxiosError<Error>;

