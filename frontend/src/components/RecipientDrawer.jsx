/**
 * RecipientDrawer — sliding panel showing all notifications for one user.
 */

import { useEffect, useState } from "react";
import { adminNotificationApi } from "../api/adminNotificationApi.js";

export default function RecipientDrawer({ userId, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const d = await adminNotificationApi.recipientHistory(userId, 30);
        if (!cancelled) setData(d);
      } catch (e) {
        if (!cancelled) setError(e?.response?.data?.detail || "Failed to load.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [userId]);

  // Close on Escape
  useEffect(() => {
    function onKey(e) { if (e.key === "Escape") onClose?.(); }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <>
      <div className="nh-drawer-backdrop" onClick={onClose} />
      <aside className="nh-drawer" role="dialog" aria-modal="true">
        <header className="nh-drawer-header">
          <div>
            <h2 style={{ marginBottom: 4, fontSize: 16 }}>
              {data?.user?.name || "Recipient"}
            </h2>
            <div
              style={{
                fontSize: 12,
                color: "var(--text-secondary)",
                fontFamily: "var(--font-mono)",
              }}
            >
              {data?.user?.email || userId}
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            style={{
              background: "transparent",
              border: "none",
              fontSize: 22,
              color: "var(--text-secondary)",
              cursor: "pointer",
              padding: 4,
            }}
          >
            ×
          </button>
        </header>

        <div className="nh-drawer-body">
          {loading && <div style={{ textAlign: "center" }}><span className="spinner" /></div>}
          {error && <div style={{ color: "var(--error)" }}>{error}</div>}

          {data && !loading && (
            <>
              <div className="nh-drawer-summary">
                <div className="nh-drawer-summary-cell">
                  <div className="nh-drawer-summary-value">{data.summary.total}</div>
                  <div className="nh-drawer-summary-label">Total received</div>
                </div>
                <div className="nh-drawer-summary-cell">
                  <div className="nh-drawer-summary-value">{data.summary.unread}</div>
                  <div className="nh-drawer-summary-label">Unread</div>
                </div>
                <div className="nh-drawer-summary-cell">
                  <div className="nh-drawer-summary-value">{data.summary.email_sent}</div>
                  <div className="nh-drawer-summary-label">Emails sent</div>
                </div>
                <div className="nh-drawer-summary-cell">
                  <div className="nh-drawer-summary-value" style={{ color: data.summary.email_failed > 0 ? "var(--error)" : undefined }}>
                    {data.summary.email_failed}
                  </div>
                  <div className="nh-drawer-summary-label">Emails failed</div>
                </div>
              </div>

              <h3 style={{ fontSize: 13, textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--text-tertiary)", marginBottom: 12 }}>
                Recent notifications
              </h3>

              {data.items.length === 0 ? (
                <div style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                  No notifications for this recipient.
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {data.items.map((n) => (
                    <div
                      key={n._id}
                      style={{
                        padding: "10px 12px",
                        border: "1px solid var(--border)",
                        borderRadius: "var(--radius)",
                        background: "var(--bg-surface)",
                      }}
                    >
                      <div style={{ fontSize: 13, fontWeight: 600 }}>
                        {n.title}
                      </div>
                      <div style={{ fontSize: 11, color: "var(--text-tertiary)", marginTop: 2 }}>
                        {new Date(n.created_at).toLocaleString()}
                        {n.email_status && (
                          <> · email: <strong>{n.email_status}</strong></>
                        )}
                        {n.read ? " · read" : " · unread"}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </aside>
    </>
  );
}