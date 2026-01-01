import axios, { AxiosError } from 'axios';
import type { AxiosHeaders, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';
import * as Sentry from '@sentry/react';
import { tokenStorage } from '../utils/storage';
import { isAuthError } from '../utils/errorHandler';
import { clearAuthAndRedirectToLogin, refreshAccessToken } from '../utils/authClient';

const TRACE_HEADER = 'X-Trace-Id';

type TraceableAxiosRequestConfig = InternalAxiosRequestConfig & {
  _traceId?: string;
  _retry?: boolean;
};

const generateTraceId = () => {
  const uuid = globalThis.crypto?.randomUUID?.();
  if (uuid) return uuid;
  return `${Date.now().toString(16)}-${Math.random().toString(16).slice(2)}`;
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
    const traceableConfig = config as TraceableAxiosRequestConfig;
    const traceId = traceableConfig._traceId || generateTraceId();
    traceableConfig._traceId = traceId;
    traceableConfig.headers.set(TRACE_HEADER, traceId);

    const token = tokenStorage.get();
    if (token) {
      traceableConfig.headers.set('Authorization', `Bearer ${token}`);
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
    const isCanceled = axios.isCancel(error);
    if (!isCanceled && !isAuthError(error)) {
      Sentry.withScope((scope) => {
        scope.setLevel('error');
        scope.setTag('error_boundary', 'axios');

        const cfg = (error.config || {}) as TraceableAxiosRequestConfig;
        scope.setExtra('method', cfg.method);
        scope.setExtra('url', cfg.baseURL ? `${cfg.baseURL}${cfg.url || ''}` : cfg.url);
        scope.setExtra('status', error.response?.status);

        const requestTraceId = cfg._traceId;
        const responseHeaders = error.response?.headers;
        const responseTraceId =
          responseHeaders && typeof (responseHeaders as AxiosHeaders).get === 'function'
            ? (responseHeaders as AxiosHeaders).get(TRACE_HEADER)
            : undefined;
        scope.setExtra('request_trace_id', requestTraceId);
        scope.setExtra('response_trace_id', responseTraceId);

        Sentry.captureException(error);
      });
    }

    if (!isAuthError(error)) {
      return Promise.reject(error);
    }

    const originalRequest = (error.config || {}) as TraceableAxiosRequestConfig;
    if (originalRequest._retry) {
      clearAuthAndRedirectToLogin();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    const refreshedToken = await refreshAccessToken();
    if (refreshedToken) {
      return axiosInstance(originalRequest);
    }

    // Refresh failed: force re-login
    clearAuthAndRedirectToLogin();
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
