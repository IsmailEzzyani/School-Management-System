import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi } from "./endpoints";
import { tokenStorage } from "./client";
import type { MeResponse, Role, UserPublic } from "../types";

interface AuthContextValue {
  user: UserPublic | null;
  profile: Record<string, unknown> | null;
  role: Role | null;
  loading: boolean;
  login: (identifier: string, password: string) => Promise<UserPublic>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [profile, setProfile] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshMe = useCallback(async () => {
    if (!tokenStorage.getAccess()) {
      setUser(null);
      setProfile(null);
      return;
    }
    try {
      const me: MeResponse = await authApi.me();
      setUser(me.user);
      setProfile(me.profile);
    } catch {
      setUser(null);
      setProfile(null);
    }
  }, []);

  useEffect(() => {
    refreshMe().finally(() => setLoading(false));
  }, [refreshMe]);

  const login = useCallback(async (identifier: string, password: string) => {
    const tokens = await authApi.login(identifier, password);
    tokenStorage.set(tokens.access_token, tokens.refresh_token);
    const me = await authApi.me();
    setUser(me.user);
    setProfile(me.profile);
    return me.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout(tokenStorage.getRefresh() ?? undefined);
    } catch {
      /* ignore */
    }
    tokenStorage.clear();
    setUser(null);
    setProfile(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, profile, role: user?.role ?? null, loading, login, logout, refreshMe }),
    [user, profile, loading, login, logout, refreshMe]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
