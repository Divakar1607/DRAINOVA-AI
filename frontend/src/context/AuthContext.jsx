import React, { createContext, useContext, useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const onUnauthorized = () => setUser(null);
    window.addEventListener("dg-unauthorized", onUnauthorized);
    const token = localStorage.getItem("dg_token");
    if (!token) {
      setLoading(false);
      return () => window.removeEventListener("dg-unauthorized", onUnauthorized);
    }
    enterpriseApi
      .me()
      .then((u) => setUser(u))
      .catch(() => localStorage.removeItem("dg_token"))
      .finally(() => setLoading(false));
    return () => window.removeEventListener("dg-unauthorized", onUnauthorized);
  }, []);

  const login = async (username, password) => {
    const res = await enterpriseApi.login(username, password);
    localStorage.setItem("dg_token", res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload) => {
    const res = await enterpriseApi.register(payload);
    localStorage.setItem("dg_token", res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    localStorage.removeItem("dg_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
