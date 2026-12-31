import { createContext, useContext } from 'react';
import type { User } from '../../api/types';

export interface RegisterData {
  full_name: string;
  email: string;
  password: string;
}

export interface AuthContextValue {
  status: 'loading' | 'guest' | 'user';
  user: User | null;
  /** Loguje i zapamiętuje token. Rzuca ApiError z komunikatem z backendu. */
  login: (email: string, password: string) => Promise<void>;
  /** Zakłada konto (rola: specjalista) i od razu loguje. */
  register: (data: RegisterData) => Promise<void>;
  /** Usuwa token. Przycisk wylogowania dojdzie w US 2.6. */
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth działa tylko wewnątrz AuthProvider');
  return value;
}

/** Dokąd przejść po zalogowaniu: strona sprzed przekierowania albo dashboard. */
export function afterLoginPath(state: unknown): string {
  const from = (state as { from?: unknown } | null)?.from;
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') ? from : '/dashboard';
}
