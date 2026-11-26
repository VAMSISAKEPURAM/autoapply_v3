import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api, setUnauthorizedHandler } from '@/services/apiClient';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [entitlement, setEntitlement] = useState(null);
  const [authenticated, setAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  const refreshAuth = useCallback(async () => {
    try {
      const data = await api.auth.me();
      if (data?.authenticated && data?.user) {
        setAuthenticated(true);
        setUser(data.user);
        setEntitlement(data.entitlement || data.user.entitlement || null);
      } else {
        setAuthenticated(false);
        setUser(null);
        setEntitlement(null);
      }
      return data;
    } catch {
      setAuthenticated(false);
      setUser(null);
      setEntitlement(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
    setUnauthorizedHandler(() => {
      setAuthenticated(false);
      setUser(null);
      setEntitlement(null);
    });
    return () => setUnauthorizedHandler(null);
  }, [refreshAuth]);

  const login = useCallback(async (email, password) => {
    const res = await api.auth.login(email, password);
    await refreshAuth();
    return res;
  }, [refreshAuth]);

  const register = useCallback(async (name, email, password, plan = 'free') => {
    const res = await api.auth.register(name, email, password, plan);
    await refreshAuth();
    return res;
  }, [refreshAuth]);

  const logout = useCallback(async () => {
    try {
      await api.auth.logout();
    } finally {
      setAuthenticated(false);
      setUser(null);
      setEntitlement(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        entitlement,
        authenticated,
        loading,
        refreshAuth,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}
