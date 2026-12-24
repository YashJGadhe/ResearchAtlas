import RoleBadge from "./RoleBadge.jsx";

export default function UserCardMobile({
  user: u,
  isSelf,
  onEdit,
  onDelete,
  onToggleActive,
}) {
  return (
    <article className="user-card">
      <header
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: "var(--space-3)",
          marginBottom: "var(--space-3)",
        }}
      >
        <div style={{ minWidth: 0, flex: 1 }}>
          <div
            style={{
              fontWeight: 600,
              fontSize: 14,
              marginBottom: 2,
              display: "flex",
              alignItems: "center",
              gap: 6,
              flexWrap: "wrap",
            }}
          >
            {u.name}
            {isSelf && (
              <span style={{ fontSize: 11, color: "var(--text-tertiary)" }}>
                (you)
              </span>
            )}
            {u.is_service_account && (
              <span
                style={{
                  fontSize: 10,
                  fontWeight: 600,
                  background: "#7C3AED",
                  color: "#fff",
                  padding: "2px 6px",
                  borderRadius: 3,
                }}
              >
                SERVICE
              </span>
            )}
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
        </div>
      </header>

      <div
        style={{
          display: "flex",
          gap: 6,
          marginBottom: "var(--space-3)",
          flexWrap: "wrap",
        }}
      >
        <RoleBadge role={u.role} />
        <span
          className={`badge ${
            u.is_active ? "badge-success" : "badge-warning"
          }`}
        >
          {u.is_active ? "active" : "inactive"}
        </span>
      </div>

      <div className="user-card-actions">
        <button className="btn btn-ghost btn-sm" onClick={onEdit}>
          Edit
        </button>
        {!u.is_service_account ? (
          <>
            <button
              className="btn btn-ghost btn-sm"
              onClick={onToggleActive}
              disabled={isSelf}
            >
              {u.is_active ? "Deactivate" : "Activate"}
            </button>
            <button
              className="btn btn-ghost btn-sm"
              style={{ color: "var(--error)" }}
              onClick={onDelete}
              disabled={isSelf}
            >
              Delete
            </button>
          </>
        ) : (
          <span
            style={{
              gridColumn: "1 / -1",
              fontSize: 11,
              color: "var(--text-tertiary)",
              textAlign: "center",
              padding: "6px 0",
            }}
          >
            🔒 Protected service account
          </span>
        )}
      </div>
    </article>
  );
}