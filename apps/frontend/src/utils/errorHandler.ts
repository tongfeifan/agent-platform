import type { AxiosError } from 'axios';
import { message } from 'antd';

/**
 * API 错误响应结构
 */
export interface ApiErrorResponse {
  detail?: string | string[];
  message?: string;
}

/**
 * 统一的错误类型
 */
export interface AppError {
  message: string;
  status?: number;
  code?: string;
}

/**
 * 从 Axios 错误中提取错误信息
 */
export const extractErrorMessage = (error: unknown): string => {
  if (error && typeof error === 'object') {
    const axiosError = error as AxiosError<ApiErrorResponse>;
    if (axiosError.response) {
      const detail = axiosError.response.data?.detail;
      if (typeof detail === 'string') {
        return detail;
      }
      if (Array.isArray(detail)) {
        return detail.join(', ');
      }
      return axiosError.response.data?.message || '请求失败';
    }
    if (axiosError.message) {
      return axiosError.message;
    }
  }
  return '未知错误';
};

/**
 * 检查是否为权限错误
 */
export const isPermissionError = (error: unknown): boolean => {
  if (error && typeof error === 'object') {
    const axiosError = error as AxiosError;
    return axiosError.response?.status === 403;
  }
  return false;
};

/**
 * 检查是否为认证错误
 */
export const isAuthError = (error: unknown): boolean => {
  if (error && typeof error === 'object') {
    const axiosError = error as AxiosError;
    return axiosError.response?.status === 401;
  }
  return false;
};

/**
 * 统一处理错误并显示消息
 */
export const handleError = (
  error: unknown,
  defaultMessage: string = '操作失败'
): void => {
  if (isPermissionError(error)) {
    message.error('您没有权限执行此操作');
    return;
  }

  const errorMessage = extractErrorMessage(error);
  message.error(errorMessage || defaultMessage);
};

/**
 * 创建 mutation 错误处理函数
 */
export const createMutationErrorHandler = (defaultMessage: string) => {
  return (error: unknown) => {
    handleError(error, defaultMessage);
  };
};

