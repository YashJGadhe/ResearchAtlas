import { useEffect, useRef, useState } from "react";
import { exportApi } from "../api/exportApi.js";
import { snapshotApi } from "../api/snapshotApi.js";
import { useToast } from "./Toast.jsx";

/**
 * ReportsDropdown — a single button that opens a menu with all
 * report downloads + the "Take Monthly Snapshot" action.
 */
export default function ReportsDropdown() {
  const { showToast } = useToast();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(null);   // which action is running
  const [showSnapshotModal, setShowSnapshotModal] = useState(false);
  const ref = useRef(null);

  // ---- Close on outside click ----
  useEffect(() => {
    function onDocClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  // ---- Download handlers ----
  async function download(key, fn, label) {
    setBusy(key);
    try {
      const filename = await fn();
      showToast(`Downloaded ${filename}`, "success");
    } catch (err) {
      const msg =
        err?.response?.data?.detail || err?.message || `${label} failed.`;
      showToast(msg, "error");
    } finally {
      setBusy(null);
      setOpen(false);
    }
  }

  const menuItemStyle = (disabled) => ({
    display: "flex",
    alignItems: "center",
    gap: 10,
    width: "100%",
    padding: "9px 14px",
    fontSize: 13,
    textAlign: "left",
    background: "transparent",
    border: "none",
    color: disabled ? "var(--text-tertiary)" : "var(--text-primary)",
    cursor: disabled ? "not-allowed" : "pointer",
    transition: "background 0.1s",
  });

  return (
    <div ref={ref} style={{ position: "relative" }}>
      <button
        className="btn btn-secondary btn-sm"
        onClick={() => setOpen((v) => !v)}
        disabled={busy !== null}
      >
        {busy ? (
          <>
            <span className="spinner" /> Working…
          </>
        ) : (
          <>Reports ▾</>
        )}
      </button>

      {open && (
        <div
          style={{
            position: "absolute",
            top: "calc(100% + 6px)",
            right: 0,
            minWidth: 240,
            background: "var(--bg-surface)",
            border: "1px solid var(--border)",
            borderRadius: "var(--radius-lg)",
            boxShadow: "var(--shadow-lg)",
            padding: "6px 0",
            zIndex: 200,
          }}
        >
          <div style={{ padding: "4px 14px", fontSize: 11, color: "var(--text-tertiary)", fontWeight: 600, letterSpacing: "0.02em" }}>
            DOWNLOADS
          </div>

          <button
            style={menuItemStyle(false)}
            onClick={() => download("excel", () => exportApi.downloadExcel(), "Citation Metrics")}
            onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-subtle)")}
            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
          >
            📄 Citation Metrics (R&D 5)
          </button>

          <button
            style={menuItemStyle(false)}
            onClick={() => download("analytics", () => exportApi.downloadAnalytics(), "Year-wise Analytics")}
            onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-subtle)")}
            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
          >
            📊 Year-wise Analytics (Faculty Papers)
          </button>

          <button
            style={menuItemStyle(false)}
            onClick={() => download("deptrd", () => exportApi.downloadDepartmentRd(), "Department R&D")}
            onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-subtle)")}
            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
          >
            🏢 Department R&D
          </button>

          <button
            style={menuItemStyle(false)}
            onClick={() => download("mrd", () => snapshotApi.downloadMonthlyRd(), "Monthly R&D")}
            onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-subtle)")}
            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
          >
            📅 Monthly R&D
          </button>

          <div style={{ height: 1, background: "var(--border)", margin: "6px 0" }} />

          <div style={{ padding: "4px 14px", fontSize: 11, color: "var(--text-tertiary)", fontWeight: 600, letterSpacing: "0.02em" }}>
            ACTIONS
          </div>

          <button
            style={menuItemStyle(false)}
            onClick={() => {
              setOpen(false);
              setShowSnapshotModal(true);
            }}
            onMouseEnter={(e) => (e.currentTarget.style.background = "var(--bg-subtle)")}
            onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
          >
            🗓 Take Monthly Snapshot
          </button>
        </div>
      )}

      {showSnapshotModal && (
        <SnapshotModal
          onCancel={() => setShowSnapshotModal(false)}
          onDone={() => setShowSnapshotModal(false)}
        />
      )}
    </div>
  );
}

// ============================================================================
// Snapshot Modal
// ============================================================================
function SnapshotModal({ onCancel, onDone }) {
  const { showToast } = useToast();
  const now = new Date();

  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];

  // Year range: 5 years back → current
  const currentYear = now.getFullYear();
  const years = Array.from({ length: 6 }, (_, i) => currentYear - 5 + i);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res = await snapshotApi.take({ year, month });
      showToast(res.message || "Snapshot saved", "success");
      onDone();
    } catch (err) {
      setError(
        err?.response?.data?.detail || err?.message || "Snapshot failed."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={backdropStyle} onClick={onCancel}>
      <div style={{ ...modalStyle, maxWidth: 420 }} onClick={(e) => e.stopPropagation()}>
        <h2 style={{ marginBottom: 8 }}>Take Monthly Snapshot</h2>
        <p style={{ color: "var(--text-secondary)", fontSize: 13, marginBottom: 20 }}>
          Save a snapshot of the R&D data for the chosen month.
          Re-taking a month overwrites the previous snapshot.
        </p>

        <form onSubmit={handleSubmit} className="stack">
          <div className="row" style={{ gap: 12 }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Month</label>
              <select
                className="input"
                value={month}
                onChange={(e) => setMonth(Number(e.target.value))}
              >
                {MONTH_NAMES.map((m, i) => (
                  <option key={m} value={i + 1}>{m}</option>
                ))}
              </select>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Year</label>
              <select
                className="input"
                value={year}
                onChange={(e) => setYear(Number(e.target.value))}
              >
                {years.map((y) => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
          </div>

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
            <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={busy}>
              Cancel
            </button>
            <div className="spacer" />
            <button type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? <><span className="spinner" /> Saving…</> : "Take Snapshot"}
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