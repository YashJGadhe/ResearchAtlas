/**
 * DeletedFacultyCardMobile — mobile card for one deleted faculty.
 */

export default function DeletedFacultyCardMobile({ faculty: f, onRestore, restoring }) {
  return (
    <article className="faculty-card is-deleted">
      <header className="faculty-card-header">
        <div style={{ minWidth: 0, flex: 1 }}>
          <h3 className="faculty-card-name">{f.name}</h3>
          <div className="faculty-card-sub">
            {f.designation || "—"} · {f.department || "—"}
          </div>
          <div className="faculty-card-updated">
            Deleted{" "}
            {f.deleted_at
              ? new Date(f.deleted_at).toLocaleString()
              : "—"}
          </div>
        </div>
      </header>

      <div className="faculty-card-actions">
        <button
          className="btn btn-primary btn-sm"
          onClick={() => onRestore(f.id, f.name)}
          disabled={restoring}
          style={{ gridColumn: "1 / -1" }}
        >
          {restoring ? (
            <>
              <span className="spinner" /> Restoring…
            </>
          ) : (
            "Restore"
          )}
        </button>
      </div>
    </article>
  );
}