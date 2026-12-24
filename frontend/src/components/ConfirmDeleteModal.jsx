/**
 * ConfirmDeleteModal — destructive-action confirmation with typed safety.
 *
 * The user must type `confirmWord` (default "DELETE") to enable the button.
 * Prevents accidental deletion.
 *
 * Usage:
 *   <ConfirmDeleteModal
 *     title="Delete all papers?"
 *     itemLabel="Dr. Mangala Madankar · 81 papers"
 *     warning="This action cannot be undone."
 *     onConfirm={async () => { ... }}
 *     onCancel={() => setOpen(false)}
 *   />
 */

import { useEffect, useRef, useState } from "react";

export default function ConfirmDeleteModal({
  title,
  itemLabel,
  warning,
  confirmWord = "DELETE",
  confirmLabel = "Delete",
  busy: externalBusy = false,
  onConfirm,
  onCancel,
}) {
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const inputRef = useRef(null);

  const matches = typed.trim() === confirmWord;
  const working = busy || externalBusy;

  // Focus the input on mount + Esc to cancel
  useEffect(() => {
    inputRef.current?.focus();

    function onKey(e) {
      if (e.key === "Escape" && !working) onCancel?.();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [working, onCancel]);

  async function handleConfirm() {
    if (!matches || working) return;
    setBusy(true);
    try {
      await onConfirm?.();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      style={backdropStyle}
      onClick={() => !working && onCancel?.()}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="card"
        style={modalStyle}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="row" style={{ gap: 12, marginBottom: 12 }}>
          <div
            aria-hidden="true"
            style={{
              width: 40,
              height: 40,
              borderRadius: 10,
              background: "#FEF2F2",
              color: "#B91C1C",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 20,
              flexShrink: 0,
            }}
          >
            ⚠️
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h2 style={{ marginBottom: 4 }}>{title}</h2>
            {itemLabel && (
              <div
                style={{
                  fontSize: 13,
                  color: "var(--text-secondary)",
                  wordBreak: "break-word",
                }}
              >
                {itemLabel}
              </div>
            )}
          </div>
        </div>

        {warning && (
          <div
            style={{
              padding: "10px 12px",
              background: "var(--error-bg)",
              border: "1px solid #FECACA",
              borderRadius: "var(--radius)",
              fontSize: 13,
              color: "#991B1B",
              lineHeight: 1.5,
              marginBottom: "var(--space-4)",
            }}
          >
            {warning}
          </div>
        )}

        <div style={{ marginBottom: "var(--space-4)" }}>
          <label
            style={{
              display: "block",
              fontSize: 12,
              fontWeight: 500,
              color: "var(--text-secondary)",
              marginBottom: 6,
            }}
          >
            Type{" "}
            <code
              style={{
                fontFamily: "var(--font-mono)",
                background: "var(--bg-subtle)",
                padding: "1px 6px",
                borderRadius: 4,
                fontSize: 12,
              }}
            >
              {confirmWord}
            </code>{" "}
            to confirm
          </label>
          <input
            ref={inputRef}
            type="text"
            className="input"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={confirmWord}
            autoComplete="off"
            spellCheck={false}
            disabled={working}
            onKeyDown={(e) => {
              if (e.key === "Enter" && matches) handleConfirm();
            }}
          />
        </div>

        <div className="row" style={{ gap: 8, justifyContent: "flex-end" }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={working}
          >
            Cancel
          </button>
          <button
            type="button"
            className="btn btn-primary"
            style={{
              background: matches ? "var(--error)" : undefined,
              opacity: matches ? 1 : 0.45,
              cursor: matches && !working ? "pointer" : "not-allowed",
            }}
            onClick={handleConfirm}
            disabled={!matches || working}
          >
            {working ? (
              <>
                <span className="spinner" /> Deleting…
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
  background: "rgba(17, 24, 39, 0.5)",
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
  maxWidth: 460,
};