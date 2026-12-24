/**
 * ProfileSummaryCard — sidebar showing read-only account info
 * and a completion badge.
 */

export default function ProfileSummaryCard({ profile }) {
  const complete = !!profile.profile_completed;

  return (
    <aside
      className="card profile-sidebar"
      style={{ padding: "var(--space-5)" }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 14,
          marginBottom: "var(--space-4)",
        }}
      >
        <div
          style={{
            width: 52,
            height: 52,
            borderRadius: "50%",
            background: "var(--accent-subtle)",
            color: "var(--accent)",
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 20,
            fontWeight: 700,
          }}
        >
          {(profile.name || "?").slice(0, 1).toUpperCase()}
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div
            style={{
              fontWeight: 600,
              fontSize: 15,
              color: "var(--text-primary)",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
          >
            {profile.name}
          </div>
          <div
            className={`badge ${
              complete ? "badge-success" : "badge-warning"
            }`}
            style={{ marginTop: 6 }}
          >
            {complete ? "✓ Complete" : "⏳ Incomplete"}
          </div>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 10,
          fontSize: 13,
          borderTop: "1px solid var(--border)",
          paddingTop: "var(--space-4)",
        }}
      >
        <SummaryRow label="Atlas ID" value={profile.atlas_id} mono />
        <SummaryRow label="Email" value={profile.email} />
        <SummaryRow label="Department" value={profile.department || "—"} />
        <SummaryRow label="Salutation" value={profile.salutation || "—"} />
        <SummaryRow label="Gender" value={profile.gender || "—"} />
      </div>
    </aside>
  );
}

function SummaryRow({ label, value, mono }) {
  return (
    <div>
      <div
        style={{
          fontSize: 10,
          fontWeight: 600,
          color: "var(--text-tertiary)",
          textTransform: "uppercase",
          letterSpacing: "0.04em",
          marginBottom: 2,
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontSize: 13,
          fontWeight: 500,
          color: "var(--text-primary)",
          fontFamily: mono ? "var(--font-mono)" : "inherit",
          wordBreak: "break-word",
        }}
      >
        {value || "—"}
      </div>
    </div>
  );
}