/**
 * Toast — top-right notification system.
 * Auto-repositions to top-center on mobile.
 */

import { createContext, useContext, useState, useCallback } from "react";

const ToastContext = createContext(null);

let nextId = 1;

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const dismiss = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showToast = useCallback(
    (message, type = "info", duration = 4000) => {
      const id = nextId++;
      setToasts((prev) => [...prev, { id, message, type }]);
      if (duration > 0) {
        setTimeout(() => dismiss(id), duration);
      }
      return id;
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ showToast, dismiss }}>
      {children}
      <ToastContainer toasts={toasts} onDismiss={dismiss} />
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside <ToastProvider>");
  return ctx;
}

// ---------------- Container ----------------

function ToastContainer({ toasts, onDismiss }) {
  if (toasts.length === 0) return null;

  return (
    <div className="toast-container">
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

function ToastItem({ toast, onDismiss }) {
  // Uses CSS variables so it adapts to theme automatically.
  // The inline palette picks up the *theme-aware* tokens.
  const palette = {
    success: { bg: "var(--success-bg)", fg: "var(--success)", bd: "var(--success)" },
    error:   { bg: "var(--error-bg)",   fg: "var(--error)",   bd: "var(--error)" },
    warning: { bg: "var(--warning-bg)", fg: "var(--warning)", bd: "var(--warning)" },
    info:    { bg: "var(--bg-surface)", fg: "var(--text-primary)", bd: "var(--border)" },
  }[toast.type] || {};

  return (
    <div
      className="toast-item"
      style={{
        background: palette.bg,
        color: palette.fg,
        borderColor: palette.bd,
      }}
    >
      <span className="toast-message">{toast.message}</span>
      <button
        className="toast-close"
        onClick={() => onDismiss(toast.id)}
        aria-label="Dismiss"
      >
        ×
      </button>
    </div>
  );
}