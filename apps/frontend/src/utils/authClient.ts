import { auth } from './cloudbase';
import { tokenStorage, userStorage, workspaceStorage } from './storage';

let refreshInFlight: Promise<string | null> | null = null;

export const refreshAccessToken = async (): Promise<string | null> => {
  if (!refreshInFlight) {
    refreshInFlight = auth
      .getAccessToken()
      .then(({ accessToken }: { accessToken?: string }) => accessToken || null)
      .catch(() => null)
      .finally(() => {
        refreshInFlight = null;
      });
  }
  const refreshed = await refreshInFlight;
  if (refreshed) {
    tokenStorage.set(refreshed);
  }
  return refreshed;
};

export const clearAuthStorage = (): void => {
  tokenStorage.remove();
  userStorage.remove();
  workspaceStorage.remove();
};

export const redirectToLogin = (): void => {
  const currentPath = window.location.pathname;
  if (currentPath === '/login') return;
  const redirect = encodeURIComponent(
    window.location.pathname + window.location.search + window.location.hash
  );
  window.location.href = `/login?redirect=${redirect}`;
};

export const clearAuthAndRedirectToLogin = (): void => {
  clearAuthStorage();
  redirectToLogin();
};

export const authFetch = async (
  input: RequestInfo | URL,
  init: RequestInit = {}
): Promise<Response> => {
  const initialHeaders = new Headers(init.headers);
  if (!initialHeaders.has('Authorization')) {
    const token = tokenStorage.get();
    if (token) initialHeaders.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(input, { ...init, headers: initialHeaders });
  if (response.status !== 401) return response;

  const refreshed = await refreshAccessToken();
  if (!refreshed) {
    clearAuthAndRedirectToLogin();
    return response;
  }

  const retryHeaders = new Headers(init.headers);
  retryHeaders.set('Authorization', `Bearer ${refreshed}`);
  const retryResponse = await fetch(input, { ...init, headers: retryHeaders });
  if (retryResponse.status === 401) {
    clearAuthAndRedirectToLogin();
  }
  return retryResponse;
};

