import axios, { AxiosError } from 'axios';
import type { AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';
import { tokenStorage } from '../utils/storage';
import { isAuthError } from '../utils/errorHandler';
import { auth } from '../utils/cloudbase';

let refreshInFlight: Promise<string | null> | null = null;

const refreshAccessToken = async (): Promise<string | null> => {
  if (!refreshInFlight) {
    refreshInFlight = auth
      .getAccessToken()
      .then(({ accessToken }: { accessToken?: string }) => accessToken || null)
      .catch(() => null)
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
};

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
  async (error: AxiosError) => {
    if (!isAuthError(error)) {
      return Promise.reject(error);
    }

    const originalRequest = (error.config || {}) as any;
    if (originalRequest._retry) {
      tokenStorage.remove();
      const currentPath = window.location.pathname;
      if (currentPath !== '/login') {
        const redirect = encodeURIComponent(
          window.location.pathname + window.location.search + window.location.hash
        );
        window.location.href = `/login?redirect=${redirect}`;
      }
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    const refreshedToken = await refreshAccessToken();
    if (refreshedToken) {
      tokenStorage.set(refreshedToken);
      return axiosInstance(originalRequest);
    }

    // Refresh failed: force re-login
    tokenStorage.remove();
    const currentPath = window.location.pathname;
    if (currentPath !== '/login') {
      const redirect = encodeURIComponent(
        window.location.pathname + window.location.search + window.location.hash
      );
      window.location.href = `/login?redirect=${redirect}`;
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
