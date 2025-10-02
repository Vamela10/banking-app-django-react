import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import api, { clearAuthTokens, setAuthTokens } from '../api/http';
import type { AuthResponse, User } from '../api/types';

interface Credentials {
  username: string;
  password: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (credentials: Credentials) => Promise<void>;
  logout: () => Promise<void>;
  refreshCurrentUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<React.PropsWithChildren> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshCurrentUser = useCallback(async () => {
    try {
      const response = await api.get<User>('me/');
      setUser(response.data);
    } catch (error) {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    const hasToken = typeof window !== 'undefined' && !!window.localStorage.getItem('accessToken');
    if (!hasToken) {
      setLoading(false);
      return;
    }

    refreshCurrentUser().finally(() => setLoading(false));
  }, [refreshCurrentUser]);

  const login = useCallback(async (credentials: Credentials) => {
    const response = await api.post<AuthResponse>('token/', credentials);
    setAuthTokens({ access: response.data.access, refresh: response.data.refresh });
    setUser(response.data.user);
  }, []);

  const logout = useCallback(async () => {
    try {
      const refreshToken = typeof window !== 'undefined' ? window.localStorage.getItem('refreshToken') : null;
      if (refreshToken) {
        await api.post('logout/', { refresh: refreshToken });
      }
    } catch (error) {
    } finally {
      clearAuthTokens();
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, loading, login, logout, refreshCurrentUser }),
    [user, loading, login, logout, refreshCurrentUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = (): AuthContextValue => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
