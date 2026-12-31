import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api, ApiError, tokenStore } from '../../api/client';
import type { User } from '../../api/types';
import { AuthContext, type AuthContextValue, type RegisterData } from './context';

interface TokenOut {
  access_token: string;
  user: User;
}

type Session = Pick<AuthContextValue, 'status' | 'user'>;

/**
 * Kim jest użytkownik: GET /api/auth/me z tokenem z localStorage.
 * Przeterminowany token jest usuwany, a pytanie powtarzane bez niego
 * (w trybie demo backend odpowie wtedy użytkownikiem demo).
 */
async function whoAmI(): Promise<User | null> {
  try {
    return await api<User>('/auth/me');
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 401 || !tokenStore.get()) return null;
    tokenStore.clear();
    return api<User>('/auth/me').catch(() => null);
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session>({ status: 'loading', user: null });

  const refresh = useCallback(async () => {
    const user = await whoAmI();
    setSession(user ? { status: 'user', user } : { status: 'guest', user: null });
  }, []);

  useEffect(() => {
    let active = true;
    whoAmI().then((user) => {
      if (active) setSession(user ? { status: 'user', user } : { status: 'guest', user: null });
    });
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const result = await api<TokenOut>('/auth/login', { method: 'POST', body: { email, password } });
    tokenStore.set(result.access_token);
    setSession({ status: 'user', user: result.user });
  }, []);

  const register = useCallback(
    async (data: RegisterData) => {
      await api<User>('/auth/register', { method: 'POST', body: data });
      await login(data.email, data.password);
    },
    [login],
  );

  const logout = useCallback(async () => {
    tokenStore.clear();
    await refresh();
  }, [refresh]);

  const value = useMemo(() => ({ ...session, login, register, logout }), [session, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
