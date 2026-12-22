"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError, clearToken, getToken, setToken } from "@/lib/api";
import type { Me, SignupRequest } from "@/types/api";

type AuthStatus = "loading" | "authed" | "anon";

interface AuthContextValue {
  user: Me | null;
  status: AuthStatus;
  login: (email: string, password: string) => Promise<void>;
  signup: (body: SignupRequest) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (u: Me) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [user, setUserState] = useState<Me | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");

  useEffect(() => {
    let cancelled = false;
    if (!getToken()) {
      setStatus("anon");
      return;
    }
    api
      .getMe()
      .then((me) => {
        if (cancelled) return;
        setUserState(me);
        setStatus("authed");
      })
      .catch((e: unknown) => {
        if (cancelled) return;
        if (e instanceof ApiError && e.status === 401) clearToken();
        setStatus("anon");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const establish = useCallback(async (token: string) => {
    setToken(token);
    const me = await api.getMe();
    setUserState(me);
    setStatus("authed");
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await api.login({ email, password });
      await establish(res.access_token);
    },
    [establish],
  );

  const signup = useCallback(
    async (body: SignupRequest) => {
      const res = await api.signup(body);
      await establish(res.access_token);
    },
    [establish],
  );

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      /* token may already be invalid; still sign out locally */
    }
    clearToken();
    setUserState(null);
    setStatus("anon");
    router.replace("/login");
  }, [router]);

  const setUser = useCallback((u: Me) => setUserState(u), []);

  const value = useMemo(
    () => ({ user, status, login, signup, logout, setUser }),
    [user, status, login, signup, logout, setUser],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
