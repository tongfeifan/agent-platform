/**
 * localStorage 工具函数
 */

const AUTH_TOKEN_KEY = 'auth_token';
const USER_INFO_KEY = 'user_info';
const CURRENT_WORKSPACE_ID_KEY = 'current_workspace_id';

/**
 * Token 相关操作
 */
export const tokenStorage = {
  get: (): string | null => {
    return localStorage.getItem(AUTH_TOKEN_KEY);
  },
  set: (token: string): void => {
    localStorage.setItem(AUTH_TOKEN_KEY, token);
  },
  remove: (): void => {
    localStorage.removeItem(AUTH_TOKEN_KEY);
  },
};

/**
 * 用户信息相关操作
 */
export const userStorage = {
  get: (): string | null => {
    return localStorage.getItem(USER_INFO_KEY);
  },
  set: (userInfo: string): void => {
    localStorage.setItem(USER_INFO_KEY, userInfo);
  },
  remove: (): void => {
    localStorage.removeItem(USER_INFO_KEY);
  },
};

/**
 * 当前工作空间 ID 相关操作
 */
export const workspaceStorage = {
  get: (): number | null => {
    const data = localStorage.getItem(CURRENT_WORKSPACE_ID_KEY);
    if (!data) return null;
    try {
      return parseInt(data, 10);
    } catch {
      return null;
    }
  },
  set: (workspaceId: number): void => {
    localStorage.setItem(CURRENT_WORKSPACE_ID_KEY, workspaceId.toString());
  },
  remove: (): void => {
    localStorage.removeItem(CURRENT_WORKSPACE_ID_KEY);
  },
};
