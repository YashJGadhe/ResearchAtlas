import { useState } from "react";
import { facultyApi } from "../api/facultyApi.js";
import { useToast } from "./Toast.jsx";
import EditFacultyModal from "./EditFacultyModal.jsx";
import HistoryModal from "./HistoryModal.jsx";
import AnalyticsModal from "./AnalyticsModal.jsx";
import FacultyCardMobile from "./FacultyCardMobile.jsx";

export default function FacultyTable({
  faculty,
  metricsByFacultyId,
  isAdmin,
  viewMode,
  onRefetch,
}) {
  const { showToast } = useToast();
  const [fetchingId, setFetchingId] = useState(null);
  const [editing, setEditing] = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [history, setHistory] = useState(null);
  const [analytics, setAnalytics] = useState(null);

  async function handleFetchOne(facultyId, name) {
    setFetchingId(facultyId);
    try {
      await facultyApi.fetchOne(facultyId);
      showToast(`Fetched metrics for ${name}`, "success");
      if (onRefetch) await onRefetch();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Fetch failed.", "error");
    } finally {
      setFetchingId(null);
    }
  }

  async function handleDelete(facultyId, name) {
    try {
      await facultyApi.remove(facultyId);
      showToast(`"${name}" moved to Deleted Faculty`, "success");
      setConfirmDelete(null);
      if (onRefetch) await onRefetch();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Delete failed.", "error");
    }
  }

  if (!faculty || faculty.length === 0) {
    return (
      <div
        className="card"
        style={{
          padding: "var(--space-8)",
          textAlign: "center",
          color: "var(--text-secondary)",
        }}
      >
        No faculty found.
      </div>
    );
  }

  return (
    <>
      {/* Desktop: table */}
      <div className="faculty-table-wrap">
      <div className="card" style={{ overflow: "hidden", padding: 0 }}>
      <div className="table-scroll">
            <table style={styles.table}>
            <thead>
              <tr>
                <th style={{ ...styles.th, ...styles.thSticky }}>Faculty</th>
                <th style={{ ...styles.th, ...styles.groupHeader, background: "#EFF6FF" }} colSpan={4}>Google Scholar</th>
                <th style={{ ...styles.th, ...styles.groupHeader, background: "#ECFDF5" }} colSpan={3}>Scopus</th>
                <th style={{ ...styles.th, ...styles.groupHeader, background: "#FEF3C7" }} colSpan={3}>Web of Science</th>
                <th style={{ ...styles.th, ...styles.thStickyRight }}>Actions</th>
              </tr>
              <tr>
                <th style={{ ...styles.th, ...styles.subHeader, ...styles.thSticky }}></th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#EFF6FF" }}>Papers</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#EFF6FF" }}>Citations</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#EFF6FF" }}>h-index</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#EFF6FF" }}>i-index</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#ECFDF5" }}>Papers</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#ECFDF5" }}>Citations</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#ECFDF5" }}>h-index</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#FEF3C7" }}>Papers</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#FEF3C7" }}>Citations</th>
                <th style={{ ...styles.th, ...styles.subHeader, background: "#FEF3C7" }}>h-index</th>
                <th style={{ ...styles.th, ...styles.subHeader, ...styles.thStickyRight }}></th>
              </tr>
            </thead>
            <tbody>
              {faculty.map((f) => {
                const m = metricsByFacultyId[f.id] || {};
                const gs = m.google_scholar || {};
                const sc = m.scopus || {};
                const wos = m.wos || {};
                const prev = m.previous || {};

                return (
                  <tr key={f.id} style={styles.tr}>
                    <td style={{ ...styles.td, ...styles.tdSticky }}>
                      <div style={{ fontWeight: 500 }}>{f.name}</div>
                      <div style={{ fontSize: 11, color: "var(--text-tertiary)" }}>
                        {f.designation} · {f.department}
                      </div>
                      <div
                        style={{
                          fontSize: 10,
                          color: "var(--text-tertiary)",
                          marginTop: 4,
                        }}
                      >
                        {m.last_fetched
                          ? `Updated ${timeAgo(m.last_fetched)}`
                          : "Not fetched yet"}
                      </div>
                    </td>

                    <td style={tdCenter}><Value value={gs.paper_count} prev={prev.google_scholar?.paper_count} status={gs.status} /></td>
                    <td style={tdCenter}><Value value={gs.citation_count} prev={prev.google_scholar?.citation_count} status={gs.status} /></td>
                    <td style={tdCenter}><Value value={gs.h_index} prev={prev.google_scholar?.h_index} status={gs.status} /></td>
                    <td style={tdCenter}><Value value={gs.i_index} prev={prev.google_scholar?.i_index} status={gs.status} /></td>

                    <td style={tdCenter}><Value value={sc.paper_count} prev={prev.scopus?.paper_count} status={sc.status} /></td>
                    <td style={tdCenter}><Value value={sc.citation_count} prev={prev.scopus?.citation_count} status={sc.status} /></td>
                    <td style={tdCenter}><Value value={sc.h_index} prev={prev.scopus?.h_index} status={sc.status} /></td>

                    <td style={tdCenter}><Value value={wos.paper_count} prev={prev.wos?.paper_count} status={wos.status} /></td>
                    <td style={tdCenter}><Value value={wos.citation_count} prev={prev.wos?.citation_count} status={wos.status} /></td>
                    <td style={tdCenter}><Value value={wos.h_index} prev={prev.wos?.h_index} status={wos.status} /></td>

                    <td style={{ ...styles.td, ...styles.tdStickyRight, textAlign: "center" }}>
                      <div className="row" style={{ gap: 6, justifyContent: "center", flexWrap: "wrap" }}>
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => setHistory(f)}
                          title="View fetch history"
                        >
                          History
                        </button>
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => setAnalytics(f)}
                          title="View year-wise analytics"
                        >
                          Analytics
                        </button>
                        {isAdmin && viewMode === "admin" && (
                          <>
                            <button
                              className="btn btn-secondary btn-sm"
                              onClick={() => handleFetchOne(f.id, f.name)}
                              disabled={fetchingId === f.id}
                            >
                              {fetchingId === f.id ? <span className="spinner" /> : "Fetch"}
                            </button>
                            <button
                              className="btn btn-ghost btn-sm"
                              onClick={() => setEditing(f)}
                              title="Edit faculty"
                            >
                              Edit
                            </button>
                            <button
                              className="btn btn-ghost btn-sm"
                              onClick={() => setConfirmDelete(f)}
                              title="Delete faculty"
                              style={{ color: "var(--error)" }}
                            >
                              Delete
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
      </div>
      
      {/* Mobile: cards */}
      <div className="faculty-cards-wrap">
        {faculty.map((f) => (
          <FacultyCardMobile
            key={f.id}
            faculty={f}
            metrics={metricsByFacultyId[f.id]}
            isAdmin={isAdmin}
            viewMode={viewMode}  /* <--- Add this line */
            fetching={fetchingId === f.id}
            onFetch={() => handleFetchOne(f.id, f.name)}
            onEdit={() => setEditing(f)}
            onDelete={() => setConfirmDelete(f)}
            onHistory={() => setHistory(f)}
            onAnalytics={() => setAnalytics(f)}
          />
        ))}
      </div>

      {editing && (
        <EditFacultyModal
          faculty={editing}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            setEditing(null);
            if (onRefetch) await onRefetch();
          }}
        />
      )}

      {confirmDelete && (
        <ConfirmDeleteModal
          faculty={confirmDelete}
          onCancel={() => setConfirmDelete(null)}
          onConfirm={() => handleDelete(confirmDelete.id, confirmDelete.name)}
        />
      )}

      {history && (
        <HistoryModal faculty={history} onClose={() => setHistory(null)} />
      )}

      {analytics && (
        <AnalyticsModal faculty={analytics} onClose={() => setAnalytics(null)} />
      )}
    </>
  );
}

// ---------------------------------------------------------------------------
// Value with delta
// ---------------------------------------------------------------------------
function Value({ value, prev, status }) {
  const isMissing = status === "failed" || status === "partial" || value == null;
  const current = value ?? 0;
  const hasPrev = prev != null;
  const delta = hasPrev ? current - prev : 0;

  let deltaEl = null;
  if (hasPrev && delta !== 0) {
    const isUp = delta > 0;
    deltaEl = (
      <span
        style={{
          marginLeft: 6,
          fontSize: 11,
          fontWeight: 500,
          color: isUp ? "var(--success)" : "var(--error)",
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {isUp ? "↑" : "↓"} {Math.abs(delta)}
      </span>
    );
  }

  return (
    <span
      style={{
        color: isMissing ? "var(--text-tertiary)" : "var(--text-primary)",
        fontWeight: isMissing ? 400 : 500,
        fontVariantNumeric: "tabular-nums",
        whiteSpace: "nowrap",
      }}
    >
      {current}
      {deltaEl}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Relative time — "3h ago", "2d ago"
// ---------------------------------------------------------------------------
function timeAgo(isoString) {
  try {
    const then = new Date(isoString).getTime();
    const now = Date.now();
    const diff = Math.max(0, now - then);
    const seconds = Math.floor(diff / 1000);
    if (seconds < 60) return "just now";
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    if (days < 30) return `${days}d ago`;
    const months = Math.floor(days / 30);
    return `${months}mo ago`;
  } catch {
    return "";
  }
}

// ---------------------------------------------------------------------------
// Delete confirm modal
// ---------------------------------------------------------------------------
function ConfirmDeleteModal({ faculty, onCancel, onConfirm }) {
  const [busy, setBusy] = useState(false);
  return (
    <div style={backdropStyle} onClick={onCancel}>
      <div
        style={{ ...modalStyle, maxWidth: 420 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Delete faculty?</h2>
        <p style={{ color: "var(--text-secondary)", marginBottom: 4 }}>
          <strong>{faculty.name}</strong> will be moved to <em>Deleted Faculty</em>.
        </p>
        <p style={{ color: "var(--text-tertiary)", fontSize: 12, marginBottom: 20 }}>
          They will be removed from the active table but can be restored later.
        </p>
        <div className="row" style={{ gap: 8 }}>
          <button className="btn btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <div className="spacer" />
          <button
            className="btn btn-primary"
            style={{ background: "var(--error)" }}
            onClick={async () => {
              setBusy(true);
              try {
                await onConfirm();
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            {busy ? <><span className="spinner" /> Deleting…</> : "Delete"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Styles
// ---------------------------------------------------------------------------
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
  maxWidth: 520,
};

const tdCenter = { padding: "12px", textAlign: "center", verticalAlign: "middle" };

const styles = {
  table: { width: "100%", borderCollapse: "collapse", fontSize: 13 },
  th: {
    padding: "10px 12px",
    textAlign: "left",
    fontWeight: 600,
    fontSize: 12,
    color: "var(--text-secondary)",
    background: "var(--bg-subtle)",
    borderBottom: "1px solid var(--border)",
    whiteSpace: "nowrap",
  },
  groupHeader: {
    textAlign: "center",
    fontSize: 12,
    fontWeight: 600,
    color: "var(--text-primary)",
    borderRight: "1px solid var(--border)",
  },
  subHeader: { fontSize: 11, fontWeight: 500, padding: "6px 10px" },
  thSticky: {
    position: "sticky",
    left: 0,
    zIndex: 2,
    minWidth: 220,
    borderRight: "1px solid var(--border)",
  },
  thStickyRight: {
    position: "sticky",
    right: 0,
    zIndex: 2,
    minWidth: 300,
    borderLeft: "1px solid var(--border)",
  },
  tr: { borderBottom: "1px solid var(--border)" },
  td: { padding: "12px", verticalAlign: "middle" },
  tdSticky: {
    position: "sticky",
    left: 0,
    background: "var(--bg-surface)",
    zIndex: 1,
    borderRight: "1px solid var(--border)",
  },
  tdStickyRight: {
    position: "sticky",
    right: 0,
    background: "var(--bg-surface)",
    zIndex: 1,
    borderLeft: "1px solid var(--border)",
  },
};