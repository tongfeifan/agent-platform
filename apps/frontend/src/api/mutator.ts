import axios, { AxiosError } from 'axios';
import type { AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';
import { tokenStorage } from '../utils/storage';
import { isAuthError } from '../utils/errorHandler';

// 创建 axios 实例
// baseURL 设置为空字符串，因为生成的 API 代码已经包含了 /api 前缀
// 如果需要自定义，可以通过环境变量 VITE_API_BASE_URL 设置
const axiosInstance = axios.create({
  baseURL: (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || '',
});

// 请求拦截器：自动添加 Token
axiosInstance.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = tokenStorage.get();
    if (token) {
      // Axios v1 中 headers 可能是 AxiosHeaders，优先使用 set
      const headersAny = config.headers as any;
      if (headersAny && typeof headersAny.set === 'function') {
        headersAny.set('Authorization', `Bearer ${token}`);
      } else {
        config.headers = config.headers ?? ({} as any);
        (config.headers as any).Authorization = `Bearer ${token}`;
      }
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
    if (isAuthError(error)) {
      // 清除 Token
      tokenStorage.remove();
      // 跳转到登录页（如果不在登录页）
      // 注意：在 axios 拦截器中无法使用 React Router，所以使用 window.location
      // 这是合理的，因为 401 错误通常需要完全重新加载应用状态
      const currentPath = window.location.pathname;
      if (currentPath !== '/login' && currentPath !== '/register') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// 扩展 Promise 类型以支持 cancel 方法
interface CancellablePromise<T> extends Promise<T> {
  cancel?: () => void;
}

export const customInstance = <T>(
  config: AxiosRequestConfig,
  options?: AxiosRequestConfig,
): CancellablePromise<T> => {
  const source = axios.CancelToken.source();
  const promise = axiosInstance({
    ...config,
    ...options,
    cancelToken: source.token,
  }).then(({ data }) => data) as CancellablePromise<T>;

  promise.cancel = () => {
    source.cancel('Query was cancelled');
  };

  return promise;
};

export default customInstance;

// 错误处理类型
export type ErrorType<Error> = AxiosError<Error>;

