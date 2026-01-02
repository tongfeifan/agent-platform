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

const looksLikeAxiosError = (value: unknown): value is AxiosError => {
  const obj = asRecord(value);
  if (!obj) return false;
  if (obj.isAxiosError === true) return true;
  if (typeof obj.name === 'string' && obj.name.toLowerCase().includes('axios')) return true;
  return false;
};

const redact = (value: unknown, seen: WeakSet<object> = new WeakSet()): unknown => {
  const MAX_STRING = 500;
  const redactKey = (key: string) =>
    /(authorization|token|password|secret|verification_code|verification_token|phone|mobile|username|name)/i.test(
      key
    );

  if (typeof value === 'string') {
    const trimmed = value.length > MAX_STRING ? `${value.slice(0, MAX_STRING)}…` : value;
    return trimmed;
  }

  if (!value || typeof value !== 'object') return value;

  if (seen.has(value as object)) return '[Circular]';
  seen.add(value as object);

  if (Array.isArray(value)) return value.slice(0, 20).map((item) => redact(item, seen));

  const obj = value as Record<string, unknown>;
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (redactKey(k)) {
      out[k] = '[REDACTED]';
      continue;
    }
    out[k] = redact(v, seen);
  }
  return out;
};

const sanitizeFingerprintPart = (value: string) => {
  // Avoid accidentally grouping on PII (e.g. phone numbers / codes) while keeping useful clustering.
  return value.replace(/\d{5,}/g, '#');
};

const extractErrorTelemetry = (error: unknown): Record<string, unknown> => {
  if (error instanceof Error) {
    const ownProps: Record<string, unknown> = {};
    for (const key of Object.keys(error as unknown as Record<string, unknown>)) {
      if (key === 'name' || key === 'message' || key === 'stack') continue;
      ownProps[key] = redact((error as unknown as Record<string, unknown>)[key]);
    }
    return {
      kind: 'Error',
      name: error.name,
      message: error.message,
      stack: error.stack,
      ...(Object.keys(ownProps).length ? { props: ownProps } : {}),
      ...(asRecord((error as unknown as { cause?: unknown }).cause)
        ? { cause: redact((error as unknown as { cause?: unknown }).cause) }
        : {}),
    };
  }

  const obj = asRecord(error);
  if (!obj) return { kind: typeof error, value: redact(error) };

  const telemetry: Record<string, unknown> = {
    kind: 'object',
    keys: Object.keys(obj).slice(0, 50),
  };

  const msg =
    (typeof obj.message === 'string' && obj.message.trim() ? obj.message : undefined) ??
    (typeof obj.errMsg === 'string' && obj.errMsg.trim() ? obj.errMsg : undefined) ??
    (typeof obj.errmsg === 'string' && obj.errmsg.trim() ? obj.errmsg : undefined) ??
    (typeof obj.errorMessage === 'string' && obj.errorMessage.trim() ? obj.errorMessage : undefined) ??
    (typeof obj.error_message === 'string' && obj.error_message.trim() ? obj.error_message : undefined) ??
    (typeof obj.error_description === 'string' && obj.error_description.trim() ? obj.error_description : undefined) ??
    (typeof obj.errorDescription === 'string' && obj.errorDescription.trim() ? obj.errorDescription : undefined);
  if (msg) telemetry.message = msg;

  const code =
    (typeof obj.code === 'string' || typeof obj.code === 'number' ? obj.code : undefined) ??
    (typeof obj.errCode === 'string' || typeof obj.errCode === 'number' ? obj.errCode : undefined) ??
    (typeof obj.errcode === 'string' || typeof obj.errcode === 'number' ? obj.errcode : undefined) ??
    (typeof obj.errorCode === 'string' || typeof obj.errorCode === 'number' ? obj.errorCode : undefined);
  if (code !== undefined) telemetry.code = code;

  // Axios details (safe subset)
  if (looksLikeAxiosError(error)) {
    const axiosError = error as AxiosError<ApiErrorResponse>;
    telemetry.axios = {
      name: axiosError.name,
      message: axiosError.message,
      status: axiosError.response?.status,
      method: axiosError.config?.method,
      url: axiosError.config?.url,
      baseURL: axiosError.config?.baseURL,
      params: redact(axiosError.config?.params),
      data: redact(axiosError.config?.data),
      response: {
        data: redact(axiosError.response?.data),
        headers: redact(axiosError.response?.headers),
      },
    };
  }

  // CloudBase / Tencent style fields (safe subset)
  telemetry.cloudbase = {
    requestId: obj.requestId ?? obj.request_id,
    status: obj.status ?? obj.statusCode ?? obj.status_code,
    data: obj.data ? redact(obj.data) : undefined,
    details: obj.details ? redact(obj.details) : undefined,
  };

  return telemetry;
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

    const detail = obj.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;

    const errorMessage = obj.errorMessage ?? obj.error_message;
    if (typeof errorMessage === 'string' && errorMessage.trim()) return errorMessage;

    const errorDescription = obj.error_description ?? obj.errorDescription;
    if (typeof errorDescription === 'string' && errorDescription.trim()) return errorDescription;

    const code = obj.code ?? obj.errCode ?? obj.errcode ?? obj.errorCode;
    if ((typeof code === 'string' || typeof code === 'number') && String(code).trim()) {
      return `错误码：${code}`;
    }
  }

  if (error && typeof error === 'object') {
    if (looksLikeAxiosError(error)) {
      const axiosError = error as AxiosError<ApiErrorResponse>;
      if (axiosError.response) {
        const detail = axiosError.response.data?.detail;
        if (typeof detail === 'string' && detail.trim()) {
          return detail;
        }
        if (Array.isArray(detail) && detail.length) {
          return detail.join(', ');
        }
        return axiosError.response.data?.message || `请求失败（HTTP ${axiosError.response.status}）`;
      }
      if (axiosError.message) {
        return axiosError.message;
      }
    }
  }
  return '未知错误';
};

/**
 * 检查是否为权限错误
 */
export const isPermissionError = (error: unknown): boolean => {
  if (looksLikeAxiosError(error)) return (error as AxiosError).response?.status === 403;
  return false;
};

/**
 * 检查是否为认证错误
 */
export const isAuthError = (error: unknown): boolean => {
  if (looksLikeAxiosError(error)) return (error as AxiosError).response?.status === 401;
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
      scope.setExtra('url', window.location.href);
      scope.setExtra('pathname', window.location.pathname);
      scope.setExtra('userAgent', navigator.userAgent);
      scope.setContext('error', extractErrorTelemetry(error));

      const normalized =
        error instanceof Error
          ? error
          : new Error(extractErrorMessage(error), { cause: redact(error) });
      scope.setFingerprint([
        'ui_toast',
        context?.feature || 'unknown_feature',
        context?.action || 'unknown_action',
        sanitizeFingerprintPart(extractErrorMessage(error)),
      ]);
      Sentry.captureException(normalized);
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

  try {
    if (isPermissionError(error)) {
      message.error('您没有权限执行此操作');
      return;
    }

    const errorMessage = extractErrorMessage(error);
    const displayMessage =
      errorMessage && errorMessage !== '未知错误' ? errorMessage : defaultMessage;
    message.error(displayMessage);
  } catch (uiError) {
    // Avoid crashing the app when the UI toast system itself throws (e.g. CSS-in-JS failures).
    try {
      Sentry.captureException(
        uiError instanceof Error
          ? uiError
          : new Error('UI toast failed while handling an error', { cause: redact(uiError) })
      );
    } catch {
      // ignore
    }
    if (import.meta.env.DEV) {
      console.error('handleError: failed to show toast', uiError, 'original error:', error);
    }
  }
};

/**
 * 创建 mutation 错误处理函数
 */
export const createMutationErrorHandler = (defaultMessage: string) => {
  return (error: unknown) => {
    handleError(error, defaultMessage);
  };
};
