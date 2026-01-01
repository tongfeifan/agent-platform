import type { AxiosError } from 'axios';
import { message } from 'antd';
import * as Sentry from '@sentry/react';

/**
 * API 错误响应结构
 */
export interface ApiErrorResponse {
  detail?: string | string[];
  message?: string;
}

type ErrorContext = {
  feature?: string;
  action?: string;
  extras?: Record<string, unknown>;
};

/**
 * 统一的错误类型
 */
export interface AppError {
  message: string;
  status?: number;
  code?: string;
}

const asRecord = (value: unknown): Record<string, unknown> | null => {
  if (value && typeof value === 'object') return value as Record<string, unknown>;
  return null;
};

/**
 * 从 Axios 错误中提取错误信息
 */
export const extractErrorMessage = (error: unknown): string => {
  // Common JS errors / SDK errors
  if (typeof error === 'string' && error.trim()) return error;

  if (error instanceof Error) {
    if (typeof error.message === 'string' && error.message.trim()) return error.message;
  }

  const obj = asRecord(error);
  if (obj) {
    const msg = obj.message;
    if (typeof msg === 'string' && msg.trim()) return msg;

    // CloudBase / Tencent style fields
    const errMsg = obj.errMsg ?? obj.errmsg;
    if (typeof errMsg === 'string' && errMsg.trim()) return errMsg;

    const errorMessage = obj.errorMessage ?? obj.error_message;
    if (typeof errorMessage === 'string' && errorMessage.trim()) return errorMessage;
  }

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

const reportErrorToSentry = (error: unknown, defaultMessage: string, context?: ErrorContext) => {
  try {
    Sentry.withScope((scope) => {
      scope.setLevel('error');
      scope.setTag('error_source', 'ui_toast');
      if (context?.feature) scope.setTag('feature', context.feature);
      if (context?.action) scope.setTag('action', context.action);
      if (context?.extras) scope.setExtras(context.extras);
      scope.setExtra('default_message', defaultMessage);
      scope.setExtra('extracted_message', extractErrorMessage(error));
      scope.setExtra('is_auth_error', isAuthError(error));
      scope.setExtra('is_permission_error', isPermissionError(error));
      Sentry.captureException(error instanceof Error ? error : new Error(extractErrorMessage(error)));
    });
  } catch {
    // Never block UI error handling on telemetry.
  }
};

/**
 * 统一处理错误并显示消息
 */
export const handleError = (
  error: unknown,
  defaultMessage: string = '操作失败',
  context?: ErrorContext
): void => {
  reportErrorToSentry(error, defaultMessage, context);

  if (isPermissionError(error)) {
    message.error('您没有权限执行此操作');
    return;
  }

  const errorMessage = extractErrorMessage(error);
  const displayMessage =
    errorMessage && errorMessage !== '未知错误' ? errorMessage : defaultMessage;
  message.error(displayMessage);
};

/**
 * 创建 mutation 错误处理函数
 */
export const createMutationErrorHandler = (defaultMessage: string) => {
  return (error: unknown) => {
    handleError(error, defaultMessage);
  };
};
