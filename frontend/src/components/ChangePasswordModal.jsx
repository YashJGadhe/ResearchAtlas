import { useState } from "react";
import { authApi } from "../api/authApi.js";
import { useToast } from "./Toast.jsx";

export default function ChangePasswordModal({ onClose, onSuccess }) {
  const { showToast } = useToast();

  const [current, setCurrent] = useState("");
  const [newPass, setNewPass] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // ---- Password strength ----
  function strength(pwd) {
    let score = 0;
    if (pwd.length >= 8) score++;
    if (pwd.length >= 12) score++;
    if (/[a-z]/.test(pwd)) score++;
    if (/[A-Z]/.test(pwd)) score++;
    if (/\d/.test(pwd)) score++;
    if (/[^A-Za-z0-9]/.test(pwd)) score++;
    if (score <= 2) return { label: "Weak", color: "#EF4444", width: "33%" };
    if (score <= 4) return { label: "OK", color: "#F59E0B", width: "66%" };
    return { label: "Strong", color: "#10B981", width: "100%" };
  }

  const s = strength(newPass);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!current) return setError("Current password is required.");
    if (newPass.length < 8) return setError("New password must be at least 8 characters.");
    if (newPass !== confirm) return setError("Passwords do not match.");
    if (newPass === current) return setError("New password must differ from current.");

    setSaving(true);
    try {
      await authApi.changePassword({
        currentPassword: current,
        newPassword: newPass,
      });
      showToast("Password updated successfully", "success");
      if (onSuccess) onSuccess();
      onClose();
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to change password.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={backdropStyle} onClick={onClose}>
      <div
        style={{ ...modalStyle, maxWidth: 440 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Change Password</h2>
        <p style={{ color: "var(--text-secondary)", fontSize: 13, marginBottom: 20 }}>
          Choose a strong password you haven't used before.
        </p>

        <form onSubmit={handleSubmit} className="stack">
          <div>
            <label style={labelStyle}>Current password</label>
            <input
              type={showPassword ? "text" : "password"}
              className="input"
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
              required
              autoFocus
            />
          </div>

          <div>
            <label style={labelStyle}>New password</label>
            <input
              type={showPassword ? "text" : "password"}
              className="input"
              value={newPass}
              onChange={(e) => setNewPass(e.target.value)}
              required
              minLength={8}
            />
            {newPass && (
              <div style={{ marginTop: 6 }}>
                <div
                  style={{
                    height: 4,
                    borderRadius: 2,
                    background: "var(--bg-subtle)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: s.width,
                      height: "100%",
                      background: s.color,
                      transition: "width 0.15s, background 0.15s",
                    }}
                  />
                </div>
                <div
                  style={{
                    fontSize: 11,
                    color: s.color,
                    marginTop: 4,
                    fontWeight: 500,
                  }}
                >
                  Strength: {s.label}
                </div>
              </div>
            )}
          </div>

          <div>
            <label style={labelStyle}>Confirm new password</label>
            <input
              type={showPassword ? "text" : "password"}
              className="input"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
              minLength={8}
            />
          </div>

          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 6,
              fontSize: 12,
              color: "var(--text-secondary)",
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={showPassword}
              onChange={(e) => setShowPassword(e.target.checked)}
            />
            Show passwords
          </label>

          {error && (
            <div
              style={{
                padding: "10px 12px",
                background: "var(--error-bg)",
                color: "#B91C1C",
                borderRadius: "var(--radius)",
                fontSize: 13,
                border: "1px solid #FECACA",
              }}
            >
              {error}
            </div>
          )}

          <div className="row" style={{ gap: 8, marginTop: "var(--space-3)" }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClose}
              disabled={saving}
            >
              Cancel
            </button>
            <div className="spacer" />
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? (
                <>
                  <span className="spinner" /> Saving…
                </>
              ) : (
                "Change Password"
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-secondary)",
};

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