import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../api/client";
import {
  clearPersistedSession,
  hydrateSession,
  initNativeShell,
  persistSession,
} from "../utils/mobile";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("ma_user");
    try {
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    initNativeShell();
    let mounted = true;
    (async () => {
      const { token, user: cachedUser } = await hydrateSession();
      if (!token) {
        if (mounted) setLoading(false);
        return;
      }
      if (cachedUser && mounted) {
        setUser(cachedUser);
      }
      try {
        const res = await api.get("/auth/me");
        if (mounted) {
          setUser(res.data);
          await persistSession(token, res.data);
        }
      } catch (err) {
        const status = err?.response?.status;
        if (status === 401 || status === 403) {
          await clearPersistedSession();
          if (mounted) setUser(null);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  const login = async (username, password) => {
    const res = await api.post("/auth/login", { username, password });
    const { access_token, user: userData } = res.data;
    await persistSession(access_token, userData);
    setUser(userData);
    return userData;
  };

  const logout = async () => {
    await clearPersistedSession();
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAdmin: user?.role === "MAIN_ADMIN" || user?.role === "MANAGER",
        isMainAdmin: user?.role === "MAIN_ADMIN",
        isManager: user?.role === "MANAGER",
        isStaff: user?.role === "STAFF",
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
