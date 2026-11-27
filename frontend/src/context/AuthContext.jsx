import React, { useState, useEffect, useCallback } from "react";
import api from "../api/client";
import { AuthContext } from "./useAuth";

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem("trade_auth_token") || null);
  const [loading, setLoading] = useState(true);

  // Listen for 401 token-expiry notifications from axios client
  useEffect(() => {
    const handleExpired = () => {
      setToken(null);
      setUser(null);
      setLoading(false);
    };
    window.addEventListener("trade-auth-expired", handleExpired);
    return () => window.removeEventListener("trade-auth-expired", handleExpired);
  }, []);

  // Fetch current user details whenever token changes
  useEffect(() => {
    let cancelled = false;
    if (!token) {
      Promise.resolve().then(() => {
        if (!cancelled) {
          setUser(null);
          setLoading(false);
        }
      });
      return () => {
        cancelled = true;
      };
    }

    api
      .get("/auth/me")
      .then((response) => {
        if (!cancelled) setUser(response.data);
      })
      .catch((err) => {
        console.error("Auth validation failed:", err.response?.data || err.message);
        localStorage.removeItem("trade_auth_token");
        if (!cancelled) {
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [token]);

  const login = useCallback(async (username, password) => {
    try {
      const response = await api.post("/auth/login", { username, password });
      const { access_token, user: userData } = response.data;
      localStorage.setItem("trade_auth_token", access_token);
      setToken(access_token);
      setUser(userData);
      return { success: true, user: userData };
    } catch (err) {
      const errorMsg =
        err.response?.data?.detail || "Network error. Please check your connection to the server.";
      return { success: false, error: errorMsg };
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/auth/logout");
    } catch (err) {
      console.warn("Server logout notification skipped:", err.message);
    } finally {
      localStorage.removeItem("trade_auth_token");
      setToken(null);
      setUser(null);
    }
  }, []);

  const changePassword = useCallback(async (currentPassword, newPassword) => {
    const response = await api.post("/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
    return response.data;
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        isAdmin: user?.role === "ADMIN",
        loading,
        login,
        logout,
        changePassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
