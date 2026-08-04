"use client";

import type { TokenPair, User } from "@veriom/shared";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { apiFetch } from "./api";

const TOKEN_STORAGE_KEY = "veriom.access_token";

interface AuthContextValue {
  user: User | null;
  accessToken: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const storedToken = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!storedToken) {
      setIsLoading(false);
      return;
    }
    apiFetch<User>("/auth/me", { token: storedToken })
      .then((currentUser) => {
        setAccessToken(storedToken);
        setUser(currentUser);
      })
      .catch(() => {
        window.localStorage.removeItem(TOKEN_STORAGE_KEY);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const applyToken = useCallback(async (token: string) => {
    const currentUser = await apiFetch<User>("/auth/me", { token });
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    setAccessToken(token);
    setUser(currentUser);
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const tokens = await apiFetch<TokenPair>("/auth/login", { method: "POST", body: { email, password } });
      await applyToken(tokens.access_token);
    },
    [applyToken],
  );

  const register = useCallback(
    async (email: string, password: string, fullName: string) => {
      await apiFetch("/auth/register", { method: "POST", body: { email, password, full_name: fullName } });
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(() => {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    setAccessToken(null);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, accessToken, isLoading, login, register, logout }),
    [user, accessToken, isLoading, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
