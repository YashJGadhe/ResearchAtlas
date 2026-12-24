/**
 * NotificationHistoryRow — one row in the history table.
 * Renders the collapsed row, and (when expanded) a detail panel below.
 */

const PRIORITY_DOTS = {
  info: "is-info",
  success: "is-success",
  warning: "is-warning",
  error: "is-error",
};

const EMAIL_STATUS = {
  sent: { cls: "is-sent", label: "✓ Sent" },
  failed: { cls: "is-failed", label: "✕ Failed" },
  skipped: { cls: "is-skipped", label: "— Skipped" },
  pending: { cls: "is-pending", label: "… Pending" },
};

function timeAgo(isoString) {
  if (!isoString) return "";
  try {
    const then = new Date(isoString).getTime();
    const diff = Math.max(0, Date.now() - then);
    const s = Math.floor(diff / 1000);
    if (s < 60) return "just now";
    const m = Math.floor(s / 60);
    if (m < 60) return `${m}m ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h}h ago`;
    const d = Math.floor(h / 24);
    if (d < 30) return `${d}d ago`;
    return `${Math.floor(d / 30)}mo ago`;
  } catch { return ""; }
}

function fullTimestamp(isoString) {
  if (!isoString) return "—";
  try {
    return new Date(isoString).toLocaleString();
  } catch { return "—"; }
}

export default function NotificationHistoryRow({
  notification: n,
  expanded,
  onToggle,
  onOpenRecipient,
  selected,
  onSelectChange,
  onResend,
}) {
  const status = EMAIL_STATUS[n.email_status] || {
    cls: "is-legacy",
    label: "— Legacy",
  };
  const priorityCls = PRIORITY_DOTS[n.priority] || "is-info";

  return (
    <>
      <tr
        className={`nh-row ${expanded ? "is-expanded" : ""}`}
        onClick={onToggle}
      >
        <td
          className="nh-checkbox-col"
          onClick={(e) => e.stopPropagation()}
          data-label="Select"
        >
          <input
            type="checkbox"
            checked={!!selected}
            onChange={(e) => onSelectChange(e.target.checked)}
            aria-label="Select notification"
          />
        </td>

        <td data-label="When">
          <div style={{ fontWeight: 500 }}>{timeAgo(n.created_at)}</div>
        </td>

        <td data-label="Recipient">
          <div className="nh-recipient">
            <span className="nh-recipient-name">
              {n.recipient_name || "Unknown"}
            </span>
            <span className="nh-recipient-email">
              {n.recipient_email || "(no email)"}
            </span>
          </div>
        </td>

        <td data-label="Type">
          <span className="badge badge-neutral" style={{ fontSize: 11 }}>
            {n.type}
          </span>
        </td>

        <td data-label="Priority">
          <span className={`nh-priority ${priorityCls}`} />
          {n.priority || "info"}
        </td>

        <td data-label="Email">
          <span className={`nh-status ${status.cls}`}>{status.label}</span>
        </td>

        <td data-label="Read">
          <span className={`nh-read ${n.read ? "" : "is-unread"}`}>
            {n.read ? "✓ Read" : "• Unread"}
          </span>
        </td>
      </tr>

      {expanded && (
        <tr className="nh-expanded-row">
          <td colSpan={7}>
            <div className="nh-expanded">
              <div className="nh-expanded-section">
                <div className="nh-expanded-label">Title</div>
                <div className="nh-expanded-title">{n.title}</div>
              </div>

              {n.body && (
                <div className="nh-expanded-section">
                  <div className="nh-expanded-label">Body</div>
                  <div className="nh-expanded-body">{n.body}</div>
                </div>
              )}

              <div className="nh-expanded-section">
                <div className="nh-expanded-label">Timeline</div>
                <div className="nh-expanded-value">
                  Created: {fullTimestamp(n.created_at)}
                  <br />
                  {n.email_sent_at && (
                    <>
                      Email sent: {fullTimestamp(n.email_sent_at)}
                      <br />
                    </>
                  )}
                  {n.read_at && (
                    <>
                      Read: {fullTimestamp(n.read_at)}
                      <br />
                    </>
                  )}
                </div>
              </div>

              {n.email_error && (
                <div className="nh-expanded-section">
                  <div className="nh-expanded-label">Email Error</div>
                  <div
                    className="nh-expanded-value"
                    style={{ color: "var(--error)" }}
                  >
                    {n.email_error}
                  </div>
                </div>
              )}

              {n.meta && Object.keys(n.meta).length > 0 && (
                <div className="nh-expanded-section">
                  <div className="nh-expanded-label">Metadata</div>
                  <div
                    className="nh-expanded-value"
                    style={{
                      fontFamily: "var(--font-mono)",
                      fontSize: 11,
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {JSON.stringify(n.meta, null, 2)}
                  </div>
                </div>
              )}

              <div className="nh-expanded-actions">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    onOpenRecipient?.();
                  }}
                >
                  View all for recipient →
                </button>

                {n.link && (
                  <a
                    className="btn btn-secondary btn-sm"
                    href={n.link}
                    onClick={(e) => e.stopPropagation()}
                  >
                    Open link ↗
                  </a>
                )}

                {onResend && (
                  <button
                    className="btn btn-ghost btn-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      onResend?.();
                    }}
                  >
                    Re-send email
                  </button>
                )}
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}