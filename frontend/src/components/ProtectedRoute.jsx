/**
 * ProtectedRoute — redirects to /login when unauthenticated.
 *
 * While the token is being validated (loading=true), renders a
 * centered spinner to avoid flicker-redirecting.
 */

import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "var(--bg-app)",
        }}
      >
        <div className="stack" style={{ alignItems: "center" }}>
          <div className="spinner" style={{ color: "var(--accent)" }} />
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            Loading…
          </p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return children;
}