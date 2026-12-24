export default function RegistrationCardMobile({ reg, onReview }) {
  return (
    <article className="user-card">
      <header style={{ marginBottom: "var(--space-3)" }}>
        <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 2 }}>
          {reg.name}
        </div>
        <div
          style={{
            fontSize: 12,
            fontFamily: "var(--font-mono)",
            color: "var(--text-secondary)",
            wordBreak: "break-all",
          }}
        >
          {reg.email}
        </div>
        <div style={{ fontSize: 11, color: "var(--text-tertiary)", marginTop: 4 }}>
          {reg.gender || "—"} · Registered{" "}
          {reg.created_at ? new Date(reg.created_at).toLocaleString() : "—"}
        </div>
      </header>

      <div className="user-card-actions">
        <button
          className="btn btn-primary btn-sm"
          onClick={() => onReview(reg)}
          style={{ gridColumn: "1 / -1" }}
        >
          Review
        </button>
      </div>
    </article>
  );
}