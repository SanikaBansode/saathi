import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { api, getToken, setToken } from '../api/client';
import type { Language, User } from '../api/types';
import { normalizeLanguage, useI18n } from '../i18n';

interface AuthValue {
  user: User | null;
  loading: boolean;
  login: (nickname: string, pin: string) => Promise<User>;
  register: (nickname: string, pin: string, language: Language) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<User | null>;
  updateUser: (payload: { language?: Language; goals?: string[] }) => Promise<User>;
  applyServerUser: (user: User) => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { setLang } = useI18n();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(() => Boolean(getToken()));

  const applyServerUser = useCallback(
    (next: User) => {
      setUser(next);
      setLang(normalizeLanguage(next.language));
    },
    [setLang]
  );

  const refreshUser = useCallback(async (): Promise<User | null> => {
    if (!getToken()) {
      setUser(null);
      return null;
    }
    try {
      const me = await api.me();
      applyServerUser(me);
      return me;
    } catch {
      setUser(null);
      return null;
    }
  }, [applyServerUser]);

  useEffect(() => {
    let active = true;
    if (getToken()) {
      refreshUser().finally(() => {
        if (active) setLoading(false);
      });
    } else {
      setLoading(false);
    }
    return () => {
      active = false;
    };
  }, [refreshUser]);

  useEffect(() => {
    const onUnauthorized = () => setUser(null);
    window.addEventListener('mindcare:unauthorized', onUnauthorized);
    return () => window.removeEventListener('mindcare:unauthorized', onUnauthorized);
  }, []);

  const login = useCallback(
    async (nickname: string, pin: string): Promise<User> => {
      const result = await api.login({ nickname, pin });
      setToken(result.access_token);
      applyServerUser(result.user);
      return result.user;
    },
    [applyServerUser]
  );

  const register = useCallback(
    async (nickname: string, pin: string, language: Language): Promise<User> => {
      const result = await api.register({ nickname, pin, language });
      setToken(result.access_token);
      applyServerUser(result.user);
      return result.user;
    },
    [applyServerUser]
  );

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const updateUser = useCallback(
    async (payload: { language?: Language; goals?: string[] }): Promise<User> => {
      const updated = await api.updateMe(payload);
      applyServerUser(updated);
      return updated;
    },
    [applyServerUser]
  );

  const value = useMemo(
    () => ({ user, loading, login, register, logout, refreshUser, updateUser, applyServerUser }),
    [user, loading, login, register, logout, refreshUser, updateUser, applyServerUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
