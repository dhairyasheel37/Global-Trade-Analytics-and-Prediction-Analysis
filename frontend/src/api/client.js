import axios from "axios";

export function resolveApiBaseUrl() {
  const runtimeRaw = typeof window !== "undefined" ? window.__RUNTIME_CONFIG__?.API_BASE_URL : "";
  const buildRaw = import.meta.env.VITE_API_BASE_URL;
  const raw = (runtimeRaw && runtimeRaw.trim()) || (buildRaw && buildRaw.trim()) || "/api";

  // Handle host-only injection (e.g., Render RENDER_EXTERNAL_URL host property)
  if (!raw.startsWith("/") && !raw.startsWith("http://") && !raw.startsWith("https://")) {
    const cleanHost = raw.replace(/\/+$/, "");
    return `https://${cleanHost}/api`;
  }
  return raw;
}

const API_BASE_URL = resolveApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Request Interceptor: Attach Bearer token from localStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("trade_auth_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Handle 401 expiry and synchronize React auth state
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      if (localStorage.getItem("trade_auth_token")) {
        localStorage.removeItem("trade_auth_token");
      }
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("trade-auth-expired"));
      }
    }
    return Promise.reject(error);
  }
);

export default api;
