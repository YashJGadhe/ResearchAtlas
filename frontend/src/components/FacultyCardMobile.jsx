/**
 * FacultyCardMobile — mobile card for one faculty member.
 * Used on screens < 900px, in place of the wide metrics table.
 */

export default function FacultyCardMobile({
  faculty: f,
  metrics,
  isAdmin,
  viewMode,
  onFetch,
  onEdit,
  onDelete,
  onHistory,
  onAnalytics,
  fetching,
}) {
  const m = metrics || {};
  const gs = m.google_scholar || {};
  const sc = m.scopus || {};
  const wos = m.wos || {};
  const prev = m.previous || {};

  return (
    <article className="faculty-card">
      <header className="faculty-card-header">
        <div style={{ minWidth: 0, flex: 1 }}>
          <h3 className="faculty-card-name">{f.name}</h3>
          <div className="faculty-card-sub">
            {f.designation || "—"} · {f.department || "—"}
          </div>
          <div className="faculty-card-updated">
            {m.last_fetched
              ? `Updated ${timeAgo(m.last_fetched)}`
              : "Not fetched yet"}
          </div>
        </div>
      </header>

      <div className="faculty-metrics-grid">
        <MetricGroup
          label="Google Scholar"
          variant="gs"
          metrics={[
            { label: "Papers", value: gs.paper_count, prev: prev.google_scholar?.paper_count },
            { label: "Cites", value: gs.citation_count, prev: prev.google_scholar?.citation_count },
            { label: "h", value: gs.h_index, prev: prev.google_scholar?.h_index },
            { label: "i", value: gs.i_index, prev: prev.google_scholar?.i_index },
          ]}
          status={gs.status}
        />
        <MetricGroup
          label="Scopus"
          variant="scopus"
          metrics={[
            { label: "Papers", value: sc.paper_count, prev: prev.scopus?.paper_count },
            { label: "Cites", value: sc.citation_count, prev: prev.scopus?.citation_count },
            { label: "h", value: sc.h_index, prev: prev.scopus?.h_index },
          ]}
          status={sc.status}
        />
        <MetricGroup
          label="Web of Science"
          variant="wos"
          metrics={[
            { label: "Papers", value: wos.paper_count, prev: prev.wos?.paper_count },
            { label: "Cites", value: wos.citation_count, prev: prev.wos?.citation_count },
            { label: "h", value: wos.h_index, prev: prev.wos?.h_index },
          ]}
          status={wos.status}
        />
      </div>

      <div className="faculty-card-actions">
        <button className="btn btn-ghost btn-sm" onClick={onHistory}>
          History
        </button>
        <button className="btn btn-ghost btn-sm" onClick={onAnalytics}>
          Analytics
        </button>
        {isAdmin && viewMode === "admin" && (
          <>
            <button
              className="btn btn-secondary btn-sm"
              onClick={onFetch}
              disabled={fetching}
            >
              {fetching ? <span className="spinner" /> : "Fetch"}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={onEdit}>
              Edit
            </button>
            <button
              className="btn btn-ghost btn-sm"
              onClick={onDelete}
              style={{ color: "var(--error)" }}
            >
              Delete
            </button>
          </>
        )}
      </div>
    </article>
  );
}

function MetricGroup({ label, variant, metrics, status }) {
  const isMissing = status === "failed" || status === "partial";

  return (
    <div className={`faculty-metric-group ${variant}`}>
      <div className="faculty-metric-group-label">{label}</div>
      <div className="faculty-metric-values">
        {metrics.map((m, i) => (
          <MetricValue key={i} {...m} missing={isMissing} />
        ))}
      </div>
    </div>
  );
}

function MetricValue({ label, value, prev, missing }) {
  const v = value ?? 0;
  const hasPrev = prev != null;
  const delta = hasPrev ? v - prev : 0;
  const noData = missing || value == null;

  return (
    <div className="faculty-metric-value">
      <div
        className={`faculty-metric-value-num ${noData ? "is-missing" : ""}`}
      >
        {noData ? "—" : v}
        {hasPrev && delta !== 0 && !noData && (
          <span
            style={{
              marginLeft: 4,
              fontSize: 10,
              fontWeight: 500,
              color: delta > 0 ? "var(--success)" : "var(--error)",
            }}
          >
            {delta > 0 ? "↑" : "↓"}
            {Math.abs(delta)}
          </span>
        )}
      </div>
      <div className="faculty-metric-value-label">{label}</div>
    </div>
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