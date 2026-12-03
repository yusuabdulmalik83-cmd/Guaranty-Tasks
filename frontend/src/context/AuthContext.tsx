import { createContext, useCallback, useEffect, useState, type ReactNode } from "react";

import { api, tokenStorage } from "@/lib/api";
import type { LoginResponse, Me } from "@/types";

interface AuthContextValue {
  user: Me | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshMe = useCallback(async () => {
    if (!tokenStorage.getAccess()) {
      setUser(null);
      return;
    }
    try {
      const me = await api.get<Me>("/me/");
      setUser(me);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    refreshMe().finally(() => setIsLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const data = await api.postPublic<LoginResponse>("/auth/login/", { email, password });
    tokenStorage.set(data.access, data.refresh);
    await refreshMe();
  }, [refreshMe]);

  const logout = useCallback(async () => {
    const refresh = tokenStorage.getRefresh();
    tokenStorage.clear();
    setUser(null);
    if (refresh) {
      // Best-effort — the user is logged out client-side regardless of
      // whether the blacklist call itself succeeds.
      api.post("/auth/logout/", { refresh }).catch(() => undefined);
    }
  }, []);

  return (
    <AuthContext.Provider value={{ user, isLoading, isAuthenticated: !!user, login, logout, refreshMe }}>
      {children}
    </AuthContext.Provider>
  );
}
