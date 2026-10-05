import { useCallback, useState } from "react";

import * as authApi from "../api/authApi";
import { getStoredAccessToken, setStoredAccessToken } from "../api/client";

export function useAuth() {
  const [accessToken, setAccessToken] = useState<string | null>(getStoredAccessToken());

  const login = useCallback(async (email: string, password: string): Promise<void> => {
    const response = await authApi.login({ email, password });
    setStoredAccessToken(response.access_token);
    setAccessToken(response.access_token);
  }, []);

  const register = useCallback(
    async (email: string, password: string, name: string): Promise<void> => {
      await authApi.register({ email, password, name });
    },
    [],
  );

  const logout = useCallback((): void => {
    setStoredAccessToken(null);
    setAccessToken(null);
  }, []);

  return {
    isAuthenticated: accessToken !== null,
    login,
    register,
    logout,
  };
}
