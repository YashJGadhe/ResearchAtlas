/**
 * AuthContext — global auth state.
 *
 * Exposes:
 *   - user         : current user object or null
 *   - loading      : true while verifying token on app startup
 *   - isAuthenticated : boolean
 *   - login(creds) : logs in + stores token + sets user
 *   - logout()     : clears token + user
 */

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
} from "react";
import { authApi } from "../api/authApi.js";
import { tokenStorage } from "../api/axiosClient.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState(
    localStorage.getItem("research_atlas_view_mode") || "auto"
  );

  // ---------- On mount: try to restore session from token ----------
  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      const token = tokenStorage.get();
      if (!token) {
        if (!cancelled) setLoading(false);
        return;
      }

      try {
        const me = await authApi.me();
        if (!cancelled) {
          setUser(me);

          // Restore view mode from storage, but validate it against the user
          const stored = localStorage.getItem("research_atlas_view_mode");

          // Admin defaults to "admin", faculty defaults to "faculty"
          const roleDefault = me?.role === "admin" ? "admin" : "faculty";

          // Validate: faculty can only be in "faculty" view.
          // Admin with faculty_id can be in either. Admin without faculty_id
          // must be in "admin" view.
          let restored = stored || roleDefault;
          if (me?.role === "faculty") {
            restored = "faculty";
          } else if (me?.role === "admin" && !me?.faculty_id) {
            restored = "admin";
          } else if (restored !== "admin" && restored !== "faculty") {
            restored = roleDefault;
          }

          setViewMode(restored);
          localStorage.setItem("research_atlas_view_mode", restored);
        }
      } catch {
        // Token invalid/expired — interceptor will have already cleared it
        if (!cancelled) setUser(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  // ---------- login ----------
  const login = useCallback(async ({ email, password }) => {
    const data = await authApi.login({ email, password });
    tokenStorage.set(data.access_token);
    setUser(data.user);

    // ✅ Reset view mode based on the newly logged-in user's role.
    // Admins default to admin view; everyone else to faculty view.
    const freshMode = data.user?.role === "admin" ? "admin" : "faculty";
    setViewMode(freshMode);
    localStorage.setItem("research_atlas_view_mode", freshMode);

    return data.user;
  }, []);

  // ---------- refreshUser ----------
  const refreshUser = useCallback(async () => {
    try {
      const me = await authApi.me();
      setUser(me);
      return me;
    } catch {
      // Silent — leave existing user
      return null;
    }
  }, []);

  // ---------- logout ----------
  const logout = useCallback(() => {
    tokenStorage.clear();
    setUser(null);

    // ✅ Clear view mode so a stale value never leaks to the next user
    localStorage.removeItem("research_atlas_view_mode");
    setViewMode("auto");
  }, []);

  // ---------- View mode toggle (for admins with faculty_id) ----------
  const toggleViewMode = useCallback((mode) => {
    const next = mode || (viewMode === "admin" ? "faculty" : "admin");
    setViewMode(next);
    localStorage.setItem("research_atlas_view_mode", next);
  }, [viewMode]);

  const value = {
    user,
    loading,
    isAuthenticated: !!user,
    login,
    logout,
    refreshUser,
    viewMode,
    setViewMode,
    toggleViewMode,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// ---------- Hook ----------
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}