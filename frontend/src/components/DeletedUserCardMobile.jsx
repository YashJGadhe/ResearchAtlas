import RoleBadge from "./RoleBadge.jsx";

export default function DeletedUserCardMobile({ user: u, onRestore, restoring }) {
  return (
    <article className="user-card is-deleted">
      <header style={{ marginBottom: "var(--space-3)" }}>
        <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 2 }}>
          {u.name}
        </div>
        <div
          style={{
            fontSize: 12,
            fontFamily: "var(--font-mono)",
            color: "var(--text-secondary)",
            wordBreak: "break-all",
          }}
        >
          {u.email}
        </div>
        <div style={{ fontSize: 11, color: "var(--text-tertiary)", marginTop: 4 }}>
          Deleted {u.deleted_at ? new Date(u.deleted_at).toLocaleString() : "—"}
        </div>
      </header>

      <div style={{ marginBottom: "var(--space-3)" }}>
        <RoleBadge role={u.role} />
      </div>

      <div className="user-card-actions">
        <button
          className="btn btn-primary btn-sm"
          onClick={onRestore}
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