import { useEffect, useState } from "react";
import { facultyApi } from "../api/facultyApi.js";

export default function HistoryModal({ faculty, onClose }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const res = await facultyApi.getHistory(faculty.id, 50);
        if (!cancelled) setHistory(res.items || []);
      } catch (err) {
        if (!cancelled) {
          setError(err?.response?.data?.detail || "Failed to load history.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [faculty.id]);

  return (
    <div style={backdropStyle} onClick={onClose}>
      <div
        style={{ ...modalStyle, maxWidth: 900 }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="row" style={{ marginBottom: "var(--space-4)" }}>
          <div>
            <h2 style={{ marginBottom: 4 }}>Fetch history</h2>
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              {faculty.name}
            </p>
          </div>
          <div className="spacer" />
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            ×
          </button>
        </div>

        {loading ? (
          <div style={{ textAlign: "center", padding: "var(--space-8)" }}>
            <div
              className="spinner"
              style={{ color: "var(--accent)", margin: "0 auto 12px" }}
            />
            Loading history…
          </div>
        ) : error ? (
          <div style={errorStyle}>{error}</div>
        ) : history.length === 0 ? (
          <div
            style={{
              textAlign: "center",
              padding: "var(--space-8)",
              color: "var(--text-secondary)",
            }}
          >
            No history yet. Run a fetch to record the first snapshot.
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table
              style={{
                width: "100%",
                borderCollapse: "collapse",
                fontSize: 12,
              }}
            >
              <thead>
                <tr>
                  <th rowSpan={2} style={{ ...thStyle, ...thLeft }}>
                    Fetched at
                  </th>
                  <th
                    colSpan={4}
                    style={{
                      ...thStyle,
                      textAlign: "center",
                      background: "#EFF6FF",
                    }}
                  >
                    Google Scholar
                  </th>
                  <th
                    colSpan={3}
                    style={{
                      ...thStyle,
                      textAlign: "center",
                      background: "#ECFDF5",
                    }}
                  >
                    Scopus
                  </th>
                  <th
                    colSpan={3}
                    style={{
                      ...thStyle,
                      textAlign: "center",
                      background: "#FEF3C7",
                    }}
                  >
                    Web of Science
                  </th>
                </tr>
                <tr>
                  <th style={{ ...thStyle, background: "#EFF6FF" }}>Papers</th>
                  <th style={{ ...thStyle, background: "#EFF6FF" }}>Cites</th>
                  <th style={{ ...thStyle, background: "#EFF6FF" }}>h</th>
                  <th style={{ ...thStyle, background: "#EFF6FF" }}>i10</th>
                  <th style={{ ...thStyle, background: "#ECFDF5" }}>Papers</th>
                  <th style={{ ...thStyle, background: "#ECFDF5" }}>Cites</th>
                  <th style={{ ...thStyle, background: "#ECFDF5" }}>h</th>
                  <th style={{ ...thStyle, background: "#FEF3C7" }}>Papers</th>
                  <th style={{ ...thStyle, background: "#FEF3C7" }}>Cites</th>
                  <th style={{ ...thStyle, background: "#FEF3C7" }}>h</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h, idx) => {
                  const gs = h.google_scholar || {};
                  const sc = h.scopus || {};
                  const wos = h.wos || {};
                  const isFirst = idx === 0;
                  return (
                    <tr
                      key={idx}
                      style={{
                        borderBottom: "1px solid var(--border)",
                        background: isFirst ? "var(--accent-subtle)" : "transparent",
                      }}
                    >
                      <td style={{ ...tdStyle, fontWeight: isFirst ? 600 : 400 }}>
                        {h.fetched_at
                          ? new Date(h.fetched_at).toLocaleString()
                          : "—"}
                        {isFirst && (
                          <span
                            style={{
                              marginLeft: 6,
                              fontSize: 10,
                              color: "var(--accent)",
                            }}
                          >
                            latest
                          </span>
                        )}
                      </td>

                      <td style={tdStyle}>{gs.paper_count ?? 0}</td>
                      <td style={tdStyle}>{gs.citation_count ?? 0}</td>
                      <td style={tdStyle}>{gs.h_index ?? 0}</td>
                      <td style={tdStyle}>{gs.i_index ?? 0}</td>

                      <td style={tdStyle}>{sc.paper_count ?? 0}</td>
                      <td style={tdStyle}>{sc.citation_count ?? 0}</td>
                      <td style={tdStyle}>{sc.h_index ?? 0}</td>

                      <td style={tdStyle}>{wos.paper_count ?? 0}</td>
                      <td style={tdStyle}>{wos.citation_count ?? 0}</td>
                      <td style={tdStyle}>{wos.h_index ?? 0}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <div
          className="row"
          style={{ marginTop: "var(--space-5)", justifyContent: "flex-end" }}
        >
          <button className="btn btn-secondary" onClick={onClose}>
            Close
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
  maxHeight: "90vh",
  overflowY: "auto",
};

const thStyle = {
  padding: "8px 10px",
  textAlign: "center",
  fontWeight: 600,
  fontSize: 11,
  color: "var(--text-secondary)",
  background: "var(--bg-subtle)",
  borderBottom: "1px solid var(--border)",
  whiteSpace: "nowrap",
};

const thLeft = {
  textAlign: "left",
  background: "var(--bg-subtle)",
};

const tdStyle = {
  padding: "8px 10px",
  textAlign: "center",
  fontVariantNumeric: "tabular-nums",
};

const errorStyle = {
  padding: "10px 12px",
  background: "var(--error-bg)",
  color: "#B91C1C",
  borderRadius: "var(--radius)",
  fontSize: 13,
  border: "1px solid #FECACA",
};