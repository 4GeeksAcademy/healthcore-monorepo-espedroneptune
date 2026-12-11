import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { apiRequest, apiJson } from "./api.js";

const TOKEN_KEY = "healthcore_access_token";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState("checking");

  function saveToken(value) {
    window.localStorage.setItem(TOKEN_KEY, value);
    setToken(value);
  }

  function clearAuth() {
    window.localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setStatus("anonymous");
  }

  async function loadCurrentUser() {
    const currentToken = window.localStorage.getItem(TOKEN_KEY);
    if (!currentToken) {
      setToken(null);
      setUser(null);
      setStatus("anonymous");
      return null;
    }
    setToken(currentToken);
    try {
      const account = await apiRequest("/auth/me");
      if (!account || typeof account !== "object" || Array.isArray(account)) throw new Error("The account response was invalid.");
      setUser(account);
      setStatus("authenticated");
      return account;
    } catch (error) {
      if (error.status === 401) clearAuth();
      else setStatus("error");
      throw error;
    }
  }

  async function login(email, password) {
    let result;
    try {
      result = await apiJson("/auth/login", "POST", { email, password }, { publicRequest: true });
    } catch (error) {
      clearAuth();
      throw error;
    }
    if (!result?.access_token) {
      clearAuth();
      throw new Error("The server did not return an access token.");
    }
    saveToken(result.access_token);
    try {
      const account = await apiRequest("/auth/me");
      if (!account || typeof account !== "object" || Array.isArray(account)) throw new Error("The account response was invalid.");
      setUser(account);
      setStatus("authenticated");
      return account;
    } catch (error) {
      clearAuth();
      throw error;
    }
  }

  async function register(payload) {
    return apiJson("/users", "POST", payload, { publicRequest: true });
  }

  function logout() {
    clearAuth();
    if (typeof window !== "undefined") window.location.assign("/login");
  }

  useEffect(() => {
    const handleUnauthorized = () => {
      clearAuth();
      if (!["/login", "/register", "/forgot-password", "/reset-password"].includes(window.location.pathname)) {
        window.location.assign("/login");
      }
    };
    window.addEventListener("healthcore:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("healthcore:unauthorized", handleUnauthorized);
  }, []);

  const value = useMemo(() => ({ token, user, status, login, register, logout, clearAuth, loadCurrentUser }), [token, user, status]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}

export function ProtectedRoute({ children }) {
  const { token, status, loadCurrentUser } = useAuth();
  const [checked, setChecked] = useState(false);
  useEffect(() => {
    let mounted = true;
    loadCurrentUser()
      .catch(() => {})
      .finally(() => {
        if (mounted) setChecked(true);
      });
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    if (checked && (!token || status === "anonymous")) window.location.replace("/login");
  }, [checked, token, status]);

  if (!checked || status === "checking") {
    return <main className="auth-loading" role="status">Checking your session…</main>;
  }
  if (status === "error") return <main className="auth-loading"><p role="alert">We could not verify your session. Check your connection and try again.</p><button type="button" className="supplier-submit" onClick={() => { setChecked(false); loadCurrentUser().catch(() => {}).finally(() => setChecked(true)); }}>Retry</button></main>;
  if (!token || status !== "authenticated") return <main className="auth-loading" role="status">Redirecting to sign in…</main>;
  return children;
}
