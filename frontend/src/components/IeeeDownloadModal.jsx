/**
 * IeeeDownloadModal — confirmation dialog before downloading
 * IEEE citations as a Word document.
 *
 * Shows a preview of what will be included (paper count, faculty count,
 * active filters) so the admin can verify before clicking Download.
 */

import { useEffect, useState } from "react";

export default function IeeeDownloadModal({
  paperCount,
  facultyCount,
  filters,
  onConfirm,
  onCancel,
}) {
  const [includeAlphabetical, setIncludeAlphabetical] = useState(false);
  const [busy, setBusy] = useState(false);

  // Close on Esc
  useEffect(() => {
    function onKey(e) {
      if (e.key === "Escape" && !busy) onCancel?.();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [busy, onCancel]);

  async function handleDownload() {
    setBusy(true);
    try {
      await onConfirm({ includeAlphabetical });
    } finally {
      setBusy(false);
    }
  }

  // Build a readable list of active filters
  const activeFilters = [];
  if (filters?.year?.length) activeFilters.push(`Year: ${filters.year.join(", ")}`);
  if (filters?.month) activeFilters.push(`Month: ${filters.month}`);
  if (filters?.dateFrom || filters?.dateTo) {
    activeFilters.push(
      `Date: ${filters.dateFrom || "—"} → ${filters.dateTo || "—"}`
    );
  }
  if (filters?.workType?.length)
    activeFilters.push(`Work type: ${filters.workType.join(", ")}`);
  if (filters?.source?.length)
    activeFilters.push(`Source: ${filters.source.join(", ")}`);
  if (filters?.quartile?.length)
    activeFilters.push(`Quartile: ${filters.quartile.join(", ")}`);
  if (filters?.joint) activeFilters.push(`Joint: ${filters.joint}`);
  if (filters?.doi && filters.doi !== "all")
    activeFilters.push(`DOI: ${filters.doi}`);
  if (filters?.query) activeFilters.push(`Search: "${filters.query}"`);

  return (
    <div
      className="pm-backdrop"
      style={{ zIndex: 1100 }}
      onClick={() => !busy && onCancel?.()}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="card"
        style={{
          width: "100%",
          maxWidth: 520,
          padding: "var(--space-6)",
          borderRadius: "var(--radius-lg)",
          boxShadow: "var(--shadow-lg)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Download IEEE Citations</h2>
        <p
          style={{
            color: "var(--text-secondary)",
            fontSize: 13,
            marginBottom: "var(--space-4)",
            lineHeight: 1.6,
          }}
        >
          A Word file will be generated with all matching papers in IEEE
          citation format (Times New Roman, 1" margins, editable).
        </p>

        {/* Preview */}
        <div
          style={{
            background: "var(--bg-subtle)",
            borderRadius: "var(--radius)",
            padding: "var(--space-4)",
            marginBottom: "var(--space-4)",
          }}
        >
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr auto",
              gap: "8px 16px",
              fontSize: 13,
            }}
          >
            <span style={{ color: "var(--text-tertiary)" }}>Total papers</span>
            <strong style={{ textAlign: "right" }}>{paperCount}</strong>

            <span style={{ color: "var(--text-tertiary)" }}>Faculty</span>
            <strong style={{ textAlign: "right" }}>{facultyCount}</strong>

            <span style={{ color: "var(--text-tertiary)" }}>
              Active filters
            </span>
            <strong style={{ textAlign: "right" }}>
              {activeFilters.length || "None"}
            </strong>
          </div>

          {activeFilters.length > 0 && (
            <div
              style={{
                marginTop: 12,
                paddingTop: 12,
                borderTop: "1px dashed var(--border)",
                fontSize: 12,
                color: "var(--text-secondary)",
                lineHeight: 1.6,
              }}
            >
              <div
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                  color: "var(--text-tertiary)",
                  marginBottom: 6,
                }}
              >
                Filters applied
              </div>
              {activeFilters.map((f, i) => (
                <div key={i}>• {f}</div>
              ))}
            </div>
          )}
        </div>

        {/* Options */}
        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
            fontSize: 13,
            cursor: "pointer",
            marginBottom: "var(--space-5)",
          }}
        >
          <input
            type="checkbox"
            checked={includeAlphabetical}
            onChange={(e) => setIncludeAlphabetical(e.target.checked)}
            disabled={busy}
          />
          Also include an alphabetical index at the end
        </label>

        {/* Actions */}
        <div className="row" style={{ gap: 8, justifyContent: "flex-end" }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={busy}
          >
            Cancel
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleDownload}
            disabled={busy || paperCount === 0}
          >
            {busy ? (
              <>
                <span className="spinner" /> Generating…
              </>
            ) : (
              "Download .docx"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}