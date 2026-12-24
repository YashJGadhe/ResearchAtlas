/**
 * PaperMobileCard — mobile-only card layout for a single paper.
 * Replaces the desktop table row on screens < 769px.
 */

export default function PaperMobileCard({ paper: p, index, onTitleClick }) {
  const isNew = !!p.__isNew;

  const sources = p.sources || (p.source ? [p.source] : []);
  const authors = p.authors || [];
  const displayAuthors =
    authors.length > 3
      ? `${authors.slice(0, 3).join(", ")} +${authors.length - 3}`
      : authors.join(", ");

  return (
    <article className={`paper-card ${isNew ? "is-new" : ""}`}>
      <div className="paper-card-meta">
        <span
          style={{
            fontWeight: 600,
            color: "var(--text-tertiary)",
          }}
        >
          #{index + 1}
        </span>
        {p.year && <span>· {p.year}</span>}
        {p.work_type && (
          <span className="badge badge-neutral">{p.work_type}</span>
        )}
        {isNew && (
          <span
            className="badge"
            style={{ background: "#A7F3D0", color: "#047857" }}
          >
            NEW
          </span>
        )}
      </div>

      <h3
        className="paper-card-title"
        onClick={() => onTitleClick?.(p)}
        style={{ cursor: "pointer", color: "var(--accent)" }}
      >
        {p.title || "Untitled"}
      </h3>

      {p.faculty_name && (
        <div className="paper-card-row">
          <span className="paper-card-row-label">Faculty</span>
          <span className="paper-card-row-value">{p.faculty_name}</span>
        </div>
      )}

      {displayAuthors && (
        <div className="paper-card-row">
          <span className="paper-card-row-label">Authors</span>
          <span className="paper-card-row-value">{displayAuthors}</span>
        </div>
      )}

      {p.journal && (
        <div className="paper-card-row">
          <span className="paper-card-row-label">Journal</span>
          <span className="paper-card-row-value">{p.journal}</span>
        </div>
      )}

      {sources.length > 0 && (
        <div className="paper-card-row">
          <span className="paper-card-row-label">Source</span>
          <span className="paper-card-row-value">
            <span style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
              {sources.map((s) => (
                <span key={s} className="badge badge-neutral">
                  {s}
                </span>
              ))}
            </span>
          </span>
        </div>
      )}

      {p.doi && (
        <div className="paper-card-row">
          <span className="paper-card-row-label">DOI</span>
          <span
            className="paper-card-row-value"
            style={{ fontFamily: "var(--font-mono)", fontSize: 11 }}
          >
            {p.doi}
          </span>
        </div>
      )}

      {(p.doi || p.source_url) && (
        <div className="paper-card-actions">
          {p.doi && (
            <a
              href={`https://doi.org/${p.doi}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open DOI ↗
            </a>
          )}
          {p.source_url && (
            <a href={p.source_url} target="_blank" rel="noopener noreferrer">
              Source ↗
            </a>
          )}
        </div>
      )}
    </article>
  );
}