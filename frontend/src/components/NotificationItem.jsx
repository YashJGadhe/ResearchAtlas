/**
 * NotificationItem — one row in the dropdown or on the /notifications page.
 */

const PRIORITY_ICONS = {
  success: "✓",
  warning: "⚠",
  error: "✕",
  info: "🔔",
};

const PRIORITY_COLORS = {
  success: { bg: "#ECFDF5", fg: "#047857", dark: "#6EE7B7" },
  warning: { bg: "#FFFBEB", fg: "#B45309", dark: "#FCD34D" },
  error:   { bg: "#FEF2F2", fg: "#B91C1C", dark: "#FCA5A5" },
  info:    { bg: "#EFF6FF", fg: "#1E40AF", dark: "#93C5FD" },
};

export default function NotificationItem({
  notification,
  onOpen,
  onDelete,
  compact = false,
}) {
  const n = notification;
  const priority = n.priority || "info";
  const colors = PRIORITY_COLORS[priority] || PRIORITY_COLORS.info;

  return (
    <button
      type="button"
      className={`notif-item ${n.read ? "" : "is-unread"} ${
        compact ? "is-compact" : ""
      }`}
      onClick={() => onOpen?.(n)}
    >
      <span
        className="notif-item-icon"
        style={{
          background: colors.bg,
          color: colors.fg,
        }}
        aria-hidden="true"
      >
        {PRIORITY_ICONS[priority] || "🔔"}
      </span>

      <span className="notif-item-body">
        <span className="notif-item-title">{n.title}</span>
        {n.body && <span className="notif-item-text">{n.body}</span>}
        <span className="notif-item-time">{timeAgo(n.created_at)}</span>
      </span>

      {onDelete && (
        <span
          className="notif-item-delete"
          onClick={(e) => {
            e.stopPropagation();
            onDelete(n);
          }}
          role="button"
          tabIndex={0}
          aria-label="Delete notification"
        >
          ×
        </span>
      )}
    </button>
  );
}

function timeAgo(isoString) {
  if (!isoString) return "";
  try {
    const then = new Date(isoString).getTime();
    const now = Date.now();
    const diff = Math.max(0, now - then);
    const s = Math.floor(diff / 1000);
    if (s < 60) return "just now";
    const m = Math.floor(s / 60);
    if (m < 60) return `${m}m ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h}h ago`;
    const d = Math.floor(h / 24);
    if (d < 30) return `${d}d ago`;
    return `${Math.floor(d / 30)}mo ago`;
  } catch {
    return "";
  }
}