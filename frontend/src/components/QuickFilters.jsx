/**
 * QuickFilters — one-click preset filter chips for the history page.
 *
 * Emits a filter object that the parent passes straight into the API.
 */

export default function QuickFilters({ activeKey, onApply }) {
  const presets = [
    {
      key: "failed_24h",
      label: "Failed (24h)",
      icon: "✕",
      color: "var(--error)",
      filters: {
        emailStatus: "failed",
        dateFrom: isoDate(-1),
      },
    },
    {
      key: "failed_all",
      label: "All failed",
      icon: "✕",
      color: "var(--error)",
      filters: { emailStatus: "failed" },
    },
    {
      key: "unread",
      label: "Unread only",
      icon: "•",
      color: "var(--accent)",
      filters: { read: false },
    },
    {
      key: "publications",
      label: "Publications",
      icon: "📄",
      color: "#7C3AED",
      filters: { type: "publication_new" },
    },
    {
      key: "today",
      label: "Today",
      icon: "📅",
      color: "#059669",
      filters: { dateFrom: isoDate(0) },
    },
  ];

  return (
    <div className="nh-quick-filters">
      {presets.map((p) => {
        const active = activeKey === p.key;
        return (
          <button
            key={p.key}
            type="button"
            className={`nh-quick-chip ${active ? "is-active" : ""}`}
            style={
              active
                ? { borderColor: p.color, color: p.color }
                : undefined
            }
            onClick={() => onApply(active ? null : p.key, p.filters)}
          >
            <span style={{ color: p.color, fontWeight: 700 }}>{p.icon}</span>
            {p.label}
          </button>
        );
      })}
    </div>
  );
}

// Return an ISO date string for N days ago (N=0 → today).
function isoDate(daysAgo) {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  return d.toISOString().slice(0, 10);
}