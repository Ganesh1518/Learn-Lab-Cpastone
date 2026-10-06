import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import * as authApi from "../api/authApi";
import { getStoredAccessToken, setStoredAccessToken } from "../api/client";
import { decodeJwt, isExpired } from "../utils/jwt";
import type { Role } from "../types/user";

export interface AuthUser {
  userId: string;
  email: string;
  role: Role;
}

interface AuthContextValue {
  user: AuthUser | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function userFromToken(token: string | null): AuthUser | null {
  if (!token) return null;
  const claims = decodeJwt(token);
  if (!claims || isExpired(claims)) return null;
  return { userId: claims.user_id, email: claims.email, role: claims.role };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(() => userFromToken(getStoredAccessToken()));

  const login = useCallback(async (email: string, password: string): Promise<void> => {
    const response = await authApi.login({ email, password });
    setStoredAccessToken(response.access_token);
    setUser(userFromToken(response.access_token));
  }, []);

  const register = useCallback(
    async (email: string, password: string, name: string): Promise<void> => {
      await authApi.register({ email, password, name });
    },
    [],
  );

  const logout = useCallback((): void => {
    setStoredAccessToken(null);
    setUser(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, isAuthenticated: user !== null, login, register, logout }),
    [user, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
