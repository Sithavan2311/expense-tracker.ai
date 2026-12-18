import React, { createContext, useContext, useEffect, useState } from 'react';
import { authService } from '../services/financeService';
import { getStoredToken } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      if (!getStoredToken()) {
        if (active) setLoading(false);
        return;
      }
      try {
        const currentUser = await authService.getCurrentUser();
        if (active) setUser(currentUser);
      } catch {
        authService.logout();
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }
    restoreSession();
    return () => {
      active = false;
    };
  }, []);

  async function login(credentials) {
    const res = await authService.login(credentials);
    setUser(res.user);
    return res.user;
  }

  async function register(payload) {
    const res = await authService.register(payload);
    setUser(res.user);
    return res.user;
  }

  async function updateProfile(payload) {
    const updated = await authService.updateProfile(payload);
    setUser(updated);
    return updated;
  }

  function logout() {
    authService.logout();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, updateProfile, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
