import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api, closeRt, getToken, setToken, setUnauthorizedHandler } from './api';

export interface User { sub: number; username: string; displayName: string; role: 'admin' | 'manager' | 'operator' }
interface Ctx {
  user: User | null; loading: boolean; login(u: string, p: string): Promise<void>; logout(): void; can(...roles: Array<'manager' | 'operator'>): boolean;
  /** 改自己的密码；成功后换用新 token，其他已登录的页面失效 */
  changePassword(oldPassword: string, newPassword: string): Promise<void>;
}

const AuthCtx = createContext<Ctx>(null as unknown as Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const logout = useCallback(() => { setToken(''); closeRt(); setUser(null); }, []);
  useEffect(() => {
    setUnauthorizedHandler(logout);
    if (!getToken()) { setLoading(false); return; }
    api<User>('/auth/me').then(setUser).catch(() => setToken('')).finally(() => setLoading(false));
  }, [logout]);
  const login = useCallback(async (username: string, password: string) => {
    const r = await api<{ token: string; user: User }>('/auth/login', { body: { username, password } });
    setToken(r.token); closeRt(); setUser(r.user);
  }, []);
  const changePassword = useCallback(async (oldPassword: string, newPassword: string) => {
    const r = await api<{ token: string }>('/auth/password', { body: { oldPassword, newPassword } });
    setToken(r.token);
  }, []);
  const can = useCallback((...roles: Array<'manager' | 'operator'>) => !!user && (user.role === 'admin' || roles.includes(user.role as 'manager' | 'operator')), [user]);
  const v = useMemo(() => ({ user, loading, login, logout, can, changePassword }), [user, loading, login, logout, can, changePassword]);
  return <AuthCtx.Provider value={v}>{children}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx);
