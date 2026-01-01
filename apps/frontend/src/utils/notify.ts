import { message } from 'antd';
import { handleError } from './errorHandler';

export const notifySuccess = (content: string): void => {
  message.success(content);
};

export const notifyError = (error: unknown, fallback: string): void => {
  handleError(error, fallback);
};

