/**
 * ConfirmModal — reusable confirmation dialog.
 *
 * Usage:
 *   <ConfirmModal
 *     title="Clear all notifications?"
 *     message="This cannot be undone."
 *     confirmLabel="Clear all"
 *     destructive
 *     onConfirm={handleClear}
 *     onCancel={() => setOpen(false)}
 *   />
 */

import { useEffect } from "react";

export default function ConfirmModal({
  title,
  message,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  destructive = false,
  busy = false,
  onConfirm,
  onCancel,
}) {
  // Esc to cancel
  useEffect(() => {
    function onKey(e) {
      if (e.key === "Escape" && !busy) onCancel?.();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [busy, onCancel]);

  return (
    <div style={backdropStyle} onClick={() => !busy && onCancel?.()}>
      <div
        className="card"
        style={{ ...modalStyle, maxWidth: 440 }}
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        <h2 style={{ marginBottom: 8 }}>{title}</h2>
        {message && (
          <p
            style={{
              color: "var(--text-secondary)",
              fontSize: 13,
              lineHeight: 1.6,
              marginBottom: 20,
            }}
          >
            {message}
          </p>
        )}
        <div className="row" style={{ gap: 8 }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={busy}
          >
            {cancelLabel}
          </button>
          <div className="spacer" />
          <button
            type="button"
            className="btn btn-primary"
            style={destructive ? { background: "var(--error)" } : undefined}
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? (
              <>
                <span className="spinner" /> Working…
              </>
            ) : (
              confirmLabel
            )}
          </button>
        </div>
      </div>
    </div>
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