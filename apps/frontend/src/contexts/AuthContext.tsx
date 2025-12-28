import { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import type { UserResponse } from '../api/management/types';
import { tokenStorage, userStorage } from '../utils/storage';
import {
  getGetCurrentUserInfoApiManagementUsersMeGetQueryKey,
  useGetCurrentUserInfoApiManagementUsersMeGet,
} from '../api/management/users/users';
import { auth } from '../utils/cloudbase';

interface AuthContextType {
  user: UserResponse | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (token: string, user?: UserResponse) => void;
  logout: () => void;
  updateUser: (user: UserResponse) => void;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [token, setToken] = useState<string | null>(tokenStorage.get());
  const [user, setUser] = useState<UserResponse | null>(() => {
    const stored = userStorage.get();
    if (stored) {
      try {
        return JSON.parse(stored) as UserResponse;
      } catch {
        return null;
      }
    }
    return null;
  });

  const isAuthenticated = !!token && !!user;

  // 如果有 token，尝试获取用户信息
  const { data: currentUser, isLoading } = useGetCurrentUserInfoApiManagementUsersMeGet(
    {
      query: {
        queryKey: getGetCurrentUserInfoApiManagementUsersMeGetQueryKey(),
        enabled: !!token && !user,
        retry: false,
      },
    }
  );

  // 当获取到用户信息时更新状态
  useEffect(() => {
    if (currentUser && token) {
      setUser(currentUser);
      userStorage.set(JSON.stringify(currentUser));
    }
  }, [currentUser, token]);

  const login = (newToken: string, newUser?: UserResponse) => {
    tokenStorage.set(newToken);
    setToken(newToken);
    if (newUser) {
      userStorage.set(JSON.stringify(newUser));
      setUser(newUser);
    } else {
      // 如果没有提供用户信息，清除旧的用户信息，让 hook 自动获取
      userStorage.remove();
      setUser(null);
    }
  };

  const logout = async () => {
    try {
      await auth.signOut();
    } catch (error) {
      console.error('CloudBase signOut error:', error);
    }
    tokenStorage.remove();
    userStorage.remove();
    setToken(null);
    setUser(null);
  };

  const updateUser = (updatedUser: UserResponse) => {
    userStorage.set(JSON.stringify(updatedUser));
    setUser(updatedUser);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated,
        login,
        logout,
        updateUser,
        isLoading: isLoading && !!token && !user,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

