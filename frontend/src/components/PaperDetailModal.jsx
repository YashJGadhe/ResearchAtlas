/**
 * PaperDetailModal — full preview of a paper, with citation formats.
 *
 * Opens when a paper title is clicked on /papers.
 * Closes on Esc, backdrop click, or the × button.
 */

import { useEffect, useMemo, useState } from "react";
import { getCitation } from "../utils/citationFormat.js";

const TAB_LABELS = {
  ieee: "IEEE",
  bibtex: "BibTeX",
  plain: "Plain text",
};

export default function PaperDetailModal({ paper, onClose }) {
  const [tab, setTab] = useState("ieee");
  const [copied, setCopied] = useState(false);

  // Close on Esc
  useEffect(() => {
    function onKey(e) {
      if (e.key === "Escape") onClose?.();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  // Prevent body scroll while open
  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, []);

  const citation = useMemo(
    () => getCitation(paper, tab),
    [paper, tab]
  );

  async function copyCitation() {
    try {
      await navigator.clipboard.writeText(citation);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard may fail on some browsers — ignore silently
    }
  }

  if (!paper) return null;

  const sources = paper.sources || (paper.source ? [paper.source] : []);

  return (
    <div
      className="pm-backdrop"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
    >
      <div className="pm-modal" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="pm-header">
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className="pm-header-label">Paper Details</div>
            <h2 className="pm-title">{paper.title || "Untitled paper"}</h2>
          </div>
          <button
            className="pm-close"
            onClick={onClose}
            aria-label="Close"
          >
            ×
          </button>
        </div>

        {/* Body */}
        <div className="pm-body">
          {/* ---- Citation ---- */}
          <div className="pm-section">
            <div className="pm-section-label">
              Citation
              <span style={{ flex: 1 }} />
              <div className="pm-tabs">
                {["ieee", "bibtex", "plain"].map((k) => (
                  <button
                    key={k}
                    className={`pm-tab ${tab === k ? "is-active" : ""}`}
                    onClick={() => { setTab(k); setCopied(false); }}
                  >
                    {TAB_LABELS[k]}
                  </button>
                ))}
              </div>
            </div>

            <div className="pm-citation-box">
              <pre className="pm-citation-text">{citation}</pre>
              <button
                type="button"
                className={`pm-copy-btn ${copied ? "is-copied" : ""}`}
                onClick={copyCitation}
              >
                {copied ? "✓ Copied" : "Copy"}
              </button>
            </div>
          </div>

          {/* ---- Details ---- */}
          <div className="pm-section">
            <div className="pm-section-label">Details</div>
            <div className="pm-details">
              <div className="pm-details-label">Authors</div>
              <div className="pm-details-value">
                {paper.authors?.length ? paper.authors.join(", ") : "—"}
              </div>

              <div className="pm-details-label">Year</div>
              <div className="pm-details-value">{paper.year ?? "—"}</div>

              <div className="pm-details-label">Venue</div>
              <div className="pm-details-value">{paper.journal || "—"}</div>

              <div className="pm-details-label">Work type</div>
              <div className="pm-details-value">{paper.work_type || "—"}</div>

              {paper.doi && (
                <>
                  <div className="pm-details-label">DOI</div>
                  <div className="pm-details-value is-mono">
                    <a
                      href={`https://doi.org/${paper.doi}`}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      {paper.doi}
                    </a>
                  </div>
                </>
              )}

              {paper.issn?.length > 0 && (
                <>
                  <div className="pm-details-label">ISSN</div>
                  <div className="pm-details-value is-mono">
                    {paper.issn.join(", ")}
                  </div>
                </>
              )}

              {paper.isbn?.length > 0 && (
                <>
                  <div className="pm-details-label">ISBN</div>
                  <div className="pm-details-value is-mono">
                    {paper.isbn.join(", ")}
                  </div>
                </>
              )}

              {paper.wos_uid && (
                <>
                  <div className="pm-details-label">WoS UID</div>
                  <div className="pm-details-value is-mono">
                    {paper.wos_uid}
                  </div>
                </>
              )}

              {paper.faculty_name && (
                <>
                  <div className="pm-details-label">Faculty</div>
                  <div className="pm-details-value">{paper.faculty_name}</div>
                </>
              )}

              {sources.length > 0 && (
                <>
                  <div className="pm-details-label">Sources</div>
                  <div className="pm-details-value">
                    <div className="pm-sources">
                      {sources.map((s) => (
                        <span key={s} className="badge badge-neutral">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Actions */}
        {(paper.doi || paper.source_url) && (
          <div className="pm-actions">
            {paper.doi && (
              <a
                className="btn btn-primary btn-sm"
                href={`https://doi.org/${paper.doi}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open DOI ↗
              </a>
            )}
            {paper.source_url && (
              <a
                className="btn btn-secondary btn-sm"
                href={paper.source_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open source ↗
              </a>
            )}
          </div>
        )}
      </div>
    </div>
  );
}