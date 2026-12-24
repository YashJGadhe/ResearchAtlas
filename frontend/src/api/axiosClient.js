/**
 * Shared Axios instance.
 *
 * - Base URL points to `/api` — Vite's dev proxy rewrites it to
 *   `http://127.0.0.1:8000` in development.
 * - Request interceptor: injects the JWT `Authorization` header.
 * - Response interceptor: on 401, clears the token and redirects to /login.
 */

import axios from "axios";

const TOKEN_KEY = "research_atlas_token";

const axiosClient = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
  timeout: 120_000, // 2 minutes — full fetch-all can take a while
});

// ---------------- Request interceptor ----------------
axiosClient.interceptors.request.use(
  (config) => {
    // 1. Attach JWT
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // 2. Auto-append view_mode to faculty/papers requests
    const url = config.url || "";
    const shouldInjectViewMode =
      url.startsWith("/faculty") ||
      url.startsWith("/papers") ||
      url.startsWith("/profile") ||
      url.startsWith("/export");

    if (shouldInjectViewMode) {
      const mode = localStorage.getItem("research_atlas_view_mode") || "auto";
      // Only inject if the caller didn't explicitly set it
      if (!config.params || config.params.view_mode === undefined) {
        config.params = { ...(config.params || {}), view_mode: mode };
      }
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// ---------------- Response interceptor ----------------
axiosClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;

    // Token expired / invalid → clear and bounce to login.
    // But don't redirect if we're already on /login (avoid loops).
    if (status === 401 && !window.location.pathname.startsWith("/login")) {
      localStorage.removeItem(TOKEN_KEY);
      window.location.href = "/login";
    }

    return Promise.reject(error);
  }
);

// ---------------- Token helpers ----------------
export const tokenStorage = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export default axiosClient;