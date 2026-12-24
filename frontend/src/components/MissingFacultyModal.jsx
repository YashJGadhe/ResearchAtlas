/**
 * MissingFacultyModal — shows which faculty succeeded/failed for a source.
 *
 * Props:
 *   source     : "google_scholar" | "scopus" | "wos"
 *   sourceLabel: human label ("Google Scholar", "Scopus", "Web of Science")
 *   faculty    : list of active faculty [{id, name, identifiers}]
 *   metricsById: map { faculty_id: { [source]: { status, error } } }
 *   onClose    : callback
 */

import { useMemo } from "react";

const SOURCE_ID_KEY = {
  google_scholar: "google_scholar_id",
  scopus: "scopus_author_id",
  wos: "wos_author_id",
};

export default function MissingFacultyModal({
  source,
  sourceLabel,
  faculty,
  metricsById,
  onClose,
}) {
  const { succeeded, missing } = useMemo(() => {
    const ok = [];
    const bad = [];
    for (const f of faculty) {
      const m = metricsById[f.id]?.[source];
      if (m?.status === "success") {
        ok.push({ name: f.name, reason: null });
      } else {
        const idKey = SOURCE_ID_KEY[source];
        const hasId = !!f?.identifiers?.[idKey];
        let reason;
        if (!hasId) reason = `No ${sourceLabel} ID configured`;
        else if (!m) reason = "Never fetched";
        else if (m.error) reason = m.error;
        else reason = `Status: ${m.status || "unknown"}`;

        bad.push({ name: f.name, reason });
      }
    }
    return { succeeded: ok, missing: bad };
  }, [faculty, metricsById, source, sourceLabel]);

  const total = faculty.length;

  return (
    <div style={backdropStyle} onClick={onClose} role="dialog" aria-modal="true">
      <div
        className="card"
        style={modalStyle}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            gap: 12,
            marginBottom: "var(--space-4)",
          }}
        >
          <div>
            <h2 style={{ marginBottom: 4 }}>{sourceLabel}</h2>
            <p
              style={{
                fontSize: 13,
                color: "var(--text-secondary)",
                margin: 0,
              }}
            >
              {succeeded.length} of {total} succeeded
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            style={{
              background: "transparent",
              border: "none",
              fontSize: 20,
              lineHeight: 1,
              color: "var(--text-secondary)",
              cursor: "pointer",
              padding: 4,
            }}
          >
            ×
          </button>
        </div>

        {/* Missing */}
        {missing.length > 0 && (
          <div style={{ marginBottom: "var(--space-5)" }}>
            <h3
              style={{
                fontSize: 13,
                color: "var(--text-secondary)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: 8,
              }}
            >
              Missing · {missing.length}
            </h3>
            <ul style={listStyle}>
              {missing.map((f, i) => (
                <li key={i} style={itemStyle}>
                  <div style={{ fontWeight: 500, fontSize: 13 }}>{f.name}</div>
                  {f.reason && (
                    <div
                      style={{
                        fontSize: 11,
                        color: "var(--text-tertiary)",
                        marginTop: 2,
                      }}
                    >
                      {f.reason}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Succeeded */}
        {succeeded.length > 0 && (
          <div>
            <h3
              style={{
                fontSize: 13,
                color: "var(--text-secondary)",
                textTransform: "uppercase",
                letterSpacing: "0.04em",
                marginBottom: 8,
              }}
            >
              Fetched · {succeeded.length}
            </h3>
            <ul style={listStyle}>
              {succeeded.map((f, i) => (
                <li key={i} style={{ ...itemStyle, paddingTop: 6, paddingBottom: 6 }}>
                  <span
                    style={{
                      color: "var(--success)",
                      marginRight: 6,
                      fontSize: 12,
                    }}
                    aria-hidden="true"
                  >
                    ✓
                  </span>
                  <span style={{ fontSize: 13 }}>{f.name}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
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
  maxWidth: 480,
  maxHeight: "85vh",
  overflowY: "auto",
};

const listStyle = {
  listStyle: "none",
  padding: 0,
  margin: 0,
};

const itemStyle = {
  padding: "8px 10px",
  borderRadius: "var(--radius-sm)",
  background: "var(--bg-subtle)",
  marginBottom: 6,
};