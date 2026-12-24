/**
 * Login page — split-screen auth layout.
 * Enforces @raisoni.net domain. Redirects to /dashboard on success.
 */

import { useState } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import AuthLayout from "../components/AuthLayout.jsx";
import FormField from "../components/FormField.jsx";
import LoadingButton from "../components/LoadingButton.jsx";

const ALLOWED_DOMAIN = "raisoni.net";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState("");
  const [showForgot, setShowForgot] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || "/dashboard";

  function validateEmail(value) {
    const v = value.trim().toLowerCase();
    if (!v) return "Email is required.";
    if (!v.includes("@")) return "Enter a valid email address.";
    if (!v.endsWith(`@${ALLOWED_DOMAIN}`)) {
      return `Email must end with @${ALLOWED_DOMAIN}`;
    }
    return "";
  }

  const emailError = email ? validateEmail(email) : "";

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    const emailErr = validateEmail(email);
    if (emailErr) {
      setError(emailErr);
      return;
    }

    try {
      await login({ email: email.trim().toLowerCase(), password });
      navigate(from, { replace: true });
    } catch (err) {
      const msg =
        err?.response?.data?.detail ||
        err?.message ||
        "Login failed. Check your email and password.";
      setError(typeof msg === "string" ? msg : "Login failed.");
    }
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to continue to Research Atlas"
      footer={
        <>
          Don't have an account? <Link to="/register">Register</Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="stack" noValidate>
        <FormField
          label="College Email"
          htmlFor="email"
          error={emailError}
          hint={!emailError && "Use your @raisoni.net email"}
        >
          <input
            id="email"
            type="email"
            className="input"
            placeholder="you@raisoni.net"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            autoFocus
            aria-invalid={!!emailError}
          />
        </FormField>

        <FormField label="Password" htmlFor="password">
          <div className="auth-password-row">
            <input
              id="password"
              type={showPwd ? "text" : "password"}
              className="input"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              style={{ paddingRight: 56 }}
            />
            <button
              type="button"
              className="auth-password-toggle"
              onClick={() => setShowPwd((v) => !v)}
              aria-label={showPwd ? "Hide password" : "Show password"}
            >
              {showPwd ? "Hide" : "Show"}
            </button>
          </div>
        </FormField>

        {error && (
          <div className="auth-error-banner" role="alert">
            <span className="auth-error-banner-icon" aria-hidden="true">⚠</span>
            <span>{error}</span>
          </div>
        )}

        <LoadingButton
          type="submit"
          className="btn btn-primary"
          style={{ padding: "10px 14px", marginTop: "var(--space-2)" }}
          loadingText="Signing in…"
        >
          Sign in
        </LoadingButton>
      </form>

      <p
        style={{
          textAlign: "center",
          marginTop: "var(--space-5)",
          fontSize: 13,
          color: "var(--text-secondary)",
        }}
      >
        Forgot password?{" "}
        <button
          type="button"
          onClick={() => setShowForgot(true)}
          style={{
            color: "var(--accent)",
            background: "none",
            border: "none",
            cursor: "pointer",
            padding: 0,
            font: "inherit",
            fontWeight: 500,
            textDecoration: "underline",
          }}
        >
          Contact admin
        </button>
      </p>

      {showForgot && (
        <div
          style={backdropStyle}
          onClick={() => setShowForgot(false)}
          role="dialog"
          aria-modal="true"
        >
          <div
            style={{ ...modalStyle, maxWidth: 440 }}
            onClick={(e) => e.stopPropagation()}
          >
            <h2 style={{ marginBottom: 8 }}>Forgot Password?</h2>
            <p
              style={{
                color: "var(--text-secondary)",
                fontSize: 13,
                marginBottom: 16,
              }}
            >
              Contact your Research Atlas administrator. They'll reset your
              password and share a temporary one.
            </p>

            <div
              style={{
                padding: "12px 14px",
                background: "var(--bg-subtle)",
                borderRadius: "var(--radius)",
                marginBottom: 16,
                fontSize: 13,
              }}
            >
              <div
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  color: "var(--text-secondary)",
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                  marginBottom: 6,
                }}
              >
                Administrator
              </div>
              <div style={{ fontWeight: 600, marginBottom: 2 }}>
                Dr. Shruti Thakur
              </div>
              <div style={{ color: "var(--text-secondary)" }}>
                shruti.thakur@raisoni.net
              </div>
            </div>

            <p
              style={{
                fontSize: 12,
                color: "var(--text-tertiary)",
                marginBottom: 16,
              }}
            >
              You'll be asked to change your password on your next login.
            </p>

            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button
                className="btn btn-primary"
                onClick={() => setShowForgot(false)}
              >
                Got it
              </button>
            </div>
          </div>
        </div>
      )}
    </AuthLayout>
  );
}

const backdropStyle = {
  position: "fixed",
  inset: 0,
  background: "rgba(17, 24, 39, 0.4)",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  zIndex: 1000,
  padding: "var(--space-4)",
};

const modalStyle = {
  background: "var(--bg-surface)",
  borderRadius: "var(--radius-lg)",
  boxShadow: "var(--shadow-lg)",
  padding: "var(--space-6)",
  width: "100%",
};